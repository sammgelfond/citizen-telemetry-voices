"""Citizen Telemetry Voices: make your own spoken alert lines for Citizen Telemetry.

    .venv/Scripts/python.exe voices_app.py

Type a line, pick a voice, listen, then ADD TO CITIZEN TELEMETRY (ALERTS & SOUNDS lists it under
MY LINES) or save it as OGG or WAV. The lines already added can be played and deleted. The model is downloaded on first start; after
that the internet is only used to look for a new version (updates.py).
"""
from __future__ import annotations

import base64
import os
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

import webview

import engine
import preferences
import updates

VERSION = "1.1.0"


def resource_dir() -> Path:
    """The web page: beside this file, or in PyInstaller's bundle."""
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


def app_dir() -> Path | None:
    """The packaged tool's folder, which an update replaces; None from the source files."""
    return Path(sys.executable).resolve().parent if is_packaged() else None


class Api:
    """What the page calls (window.pywebview.api); every call runs on its own thread."""

    def __init__(self) -> None:
        self._window: webview.Window | None = None
        self._folder = engine.models_dir()
        self._speaker = engine.Speaker(self._folder)
        self._last: dict | None = None
        self._progress = {"done": 0, "total": 0}
        self._downloading = False
        self._error = ""
        self._lock = threading.Lock()
        self._updater = updates.Updater(VERSION, app_dir())
        self._preferences = preferences.Preferences(engine.data_dir() / "settings.json")
        # Someone without the voices starts with the tool: nothing is new to them.
        if self._preferences.seen is None and engine.missing_files(self._folder):
            self._preferences.seen = VERSION
            self._save_preferences()

    def _save_preferences(self) -> dict:
        try:
            self._preferences.save()
        except OSError as error:
            return {"error": f"Could not save your choice: {error.strerror or error}"}
        return {}

    def state(self) -> dict:
        missing = engine.missing_files(self._folder)
        return {
            "version": VERSION,
            "ready": not missing,
            "downloadSize": sum(item.size for item in missing),
            "downloading": self._downloading,
            "progress": dict(self._progress),
            "error": self._error,
            "maxText": engine.MAX_TEXT,
            "minSpeed": engine.MIN_SPEED,
            "maxSpeed": engine.MAX_SPEED,
        }

    def download(self) -> dict:
        with self._lock:
            if self._downloading:
                return self.state()
            self._downloading, self._error = True, ""
        threading.Thread(target=self._download, daemon=True).start()
        return self.state()

    def _download(self) -> None:
        try:
            engine.download(self._folder, lambda done, total: self._progress.update(done=done, total=total))
        except Exception as error:  # shown on the page; the next try starts over
            self._error = str(error)
        finally:
            self._downloading = False

    def voices(self) -> dict:
        """The voices to pick from, or why they did not load; a damaged model file is dropped."""
        if engine.missing_files(self._folder):
            return {"error": "Download the voices first."}
        try:
            names = self._speaker.voices()
        except Exception as error:  # onnxruntime has its own kinds; the page shows it
            try:
                damaged = engine.drop_damaged(self._folder)
            except OSError:
                damaged = False
            return {"error": "A voice file was damaged: download it again." if damaged else str(error)}
        return {"voices": [{"id": voice, "label": engine.voice_label(voice), "inApp": voice in engine.IN_APP} for voice in names]}

    def speak(self, text: str, voice: str, speed: float) -> dict:
        if engine.missing_files(self._folder):
            return {"error": "Download the voices first."}
        try:
            samples, rate = self._speaker.speak(text, voice, speed)
        except ValueError as error:
            return {"error": str(error)}
        self._last = {
            "samples": samples,
            "rate": rate,
            "name": engine.file_name(engine.clean_text(text), voice),
            "text": engine.clean_text(text),
            "voice": engine.voice_name(voice),
        }
        wav = engine.encode(samples, rate, "wav")
        return {"audio": base64.b64encode(wav).decode("ascii"), "seconds": round(len(samples) / rate, 2), "name": self._last["name"]}

    def save(self, kind: str) -> dict:
        if not self._last or kind not in ("ogg", "wav") or self._window is None:
            return {"error": "Make a line first."}
        chosen = self._window.create_file_dialog(
            webview.FileDialog.SAVE,
            directory=str(Path.home() / "Documents"),
            save_filename=f"{self._last['name']}.{kind}",
            file_types=(f"{kind.upper()} sound (*.{kind})",),
        )
        if not chosen:
            return {"cancelled": True}
        path = Path(chosen if isinstance(chosen, str) else chosen[0])
        if path.suffix.lower() != f".{kind}":
            path = path.with_suffix(f".{kind}")
        data = engine.encode(self._last["samples"], self._last["rate"], kind)
        try:
            path.write_bytes(data)
        except OSError as error:
            return {"error": f"Could not save it: {error.strerror or error}"}
        return {"path": str(path), "file": path.name}

    def add_to_app(self) -> dict:
        """Put the line in Citizen Telemetry's voices folder: ALERTS & SOUNDS lists it under MY LINES."""
        if not self._last:
            return {"error": "Make a line first."}
        ogg = engine.encode(self._last["samples"], self._last["rate"], "ogg")
        try:
            path = engine.add_to_app(engine.app_voices_dir(), self._last["name"], ogg, self._last["text"], self._last["voice"])
        except (OSError, ValueError) as error:
            return {"error": f"Could not add it: {error}"}
        return {"path": str(path), "file": path.name, "text": self._last["text"]}

    def lines(self) -> dict:
        """The lines in Citizen Telemetry's MY LINES."""
        try:
            return {"lines": engine.app_lines(engine.app_voices_dir())}
        except OSError as error:
            return {"error": f"Could not read your lines: {error.strerror or error}"}

    def line_audio(self, name: str) -> dict:
        try:
            data = engine.line_path(engine.app_voices_dir(), name).read_bytes()
        except (OSError, ValueError):
            return {"error": "This line is no longer there."}
        return {"audio": base64.b64encode(data).decode("ascii")}

    def delete_line(self, name: str) -> dict:
        try:
            engine.delete_line(engine.app_voices_dir(), name)
        except (OSError, ValueError) as error:
            return {"error": f"Could not delete it: {getattr(error, 'strerror', None) or error}"}
        return {}

    def whats_new(self, everything: bool = False) -> list[dict]:
        """The recaps not seen yet, or all of them."""
        recaps = preferences.recaps(resource_dir() / "web")
        return recaps if everything else preferences.unseen(recaps, self._preferences.seen)

    def close_whats_new(self) -> dict:
        if self._preferences.seen == VERSION:
            return {}
        self._preferences.seen = VERSION
        return self._save_preferences()

    def update_state(self) -> dict:
        return {**self._updater.state(), "checkAtStart": self._preferences.check_updates}

    def check_updates(self, by_hand: bool = False) -> dict:
        """Look for a new version: at start when the player left that on, or with CHECK NOW."""
        if by_hand or self._preferences.check_updates:
            self._updater.check()
        return self.update_state()

    def set_check_updates(self, enabled: bool) -> dict:
        self._preferences.check_updates = bool(enabled)
        return self._save_preferences()

    def install_update(self) -> dict:
        if self._updater.begin_install():
            threading.Thread(target=self._updater.install, args=(self._close,), daemon=True).start()
        return self.update_state()

    def open_release_page(self) -> None:
        webbrowser.open(self._updater.page())

    def _close(self) -> None:
        time.sleep(0.5)  # the page shows INSTALLING first
        if self._window is not None:
            self._window.destroy()

    def show_file(self, path: str) -> None:
        """Open Explorer with the saved file selected."""
        if os.name == "nt" and Path(path).is_file():
            subprocess.Popen(["explorer", "/select,", str(Path(path))])


ZONE_STREAM = ":Zone.Identifier"


def is_packaged() -> bool:
    return bool(getattr(sys, "frozen", False))


def unblock_libraries(folder: Path) -> int:
    """Remove Windows' "downloaded from the internet" mark from the .dll files under `folder`.

    Unzipped with Explorer, every file of the downloaded zip keeps that mark (an NTFS stream named
    Zone.Identifier), and .NET Framework then refuses to load pythonnet's Python.Runtime.dll: the
    window never opens. The tool's own files are trusted, so the mark is dropped before pywebview
    loads them. Returns how many were unblocked; a file that cannot be changed is left as it is.
    """
    unblocked = 0
    for library in folder.rglob("*.dll"):
        try:
            Path(str(library) + ZONE_STREAM).unlink()
        except OSError:  # no mark, a read-only folder, or a drive without NTFS streams
            continue
        unblocked += 1
    return unblocked


def show_startup_error(error: BaseException) -> None:
    """Without a console, a failed start would vanish without a word: say it in a message box."""
    import ctypes

    hint = ""
    if "Python.Runtime" in str(error):
        hint = (
            "\n\nWindows may be blocking the tool's files because they were downloaded. "
            "Right-click the downloaded zip, choose Properties, tick Unblock, click OK, "
            "then unzip it again."
        )
    text = f"Citizen Telemetry Voices could not start.\n\n{type(error).__name__}: {error}{hint}"
    if isinstance(error, updates.UpdateError):
        text = str(error)
    ctypes.windll.user32.MessageBoxW(None, text, "Citizen Telemetry Voices", 0x10)  # MB_ICONERROR


def main() -> None:
    if not is_packaged():
        open_window()
        return
    try:
        if sys.argv[1:2] == [updates.APPLY]:
            updates.apply(sys.argv[2:])
            return
        unblock_libraries(resource_dir())
        threading.Thread(target=updates.clean_up, args=(app_dir(),), daemon=True).start()
        open_window()
    except Exception as error:  # noqa: BLE001 - shown to the player, then the tool stops
        show_startup_error(error)
        sys.exit(1)


def open_window() -> None:
    api = Api()
    api._window = webview.create_window(
        "Citizen Telemetry Voices",
        str(resource_dir() / "web" / "index.html"),
        js_api=api,
        width=920,
        height=760,
        min_size=(640, 560),
        background_color="#111210",
    )
    webview.start()


if __name__ == "__main__":
    main()
