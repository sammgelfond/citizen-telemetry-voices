"""Speak a line with Kokoro, the way Citizen Telemetry's own alert lines are made.

The model is downloaded once (pinned URL, size and SHA-256) into %LOCALAPPDATA%\\CitizenTelemetryVoices
and everything else runs offline. A line is trimmed, brought to an even loudness and saved as
OGG Opus or WAV, the same treatment as Citizen Telemetry's shipped lines (tools/voices/make_voices.py).
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import threading
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np
import soundfile as sf

APP_FOLDER = "CitizenTelemetryVoices"
USER_AGENT = "CitizenTelemetryVoices"
MAX_TEXT = 200
MIN_SPEED, MAX_SPEED = 0.7, 1.4
TARGET_RMS = 0.1
PEAK = 0.95
SILENCE = 0.01
PADDING_S = 0.04
RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"


@dataclass(frozen=True)
class ModelFile:
    name: str
    size: int
    sha256: str

    @property
    def url(self) -> str:
        return f"{RELEASE}/{self.name}"


# Kokoro v1.0 (Apache-2.0), as published by kokoro-onnx. fp16: half the size of the full model.
MODEL = ModelFile("kokoro-v1.0.fp16.onnx", 177464787, "c1610a859f3bdea01107e73e50100685af38fff88f5cd8e5c56df109ec880204")
VOICES = ModelFile("voices-v1.0.bin", 28214398, "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d")
FILES = (MODEL, VOICES)

# The three voices Citizen Telemetry ships its lines in, listed first.
IN_APP = ("af_heart", "af_bella", "bf_emma")
ACCENTS = {"a": "US", "b": "UK"}
GENDERS = {"f": "female", "m": "male"}


def data_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(base) / APP_FOLDER


def models_dir() -> Path:
    return data_dir() / "models"


# Citizen Telemetry lists the lines in this folder under MY LINES (its my_voices.py, same name rule).
APP_LINE_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


def app_voices_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(base) / "CitizenTelemetry" / "voices"


def voice_name(voice: str) -> str:
    """af_heart → Heart."""
    return voice.split("_", 1)[-1].capitalize()


def line_path(folder: Path, name: str) -> Path:
    """The .ogg of a line; its name can never point outside the folder."""
    if not APP_LINE_NAME.fullmatch(name):
        raise ValueError(f"Not a line name: {name!r}")
    return folder / f"{name}.ogg"


def line_details(path: Path) -> dict[str, str]:
    """The text and voice kept beside a line's .ogg ("" when missing or unreadable)."""
    try:
        details = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        details = None
    if not isinstance(details, dict):
        details = {}
    return {key: " ".join(value.split()) if isinstance(value := details.get(key), str) else "" for key in ("text", "voice")}


def free_name(folder: Path, name: str, text: str, voice: str) -> str:
    """`name`, or name-2, name-3… when another line has it (long lines can start with the same words).

    The same text in the same voice keeps its name: it is that line made again, and replaces it.
    """
    line_path(folder, name)  # refuses what is not a name, before it is shortened below
    number = 1
    while True:
        suffix = f"-{number}" if number > 1 else ""
        candidate = f"{name[:64 - len(suffix)]}{suffix}"
        path = line_path(folder, candidate)
        if not path.exists() or line_details(path) == {"text": text, "voice": voice}:
            return candidate
        number += 1


def add_to_app(folder: Path, name: str, ogg: bytes, text: str, voice: str) -> Path:
    """Write <name>.ogg and <name>.json ({text, voice}) for Citizen Telemetry; never over another line."""
    path = line_path(folder, free_name(folder, name, text, voice))
    folder.mkdir(parents=True, exist_ok=True)
    # The text first: the app lists a line by its .ogg and never sees one without its text.
    for target, data in ((path.with_suffix(".json"), json.dumps({"text": text, "voice": voice}).encode("utf-8")), (path, ogg)):
        part = target.with_name(target.name + ".part")
        part.write_bytes(data)
        os.replace(part, target)
    return path


def app_lines(folder: Path) -> list[dict[str, str]]:
    """The lines in Citizen Telemetry's MY LINES, by their text like in the app."""
    if not folder.is_dir():
        return []
    found = []
    for path in folder.iterdir():
        if path.suffix == ".ogg" and APP_LINE_NAME.fullmatch(path.stem) and path.is_file():
            details = line_details(path)
            found.append({"name": path.stem, "text": details["text"] or path.stem.replace("-", " "), "voice": details["voice"]})
    return sorted(found, key=lambda line: (line["text"].lower(), line["name"]))


def delete_line(folder: Path, name: str) -> None:
    """Remove a line from MY LINES. The .ogg first: the app lists a line by it."""
    path = line_path(folder, name)
    path.unlink(missing_ok=True)
    path.with_suffix(".json").unlink(missing_ok=True)


def missing_files(folder: Path) -> list[ModelFile]:
    """The model files not there yet (a file of the wrong size counts as missing)."""
    return [item for item in FILES if not (folder / item.name).is_file() or (folder / item.name).stat().st_size != item.size]


def download(folder: Path, progress: Callable[[int, int], None], opener=urllib.request.urlopen) -> None:
    """Fetch the missing files, checking size and SHA-256; a bad file is never kept."""
    folder.mkdir(parents=True, exist_ok=True)
    todo = missing_files(folder)
    total = sum(item.size for item in todo)
    done = 0
    for item in todo:
        part = folder / f"{item.name}.part"
        digest = hashlib.sha256()
        request = urllib.request.Request(item.url, headers={"User-Agent": USER_AGENT})
        try:
            with opener(request, timeout=60) as response, open(part, "wb") as handle:
                while chunk := response.read(1 << 20):
                    handle.write(chunk)
                    digest.update(chunk)
                    done += len(chunk)
                    progress(done, total)
            if part.stat().st_size != item.size or digest.hexdigest() != item.sha256:
                raise ValueError(f"{item.name} did not download correctly: try again")
            part.replace(folder / item.name)
        finally:
            part.unlink(missing_ok=True)


def drop_damaged(folder: Path) -> bool:
    """Delete the model files whose SHA-256 is wrong, so that they download again. True if any was."""
    dropped = False
    for item in FILES:
        path = folder / item.name
        if not path.is_file():
            continue
        with open(path, "rb") as handle:
            good = hashlib.file_digest(handle, "sha256").hexdigest() == item.sha256
        if not good:
            path.unlink()
            dropped = True
    return dropped


def voice_label(voice: str) -> str:
    """af_heart → "Heart · US, female"."""
    accent = ACCENTS.get(voice[:1], voice[:1].upper())
    gender = GENDERS.get(voice[1:2], "")
    name = voice.split("_", 1)[-1].replace("_", " ").title()
    return f"{name} · {accent}, {gender}" if gender else f"{name} · {accent}"


def english_voices(available: list[str]) -> list[str]:
    """English voices only (a = US, b = UK), the app's three first."""
    english = sorted(voice for voice in available if voice[:1] in ACCENTS and voice[1:2] in GENDERS and "_" in voice)
    return [voice for voice in IN_APP if voice in english] + [voice for voice in english if voice not in IN_APP]


def clean_text(text: str) -> str:
    text = " ".join(str(text).split())
    if not text:
        raise ValueError("Type a line first.")
    if len(text) > MAX_TEXT:
        raise ValueError(f"Keep the line under {MAX_TEXT} characters.")
    return text


def tidy(samples: np.ndarray, rate: int) -> np.ndarray:
    """Silence trimmed (a little kept), loudness evened, peaks kept under PEAK."""
    samples = np.asarray(samples, dtype=np.float64)
    loud = np.flatnonzero(np.abs(samples) > SILENCE)
    if loud.size:
        pad = int(PADDING_S * rate)
        samples = samples[max(0, loud[0] - pad) : loud[-1] + pad]
    rms = float(np.sqrt(np.mean(samples**2))) if samples.size else 0.0
    if rms > 0:
        samples = samples * (TARGET_RMS / rms)
    peak = float(np.max(np.abs(samples))) if samples.size else 0.0
    if peak > PEAK:
        samples = samples * (PEAK / peak)
    return samples.astype(np.float32)


def encode(samples: np.ndarray, rate: int, kind: str) -> bytes:
    """OGG (Opus, small) or WAV (plays anywhere)."""
    buffer = io.BytesIO()
    if kind == "ogg":
        sf.write(buffer, samples, rate, format="OGG", subtype="OPUS")
    elif kind == "wav":
        sf.write(buffer, samples, rate, format="WAV", subtype="PCM_16")
    else:
        raise ValueError(f"Unknown format {kind}")
    return buffer.getvalue()


def file_name(text: str, voice: str) -> str:
    """A file name from the line: "Shields down." + af_heart → shields-down-heart."""
    words = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48].strip("-") or "line"
    return f"{words}-{voice.split('_', 1)[-1]}"


class Speaker:
    """Kokoro, loaded once on first use (a few seconds), one line at a time."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self._kokoro = None
        self._lock = threading.Lock()

    def _engine(self):
        if self._kokoro is None:
            from kokoro_onnx import Kokoro

            self._kokoro = Kokoro(str(self.folder / MODEL.name), str(self.folder / VOICES.name))
        return self._kokoro

    def voices(self) -> list[str]:
        with self._lock:
            return english_voices(list(self._engine().get_voices()))

    def speak(self, text: str, voice: str, speed: float) -> tuple[np.ndarray, int]:
        text = clean_text(text)
        speed = min(MAX_SPEED, max(MIN_SPEED, float(speed)))
        with self._lock:
            engine = self._engine()
            if voice not in engine.get_voices():
                raise ValueError(f"Unknown voice {voice}")
            samples, rate = engine.create(text, voice=voice, speed=speed, lang="en-gb" if voice.startswith("b") else "en-us")
        return tidy(samples, rate), rate
