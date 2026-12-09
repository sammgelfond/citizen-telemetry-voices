# PyInstaller recipe: one folder, CitizenTelemetryVoices.exe and _internal. Build with tools/build_exe.sh.
# -*- mode: python -*-
import os
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, copy_metadata

ROOT = Path(SPECPATH).parent
VERSION_FILE = os.environ.get("CTV_VERSION_FILE")

datas = [(str(ROOT / "web"), "web"), (str(ROOT / "assets" / "app.ico"), "assets")]
binaries = []
hiddenimports = []
# Kokoro and what reads the text: data files (config, espeak-ng-data, language tables) and the espeak-ng DLL.
for package in ("kokoro_onnx", "espeakng_loader", "phonemizer", "language_tags", "segments", "csvw"):
    package_datas, package_binaries, package_imports = collect_all(package)
    datas += package_datas
    binaries += package_binaries
    hiddenimports += package_imports
# kokoro_onnx and phonemizer read their own version from the package metadata.
for distribution in ("kokoro-onnx", "phonemizer-fork"):
    datas += copy_metadata(distribution)

a = Analysis(
    [str(ROOT / "voices_app.py")],
    pathex=[str(ROOT)],
    datas=datas,
    binaries=binaries,
    hiddenimports=hiddenimports,
    excludes=["tkinter", "pip", "setuptools", "pytest", "IPython", "matplotlib"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="CitizenTelemetryVoices",
    icon=str(ROOT / "assets" / "app.ico"),
    version=VERSION_FILE,
    console=False,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="CitizenTelemetryVoices", upx=False)
