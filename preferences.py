"""The tool's own small choices, in %LOCALAPPDATA%\\CitizenTelemetryVoices\\settings.json, and WHAT'S NEW."""
from __future__ import annotations

import json
import os
from pathlib import Path

from updates import parse_version


class Preferences:
    """`checkUpdates` (look for a new version at start) and `seen` (the version whose WHAT'S NEW was closed)."""

    def __init__(self, path: Path) -> None:
        self._path = path
        try:
            values = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            values = None
        values = values if isinstance(values, dict) else {}
        self.check_updates = values.get("checkUpdates") is not False
        self.seen = values.get("seen") if parse_version(values.get("seen")) else None

    def save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        part = self._path.with_name(f"{self._path.name}.part")
        part.write_text(json.dumps({"checkUpdates": self.check_updates, "seen": self.seen}), encoding="utf-8")
        os.replace(part, self._path)


def recaps(page_dir: Path) -> list[dict]:
    """WHAT'S NEW, the newest version first: [{version, items: [{name, text}]}]."""
    return json.loads((page_dir / "whats-new.json").read_text(encoding="utf-8"))


def unseen(all_recaps: list[dict], seen: str | None) -> list[dict]:
    """`seen` is None for a player who comes from 1.0.0, which had none."""
    return [recap for recap in all_recaps if seen is None or parse_version(recap["version"]) > parse_version(seen)]
