# Citizen Telemetry Voices

**Make your own spoken alerts for [Citizen Telemetry](https://github.com/sammgelfond/citizen-telemetry), in the same voices as its built-in ones.**

Citizen Telemetry ships 49 spoken lines ("Shields down", "Fuel low", "Quantum drive ready"…). This small Windows tool lets you make any other line: type it, pick a voice, listen, save it. Then use the file in Citizen Telemetry like any alert sound.

- **The same voices:** Heart, Bella and Emma, the voices of Citizen Telemetry's own lines, plus 25 more English voices.
- **The same finish:** every line is trimmed and brought to the same loudness as the built-in ones.
- **Offline:** the voice model downloads once (about 206 MB); after that nothing leaves your PC.
- **Free and open source** (GPL-3.0).

## Use it

1. Start the tool. The first time, click **DOWNLOAD THE VOICES** and wait for the download to finish.
2. **Type a line** (up to 200 characters), **pick a voice**, set the **speed** and click **▶ SPEAK** (or Ctrl + Enter).
3. Happy with it? Click **+ ADD TO CITIZEN TELEMETRY**. The line goes to Citizen Telemetry's settings folder (`%LOCALAPPDATA%\CitizenTelemetry\voices`).
4. In Citizen Telemetry: **ALERTS & SOUNDS** → your alert → **VOICE** → pick your line under **MY LINES**. **SOUND** (plain, cockpit chime, radio) and **SAY TWICE** work as with the built-in lines. MY LINES needs a Citizen Telemetry newer than 1.0.0-rc.5.

You can also **SAVE AS OGG** (small) or **SAVE AS WAV** (plays anywhere) and use the file elsewhere, or in Citizen Telemetry with **VOICE** on **OFF** → **CHOOSE AUDIO FILE**.

Tip: spell numbers and short names the way they are said ("two seven zero", "Vee-tol") when a voice reads them oddly.

## Run it

A packaged download is coming. For now, run it from the source files with **Python 3.14** on **Windows 10 or 11**:

```bat
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe voices_app.py
```

Or double-click `run.bat`, which does the same (it sets things up the first time).

## Privacy

The only time the tool uses the internet is the first download of the voice model, from the [kokoro-onnx releases on GitHub](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) (sent with the User-Agent "CitizenTelemetryVoices"). Each file is checked against a fixed size and SHA-256 before it is kept. Your lines are made on your PC and saved only where you choose.

The model lives in `%LOCALAPPDATA%\CitizenTelemetryVoices\models`. Delete that folder to free the space.

## Develop

```bat
.venv\Scripts\python.exe -m unittest
```

`engine.py` downloads the model and speaks a line; `voices_app.py` is the window (pywebview); `web/` is the page. The tests never use the internet or your settings folder.

## License

Citizen Telemetry Voices is free software under the [GNU General Public License v3.0](LICENSE): you may use, change and share it, also commercially, as long as what you share stays under the same license. It uses espeak-ng (GPL-3.0) to read the text, which is why it is GPL. The voices come from the [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) model (Apache-2.0). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

The lines you make are yours.

Citizen Telemetry Voices is an independent community project, not affiliated with Cloud Imperium Games. Star Citizen is a trademark of Cloud Imperium Rights LLC.
