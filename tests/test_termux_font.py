"""フォント取得と再読込をモック化し、一時領域だけで配置・退避を確認する。"""

import contextlib
import hashlib
import io
from pathlib import Path
import subprocess
import tempfile
import types
import unittest
from unittest import mock
import urllib.error
import zipfile

from chezmoi_template import render_template


SOURCE = Path(__file__).resolve().parents[1] / "home/.chezmoiscripts/run_after_install-termux-font.py.tmpl"
font_installer = types.ModuleType("termux_font")
exec(compile(render_template(SOURCE), str(SOURCE), "exec"), font_installer.__dict__)


class TermuxFontTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="termux font ")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.directory = self.base / ".termux"
        self.font = self.directory / "font.ttf"
        self.content = b"dummy verified font\n"
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w") as contents:
            contents.writestr(font_installer.MEMBER, self.content)
        self.archive = archive.getvalue()
        self.patch("ARCHIVE_SHA256", hashlib.sha256(self.archive).hexdigest())
        self.patch("FONT_SHA256", hashlib.sha256(self.content).hexdigest())
        self.download = self.patch("urllib.request.urlopen", side_effect=lambda *args, **kwargs: io.BytesIO(self.archive))
        self.reload = self.patch("subprocess.run")
        self.which = self.patch("shutil.which", return_value="/mock/bin/termux-reload-settings")
        # 実行ログはテスト結果へ混ぜない。
        self.output = contextlib.redirect_stdout(io.StringIO())
        self.output.__enter__()
        self.addCleanup(self.output.__exit__, None, None, None)

    def patch(self, name, *args, **kwargs):
        target = font_installer
        parts = name.split(".")
        for part in parts[:-1]:
            target = getattr(target, part)
        patcher = mock.patch.object(target, parts[-1], *args, **kwargs)
        result = patcher.start()
        self.addCleanup(patcher.stop)
        return result

    def existing_font(self, content=b"previous font\n"):
        self.directory.mkdir(exist_ok=True)
        self.font.write_bytes(content)
        return self.directory / f"font.ttf.bak.{hashlib.sha256(content).hexdigest()}"

    def assert_cleaned(self):
        self.assertEqual(list(self.directory.glob(".hackgen-*")), [])

    def test_first_install_verifies_extracts_and_reloads(self):
        font_installer.install_font(self.directory)
        self.assertEqual(self.font.read_bytes(), self.content)
        self.assertEqual(self.font.stat().st_mode & 0o777, 0o644)
        self.assertEqual(list(self.directory.glob("font.ttf.bak.*")), [])
        self.download.assert_called_once_with(font_installer.URL, timeout=60)
        self.reload.assert_called_once_with(["/mock/bin/termux-reload-settings"], check=True)
        self.assert_cleaned()

    def test_matching_font_skips_download_but_reloads(self):
        self.existing_font(self.content)
        font_installer.install_font(self.directory)
        self.download.assert_not_called()
        self.reload.assert_called_once()
        self.assertEqual(list(self.directory.glob("font.ttf.bak.*")), [])

    def test_replacement_preserves_original_and_reuses_backup(self):
        backup = self.existing_font()
        for _ in range(2):
            font_installer.install_font(self.directory)
            self.assertEqual(self.font.read_bytes(), self.content)
            self.assertEqual(backup.read_bytes(), b"previous font\n")
            self.assertEqual(list(self.directory.glob("font.ttf.bak.*")), [backup])
            self.assert_cleaned()
            self.font.write_bytes(b"previous font\n")

    def test_replacement_works_without_hardlink_support(self):
        backup = self.existing_font()
        with mock.patch.object(Path, "hardlink_to", side_effect=NotImplementedError("hardlink unsupported")):
            font_installer.install_font(self.directory)
        self.assertEqual(self.font.read_bytes(), self.content)
        self.assertEqual(backup.read_bytes(), b"previous font\n")
        self.reload.assert_called_once()
        self.assert_cleaned()

    def test_partial_backup_failure_preserves_font_and_allows_retry(self):
        backup = self.existing_font()
        copyfileobj = font_installer.shutil.copyfileobj

        def fail_backup_copy(source, target):
            if target.name == str(backup):
                target.write(b"partial backup")
                raise OSError("mock backup write failure")
            return copyfileobj(source, target)

        with mock.patch.object(font_installer.shutil, "copyfileobj", side_effect=fail_backup_copy):
            with self.assertRaisesRegex(OSError, "backup write failure"):
                font_installer.install_font(self.directory)
        self.assertEqual(self.font.read_bytes(), b"previous font\n")
        self.assertFalse(backup.exists())
        self.reload.assert_not_called()
        self.assert_cleaned()
        font_installer.install_font(self.directory)
        self.assertEqual(self.font.read_bytes(), self.content)
        self.assertEqual(backup.read_bytes(), b"previous font\n")

    def test_download_and_validation_failures_preserve_font(self):
        backup = self.existing_font()
        for kind in ("network", "archive_hash", "font_hash", "invalid_zip", "missing_member"):
            with self.subTest(kind=kind):
                archive = self.archive
                error = None
                expected = (ValueError, zipfile.BadZipFile, KeyError, OSError)
                if kind == "network":
                    error = urllib.error.URLError("mock offline")
                elif kind == "invalid_zip":
                    archive = b"invalid zip"
                elif kind == "missing_member":
                    buffer = io.BytesIO()
                    with zipfile.ZipFile(buffer, "w") as contents:
                        contents.writestr("other.ttf", self.content)
                    archive = buffer.getvalue()
                archive_hash = "mismatch" if kind == "archive_hash" else hashlib.sha256(archive).hexdigest()
                font_hash = "mismatch" if kind == "font_hash" else hashlib.sha256(self.content).hexdigest()
                with mock.patch.object(font_installer, "ARCHIVE_SHA256", archive_hash), \
                     mock.patch.object(font_installer, "FONT_SHA256", font_hash):
                    self.download.side_effect = error or (lambda *args, **kwargs: io.BytesIO(archive))
                    with self.assertRaises(expected):
                        font_installer.install_font(self.directory)
                self.assertEqual(self.font.read_bytes(), b"previous font\n")
                self.assertFalse(backup.exists())
                self.reload.assert_not_called()
                self.assert_cleaned()

    def test_failed_replace_preserves_original_and_allows_retry(self):
        backup = self.existing_font()
        with mock.patch.object(Path, "replace", side_effect=OSError("mock disk failure")):
            with self.assertRaises(OSError):
                font_installer.install_font(self.directory)
        self.assertEqual(self.font.read_bytes(), b"previous font\n")
        self.assertEqual(backup.read_bytes(), b"previous font\n")
        self.reload.assert_not_called()
        self.assert_cleaned()
        font_installer.install_font(self.directory)
        self.assertEqual(self.font.read_bytes(), self.content)
        self.assertEqual(backup.read_bytes(), b"previous font\n")

    def test_reload_failure_is_reported_and_retry_needs_no_download(self):
        self.reload.side_effect = subprocess.CalledProcessError(7, "mock reload")
        with mock.patch.object(Path, "home", return_value=self.base), contextlib.redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(font_installer.main(), 1)
        self.assertIn("適用に失敗", errors.getvalue())
        self.assertEqual(self.font.read_bytes(), self.content)
        self.download.reset_mock()
        self.reload.side_effect = None
        font_installer.install_font(self.directory)
        self.download.assert_not_called()
        self.assertEqual(self.reload.call_count, 2)

    def test_without_termux_reload_stops_before_file_changes(self):
        self.which.return_value = None
        with self.assertRaisesRegex(ValueError, "Termux本体"):
            font_installer.install_font(self.directory)
        self.assertFalse(self.directory.exists())
        self.download.assert_not_called()

    def test_linked_directory_and_font_are_preserved(self):
        outside = self.base / "outside"
        outside.mkdir()
        (outside / "font.ttf").write_bytes(b"linked font\n")
        self.directory.symlink_to(outside, target_is_directory=True)
        with self.assertRaises(ValueError):
            font_installer.install_font(self.directory)
        self.directory.unlink()
        self.directory.mkdir()
        self.font.symlink_to(outside / "font.ttf")
        with self.assertRaises(ValueError):
            font_installer.install_font(self.directory)
        self.assertTrue(self.font.is_symlink())
        self.assertEqual((outside / "font.ttf").read_bytes(), b"linked font\n")
        self.download.assert_not_called()

    def test_unexpected_backup_is_preserved_without_replacing_font(self):
        backup = self.existing_font()
        backup.write_bytes(b"unexpected backup\n")
        with self.assertRaisesRegex(ValueError, "バックアップのSHA256"):
            font_installer.install_font(self.directory)
        self.assertEqual(self.font.read_bytes(), b"previous font\n")
        self.assertEqual(backup.read_bytes(), b"unexpected backup\n")
        self.reload.assert_not_called()
        self.assert_cleaned()


if __name__ == "__main__":
    unittest.main()
