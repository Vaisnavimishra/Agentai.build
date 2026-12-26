
import base64
import hashlib
import io
import os
import wave

import anthropic
import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()  # reads API keys from the .env file
SARVAM_KEY = os.getenv("SARVAM_API_KEY", "").strip()
CLAUDE_KEY = os.getenv("ANTHROPIC_API_KEY", "").strip()
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-haiku-5-5")
SARVAM_URL = "https://api.sarvam.ai"

SYSTEM_PROMPT = (
    "You are Bolo, a friendly Hindi voice assistant. Always reply in simple, natural "
    "spoken Hindi in Devanagari script. Your reply is read aloud, so use 2 to 4 short "
    "sentences, with no markdown, lists, emojis or links. You have no live internet "
    "access; say so if asked for current news, weather or prices."
)


def sarvam_post(path, **kwargs):
    """Call a Sarvam API and turn failures into readable messages."""
    r = requests.post(f"{SARVAM_URL}/{path}", timeout=60,
                      headers={"api-subscription-key": SARVAM_KEY}, **kwargs)
    if r.status_code in (401, 403):
        raise RuntimeError("Sarvam API key गलत है। .env फ़ाइल जाँचें।")
    if r.status_code == 429:
        raise RuntimeError("Sarvam की सीमा पूरी हो गई। थोड़ा रुकें या credits जाँचें।")
    if not r.ok:
        raise RuntimeError(f"Sarvam error {r.status_code}: {r.text[:300]}")
    return r.json()


def speech_to_text(audio):
    data = sarvam_post(
        "speech-to-text",
        files={"file": ("speech.wav", audio, "audio/wav")},
        data={"model": "saaras:v4", "mode": "transcribe", "language_code": "hi-IN"},
    )
    return data.get("transcript", "").strip()


def ask_claude(question, history):
    messages = []
    for turn in history[-6:]:  # remember the last 6 exchanges
        messages.append({"role": "user", "content": turn["question"]})
        messages.append({"role": "assistant", "content": turn["answer"]})
    messages.append({"role": "user", "content": question})
    reply = anthropic.Anthropic(api_key=CLAUDE_KEY).messages.create(
        model=CLAUDE_MODEL, max_tokens=2000, system=SYSTEM_PROMPT, messages=messages
    )
    text = " ".join(b.text for b in reply.content if b.type == "text").strip()
    if not text:
        raise RuntimeError("Claude से जवाब नहीं मिला। दूसरा सवाल पूछें।")
    return text


def text_to_speech(text, speaker, pace):
    data = sarvam_post("text-to-speech", json={
        "text": text[:2500], "target_language_code": "hi-IN",
        "model": "bulbul:v3", "speaker": speaker, "pace": pace,
    })
    return base64.b64decode(data["audios"][0])


def seconds_long(audio):
    with wave.open(io.BytesIO(audio)) as w:
        return w.getnframes() / w.getframerate()


# ---------- Page ----------
st.set_page_config(page_title="बोलो | Hindi Voice Assistant", page_icon="🎙️")
st.markdown("""<style>
.block-container {max-width: 720px; padding-top: 3rem;}
.hero {background:#0B5D66; color:#fff; border-radius:28px 28px 28px 4px; padding:1.5rem;}
.hero h1 {color:#fff; font-size:2.8rem; padding:0;}
.hero p {margin:.4rem 0 0; font-size:1.05rem;}
[data-testid="stAudioInput"] {border:3px solid #F2A900; border-radius:16px; padding:4px;}
</style>
<div class="hero"><h1>बोलो</h1><p>माइक दबाइए, हिंदी में पूछिए और जवाब सुनिए।</p></div>""",
            unsafe_allow_html=True)

st.session_state.setdefault("history", [])
st.session_state.setdefault("last_audio", None)
st.session_state.setdefault("autoplay", False)

with st.sidebar:
    st.header("Settings")
    speaker = st.selectbox("आवाज़ (voice)", ["priya", "neha", "ritu", "shubh", "rahul"])
    pace = st.slider("बोलने की गति (speed)", 0.7, 1.5, 1.0, 0.1)
    if st.button("बातचीत मिटाएँ (clear chat)", use_container_width=True):
        st.session_state.history = []
        st.rerun()

missing = [name for name, value in
           [("SARVAM_API_KEY", SARVAM_KEY), ("ANTHROPIC_API_KEY", CLAUDE_KEY)] if not value]
if missing:
    st.error(f"{', '.join(missing)} नहीं मिली। .env फ़ाइल में key डालें और ऐप दोबारा चलाएँ।")
    st.stop()

recording = st.audio_input("🎙️ रिकॉर्ड करें (30 सेकंड से कम)", sample_rate=16000)

if recording:
    audio = recording.getvalue()
    fingerprint = hashlib.md5(audio).hexdigest()
    if fingerprint != st.session_state.last_audio:  # process each recording once
        st.session_state.last_audio = fingerprint
        try:
            if seconds_long(audio) > 30:
                raise RuntimeError("रिकॉर्डिंग 30 सेकंड से लंबी है। छोटा सवाल पूछें।")
            with st.spinner("आपकी आवाज़ समझ रहे हैं..."):
                question = speech_to_text(audio)
            if not question:
                raise RuntimeError("कुछ सुनाई नहीं दिया। माइक के पास साफ़ बोलें।")
            with st.spinner("जवाब सोच रहे हैं..."):
                answer = ask_claude(question, st.session_state.history)
            turn = {"question": question, "answer": answer, "audio": None}
            st.session_state.history.append(turn)
            with st.spinner("जवाब की आवाज़ बना रहे हैं..."):
                turn["audio"] = text_to_speech(answer, speaker, pace)
            st.session_state.autoplay = True
        except anthropic.AuthenticationError:
            st.error("Claude API key गलत है। .env फ़ाइल जाँचें।")
        except anthropic.RateLimitError:
            st.error("Claude की सीमा पूरी हो गई। थोड़ी देर बाद कोशिश करें।")
        except anthropic.APIError as e:
            st.error(f"Claude error: {e}")
        except requests.RequestException:
            st.error("Sarvam से संपर्क नहीं हुआ। इंटरनेट जाँचकर दोबारा रिकॉर्ड करें।")
        except Exception as e:
            st.error(str(e))

# ---------- Conversation history ----------
history = st.session_state.history
if not history:
    st.info("पूछकर देखिए: “भारत की राजधानी क्या है?” या “मुझे एक छोटी कहानी सुनाओ।”")
for i, turn in enumerate(history):
    with st.chat_message("user"):
        st.write(turn["question"])
    with st.chat_message("assistant"):
        st.write(turn["answer"])
        if turn["audio"]:
            play = st.session_state.autoplay and i == len(history) - 1
            st.audio(turn["audio"], format="audio/wav", autoplay=play)
st.session_state.autoplay = False
