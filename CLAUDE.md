# Citizen Telemetry Voices: notes for Claude

A small Windows tool (Python, pywebview) that makes spoken alert lines with Kokoro, for players of Citizen Telemetry (a separate repo, `sammgelfond/citizen-telemetry`). The two programs share only files: ADD TO CITIZEN TELEMETRY writes `<name>.ogg` + `<name>.json` (`{text, voice}`) in `%LOCALAPPDATA%\CitizenTelemetry\voices` (`add_to_app()`, `app_voices_dir()`), which the app lists under MY LINES (its `my_voices.py`: same name rule `APP_LINE_NAME`, OGG only); SAVE AS OGG/WAV still works with CHOOSE AUDIO FILE. Never import code from one repo into the other; keep the name rule and the folder in step with the app.

## Commands

- Tests: `.venv/Scripts/python.exe -m unittest`
- Run: `.venv/Scripts/python.exe voices_app.py`
- Python 3.14 (onnxruntime has wheels for it; check before moving to a newer Python).

## Rules

- **GPL-3.0**, because of espeak-ng (through kokoro-onnx). Citizen Telemetry has its own, different license: keep the code apart.
- **UI text in English.** The user writes in French; reply in French.
- **Personal data:** keep the user's name, email and device details out of committed files and out of requests. Downloads use the User-Agent "CitizenTelemetryVoices". Before a push, search the tree for the user's Windows folder.
- **The model is never committed** (GitHub refuses files over 100 MB): `engine.py` downloads it from the pinned kokoro-onnx release (`MODEL`, `VOICES`: name, size, SHA-256) into `%LOCALAPPDATA%\CitizenTelemetryVoices\models`, checks both and keeps nothing that fails. The only other internet use is the check for a new version (`updates.py`), which the player can turn off.
- **Lines sound like Citizen Telemetry's shipped ones:** `tidy()` (trim, RMS 0.1, peak 0.95) matches `tools/voices/make_voices.py` there; keep them in step. `IN_APP` lists the app's three voices (af_heart, af_bella, bf_emma), shown first.
- Tests never use the internet or the real settings folder (fake opener, temporary folders).
- Commit and push only when the user asks.
- **Packaged tool:** `bash tools/build_exe.sh OUT_DIR` (PyInstaller 6.22 from `requirements-dev.txt`, `tools/CitizenTelemetryVoices.spec`, one folder, no console, no UPX) makes `CitizenTelemetryVoices.exe` and `CitizenTelemetryVoices-VERSION-windows.zip`; the version is `VERSION` in `voices_app.py`. The spec collects kokoro_onnx, espeakng_loader (DLL + espeak-ng-data), phonemizer, language_tags, segments, csvw and the metadata of kokoro-onnx and phonemizer-fork; the model is never bundled. `tools/collect_licenses.py` copies every bundled package's licence (all of the venv but the build tools; `WITHOUT_FILE` for wheels without one) plus `tools/licenses` (WebView2 SDK, espeak-ng). The icon is `assets/app.ico` from `tools/make_icon.py`. At start the packaged tool removes the download mark (Zone.Identifier) from its own .dll files (`unblock_libraries()` in `voices_app.py`), or .NET refuses pythonnet's Python.Runtime.dll when the zip was unzipped with Explorer; a failed start shows a message box (`show_startup_error()`). Before shipping, start the built .exe from a zip extracted with every file marked ZoneId=3 (speak a line, and a download in an empty LOCALAPPDATA) and search the build for the user's Windows folder. Releases: tag `vX.Y.Z`, a full GitHub release (latest) with the zip from 1.0.0 on (0.1.x were pre-releases), only when the user asks; move CHANGELOG's Unreleased into the version.
- **Updates: what can never change.** Every installed copy since 1.1.0 looks for the tag `vX.Y.Z` (a pre-release or a suffix is never offered), the asset `CitizenTelemetryVoices-<version>-windows.zip` (GitHub's SHA-256, everything inside `CitizenTelemetryVoices/`), then starts the new .exe with `--apply-update PID FOLDER`; the swap is the new version's code. A new top-level file in a build goes in `OURS` (`updates.py`). Before a release: `node tools/try_update.mjs OLD_ZIP NEW_ZIP WORK_DIR` (a made-up GitHub, settings and install; NEW needs a higher version).
- **WHAT'S NEW:** `web/whats-new.json`, one recap for each version with something a player notices, written before its release.
- GitHub page: README.md and README.fr.md (keep both in step), screenshots in `screenshots/` (taken from the real window over CDP, with a scratch LOCALAPPDATA, never the player's folders), issue templates in `.github/ISSUE_TEMPLATE` (bug, pronunciation, idea), `checks.yml` runs the tests on Windows. Add player-visible changes to CHANGELOG.md under Unreleased.

## Code notes

- `engine.py`: model files, download, `Speaker` (Kokoro loaded once, one line at a time under a lock), `tidy()`, `encode()` (OGG Opus or WAV), `file_name()`. MY LINES: `free_name()` (a line never takes another's file; the same text and voice replaces itself), `app_lines()` (listed like the app does), `delete_line()`; every name goes through `line_path()`. `drop_damaged()` deletes a model file with a wrong SHA-256, only after the voices failed to load.
- `updates.py`: `Updater` (check, install), `unpack()`, `swap()` (the old files come back if it fails), `clean_up()`. `preferences.py`: `settings.json` (`checkUpdates`, `seen`) and the recaps not seen yet.
- `voices_app.py`: `Api` is the page's `window.pywebview.api`; its attributes are private (pywebview exposes public ones to the page). Each call runs on its own thread. What can go wrong is returned as `{error}`.
- `web/`: plain HTML, CSS and JS, no build step; Citizen Telemetry's BRASS colours. `spoken` in `app.js` is what the last line was made from: ADD and SAVE are off when the page says something else.
