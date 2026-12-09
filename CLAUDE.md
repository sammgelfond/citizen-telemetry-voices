# Citizen Telemetry Voices: notes for Claude

A small Windows tool (Python, pywebview) that makes spoken alert lines with Kokoro, for players of Citizen Telemetry (a separate repo, `sammgelfond/citizen-telemetry`). The two programs share only audio files: the player saves a line here and picks it in Citizen Telemetry's ALERTS & SOUNDS → CHOOSE AUDIO FILE. Never import code from one repo into the other.

## Commands

- Tests: `.venv/Scripts/python.exe -m unittest`
- Run: `.venv/Scripts/python.exe voices_app.py`
- Python 3.14 (onnxruntime has wheels for it; check before moving to a newer Python).

## Rules

- **GPL-3.0**, because of espeak-ng (through kokoro-onnx). Citizen Telemetry has its own, different license: keep the code apart.
- **UI text in English.** The user writes in French; reply in French.
- **Personal data:** keep the user's name, email and device details out of committed files and out of requests. Downloads use the User-Agent "CitizenTelemetryVoices". Before a push, search the tree for the user's Windows folder.
- **The model is never committed** (GitHub refuses files over 100 MB): `engine.py` downloads it from the pinned kokoro-onnx release (`MODEL`, `VOICES`: name, size, SHA-256) into `%LOCALAPPDATA%\CitizenTelemetryVoices\models`, checks both and keeps nothing that fails. That download is the only internet use.
- **Lines sound like Citizen Telemetry's shipped ones:** `tidy()` (trim, RMS 0.1, peak 0.95) matches `tools/voices/make_voices.py` there; keep them in step. `IN_APP` lists the app's three voices (af_heart, af_bella, bf_emma), shown first.
- Tests never use the internet or the real settings folder (fake opener, temporary folders).
- Commit and push only when the user asks.

## Code notes

- `engine.py`: model files, download, `Speaker` (Kokoro loaded once, one line at a time under a lock), `tidy()`, `encode()` (OGG Opus or WAV), `file_name()`.
- `voices_app.py`: `Api` is the page's `window.pywebview.api`; its attributes are private (pywebview exposes public ones to the page). Each call runs on its own thread.
- `web/`: plain HTML, CSS and JS, no build step; Citizen Telemetry's BRASS colours.
