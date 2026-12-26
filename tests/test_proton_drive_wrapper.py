"""実認証せず、Proton DriveのUbuntu用実行環境を確認する。"""

import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
WRAPPER = ROOT / "home/dot_local/bin/executable_proton-drive-ubuntu"


class ProtonDriveWrapperTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="proton drive wrapper ")
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        self.binary = self.home / ".local/bin/proton-drive"
        self.binary.parent.mkdir(parents=True)
        self.termux = self.home / "termux/bin"
        self.termux.mkdir(parents=True)
        # この偽gpg2が見つかれば、passと同じ優先判定で失敗する。
        gpg2 = self.termux / "gpg2"
        gpg2.write_text("#!/bin/sh\nexit 99\n")
        gpg2.chmod(0o755)
        self.environment = {
            "HOME": str(self.home),
            "PATH": f"{self.termux}:{self.binary.parent}:/usr/bin:/bin",
            "PROTON_DRIVE_CREDENTIALS_STORE": "unsafe_file",
            "PASSWORD_STORE_DIR": str(self.home / "private store"),
            "GNUPGHOME": str(self.home / "private gnupg"),
        }

    def run_wrapper(self, *args):
        return subprocess.run(["/bin/bash", str(WRAPPER), *args],
                              env=self.environment, capture_output=True, text=True, timeout=10)

    def test_child_environment_arguments_and_exit_status(self):
        self.binary.write_text(f"#!{sys.executable}" """
import json, os, shutil, sys
print(json.dumps({"args": sys.argv[1:], "path": os.environ["PATH"],
                  "store": os.environ["PROTON_DRIVE_CREDENTIALS_STORE"],
                  "directory": os.environ["PASSWORD_STORE_DIR"],
                  "gnupg": os.environ["GNUPGHOME"],
                  "gpg2": shutil.which("gpg2")}))
sys.exit(42)
""")
        self.binary.chmod(0o755)
        original_path = os.environ.get("PATH")
        result = self.run_wrapper("filesystem", "list", "/my-files/space and 日本語", "")
        self.assertEqual(result.returncode, 42, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["args"], ["filesystem", "list", "/my-files/space and 日本語", ""])
        self.assertEqual(data["path"], "/usr/bin:/bin")
        self.assertEqual(data["store"], "pass")
        self.assertEqual(data["directory"], self.environment["PASSWORD_STORE_DIR"])
        self.assertEqual(data["gnupg"], self.environment["GNUPGHOME"])
        self.assertNotEqual(data["gpg2"], str(self.termux / "gpg2"))
        self.assertEqual(os.environ.get("PATH"), original_path)

    def test_password_store_default_and_explicit_override(self):
        self.binary.write_text(f'#!{sys.executable}\nimport os\nprint(os.environ["PASSWORD_STORE_DIR"])\n')
        self.binary.chmod(0o755)
        default = str(self.home / ".local/share/proton-drive/password-store")
        for value, expected in ((None, default), ("", default), ("/custom store", "/custom store")):
            with self.subTest(value=value):
                if value is None:
                    self.environment.pop("PASSWORD_STORE_DIR", None)
                else:
                    self.environment["PASSWORD_STORE_DIR"] = value
                result = self.run_wrapper()
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, expected + "\n")

    def test_missing_or_nonexecutable_cli_stops(self):
        for present in (False, True):
            with self.subTest(present=present):
                if present:
                    self.binary.write_text("must not execute\n")
                    self.binary.chmod(0o600)
                result = self.run_wrapper("auth", "login")
                self.assertEqual(result.returncode, 127)
                self.assertEqual(result.stdout, "")
                self.assertIn("~/.local/bin/proton-drive", result.stderr)

    def test_make_targets_only_apply_requested_files(self):
        chezmoi = self.binary.with_name("chezmoi")
        chezmoi.write_text(f"#!{sys.executable}\nimport json, sys\nprint(json.dumps(sys.argv[1:]))\n")
        chezmoi.chmod(0o755)
        for target, extra in (("proton-drive-wrapper", []), ("proton-drive-directories-install", [
            str(self.binary.with_name("setup-proton-drive-directories.py")),
            str(self.binary.with_name("audit-proton-drive-directories.py")),
            str(self.binary.with_name("audit-proton-drive-names.py")),
            str(self.binary.with_name("audit-proton-drive-capacity.py")),
            str(self.home / ".local/lib/proton_drive_directories.py"),
            str(self.home / ".config/proton-drive/directories.toml"),
            str(self.home / ".config/proton-drive/naming.toml"),
        ])):
            with self.subTest(target=target):
                result = subprocess.run(
                    ["/usr/bin/make", "-s", "-f", str(ROOT / "Makefile"), target, f"HOME={self.home}"],
                    env=self.environment, capture_output=True, text=True, timeout=10,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout), [
                    "--source", str(ROOT), "apply", "--include=files", "--refresh-externals=never",
                    str(self.binary.with_name("proton-drive-ubuntu")), *extra,
                ])

    @unittest.skipUnless(shutil.which("chezmoi"), "chezmoiが必要です")
    def test_install_creates_missing_parents_and_deploys_only_requested_files(self):
        destination = self.home / "fresh home"
        destination.mkdir()
        source = self.home / "isolated source"
        source.mkdir()
        files = {
            "dot_local/bin/executable_proton-drive-ubuntu": ".local/bin/proton-drive-ubuntu",
            "dot_local/bin/executable_setup-proton-drive-directories.py": ".local/bin/setup-proton-drive-directories.py",
            "dot_local/bin/executable_audit-proton-drive-directories.py": ".local/bin/audit-proton-drive-directories.py",
            "dot_local/bin/executable_audit-proton-drive-names.py": ".local/bin/audit-proton-drive-names.py",
            "dot_local/bin/executable_audit-proton-drive-capacity.py": ".local/bin/audit-proton-drive-capacity.py",
            "dot_config/proton-drive/naming.toml": ".config/proton-drive/naming.toml",
            "dot_local/lib/proton_drive_directories.py": ".local/lib/proton_drive_directories.py",
            "dot_config/proton-drive/directories.toml": ".config/proton-drive/directories.toml",
            "dot_unrelated": ".unrelated",
        }
        for name in files:
            path = source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("fixture content; must not execute\n")
        config = self.home / "isolated-config.json"
        config.write_text("{}\n")
        command = shlex.join([
            shutil.which("chezmoi"), "--config", str(config), "--source", str(source),
            "--destination", str(destination), "--cache", str(self.home / "cache"),
            "--persistent-state", str(self.home / "state.db"), "--no-tty",
        ])
        for attempt in range(2):
            with self.subTest(attempt=attempt):
                result = subprocess.run(
                    ["/usr/bin/make", "-s", "-f", str(ROOT / "Makefile"),
                     "proton-drive-directories-install", f"HOME={destination}", f"CHEZMOI={command}"],
                    env={**self.environment, "HOME": str(destination)},
                    capture_output=True, text=True, timeout=15,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                for target in files.values():
                    if target == ".unrelated":
                        self.assertFalse((destination / target).exists())
                    else:
                        self.assertEqual((destination / target).read_text(), "fixture content; must not execute\n")


if __name__ == "__main__":
    unittest.main()
