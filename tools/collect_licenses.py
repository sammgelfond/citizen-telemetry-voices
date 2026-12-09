"""Copy the licence files of everything the packaged tool bundles into APP/licenses.

    .venv/Scripts/python.exe tools/collect_licenses.py APP_DIR

Run by tools/build_exe.sh. Takes every package of the venv except the build tools; a package with
no licence file stops the build unless it is in WITHOUT_FILE (THIRD_PARTY_NOTICES.md names its
licence). Licences no package carries are kept in tools/licenses and copied as they are: the
WebView2 SDK DLLs inside pywebview, and espeak-ng (its DLL and data inside espeakng-loader).
"""

from __future__ import annotations

import shutil
import sys
from importlib import metadata
from pathlib import Path

# Used to build, never bundled.
BUILD_ONLY = {"pip", "setuptools", "pyinstaller", "pyinstaller-hooks-contrib", "altgraph", "pefile", "pywin32-ctypes"}
# Wheels that ship no licence file: the notices file names their licence.
WITHOUT_FILE = {"proxy_tools", "espeakng-loader", "flatbuffers"}
MARKERS = ("LICENSE", "LICENCE", "COPYING", "NOTICE", "AUTHORS")
EXTRA = Path(__file__).resolve().parent / "licenses"


def normal(name: str) -> str:
    return name.lower().replace("_", "-")


def main() -> None:
    target = Path(sys.argv[1]) / "licenses"
    shutil.rmtree(target, ignore_errors=True)
    count = 0
    for dist in sorted(metadata.distributions(), key=lambda item: normal(item.metadata["Name"])):
        name = dist.metadata["Name"]
        if normal(name) in BUILD_ONLY:
            continue
        files = [f for f in dist.files or [] if any(marker in f.name.upper() for marker in MARKERS)]
        if not files:
            if normal(name) in {normal(item) for item in WITHOUT_FILE}:
                continue
            raise SystemExit(f"No licence file found for {name}.")
        for file in files:
            parts = file.parts[file.parts.index("licenses") + 1 :] if "licenses" in file.parts else (file.name,)
            destination = target / f"{normal(name)}-{dist.version}" / Path(*parts)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(Path(dist.locate_file(file)), destination)
        count += 1
    python = Path(sys.base_prefix) / "LICENSE.txt"
    destination = target / f"python-{sys.version.split()[0]}" / "LICENSE.txt"
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(python, destination)
    for folder in sorted(item for item in EXTRA.iterdir() if item.is_dir()):
        shutil.copytree(folder, target / folder.name)
        count += 1
    print(f"-> {target} ({count + 1} licences; no file: {', '.join(sorted(WITHOUT_FILE))})")


if __name__ == "__main__":
    main()
