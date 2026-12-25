# Translation Pro

    pip install -r requirements.txt
    python main.py            # desktop app
    python web/app.py         # optional web UI at http://127.0.0.1:5000

Voice input uses `sounddevice` (no compiler needed; PyAudio is NOT required). Optional: install Tesseract OCR (images).

## Why translation used to fail
Google blocked/rate-limited the request, and the old MyMemory fallback rejected
short language codes ("en"), hiding the real problem. The engine now tries
4 providers in order, splits long text, throttles requests and shows clear messages.
If every provider is limited, wait ~1 minute or switch network. Logs: data/logs/app.log
