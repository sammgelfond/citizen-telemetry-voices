#!/bin/bash
# Build the packaged tool (no Python needed to run it) and zip it.
#
#   tools/build_exe.sh OUT_DIR
#   → OUT_DIR/CitizenTelemetryVoices/CitizenTelemetryVoices.exe and OUT_DIR/CitizenTelemetryVoices-VERSION-windows.zip
#
# Needs the dev requirements in .venv (PyInstaller): .venv/Scripts/python.exe -m pip install -r requirements-dev.txt
# The version is VERSION in voices_app.py. Work files go to OUT_DIR/work, never into the repository.
# The voice model is never bundled: the tool downloads it on first start.
set -eu
OUT_DIR="${1:?usage: build_exe.sh OUT_DIR}"
cd "$(dirname "$0")/.."
PY="$(pwd)/.venv/Scripts/python.exe"
VERSION="$(sed -n 's/^VERSION = "\([^"]*\)".*/\1/p' voices_app.py | head -1)"
NUMBERS="$(echo "$VERSION" | sed 's/[^0-9.].*//')"
IFS=. read -r MAJOR MINOR PATCH <<<"$NUMBERS"

mkdir -p "$OUT_DIR/work"
OUT_DIR="$(cd "$OUT_DIR" && pwd -W 2>/dev/null || pwd)"
VERSION_FILE="$OUT_DIR/work/version_info.txt"
cat > "$VERSION_FILE" <<INFO
VSVersionInfo(
  ffi=FixedFileInfo(filevers=($MAJOR, $MINOR, $PATCH, 0), prodvers=($MAJOR, $MINOR, $PATCH, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('ProductName', 'Citizen Telemetry Voices'),
      StringStruct('FileDescription', 'Citizen Telemetry Voices'),
      StringStruct('FileVersion', '$VERSION'),
      StringStruct('ProductVersion', '$VERSION'),
      StringStruct('OriginalFilename', 'CitizenTelemetryVoices.exe'),
      StringStruct('LegalCopyright', 'GPL-3.0, see LICENSE')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
INFO

rm -rf "$OUT_DIR/CitizenTelemetryVoices"
CTV_VERSION_FILE="$VERSION_FILE" "$PY" -m PyInstaller --noconfirm --clean \
  --distpath "$OUT_DIR" --workpath "$OUT_DIR/work" tools/CitizenTelemetryVoices.spec

APP="$OUT_DIR/CitizenTelemetryVoices"
cp LICENSE THIRD_PARTY_NOTICES.md README.md README.fr.md "$APP/"
"$PY" tools/collect_licenses.py "$APP"

ZIP="$OUT_DIR/CitizenTelemetryVoices-$VERSION-windows.zip"
rm -f "$ZIP"
"$PY" -c "import shutil, sys; shutil.make_archive(sys.argv[1], 'zip', root_dir=sys.argv[2], base_dir='CitizenTelemetryVoices')" \
  "${ZIP%.zip}" "$OUT_DIR"
echo "-> $APP/CitizenTelemetryVoices.exe"
echo "-> $ZIP"
