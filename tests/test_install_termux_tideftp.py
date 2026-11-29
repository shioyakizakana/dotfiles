"""通信・コンパイラ・版取得をモック化し、Termux版TideFTPの導入と旧版の保護を確認する。"""

import contextlib
import hashlib
import io
import os
from pathlib import Path
import subprocess
import tempfile
import types
import unittest
from unittest import mock
import zipfile

from chezmoi_template import render_template


SOURCE = Path(__file__).resolve().parents[1] / "home/.chezmoiscripts/run_after_install-termux-tideftp.py.tmpl"


class TermuxTideftpInstallTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = render_template(SOURCE)

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="termux tideftp ")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.directory = self.base / "bin with spaces"
        self.binary = self.directory / "tideftp"
        self.prefix = self.base / "prefix"
        (self.prefix / "bin").mkdir(parents=True)
        for name in ("go", "clang"):
            path = self.prefix / "bin" / name
            path.write_text("fixture; must not execute\n")
            path.chmod(0o700)
        self.module = types.ModuleType("termux_tideftp_fixture")
        exec(compile(self.source, str(SOURCE), "exec"), self.module.__dict__)
        self.original = b"previous native TideFTP fixture"
        self.built = b"new native TideFTP fixture"
        self.versions = {self.original: "dev", self.built: self.module.VERSION}
        self.host_os = "android"
        self.build_error = None
        self.during_build = None
        self.builds = []
        self.set_archive([(f"TideFTP-{self.module.COMMIT}/go.mod", b"module tideftp\n")])
        self.download = self.enterContext(mock.patch.object(
            self.module.urllib.request, "urlopen", side_effect=lambda *args, **kwargs: io.BytesIO(self.archive)))
        self.process = self.enterContext(mock.patch.object(self.module.subprocess, "run", side_effect=self.run_command))
        self.enterContext(mock.patch.dict(os.environ, {"HOME": str(self.base / "home"), "PATH": str(self.prefix / "bin")}, clear=True))
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))

    def set_archive(self, members):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w") as contents:
            for name, content in members:
                contents.writestr(name, content)
        self.archive = stream.getvalue()
        self.module.SOURCE_SHA256 = hashlib.sha256(self.archive).hexdigest()

    def run_command(self, arguments, **options):
        if arguments[1:] == ["env", "GOHOSTOS", "GOHOSTARCH"]:
            return subprocess.CompletedProcess(arguments, 0, self.host_os + "\narm64\n", "")
        if arguments[1] == "build":
            self.builds.append((arguments, options))
            staged = Path(arguments[arguments.index("-o") + 1])
            staged.write_bytes(self.built)
            if self.during_build:
                self.during_build()
            if self.build_error:
                raise self.build_error
            return subprocess.CompletedProcess(arguments, 0)
        self.assertEqual(arguments[1:], ["--version"])
        version = self.versions[Path(arguments[0]).read_bytes()]
        return subprocess.CompletedProcess(arguments, 0, "tideftp " + version + "\n", "")

    def existing_binary(self):
        self.directory.mkdir(exist_ok=True)
        self.binary.write_bytes(self.original)
        self.binary.chmod(0o755)
        return self.directory / ("tideftp.bak." + hashlib.sha256(self.original).hexdigest())

    def install(self):
        self.module.install_tideftp(self.directory, self.prefix)

    def assert_no_work(self):
        self.assertEqual(list(self.directory.glob(".tideftp-*")), [])

    def test_first_install_uses_native_go_and_release_version(self):
        with mock.patch.dict(os.environ, {"GOOS": "linux", "GOARCH": "amd64", "GOFLAGS": "fixture flags",
                                         "GOTOOLCHAIN": "auto", "PROTON_PASS_ENCRYPTION_KEY": "fixture-key"}):
            self.install()
        self.assertEqual(self.binary.read_bytes(), self.built)
        self.assertEqual(self.binary.stat().st_mode & 0o777, 0o755)
        arguments, options = self.builds[0]
        self.assertEqual(arguments[0], str(self.prefix / "bin/go"))
        self.assertIn("-mod=readonly", arguments)
        self.assertIn("-ldflags=-s -w -X main.version=" + self.module.VERSION, arguments)
        for name, value in {"GOOS": "android", "GOARCH": "arm64", "CGO_ENABLED": "1", "GOENV": "off",
                            "GOTOOLCHAIN": "local", "GOWORK": "off", "GOFLAGS": ""}.items():
            self.assertEqual(options["env"][name], value)
        self.assertNotIn("PROTON_PASS_ENCRYPTION_KEY", options["env"])
        self.download.assert_called_once_with(self.module.URL, timeout=60)
        self.assert_no_work()

    def test_dev_replacement_preserves_original_and_skips_rebuild(self):
        backup = self.existing_binary()
        for _ in range(2):
            self.install()
            self.assertEqual(self.binary.read_bytes(), self.built)
            self.assertEqual(backup.read_bytes(), self.original)
            self.assert_no_work()
        self.assertEqual(len(self.builds), 1)
        self.assertEqual(self.download.call_count, 1)

    def test_same_or_newer_release_is_not_replaced(self):
        self.existing_binary()
        for version in (self.module.VERSION, self.module.VERSION.removeprefix("v"), "v99.0.0"):
            with self.subTest(version=version):
                self.versions[self.original] = version
                self.install()
                self.assertEqual(self.binary.read_bytes(), self.original)
        self.download.assert_not_called()
        self.assertEqual(self.builds, [])

    def test_older_release_is_upgraded_with_backup(self):
        backup = self.existing_binary()
        self.versions[self.original] = "v0.4.4"
        self.install()
        self.assertEqual(self.binary.read_bytes(), self.built)
        self.assertEqual(backup.read_bytes(), self.original)

    def test_unknown_binary_and_symlinks_are_preserved(self):
        self.existing_binary()
        self.versions[self.original] = "unrecognized"
        with self.assertRaisesRegex(ValueError, "版を判定"):
            self.install()
        self.assertEqual(self.binary.read_bytes(), self.original)
        self.binary.unlink()
        target = self.base / "preserved"
        target.write_bytes(self.original)
        self.binary.symlink_to(target)
        with self.assertRaisesRegex(ValueError, "通常ファイル"):
            self.install()
        linked = self.base / "linked-bin"
        linked.symlink_to(self.directory)
        with self.assertRaisesRegex(ValueError, "リンク先"):
            self.module.install_tideftp(linked, self.prefix)
        self.assertEqual(target.read_bytes(), self.original)
        self.download.assert_not_called()

    def test_missing_compiler_and_linux_go_stop_before_download(self):
        self.existing_binary()
        clang = self.prefix / "bin/clang"
        clang.chmod(0o600)
        with self.assertRaisesRegex(ValueError, "golangとclang"):
            self.install()
        clang.chmod(0o700)
        self.host_os = "linux"
        with self.assertRaisesRegex(ValueError, "Termux版Go"):
            self.install()
        self.download.assert_not_called()
        self.assertEqual(self.binary.read_bytes(), self.original)

    def test_invalid_checksum_and_archive_path_preserve_binary(self):
        backup = self.existing_binary()
        self.module.SOURCE_SHA256 = "0" * 64
        with self.assertRaisesRegex(ValueError, "SHA256"):
            self.install()
        self.set_archive([(f"TideFTP-{self.module.COMMIT}/../escaped", b"fixture")])
        with self.assertRaisesRegex(ValueError, "想定外のパス"):
            self.install()
        self.assertEqual(self.binary.read_bytes(), self.original)
        self.assertFalse(backup.exists())
        self.assertEqual(self.builds, [])
        self.assert_no_work()

    def test_download_and_build_failures_allow_retry(self):
        backup = self.existing_binary()
        with mock.patch.object(self.module.urllib.request, "urlopen", side_effect=OSError("fixture download failure")):
            with self.assertRaises(OSError):
                self.install()
        self.build_error = subprocess.CalledProcessError(1, "fixture-go")
        with self.assertRaises(subprocess.CalledProcessError):
            self.install()
        self.assertEqual(self.binary.read_bytes(), self.original)
        self.assertFalse(backup.exists())
        self.assert_no_work()
        self.build_error = None
        self.install()
        self.assertEqual(backup.read_bytes(), self.original)

    def test_candidate_version_and_concurrent_changes_are_checked(self):
        backup = self.existing_binary()
        self.versions[self.built] = "dev"
        with self.assertRaisesRegex(ValueError, "バージョンが一致"):
            self.install()
        self.assertEqual(self.binary.read_bytes(), self.original)
        self.versions[self.built] = self.module.VERSION
        self.during_build = lambda: self.binary.write_bytes(b"concurrent fixture change")
        with self.assertRaisesRegex(ValueError, "配置先が変更"):
            self.install()
        self.assertEqual(self.binary.read_bytes(), b"concurrent fixture change")
        self.assertFalse(backup.exists())
        self.assert_no_work()

    def test_existing_backup_is_verified_and_reused(self):
        backup = self.existing_binary()
        backup.write_bytes(b"invalid backup fixture")
        with self.assertRaisesRegex(ValueError, "バックアップのSHA256"):
            self.install()
        self.assertEqual(self.binary.read_bytes(), self.original)
        self.assertEqual(backup.read_bytes(), b"invalid backup fixture")
        backup.write_bytes(self.original)
        self.install()
        self.assertEqual(backup.read_bytes(), self.original)

    def test_partial_backup_failure_keeps_binary_and_allows_retry(self):
        backup = self.existing_binary()
        copy = self.module.shutil.copyfileobj

        def fail_backup(source, target):
            if target.name == str(backup):
                target.write(b"partial fixture")
                raise OSError("fixture backup failure")
            return copy(source, target)

        with mock.patch.object(self.module.shutil, "copyfileobj", side_effect=fail_backup):
            with self.assertRaises(OSError):
                self.install()
        self.assertEqual(self.binary.read_bytes(), self.original)
        self.assertFalse(backup.exists())
        self.assert_no_work()
        self.install()
        self.assertEqual(backup.read_bytes(), self.original)

    def test_publish_failure_preserves_binary_and_backup(self):
        backup = self.existing_binary()
        with mock.patch.object(Path, "replace", side_effect=OSError("fixture publish failure")):
            with self.assertRaises(OSError):
                self.install()
        self.assertEqual(self.binary.read_bytes(), self.original)
        self.assertEqual(backup.read_bytes(), self.original)
        self.assert_no_work()
