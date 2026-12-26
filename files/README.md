# बोलो: Hindi Voice AI Assistant

Speak in Hindi -> Sarvam Saaras v4 (speech to text) -> Claude (answer) -> Sarvam Bulbul v3 (speech).

## Setup on Windows
1. Install Python 3.11 or newer from https://www.python.org/downloads/ and tick **Add Python to PATH**.
2. Get a Sarvam key from https://dashboard.sarvam.ai and a Claude key from https://platform.claude.com
   (the Claude API needs credits; a Claude chat subscription does not include them).
3. Unzip the folder. Open it in File Explorer, type `cmd` in the address bar, press Enter.
4. Run these one at a time:

       python -m venv venv
       venv\Scripts\activate
       pip install -r requirements.txt
       copy .env.example .env
       notepad .env

5. Paste your two keys in Notepad (no quotes, no spaces) and save.
6. Start the app:

       streamlit run app.py

7. Open http://localhost:8501, allow the microphone, record, speak, then press stop.

Next time: open `cmd` in the folder, run `venv\Scripts\activate`, then `streamlit run app.py`.

## Problems
| Problem | Fix |
|---|---|
| `python` not recognized | Reinstall Python with "Add to PATH", or use `py` instead |
| Key not found | The file must be named `.env`, not `.env.txt` |
| Mic not working | Use Chrome or Edge; allow the mic in the browser and Windows privacy settings |
| No sound | Press play on the audio bar (browsers can block autoplay) |

## Phone use
The layout fits phones, but phone browsers only allow the mic over HTTPS, so a
`http://192.168...` address will not record. Deploy (for example on Streamlit Community
Cloud, adding the keys as Secrets) to use it on a phone. A public link spends your
API credits, so share it carefully.

## 1-minute demo
Ask a question, then a follow-up ("उसके बारे में और बताओ") to show it remembers, then change the voice.
