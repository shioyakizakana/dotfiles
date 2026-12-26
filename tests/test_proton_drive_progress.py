"""実接続せず、一覧取得の待機中にも監査の進捗が届くことを確認する。"""

from contextlib import redirect_stderr, redirect_stdout
import importlib.util
import io
import time
import unittest
from unittest.mock import patch

from test_proton_drive_directories import ROOT


spec = importlib.util.spec_from_file_location(
    "drive_progress", ROOT / "home/dot_local/lib/proton_drive_directories.py")
drive = importlib.util.module_from_spec(spec)
spec.loader.exec_module(drive)


class ProtonDriveProgressTests(unittest.TestCase):
    def test_progress_arrives_during_wait_without_paths_or_stdout(self):
        for elapsed, formatted in ((0, "0分00秒"), (59, "0分59秒"), (60, "1分00秒"),
                                   (65, "1分05秒"), (340, "5分40秒"), (3600, "60分00秒")):
            with self.subTest(elapsed=elapsed):
                output, errors = io.StringIO(), io.StringIO()

                def listing(cli, parent):
                    clock.return_value = elapsed
                    time.sleep(0.15)
                    self.assertIn("監査中:", errors.getvalue())
                    return [("private-name", "file")]

                with patch.object(drive.time, "monotonic", return_value=0) as clock, \
                        patch.object(drive, "AUDIT_PROGRESS_INTERVAL", 0.01), \
                        patch.object(drive, "read_children", side_effect=listing), \
                        redirect_stdout(output), redirect_stderr(errors):
                    observed, incomplete = drive.scan_structure(None)
                    stopped = errors.getvalue()
                    time.sleep(0.03)
                    self.assertEqual(errors.getvalue(), stopped)
                self.assertIn("一覧処理 0件終了", stopped)
                self.assertIn(f"経過 {elapsed}秒（{formatted}）", stopped)
                self.assertNotIn("private-name", stopped)
                self.assertNotIn("/my-files", stopped)
                self.assertEqual(output.getvalue(), "")
                self.assertEqual(observed["private-name"], [("private-name", "file")])
                self.assertEqual(incomplete, {})

    def test_failed_listing_and_interrupt_stop_progress(self):
        for error in (drive.SetupError("dummy-secret"), KeyboardInterrupt()):
            with self.subTest(error=type(error).__name__):
                errors = io.StringIO()

                def listing(cli, parent):
                    time.sleep(0.05)
                    raise error

                with patch.object(drive, "AUDIT_PROGRESS_INTERVAL", 0.01), \
                        patch.object(drive, "read_children", side_effect=listing), \
                        redirect_stderr(errors):
                    if isinstance(error, KeyboardInterrupt):
                        with self.assertRaises(KeyboardInterrupt):
                            drive.scan_structure(None)
                    else:
                        _, incomplete = drive.scan_structure(None)
                        self.assertIn("", incomplete)
                    stopped = errors.getvalue()
                    time.sleep(0.03)
                    self.assertEqual(errors.getvalue(), stopped)
                self.assertIn("監査中:", stopped)
                self.assertNotIn("dummy-secret", stopped)
