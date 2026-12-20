import hashlib
import io
import json
import re
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import preferences
import updates
import voices_app

DOWNLOADS = f"{updates.REPOSITORY}/releases/download/"


def zip_of(files: dict[str, str]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, text in files.items():
            archive.writestr(name, text)
    return buffer.getvalue()


GOOD = zip_of({
    "CitizenTelemetryVoices/": "",
    "CitizenTelemetryVoices/CitizenTelemetryVoices.exe": "new exe",
    "CitizenTelemetryVoices/README.md": "new readme",
    "CitizenTelemetryVoices/_internal/web/index.html": "new page",
})


def release(tag: str, data: bytes = GOOD, **changes) -> dict:
    name = f"CitizenTelemetryVoices-{tag.removeprefix('v')}-windows.zip"
    asset = {"name": name, "browser_download_url": f"{DOWNLOADS}{tag}/{name}", "size": len(data), "digest": f"sha256:{hashlib.sha256(data).hexdigest()}"}
    return {"tag_name": tag, "draft": False, "prerelease": False, "assets": [{**asset, **changes}]}


def opener(releases: list, data: bytes = GOOD):
    def open_url(request, timeout):
        assert request.get_header("User-agent") == "CitizenTelemetryVoices"
        return io.BytesIO(json.dumps(releases).encode() if request.full_url == updates.API_URL else data)

    return open_url


def tree(folder: Path) -> dict[str, str]:
    return {path.relative_to(folder).as_posix(): path.read_text() for path in folder.rglob("*") if path.is_file()}


class ReleaseTest(unittest.TestCase):
    def test_the_newest_full_release_is_offered(self):
        releases = [release("v1.9.0"), release("v1.10.0"), release("v1.2.0"), {"tag_name": None}, "x", release("v3.0.0-rc.1")]
        releases += [{**release("v4.0.0"), "draft": True}, {**release("v5.0.0"), "prerelease": True}]
        found = updates.newest_release(releases, "1.1.0")
        self.assertEqual((found.version, found.size), ("1.10.0", len(GOOD)))
        self.assertTrue(found.url.startswith(DOWNLOADS))
        self.assertIsNone(updates.newest_release(releases, "1.10.0"))
        for bad in (None, {}, [], [{"tag_name": "latest"}]):
            self.assertIsNone(updates.newest_release(bad, "1.1.0"))

    def test_a_zip_that_cannot_be_checked_is_only_a_link(self):
        for changes in (
            {"browser_download_url": "https://example.com/x.zip"}, {"digest": None}, {"digest": "sha256:12"},
            {"size": 0}, {"size": updates.MAX_ZIP_BYTES + 1}, {"name": "other.zip"},
        ):
            found = updates.newest_release([release("v2.0.0", **changes)], "1.1.0")
            self.assertEqual((found.url, found.page), ("", f"{updates.REPOSITORY}/releases/tag/v2.0.0"), changes)

    def test_only_this_pc_can_stand_in_for_github(self):
        for address, allowed in (("http://127.0.0.1:81/releases", True), ("http://example.com/x", False), ("http://127.0.0.1:81@example.com/", False)):
            with mock.patch.dict("os.environ", {updates.TEST_API: address}):
                self.assertEqual(updates.test_api() is not None, allowed, address)


class InstallTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.app = Path(folder.name) / "app"
        for name, text in (
            ("CitizenTelemetryVoices.exe", "old exe"), ("_internal/old.dll", "old library"), ("README.md", "old readme"),
            ("my line.ogg", "the player's"), ("notes.old", "the player's too"),
        ):
            (self.app / name).parent.mkdir(parents=True, exist_ok=True)
            (self.app / name).write_text(text)
        self.before = tree(self.app)

    def updater(self, releases: list) -> updates.Updater:
        updater = updates.Updater("1.1.0", self.app)
        updater.check(opener(releases))
        return updater

    def test_a_click_downloads_unpacks_and_starts_the_new_version(self):
        started, closed = [], []
        updater = self.updater([release("v1.2.0")])
        self.assertEqual(updater.state()["version"], "1.2.0")
        self.assertTrue(updater.begin_install())
        self.assertFalse(updater.begin_install())
        self.assertEqual(updater.state()["status"], "downloading")
        updater.install(lambda: closed.append(True), lambda *call: started.append(call), opener([]))
        new = self.app / "_update" / "CitizenTelemetryVoices"
        self.assertEqual(started[0][:2], (new / "CitizenTelemetryVoices.exe", "--apply-update"))
        self.assertEqual(started[0][3], str(self.app))
        self.assertEqual(closed, [True])

        updates.swap(new, self.app, attempts=1)
        updates.clean_up(self.app, attempts=1)
        self.assertEqual(tree(self.app), {
            "CitizenTelemetryVoices.exe": "new exe", "README.md": "new readme", "_internal/web/index.html": "new page",
            "my line.ogg": "the player's", "notes.old": "the player's too",
        })

    def test_a_bad_zip_changes_nothing(self):
        outside = zip_of({"CitizenTelemetryVoices/CitizenTelemetryVoices.exe": "x", "CitizenTelemetryVoices/../../evil.txt": "x"})
        for published, received in (
            (GOOD, GOOD[:-1]), (GOOD, GOOD + b"x"), (GOOD, b"x" * len(GOOD)),
            (outside, outside), (b"not a zip", b"not a zip"), (zip_of({"CitizenTelemetryVoices/x": ""}),) * 2,
        ):
            updater = self.updater([release("v1.2.0", published)])
            self.assertTrue(updater.begin_install())
            updater.install(self.fail, self.fail, opener([], received))
            self.assertTrue(updater.state()["error"])
            self.assertEqual(updater.state()["status"], "idle")
            self.assertEqual(tree(self.app), self.before)
            self.assertFalse((self.app / "_update").exists())

    def test_paths_stay_in_the_folder(self):
        for name in ("CitizenTelemetryVoices/", "CitizenTelemetryVoices/a/b.txt", "CitizenTelemetryVoices/.hidden"):
            self.assertTrue(updates.is_safe(name), name)
        for name in ("a.txt", "/CitizenTelemetryVoices/a", "CitizenTelemetryVoices/../a", "CitizenTelemetryVoices//a", "CitizenTelemetryVoices/C:/a",
                     "CitizenTelemetryVoices\\..\\a", "CitizenTelemetryVoices/a:b", "CitizenTelemetryVoices/.. /a", "CitizenTelemetryVoices/a\0"):
            self.assertFalse(updates.is_safe(name), name)

    def test_a_swap_that_fails_puts_the_old_files_back(self):
        new = self.app / "_update" / "CitizenTelemetryVoices"
        (new / "_internal").mkdir(parents=True)
        for name in ("CitizenTelemetryVoices.exe", "README.md", "_internal/new.dll", "added.txt"):
            (new / name).write_text("new")
        copy = updates.shutil.copy2

        def full_disk(source, *rest, **options):
            if Path(source).name == "README.md":
                raise OSError("disk full")
            return copy(source, *rest, **options)

        with mock.patch.object(updates.shutil, "copy2", full_disk), self.assertRaises(OSError):
            updates.swap(new, self.app, attempts=1)
        updates.shutil.rmtree(self.app / "_update")
        self.assertEqual(tree(self.app), self.before)

    def test_no_internet_is_said_and_tried_again(self):
        def offline(request, timeout):
            raise OSError("no internet")

        updater = updates.Updater("1.1.0", self.app)
        updater.check(offline)
        self.assertIn("no internet", updater.state()["error"])
        updater.check(opener([release("v1.1.0")]))
        self.assertEqual((updater.state()["error"], updater.state()["version"]), ("", ""))

    def test_from_the_source_files_there_is_only_the_page(self):
        updater = updates.Updater("1.1.0", None)
        updater.check(opener([release("v1.2.0")]))
        self.assertFalse(updater.state()["canInstall"])
        self.assertFalse(updater.begin_install())
        self.assertEqual(updater.page(), f"{updates.REPOSITORY}/releases/tag/v1.2.0")

    def test_apply_refuses_what_is_not_the_tool(self):
        for arguments in ([], ["x", "y"], ["1", str(self.app / "_internal")]):
            with self.assertRaises(updates.UpdateError):
                updates.apply(arguments)


class PreferencesTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "new" / "settings.json"

    def test_choices_are_kept_and_a_broken_file_means_the_defaults(self):
        choices = preferences.Preferences(self.path)
        self.assertEqual((choices.check_updates, choices.seen), (True, None))
        choices.check_updates, choices.seen = False, "1.1.0"
        choices.save()
        again = preferences.Preferences(self.path)
        self.assertEqual((again.check_updates, again.seen), (False, "1.1.0"))
        for broken in ("", "[]", '{"seen": 3}', '{"seen": "x"}'):
            self.path.write_text(broken)
            choices = preferences.Preferences(self.path)
            self.assertEqual((choices.check_updates, choices.seen), (True, None), broken)

    def test_recaps_are_shown_once(self):
        recaps = preferences.recaps(Path(voices_app.__file__).parent / "web")
        self.assertEqual(preferences.unseen(recaps, None), recaps)
        self.assertEqual(preferences.unseen(recaps, voices_app.VERSION), [])
        versions = [updates.parse_version(recap["version"]) for recap in recaps]
        self.assertEqual(versions, sorted(versions, reverse=True))
        for item in (item for recap in recaps for item in recap["items"]):
            self.assertTrue(item["name"] and item["text"])

    def test_every_version_is_one_that_installed_copies_understand(self):
        self.assertIsNotNone(updates.parse_version(voices_app.VERSION))
        self.assertTrue(re.fullmatch(r"\d+\.\d+\.\d+", voices_app.VERSION))


if __name__ == "__main__":
    unittest.main()
