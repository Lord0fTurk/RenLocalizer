import os
import tempfile
import threading
import time
import unittest



from shop import make_shop
from src.games.rpgmaker.workshop import Workshop
class _FastParser:
    def apply_translation(self, fp: str, changes: dict, original_data=None) -> str:
        return "translated:" + ",".join(changes.values())


class _HangingParser:
    def __init__(self, release: threading.Event) -> None:
        self._release = release

    def apply_translation(self, fp: str, changes: dict, original_data=None) -> str:
        self._release.wait(timeout=30)
        return "late"


class TestSavePhaseTimeouts(unittest.TestCase):
    def _make_pipeline(self) -> Workshop:
        pipeline = make_shop({"use_cache": False, "backup_enabled": False})
        pipeline.SAVE_PER_FILE_LIMIT_SEC = 1
        pipeline.SAVE_TOTAL_LIMIT_SEC = 30
        return pipeline

    def test_hung_file_is_skipped_and_others_are_saved(self) -> None:
        release = threading.Event()
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            good = os.path.join(tmpdir, "good.txt")
            bad = os.path.join(tmpdir, "bad.txt")
            for path in (good, bad):
                with open(path, "w", encoding="utf-8") as handle:
                    handle.write("original")

            parsed = {
                good: (_FastParser(), [("k", "src", "tag")]),
                bad: (_HangingParser(release), [("k", "src", "tag")]),
            }
            results = {(good, "k"): "GOOD", (bad, "k"): "BAD"}

            pipeline = self._make_pipeline()
            logs: list[tuple[str, str]] = []
            pipeline.log_message.connect(lambda level, msg: logs.append((level, msg)))

            started = time.monotonic()
            try:
                pipeline._save_translations(parsed, results)
                elapsed = time.monotonic() - started

                self.assertLess(elapsed, 10, "save phase must not wait on the hung worker")
                with open(good, "r", encoding="utf-8") as handle:
                    self.assertEqual(handle.read(), "translated:GOOD")
                with open(bad, "r", encoding="utf-8") as handle:
                    self.assertEqual(handle.read(), "original")
                self.assertTrue(any("Skipped bad.txt" in msg for _lvl, msg in logs))
            finally:
                release.set()
                time.sleep(0.5)  # let the released worker finish before the temp dir is removed

    @unittest.skipUnless(os.name == "nt", "Requires Windows sharing modes")
    def test_locked_file_is_preserved_and_can_be_saved_after_unlock(self) -> None:
        import pytest

        win32file = pytest.importorskip("win32file")
        with tempfile.TemporaryDirectory() as tmpdir:
            locked = os.path.join(tmpdir, "locked.txt")
            available = os.path.join(tmpdir, "available.txt")
            for path in (locked, available):
                with open(path, "w", encoding="utf-8") as handle:
                    handle.write("original")

            parsed = {path: (_FastParser(), [("k", "src", "tag")]) for path in (locked, available)}
            results = {(path, "k"): "translated" for path in parsed}
            pipeline = self._make_pipeline()
            pipeline.SAVE_PER_FILE_LIMIT_SEC = 10
            lock = win32file.CreateFile(
                locked, win32file.GENERIC_READ, win32file.FILE_SHARE_READ,
                None, win32file.OPEN_EXISTING, win32file.FILE_ATTRIBUTE_NORMAL, None,
            )
            try:
                failures = pipeline._save_translations(parsed, results)
                self.assertIn(locked, failures)
                with open(locked, encoding="utf-8") as handle:
                    self.assertEqual(handle.read(), "original")
                with open(available, encoding="utf-8") as handle:
                    self.assertEqual(handle.read(), "translated:translated")

            finally:
                lock.Close()

            self.assertEqual(pipeline._save_translations(parsed, {(locked, "k"): "translated"}), {})
            with open(locked, encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "translated:translated")

    def test_timed_out_parser_does_not_write_after_it_resumes(self) -> None:
        release = threading.Event()
        parser_threads: list[threading.Thread] = []

        class SlowParser(_FastParser):
            def apply_translation(self, fp: str, changes: dict[str, str], original_data: str | None = None) -> str:
                parser_threads.append(threading.current_thread())
                release.wait(10)
                return super().apply_translation(fp, changes, original_data)

        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "slow.txt")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("original")
            try:
                pipeline = self._make_pipeline()
                pipeline._save_translations({path: (SlowParser(), [("k", "src", "tag")])}, {(path, "k"): "late"})
            finally:
                release.set()
                for thread in parser_threads:
                    thread.join(5)
                    self.assertFalse(thread.is_alive())
            with open(path, encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "original")

    def test_stop_request_returns_without_waiting_for_hung_worker(self) -> None:
        release = threading.Event()
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            bad = os.path.join(tmpdir, "bad.txt")
            with open(bad, "w", encoding="utf-8") as handle:
                handle.write("original")

            parsed = {bad: (_HangingParser(release), [("k", "src", "tag")])}
            results = {(bad, "k"): "BAD"}

            pipeline = self._make_pipeline()
            pipeline.SAVE_PER_FILE_LIMIT_SEC = 60  # rely on Stop, not the per-file limit
            stop = threading.Event()
            pipeline.cancelled = stop.is_set
            threading.Timer(0.5, stop.set).start()

            started = time.monotonic()
            try:
                pipeline._save_translations(parsed, results)
                self.assertLess(time.monotonic() - started, 10)
            finally:
                release.set()
                time.sleep(0.5)  # let the released worker finish before the temp dir is removed


if __name__ == "__main__":
    unittest.main()
