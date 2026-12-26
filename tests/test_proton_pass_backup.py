"""ダミー暗号文だけでアーカイブ境界と復旧確認を検証する。"""

import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest

from chezmoi_template import render_template


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "home/dot_local/bin/executable_proton-pass-backup.py.tmpl"
FILES = ("age/id_proton_pat.age", "age/proton-pass-recipient.txt",
         "proton-pass/token.age", "proton-pass/encryption-key.age")
ARCHIVE = "proton-pass-global-pq.tar"


class ProtonPassBackupTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="pq backup ")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.home = self.base / "home"
        self.bin = self.base / "bin"
        self.bin.mkdir()
        self.env = {"HOME": str(self.home), "PATH": str(self.bin)}
        self.payloads = {}
        for name in FILES:
            data = b"age1pq1fixture\n" if name.endswith(".txt") else b"age-encryption.org/v1\nfixture encrypted"
            self.payloads[name] = data
            path = self.home / ".local/share" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            path.chmod(0o600)
        self.backup = self.base / "backup"
        self.restored = self.base / "restore"
        self.stub("age", """
import os,sys
from pathlib import Path
with open(os.environ['TRACE'],'a') as f:f.write(Path(sys.argv[-1]).name+'\\n')
if os.environ.get('FAIL_AGE') == Path(sys.argv[-1]).name:
 raise SystemExit(1)
sys.stdout.write('dummy-private-value')
""")
        self.stub("age-keygen", """
import os,sys
sys.stdin.read()
if os.environ.get('FAIL_KEYGEN'):
 print('dummy-private-value',file=sys.stderr)
 raise SystemExit(1)
print('age1pq1other' if os.environ.get('WRONG_RECIPIENT') else 'age1pq1fixture')
""")
        self.trace = self.base / "trace"
        self.env["TRACE"] = str(self.trace)

    def stub(self, name, body):
        path = self.bin / name
        path.write_text(f"#!{sys.executable}\n" + body)
        path.chmod(0o700)

    def invoke(self, *arguments, **environment):
        return subprocess.run([sys.executable, "-B", str(SOURCE), *map(str, arguments)],
                              env={**self.env, **environment}, capture_output=True,
                              text=True, timeout=10)

    def create(self):
        result = self.invoke("create", self.backup)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_create_and_restore_exact_files_and_permissions_without_decryption(self):
        self.create()
        self.assertFalse(self.trace.exists())
        result = self.invoke("restore", self.backup, self.restored)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.trace.exists())
        for name, data in self.payloads.items():
            path = self.restored / name
            self.assertEqual(path.read_bytes(), data)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(path.parent.stat().st_mode & 0o777, 0o700)
        self.assertEqual(self.backup.stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.backup / ARCHIVE).stat().st_mode & 0o777, 0o600)

    def test_roundtrip_copies_restore_and_check_without_changing_source(self):
        self.create()
        expected = {name: (self.backup / name).read_bytes() for name in (ARCHIVE, "SHA256SUMS")}
        remote = self.base / "remote"
        downloaded = self.base / "downloaded"
        shutil.copytree(self.backup, remote)
        shutil.copytree(remote, downloaded)
        for name, content in expected.items():
            self.assertEqual((downloaded / name).read_bytes(), content)
        self.assertEqual(self.invoke("restore", downloaded, self.restored).returncode, 0)
        result = self.invoke("check", self.restored)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("dummy-private-value", result.stdout + result.stderr)
        for name, content in self.payloads.items():
            self.assertEqual((self.restored / name).read_bytes(), content)
            self.assertEqual((self.home / ".local/share" / name).read_bytes(), content)
        for name, content in expected.items():
            self.assertEqual((self.backup / name).read_bytes(), content)

    def test_missing_archive_or_checksum_stops_before_creating_restore_directory(self):
        self.create()
        for name in (ARCHIVE, "SHA256SUMS"):
            with self.subTest(missing=name):
                source = self.base / ("missing-" + name)
                shutil.copytree(self.backup, source)
                (source / name).unlink()
                result = self.invoke("restore", source, self.restored)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertFalse(self.restored.exists())

    def test_existing_destinations_are_preserved(self):
        self.create()
        before = (self.backup / ARCHIVE).read_bytes()
        self.assertNotEqual(self.invoke("create", self.backup).returncode, 0)
        self.assertEqual((self.backup / ARCHIVE).read_bytes(), before)
        self.restored.mkdir()
        marker = self.restored / "existing"
        marker.write_text("keep")
        self.assertNotEqual(self.invoke("restore", self.backup, self.restored).returncode, 0)
        self.assertEqual(marker.read_text(), "keep")

    def test_plaintext_identity_and_source_symlink_are_rejected(self):
        identity = self.home / ".local/share" / FILES[0]
        identity.write_text("dummy-plaintext-identity")
        self.assertNotEqual(self.invoke("create", self.backup).returncode, 0)
        self.assertFalse(self.backup.exists())
        identity.unlink()
        identity.symlink_to(self.home / ".local/share" / FILES[2])
        self.assertNotEqual(self.invoke("create", self.backup).returncode, 0)
        self.assertFalse(self.backup.exists())

    def test_custom_live_paths(self):
        custom = self.base / "custom"
        custom.mkdir()
        identity = custom / "identity.age"
        recipient = custom / "recipient.txt"
        shutil.copyfile(self.home / ".local/share" / FILES[0], identity)
        shutil.copyfile(self.home / ".local/share" / FILES[1], recipient)
        result = self.invoke("create", self.backup, AGE_IDENTITY_FILE=str(identity),
                             AGE_RECIPIENT_FILE=str(recipient),
                             XDG_DATA_HOME=str(self.home / ".local/share"))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_destination_inside_repository_or_symlink_parent_is_rejected(self):
        (self.base / ".git").mkdir()
        self.assertNotEqual(self.invoke("create", self.backup).returncode, 0)
        (self.base / ".git").rmdir()
        link = self.base / "link"
        link.symlink_to(self.home, target_is_directory=True)
        self.assertNotEqual(self.invoke("create", link / "backup").returncode, 0)

    def test_parent_reference_cannot_hide_symlink(self):
        link = self.base / "link"
        link.symlink_to(self.home / ".local", target_is_directory=True)
        result = self.invoke("create", link / ".." / "backup")
        self.assertEqual(result.returncode, 1)
        self.assertIn("シンボリックリンク", result.stderr)
        self.assertFalse(self.backup.exists())
        self.assertFalse((self.home / "backup").exists())

    def test_relative_parent_reference_without_symlink_is_allowed(self):
        result = subprocess.run(
            [sys.executable, "-B", str(SOURCE), "create", "home/../backup"],
            cwd=self.base, env=self.env, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.backup / ARCHIVE).is_file())

    def test_checksum_corruption_stops_before_creating_restore_directory(self):
        self.create()
        with (self.backup / ARCHIVE).open("ab") as stream:
            stream.write(b"corruption")
        result = self.invoke("restore", self.backup, self.restored)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("チェックサム", result.stderr)
        self.assertFalse(self.restored.exists())

    def test_oversized_input_stops_before_creating_backup(self):
        path = self.home / ".local/share" / FILES[2]
        path.write_bytes(b"age-encryption.org/v1\n" + b"x" * (1024 * 1024))
        self.assertNotEqual(self.invoke("create", self.backup).returncode, 0)
        self.assertFalse(self.backup.exists())

    def malicious_archive(self, kind):
        self.backup.mkdir()
        with tarfile.open(self.backup / ARCHIVE, "w") as archive:
            for name, content in self.payloads.items():
                if kind == "missing" and name == FILES[0]:
                    continue
                info = tarfile.TarInfo(name)
                info.size = len(content)
                archive.addfile(info, io.BytesIO(content))
            if kind != "missing":
                info = tarfile.TarInfo(FILES[0] if kind == "duplicate" else "../outside")
                info.size = 1
                if kind == "link":
                    info.name = "extra-link"
                    info.type = tarfile.SYMTYPE
                    info.linkname = "/tmp/outside"
                    info.size = 0
                archive.addfile(info, io.BytesIO(b"x"))
        digest = hashlib.sha256((self.backup / ARCHIVE).read_bytes()).hexdigest()
        (self.backup / "SHA256SUMS").write_text(f"{digest}  {ARCHIVE}\n")

    def test_untrusted_members_are_rejected_even_with_matching_checksum(self):
        for kind in ("missing", "duplicate", "traversal", "link"):
            with self.subTest(kind=kind):
                self.malicious_archive(kind)
                self.assertNotEqual(self.invoke("restore", self.backup, self.restored).returncode, 0)
                self.assertFalse(self.restored.exists())
                shutil.rmtree(self.backup)

    def test_check_decrypts_without_printing_plaintext(self):
        self.create()
        self.assertEqual(self.invoke("restore", self.backup, self.restored).returncode, 0)
        result = self.invoke("check", self.restored)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("dummy-private-value", result.stdout + result.stderr)
        self.assertEqual(self.trace.read_text().splitlines(),
                         ["id_proton_pat.age", "token.age", "encryption-key.age"])

    def test_check_failure_is_not_success_and_does_not_leak_keygen_error(self):
        self.create()
        self.assertEqual(self.invoke("restore", self.backup, self.restored).returncode, 0)
        for variables in ({"FAIL_KEYGEN": "1"}, {"WRONG_RECIPIENT": "1"},
                          {"FAIL_AGE": "id_proton_pat.age"}, {"FAIL_AGE": "token.age"},
                          {"FAIL_AGE": "encryption-key.age"}):
            with self.subTest(variables=variables):
                result = self.invoke("check", self.restored, **variables)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn("dummy-private-value", result.stdout + result.stderr)

    def test_template_has_linux_and_termux_python_shebang(self):
        normal = render_template(SOURCE)
        self.assertTrue(normal.startswith("#!/usr/bin/env python3\n"))
        compile(normal, "backup", "exec")
        prefix_directory = tempfile.TemporaryDirectory(prefix="pq-prefix-")
        self.addCleanup(prefix_directory.cleanup)
        prefix = Path(prefix_directory.name)
        (prefix / "bin").mkdir(parents=True)
        (prefix / "bin/env").symlink_to(shutil.which("env"))
        (prefix / "bin/python3").symlink_to(sys.executable)
        source = self.base / "empty-source"
        source.mkdir()
        config = self.base / "config.json"
        config.write_text(json.dumps({"data": {"termux": True}}))
        environment = {**self.env, "PREFIX": str(prefix), "PATH": str(prefix / "bin")}
        rendered = subprocess.run(
            [shutil.which("chezmoi"), "--config", str(config), "--source", str(source),
             "--destination", str(self.home), "--cache", str(self.base / "cache"),
             "--persistent-state", str(self.base / "state.db"),
             "--refresh-externals=never", "--no-tty", "execute-template"],
            input=SOURCE.read_text(), env=environment, capture_output=True, text=True, check=True,
        ).stdout
        self.assertEqual(rendered.splitlines()[0], f"#!{prefix}/bin/env python3")
        command = self.base / "backup.py"
        command.write_text(rendered)
        command.chmod(0o700)
        result = subprocess.run([str(command), "--help"], env=environment,
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
