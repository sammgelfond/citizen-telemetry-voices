import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import soundfile as sf

import engine


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def fake_files(contents: dict[str, bytes]) -> tuple[engine.ModelFile, ...]:
    return tuple(engine.ModelFile(name, len(data), hashlib.sha256(data).hexdigest()) for name, data in contents.items())


class DownloadTest(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.contents = {"model.onnx": b"m" * 3000, "voices.bin": b"v" * 1000}
        self.files = fake_files(self.contents)

    def opener(self, contents):
        def open_url(request, timeout):
            self.assertEqual(request.get_header("User-agent"), engine.USER_AGENT)
            return FakeResponse(contents[request.full_url.rsplit("/", 1)[-1]])

        return open_url

    def test_downloads_missing_files_and_reports_progress(self):
        seen = []
        with mock.patch.object(engine, "FILES", self.files):
            self.assertEqual(len(engine.missing_files(self.folder)), 2)
            engine.download(self.folder, lambda done, total: seen.append((done, total)), opener=self.opener(self.contents))
            self.assertEqual(engine.missing_files(self.folder), [])
        self.assertEqual(seen[-1], (4000, 4000))
        self.assertEqual((self.folder / "model.onnx").read_bytes(), self.contents["model.onnx"])
        self.assertEqual(list(self.folder.glob("*.part")), [])

    def test_a_corrupt_download_is_never_kept(self):
        broken = {**self.contents, "voices.bin": b"x" * 1000}
        with mock.patch.object(engine, "FILES", self.files):
            with self.assertRaises(ValueError):
                engine.download(self.folder, lambda *_: None, opener=self.opener(broken))
            self.assertEqual([item.name for item in engine.missing_files(self.folder)], ["voices.bin"])
        self.assertFalse((self.folder / "voices.bin").exists())
        self.assertEqual(list(self.folder.glob("*.part")), [])

    def test_a_file_of_the_wrong_size_counts_as_missing(self):
        (self.folder / "model.onnx").write_bytes(b"short")
        with mock.patch.object(engine, "FILES", self.files):
            self.assertIn("model.onnx", [item.name for item in engine.missing_files(self.folder)])

    def test_a_damaged_file_of_the_right_size_is_dropped(self):
        (self.folder / "model.onnx").write_bytes(b"x" * 3000)
        (self.folder / "voices.bin").write_bytes(self.contents["voices.bin"])
        with mock.patch.object(engine, "FILES", self.files):
            self.assertEqual(engine.missing_files(self.folder), [])
            self.assertTrue(engine.drop_damaged(self.folder))
            self.assertEqual([item.name for item in engine.missing_files(self.folder)], ["model.onnx"])
            self.assertFalse(engine.drop_damaged(self.folder))

    def test_pinned_files_come_from_the_kokoro_onnx_release(self):
        for item in engine.FILES:
            self.assertTrue(item.url.startswith("https://github.com/thewh1teagle/kokoro-onnx/releases/download/"))
            self.assertEqual(len(item.sha256), 64)


class LineTest(unittest.TestCase):
    def test_tidy_trims_silence_and_evens_loudness(self):
        rate = 24000
        tone = 0.5 * np.sin(np.linspace(0, 200 * np.pi, rate))
        samples = np.concatenate([np.zeros(rate), tone, np.zeros(rate)])
        tidied = engine.tidy(samples, rate)
        self.assertLess(len(tidied), rate * 1.2)
        self.assertAlmostEqual(float(np.sqrt(np.mean(tidied**2))), engine.TARGET_RMS, places=2)
        self.assertLessEqual(float(np.max(np.abs(tidied))), engine.PEAK + 1e-6)
        self.assertEqual(len(engine.tidy(np.zeros(100), rate)), 100)

    def test_encode_gives_files_that_read_back(self):
        rate = 24000
        samples = engine.tidy(0.3 * np.sin(np.linspace(0, 100 * np.pi, rate)), rate)
        for kind in ("ogg", "wav"):
            data, read_rate = sf.read(io.BytesIO(engine.encode(samples, rate, kind)))
            self.assertEqual(read_rate, rate if kind == "wav" else read_rate)
            self.assertGreater(len(data), rate // 2)
        with self.assertRaises(ValueError):
            engine.encode(samples, rate, "mp3")

    def test_text_is_cleaned_and_limited(self):
        self.assertEqual(engine.clean_text("  Shields \n down.  "), "Shields down.")
        with self.assertRaises(ValueError):
            engine.clean_text("   ")
        with self.assertRaises(ValueError):
            engine.clean_text("a" * (engine.MAX_TEXT + 1))

    def test_file_names_come_from_the_line(self):
        self.assertEqual(engine.file_name("Shields down.", "af_heart"), "shields-down-heart")
        self.assertEqual(engine.file_name("!!!", "bf_emma"), "line-emma")
        self.assertLessEqual(len(engine.file_name("word " * 40, "af_bella")), 48 + 6)

    def test_voices_are_english_with_the_app_ones_first(self):
        voices = engine.english_voices(["zf_xiaobei", "am_michael", "bf_emma", "af_bella", "af_heart", "jf_alpha", "bm_george"])
        self.assertEqual(voices, ["af_heart", "af_bella", "bf_emma", "am_michael", "bm_george"])
        self.assertEqual(engine.voice_label("af_heart"), "Heart · US, female")
        self.assertEqual(engine.voice_label("bm_george"), "George · UK, male")

    def test_data_lives_in_its_own_folder(self):
        with mock.patch.dict("os.environ", {"LOCALAPPDATA": "C:/Data"}):
            self.assertEqual(engine.models_dir(), Path("C:/Data/CitizenTelemetryVoices/models"))


class AddToAppTest(unittest.TestCase):
    def test_writes_the_line_and_its_text_for_citizen_telemetry(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "CitizenTelemetry" / "voices"
            path = engine.add_to_app(target, "shields-down-heart", b"OggS1", "Shields down.", "Heart")
            self.assertEqual(path, target / "shields-down-heart.ogg")
            self.assertEqual(path.read_bytes(), b"OggS1")
            self.assertEqual(json.loads(path.with_suffix(".json").read_text(encoding="utf-8")), {"text": "Shields down.", "voice": "Heart"})
            engine.add_to_app(target, "shields-down-heart", b"OggS2", "Shields down.", "Heart")
            self.assertEqual(path.read_bytes(), b"OggS2")
            self.assertEqual(sorted(item.name for item in target.iterdir()), ["shields-down-heart.json", "shields-down-heart.ogg"])
            for name in ("../x", "Bad", "", "a" * 65):
                with self.assertRaises(ValueError):
                    engine.add_to_app(target, name, b"OggS", "x", "Heart")

    def test_a_line_never_replaces_another_one(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)
            first = "Warning, the quantum drive is overheating, shut it down now"
            second = "Warning, the quantum drive is overheating, shut it off"
            name = engine.file_name(first, "af_heart")
            self.assertEqual(name, engine.file_name(second, "af_heart"))
            one = engine.add_to_app(target, name, b"OggS1", first, "Heart")
            two = engine.add_to_app(target, name, b"OggS2", second, "Heart")
            self.assertEqual((one.stem, two.stem), (name, f"{name}-2"))
            self.assertEqual(engine.add_to_app(target, name, b"OggS3", second, "Heart"), two)
            self.assertEqual((one.read_bytes(), two.read_bytes()), (b"OggS1", b"OggS3"))
            # A file without its text is someone's line too; the number never makes a name too long.
            (target / f"{'a' * 64}.ogg").write_bytes(b"OggS")
            self.assertEqual(engine.add_to_app(target, "a" * 64, b"OggS", "x", "Heart").stem, "a" * 62 + "-2")

    def test_lines_are_listed_and_deleted(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "voices"
            self.assertEqual(engine.app_lines(target), [])
            engine.add_to_app(target, "b-heart", b"OggS", "Bravo.", "Heart")
            engine.add_to_app(target, "z-emma", b"OggS", "alpha.", "Emma")
            (target / "no-text.ogg").write_bytes(b"OggS")
            (target / "broken.ogg").write_bytes(b"OggS")
            (target / "broken.json").write_text('["text"]', encoding="utf-8")
            (target / "Not A Line.ogg").write_bytes(b"OggS")
            (target / "other.wav").write_bytes(b"RIFF")
            self.assertEqual([line["text"] for line in engine.app_lines(target)], ["alpha.", "Bravo.", "broken", "no text"])
            self.assertEqual(engine.app_lines(target)[0], {"name": "z-emma", "text": "alpha.", "voice": "Emma"})
            engine.delete_line(target, "z-emma")
            engine.delete_line(target, "z-emma")  # already gone: nothing to say
            self.assertEqual(list(target.glob("z-emma.*")), [])
            (Path(folder) / "x.ogg").write_bytes(b"OggS")
            for name in ("../x", "b-heart\n", "Not A Line"):
                with self.assertRaises(ValueError):
                    engine.delete_line(target, name)
            self.assertTrue((Path(folder) / "x.ogg").exists())

    def test_every_file_name_is_one_the_app_accepts(self):
        for voice in ("af_heart", "bf_emma", "af_jessica", "am_michael"):
            for text in ("Shields down.", "word " * 40, "!!!", "Écran 3"):
                self.assertRegex(engine.file_name(engine.clean_text(text), voice), engine.APP_LINE_NAME)
        self.assertEqual(engine.voice_name("af_heart"), "Heart")

    def test_the_app_folder_is_citizen_telemetrys_settings(self):
        with mock.patch.dict("os.environ", {"LOCALAPPDATA": "C:/Data"}):
            self.assertEqual(engine.app_voices_dir(), Path("C:/Data/CitizenTelemetry/voices"))



class ErrorsTest(unittest.TestCase):
    """What goes wrong comes back to the page as words, never as an exception it would not show."""

    def setUp(self):
        import voices_app

        self.folder = Path(tempfile.mkdtemp())
        with mock.patch.dict("os.environ", {"LOCALAPPDATA": str(self.folder)}):
            self.api = voices_app.Api()

    def test_a_save_that_fails_says_so(self):
        self.api._last = {"samples": np.zeros(2400, dtype=np.float32), "rate": 24000, "name": "x", "text": "x", "voice": "Heart"}
        self.api._window = mock.Mock()
        self.api._window.create_file_dialog.return_value = str(self.folder / "gone" / "x.wav")
        self.assertIn("Could not save it", self.api.save("wav")["error"])

    def test_voices_that_do_not_load_say_so(self):
        with mock.patch.object(engine, "missing_files", return_value=[]):
            self.api._speaker = mock.Mock()
            self.api._speaker.voices.side_effect = RuntimeError("no memory")
            self.assertEqual(self.api.voices(), {"error": "no memory"})
            with mock.patch.object(engine, "drop_damaged", return_value=True):
                self.assertIn("damaged", self.api.voices()["error"])


class UnblockTest(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "win32", "NTFS streams are a Windows thing")
    def test_unblock_drops_the_download_mark_from_libraries_only(self):
        import voices_app

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "pythonnet" / "runtime").mkdir(parents=True)
            marked = root / "pythonnet" / "runtime" / "Python.Runtime.dll"
            clean = root / "clean.dll"
            page = root / "index.html"
            for path in (marked, clean, page):
                path.write_bytes(b"x")
            for path in (marked, page):
                try:
                    Path(str(path) + voices_app.ZONE_STREAM).write_text("[ZoneTransfer]\nZoneId=3\n")
                except OSError:
                    self.skipTest("the temporary folder has no NTFS streams")
            self.assertEqual(voices_app.unblock_libraries(root), 1)
            self.assertFalse(Path(str(marked) + voices_app.ZONE_STREAM).exists())
            self.assertEqual(marked.read_bytes(), b"x")
            self.assertTrue(Path(str(page) + voices_app.ZONE_STREAM).exists())
            self.assertEqual(voices_app.unblock_libraries(root), 0)


if __name__ == "__main__":
    unittest.main()
