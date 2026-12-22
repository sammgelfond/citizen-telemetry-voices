<img src="assets/logo.svg" width="88" alt="Citizen Telemetry Voices logo: a brass hexagon with a sound wave">

# Citizen Telemetry Voices

**Make your own spoken alerts for [Citizen Telemetry](https://github.com/sammgelfond/citizen-telemetry), in the same voices as its built-in ones.**

[English](README.md) · [Français](README.fr.md) · [Citizen Telemetry](https://github.com/sammgelfond/citizen-telemetry) · [![Checks](https://github.com/sammgelfond/citizen-telemetry-voices/actions/workflows/checks.yml/badge.svg)](https://github.com/sammgelfond/citizen-telemetry-voices/actions/workflows/checks.yml) [![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-d3b77f)](LICENSE) [![Support me on Ko-fi](https://img.shields.io/badge/Ko--fi-Support%20me-FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/sammgelfond)

Citizen Telemetry ships 49 spoken lines ("Shields down", "Fuel low", "Quantum drive ready"…). This small Windows tool lets you make any other line: type it, pick a voice, listen, and send it to Citizen Telemetry in one click.

[![Watch the video: Citizen Telemetry Voices in one minute](screenshots/video.png)](https://youtu.be/LDnVC2HhPJU)

**[▶ Watch the video (1 minute, with sound)](https://youtu.be/LDnVC2HhPJU)**

![Citizen Telemetry Voices: a line typed, the Emma voice picked, and the line added to Citizen Telemetry](screenshots/maker.png)

## What you get

- **The same voices:** Heart, Bella and Emma, the voices of Citizen Telemetry's own lines, plus 25 more English voices (American and British).
- **The same finish:** every line is trimmed and brought to the same loudness as the built-in ones, so your lines do not stand out.
- **One click to the app:** **+ ADD TO CITIZEN TELEMETRY** puts the line in the app's **MY LINES** list. Cockpit chime, radio and SAY TWICE work on it like on the built-in lines.
- **Your lines in one list:** play again or delete the ones you added to Citizen Telemetry, without looking for their files.
- **Made on your PC:** the voice model downloads once (about 206 MB); after that your lines are made without internet, and never leave your PC.
- **New versions in one click:** the tool tells you when there is one (from 1.1.0 on).
- **Free and open source** (GPL-3.0). The lines you make are yours.

| First start | Your line in Citizen Telemetry |
| --- | --- |
| ![First start: the voice model downloads once](screenshots/first-start.png) | ![ALERTS & SOUNDS in Citizen Telemetry: the Gear down alert speaks "Gear down. Ready to land." in Emma's voice, with the cockpit chime](screenshots/my-lines.png) |

## Use it

1. Start the tool. The first time, click **DOWNLOAD THE VOICES** and wait for the download to finish.
2. **Type a line** (up to 200 characters), **pick a voice**, set the **speed** and click **▶ SPEAK** (or Ctrl + Enter). Not quite right? Change a word or the speed and speak again.
3. Happy with it? Click **+ ADD TO CITIZEN TELEMETRY**.
4. In Citizen Telemetry: **ALERTS & SOUNDS** → your alert → **VOICE** → pick your line under **MY LINES**. Choose its **SOUND** (plain, cockpit chime or radio) and tick **SAY TWICE** if you want it repeated.

MY LINES needs [Citizen Telemetry 1.0.0](https://github.com/sammgelfond/citizen-telemetry/releases/latest) or newer. With an older one, **SAVE AS OGG** (small) or **SAVE AS WAV** (plays anywhere), then in Citizen Telemetry leave **VOICE** on **OFF** and click **CHOOSE AUDIO FILE**.

### Tips

- Spell numbers and short names the way they are said: "two seven zero", "Vee-tol".
- Short lines work best as alerts: two to five words.
- To remove a line from MY LINES, click **DELETE** beside it in the tool's own **MY LINES** list. An alert that used it shows **FILE MISSING**.

## Install

**Windows 10 or 11**, nothing else to install:

1. Download **`CitizenTelemetryVoices-VERSION-windows.zip`** from the [latest release](https://github.com/sammgelfond/citizen-telemetry-voices/releases).
2. Unzip it anywhere (for example in `Documents`), open the `CitizenTelemetryVoices` folder and double-click **`CitizenTelemetryVoices.exe`**.
3. Windows may warn that the app is from an unknown publisher (it is not signed): click **More info → Run anyway**.

**Update:** when a newer version is out, the tool says so at the top of its window: click **INSTALL & RESTART**. Version 1.0.0 cannot do that: download the new zip by hand once.

To remove it, delete that folder, and `%LOCALAPPDATA%\CitizenTelemetryVoices` for the voice model.

### From the source files

With **[Python 3.14](https://www.python.org/downloads/)**: **Code → Download ZIP** at the top of this page, unzip it and double-click **`run.bat`** (the first time it sets up Python's packages, a few minutes). Or from a terminal:

```bat
git clone https://github.com/sammgelfond/citizen-telemetry-voices.git
cd citizen-telemetry-voices
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe voices_app.py
```

## Privacy

The tool uses the internet for two things. The first is the download of the voice model, once, from the [kokoro-onnx releases on GitHub](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) (sent with the User-Agent "CitizenTelemetryVoices"). Each file is checked against a fixed size and SHA-256 before it is kept. The second is looking for a new version on this project's GitHub page, when the tool starts: nothing about you or your lines is sent, and **LOOK FOR A NEW VERSION AT START** (bottom of the window) turns it off. A new version is downloaded only when you click **INSTALL & RESTART**, and checked the same way. Your lines are made on your PC and saved only in Citizen Telemetry's settings folder or where you choose.

Where things are:

| What | Where |
| --- | --- |
| The voice model (206 MB) | `%LOCALAPPDATA%\CitizenTelemetryVoices\models`: delete it to free the space |
| The tool's own choices | `%LOCALAPPDATA%\CitizenTelemetryVoices\settings.json` |
| Lines added to Citizen Telemetry | `%LOCALAPPDATA%\CitizenTelemetry\voices` |

## Report a problem or suggest an idea

- **Something does not work:** [open a bug report](https://github.com/sammgelfond/citizen-telemetry-voices/issues/new?template=bug_report.yml).
- **A word sounds wrong:** [tell us which one](https://github.com/sammgelfond/citizen-telemetry-voices/issues/new?template=pronunciation.yml); a different spelling often fixes it.
- **An idea:** [suggest it](https://github.com/sammgelfond/citizen-telemetry-voices/issues/new?template=feature_request.yml).
- **A problem in Citizen Telemetry itself:** report it on [Citizen Telemetry's page](https://github.com/sammgelfond/citizen-telemetry/issues).

Reports can be written in English or French.

## Develop

```bat
.venv\Scripts\python.exe -m unittest
```

`engine.py` downloads the model and speaks a line; `voices_app.py` is the window (pywebview); `updates.py` finds and installs new versions; `web/` is the page (plain HTML, CSS and JS). The tests never use the internet or your settings folders.

To build the .exe and its zip: `.venv\Scripts\python.exe -m pip install -r requirements-dev.txt`, then `bash tools/build_exe.sh OUT_DIR` (Git Bash). The voice model is never bundled. See [CHANGELOG.md](CHANGELOG.md) for what changed.

## License

Citizen Telemetry Voices is free software under the [GNU General Public License v3.0](LICENSE): you may use, change and share it, also commercially, as long as what you share stays under the same license. It uses espeak-ng (GPL-3.0) to read the text, which is why it is GPL. The voices come from the [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) model (Apache-2.0). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

The lines you make are yours.

Citizen Telemetry Voices is an independent community project, not affiliated with Cloud Imperium Games. Star Citizen is a trademark of Cloud Imperium Rights LLC.
