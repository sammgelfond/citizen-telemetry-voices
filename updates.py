"""New versions: looked for at start, downloaded and installed only when the player clicks.

The project's GitHub releases name the newest version. INSTALL & RESTART downloads its
`CitizenTelemetryVoices-<version>-windows.zip`, checks it (size, SHA-256, every path) and unpacks it in
`_update` beside the .exe. The new .exe then starts with `--apply-update PID FOLDER`: it waits for the old
tool to close, swaps the files (the old ones become `*.old`, put back if anything fails) and starts the
tool, which removes the leftovers.

Every installed copy since 1.1.0 relies on the tag `vX.Y.Z`, the name of the zip, its
`CitizenTelemetryVoices/` folder and these arguments: never change them.
"""
from __future__ import annotations

import ctypes
import hashlib
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from engine import USER_AGENT

APPLY = "--apply-update"
REPOSITORY = "https://github.com/sammgelfond/citizen-telemetry-voices"
API_URL = "https://api.github.com/repos/sammgelfond/citizen-telemetry-voices/releases?per_page=30"
# Tests and tools only: a made-up GitHub on this PC, never anything else.
TEST_API = "CTV_UPDATE_API"
APP_FOLDER = "CitizenTelemetryVoices"
EXE = "CitizenTelemetryVoices.exe"
STAGING = "_update"
# What a build holds. Only these have an .old to remove: any other file in the folder is the player's.
OURS = (EXE, "_internal", "licenses", "LICENSE", "THIRD_PARTY_NOTICES.md", "README.md", "README.fr.md")
MAX_LIST_BYTES = 2 * 1024 * 1024
MAX_ZIP_BYTES = 300 * 1024 * 1024
# Antivirus scans and closing processes hold files for a moment.
ATTEMPTS = 40
ATTEMPT_DELAY_S = 0.25
EXIT_TIMEOUT_MS = 60_000


class UpdateError(Exception):
    """Something to tell the player."""


# --- versions and releases ------------------------------------------------------------------------------


def parse_version(text: str) -> tuple[int, int, int] | None:
    """"1.2.0" or "v1.2.0". Anything else, a pre-release too, is not a version to offer."""
    match = re.fullmatch(r"v?([0-9]{1,6})\.([0-9]{1,6})\.([0-9]{1,6})", text) if isinstance(text, str) else None
    return tuple(int(part) for part in match.groups()) if match else None


@dataclass(frozen=True)
class Release:
    version: str
    page: str
    # The Windows zip; no url when the release has none that can be checked (the page is then the way).
    url: str = ""
    size: int = 0
    sha256: str = ""


def newest_release(releases: object, current: str, downloads: str = f"{REPOSITORY}/releases/download/") -> Release | None:
    """The newest published version above `current`."""
    best: tuple[tuple[int, int, int], dict] | None = None
    for release in releases if isinstance(releases, list) else []:
        if not isinstance(release, dict) or release.get("draft") or release.get("prerelease"):
            continue
        version = parse_version(release.get("tag_name"))
        if version and version > (parse_version(current) or (0, 0, 0)) and (best is None or version > best[0]):
            best = (version, release)
    if best is None:
        return None
    version = ".".join(map(str, best[0]))
    page = f"{REPOSITORY}/releases/tag/v{version}"
    assets = best[1].get("assets")
    for asset in assets if isinstance(assets, list) else []:
        if not isinstance(asset, dict) or asset.get("name") != f"CitizenTelemetryVoices-{version}-windows.zip":
            continue
        url, size, digest = asset.get("browser_download_url"), asset.get("size"), asset.get("digest")
        if (
            isinstance(url, str)
            and url.startswith(downloads)
            and isinstance(size, int)
            and 0 < size <= MAX_ZIP_BYTES
            and isinstance(digest, str)
            and re.fullmatch(r"sha256:[0-9a-f]{64}", digest)
        ):
            return Release(version, page, url, size, digest.removeprefix("sha256:"))
    return Release(version, page)


def test_api() -> str | None:
    address = os.environ.get(TEST_API, "")
    return address if re.match(r"http://127\.0\.0\.1:[0-9]+/", address) else None


def find_release(current: str, opener=urllib.request.urlopen) -> Release | None:
    api = test_api()
    request = urllib.request.Request(api or API_URL, headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"})
    with opener(request, timeout=20) as response:
        releases = json.loads(response.read(MAX_LIST_BYTES))
    return newest_release(releases, current, api.rsplit("/", 1)[0] + "/") if api else newest_release(releases, current)


# --- the zip --------------------------------------------------------------------------------------------


def download(release: Release, path: Path, progress: Callable[[int, int], None], opener=urllib.request.urlopen) -> None:
    """Fetch the zip; one that is not exactly the published one is refused."""
    digest, done = hashlib.sha256(), 0
    request = urllib.request.Request(release.url, headers={"User-Agent": USER_AGENT})
    with opener(request, timeout=60) as response, open(path, "wb") as handle:
        while done <= release.size and (chunk := response.read(1 << 20)):
            handle.write(chunk)
            digest.update(chunk)
            done += len(chunk)
            progress(min(done, release.size), release.size)
    if done != release.size or digest.hexdigest() != release.sha256:
        raise UpdateError("The new version did not download correctly: try again.")


def is_safe(name: str) -> bool:
    """Inside `CitizenTelemetryVoices/`, and nowhere else."""
    first, *rest = name.removesuffix("/").split("/")
    return first == APP_FOLDER and all(part.strip(". ") for part in rest) and not re.search(r'[\\:*?"<>|\x00-\x1f]', name)


def unpack(zip_path: Path, staging: Path) -> Path:
    """Unpack a checked zip into `staging`: all of it, or an error. Returns the new tool's folder."""
    with zipfile.ZipFile(zip_path) as archive:
        # orig_filename: what the zip says, before Python tidies it.
        names = [entry.orig_filename for entry in archive.infolist()]
        if strange := [name for name in names if not is_safe(name)]:
            raise UpdateError(f"Unexpected path in the new version: {strange[0]!r}")
        if f"{APP_FOLDER}/{EXE}" not in names:
            raise UpdateError(f"The new version has no {EXE}.")
        archive.extractall(staging)
    return staging / APP_FOLDER


# --- swapping the files (run by the new .exe) --------------------------------------------------------------


def retry(action: Callable[[], object], attempts: int = ATTEMPTS) -> None:
    for attempt in range(attempts):
        try:
            action()
            return
        except PermissionError:  # held by someone, or really refused
            if attempt == attempts - 1:
                raise
            time.sleep(ATTEMPT_DELAY_S)


def remove(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)


def old(path: Path) -> Path:
    return path.with_name(f"{path.name}.old")


def swap(source: Path, target: Path, attempts: int = ATTEMPTS) -> None:
    """Put the files of `source` (the new version) into `target` (the tool's folder).

    The old ones become `*.old` first; when anything fails they are put back, so the tool still starts.
    """
    names = [path.name for path in source.iterdir() if path.name != STAGING]
    moved: list[Path] = []
    copied: list[Path] = []
    try:
        for current in (target / name for name in names):
            if current.exists():
                retry(lambda: remove(old(current)), attempts)
                retry(lambda: current.rename(old(current)), attempts)
                moved.append(current)
        for name in names:
            new = target / name
            copied.append(new)  # even half copied, it goes away
            if (source / name).is_dir():
                shutil.copytree(source / name, new)
            else:
                shutil.copy2(source / name, new)
    except OSError:
        for path in copied:
            quietly(lambda: retry(lambda: remove(path), attempts))
        for path in moved:
            quietly(lambda: retry(lambda: old(path).rename(path), attempts))
        raise


def quietly(action: Callable[[], object]) -> None:
    try:
        action()
    except OSError:
        pass


def clean_up(app_dir: Path, attempts: int = ATTEMPTS) -> None:
    """Remove what an update left: the old files and the unpacked zip."""
    leftovers = [old(app_dir / name) for name in OURS if (app_dir / name).exists()] + [app_dir / STAGING]
    for path in leftovers:
        if path.exists():
            quietly(lambda: retry(lambda: remove(path), attempts))


def wait_for_exit(pid: int) -> bool:
    """Whether the old tool closed in time."""
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel32.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    process = kernel32.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
    if not process:
        return True  # already gone
    try:
        return kernel32.WaitForSingleObject(process, EXIT_TIMEOUT_MS) == 0
    finally:
        kernel32.CloseHandle(process)


def launch(exe: Path, *arguments: str) -> None:
    """Start the tool on its own. PyInstaller's marks are dropped, or it would look for its files here."""
    if getattr(sys, "frozen", False):
        ctypes.windll.kernel32.SetDllDirectoryW(None)
    subprocess.Popen(
        [str(exe), *arguments],
        cwd=exe.parent,
        env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"},
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
    )


def apply(arguments: list[str]) -> None:
    """`CitizenTelemetryVoices.exe --apply-update PID FOLDER`, started from `_update`."""
    if len(arguments) != 2 or not arguments[0].isdecimal():
        raise UpdateError(f"{APPLY} needs a process and a folder.")
    pid, target = int(arguments[0]), Path(arguments[1])
    if not (target / EXE).is_file():
        raise UpdateError(f"There is no {EXE} in {target}.")
    if not wait_for_exit(pid):
        raise UpdateError("The tool did not close. Close it, then install the new version again.")
    try:
        swap(Path(sys.executable).parent, target)
    except OSError as error:
        launch(target / EXE)
        raise UpdateError(
            "The new version could not be installed; the one you had is back. "
            f"Close every Citizen Telemetry Voices window, then try again.\n\n{error}"
        ) from error
    launch(target / EXE)


# --- what the page shows -----------------------------------------------------------------------------------


class Updater:
    """Looks for a new version and installs it. `app_dir` is None when the tool runs from its source files:
    it then only links to the page."""

    def __init__(self, version: str, app_dir: Path | None) -> None:
        self.version = version
        self._app_dir = app_dir
        self._release: Release | None = None
        self._status = "idle"  # idle, checking, downloading, installing
        self._error = ""
        self._progress = (0, 0)
        self._lock = threading.Lock()

    def state(self) -> dict:
        release = self._release
        return {
            "version": release.version if release else "",
            "canInstall": bool(release and release.url and self._app_dir),
            "status": self._status,
            "error": self._error,
            "done": self._progress[0],
            "total": self._progress[1],
        }

    def page(self) -> str:
        return self._release.page if self._release else f"{REPOSITORY}/releases"

    def _start(self, status: str) -> bool:
        with self._lock:
            if self._status != "idle":
                return False
            self._status, self._error = status, ""
            return True

    def check(self, opener=urllib.request.urlopen) -> None:
        if not self._start("checking"):
            return
        try:
            self._release = find_release(self.version, opener)
        except (OSError, ValueError, http.client.HTTPException) as error:
            self._error = f"Could not look for a new version: {getattr(error, 'reason', None) or error}"
        finally:
            self._status = "idle"

    def begin_install(self) -> bool:
        """Whether install() may run; from here on, state() says "downloading"."""
        if not self._release or not self._release.url or not self._app_dir or not self._start("downloading"):
            return False
        self._progress = (0, self._release.size)
        return True

    def install(self, close: Callable[[], None], start=launch, opener=urllib.request.urlopen) -> None:
        """After begin_install(): download and unpack, start the new .exe, then close this one."""
        release, app_dir = self._release, self._app_dir
        staging = app_dir / STAGING
        try:
            remove(staging)
            staging.mkdir()
            zip_path = staging / "update.zip"
            download(release, zip_path, lambda done, total: setattr(self, "_progress", (done, total)), opener)
            self._status = "installing"
            new = unpack(zip_path, staging)
            zip_path.unlink()
            start(new / EXE, APPLY, str(os.getpid()), str(app_dir))
        except (OSError, UpdateError, zipfile.BadZipFile, http.client.HTTPException) as error:
            self._error = f"The tool cannot write in its own folder: {app_dir}" if isinstance(error, PermissionError) else str(error)
            quietly(lambda: remove(staging))
            self._status = "idle"
            return
        close()
