"""通信・コンパイラ・版取得をモック化し、Termux版TideFTPの導入と旧版の保護を確認する。"""

import contextlib
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import types
import unittest
from unittest import mock
import zipfile

from chezmoi_template import render_template


SOURCE = Path(__file__).resolve().parents[1] / "home/dot_local/bin/executable_install-termux-tideftp.tmpl"


class TermuxTideftpInstallTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = render_template(SOURCE)
        cls.wrapper = SOURCE.parents[2] / ".chezmoiscripts/run_after_install-termux-tideftp.py.tmpl"
        cls.wrapper_source = render_template(cls.wrapper)

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="termux tideftp ")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.directory = self.base / "bin with spaces"
        self.binary = self.directory / "tideftp"
        self.prefix = self.base / "prefix"
        (self.prefix / "bin").mkdir(parents=True)
        for name in ("go", "clang", "git"):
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
        self.git_calls = []
        self.git_commit = self.module.COMMIT
        self.git_error = None
        self.github = {}
        self.set_archive([(f"TideFTP-{self.module.COMMIT}/go.mod", b"module tideftp\n")])
        self.download = self.enterContext(mock.patch.object(
            self.module.urllib.request, "urlopen", side_effect=self.urlopen))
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

    def urlopen(self, request, **options):
        if isinstance(request, str):
            self.assertEqual(request, self.module.URL)
            return io.BytesIO(self.archive)
        self.assertTrue(request.full_url.startswith(self.module.API_URL))
        path = request.full_url.removeprefix(self.module.API_URL)
        return io.BytesIO(json.dumps(self.github[path]).encode())

    def set_release(self, version="v0.5.0", age=25):
        published = datetime.now(timezone.utc) - timedelta(hours=age)
        release = {"tag_name": version, "draft": False, "prerelease": False,
                   "published_at": published.strftime("%Y-%m-%dT%H:%M:%SZ")}
        self.github["/releases?per_page=100"] = [release]
        self.github["/git/ref/tags/" + version] = {"object": {"type": "commit", "sha": self.module.COMMIT}}
        self.versions[self.built] = version
        return release

    def run_command(self, arguments, **options):
        if Path(arguments[0]).name == "git":
            self.git_calls.append((arguments, options))
            if "init" in arguments:
                Path(arguments[-1]).mkdir()
            if "fetch" in arguments and self.git_error:
                raise self.git_error
            output = self.git_commit + "\n" if "rev-parse" in arguments else ""
            return subprocess.CompletedProcess(arguments, 0, output, "")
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

    def install(self, *, update=False):
        self.module.install_tideftp(self.directory, self.prefix, update=update)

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

    def test_explicit_update_resolves_tag_and_preserves_previous_release(self):
        backup = self.existing_binary()
        self.versions[self.original] = self.module.VERSION
        self.set_release()
        tag_sha = "a" * 40
        self.github["/git/ref/tags/v0.5.0"] = {"object": {"type": "tag", "sha": tag_sha}}
        self.github["/git/tags/" + tag_sha] = {"object": {"type": "commit", "sha": self.module.COMMIT}}
        with mock.patch.dict(os.environ, {"GIT_DIR": "fixture-other-repo", "GIT_CONFIG_COUNT": "9",
                                         "GIT_CONFIG_GLOBAL": "fixture-config"}):
            self.install(update=True)
        self.assertEqual(self.binary.read_bytes(), self.built)
        self.assertEqual(backup.read_bytes(), self.original)
        self.assertIn("-ldflags=-s -w -X main.version=v0.5.0", self.builds[0][0])
        for arguments, options in self.git_calls:
            self.assertEqual(arguments[0], str(self.prefix / "bin/git"))
            self.assertIn("core.hooksPath=" + os.devnull, arguments)
            self.assertEqual({key: value for key, value in options["env"].items() if key.startswith("GIT_")}, {
                "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TERMINAL_PROMPT": "0",
            })
        count = self.download.call_count
        self.install()
        self.assertEqual(self.download.call_count, count)
        self.assertEqual(len(self.builds), 1)
        self.assert_no_work()

    def test_update_waits_24_hours_and_ignores_draft_prerelease_and_invalid_tags(self):
        self.existing_binary()
        older = dict(self.set_release("v0.4.4"))
        newer = dict(self.set_release("v0.5.0", age=23))
        self.github["/releases?per_page=100"] = [
            {**older, "tag_name": "v99.0.0", "prerelease": True},
            {**older, "tag_name": "v98.0.0", "draft": True},
            {**older, "tag_name": "../invalid"}, newer, older,
        ]
        self.assertEqual(self.module.latest_release(), "v0.4.4")
        self.versions[self.original] = self.module.VERSION
        self.install(update=True)
        self.assertEqual(self.binary.read_bytes(), self.original)
        self.assertEqual(self.builds, [])
        self.assertEqual(self.git_calls, [])
        self.github["/releases?per_page=100"] = [newer]
        self.install(update=True)
        self.assertEqual(self.builds, [])

    def test_update_requires_existing_installation_before_network(self):
        with self.assertRaisesRegex(ValueError, "未導入"):
            self.install(update=True)
        self.download.assert_not_called()
        self.assertEqual(self.builds, [])

    def test_update_metadata_and_tag_failures_preserve_binary(self):
        backup = self.existing_binary()
        release = self.set_release()
        for releases in ({}, [None], [{**release, "published_at": None}],
                         [{**release, "published_at": "invalid"}]):
            with self.subTest(releases=releases):
                self.github["/releases?per_page=100"] = releases
                with self.assertRaises(ValueError):
                    self.install(update=True)
        self.set_release()
        for reference in ({}, [], {"object": {"type": "commit", "sha": "invalid"}},
                          {"object": {"type": "commit", "sha": int("1" * 40)}},
                          {"object": {"type": "tree", "sha": "a" * 40}}):
            with self.subTest(reference=reference):
                self.github["/git/ref/tags/v0.5.0"] = reference
                with self.assertRaises(ValueError):
                    self.install(update=True)
        self.assertEqual(self.binary.read_bytes(), self.original)
        self.assertFalse(backup.exists())
        self.assertEqual(self.builds, [])

    def test_update_checks_commit_before_checkout_and_build(self):
        backup = self.existing_binary()
        self.set_release()
        self.git_commit = "b" * 40
        with self.assertRaisesRegex(ValueError, "コミットが公開タグと一致"):
            self.install(update=True)
        self.assertFalse(any("checkout" in arguments for arguments, _ in self.git_calls))
        self.assertEqual(self.binary.read_bytes(), self.original)
        self.assertFalse(backup.exists())
        self.assertEqual(self.builds, [])
        self.assert_no_work()

    def test_update_without_native_git_preserves_binary(self):
        backup = self.existing_binary()
        self.set_release()
        (self.prefix / "bin/git").chmod(0o600)
        with self.assertRaisesRegex(ValueError, "Termuxのgit"):
            self.install(update=True)
        self.assertEqual(self.binary.read_bytes(), self.original)
        self.assertFalse(backup.exists())
        self.assertEqual(self.git_calls, [])
        self.assertEqual(self.builds, [])
        self.assert_no_work()

    def test_update_fetch_and_build_failures_allow_retry(self):
        backup = self.existing_binary()
        self.set_release()
        self.git_error = subprocess.CalledProcessError(1, "fixture-git")
        with self.assertRaises(subprocess.CalledProcessError):
            self.install(update=True)
        self.git_error = None
        self.build_error = subprocess.CalledProcessError(1, "fixture-go")
        with self.assertRaises(subprocess.CalledProcessError):
            self.install(update=True)
        self.assertEqual(self.binary.read_bytes(), self.original)
        self.assertFalse(backup.exists())
        self.assert_no_work()
        self.build_error = None
        self.install(update=True)
        self.assertEqual(self.binary.read_bytes(), self.built)
        self.assertEqual(backup.read_bytes(), self.original)

    def test_apply_delegates_to_shared_installer_without_update(self):
        installer = str(Path.home() / ".local/bin/install-termux-tideftp")
        with mock.patch.object(os, "execv") as execute:
            exec(compile(self.wrapper_source, str(self.wrapper), "exec"), {"__name__": "fixture"})
        execute.assert_called_once_with(installer, [installer])

    def test_update_option_reaches_shared_installation(self):
        with mock.patch.object(self.module.sys, "argv", ["fixture", "--update"]), \
                mock.patch.object(self.module, "install_tideftp") as install:
            self.assertEqual(self.module.main(), 0)
        install.assert_called_once_with(Path.home() / ".local/bin", self.module.TERMUX_PREFIX, update=True)
