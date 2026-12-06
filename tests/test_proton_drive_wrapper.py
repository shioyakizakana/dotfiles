"""実認証せず、Proton DriveのUbuntu用実行環境を確認する。"""

import json
import os
from pathlib import Path
import subprocess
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
        self.binary.write_text("""#!/usr/bin/python3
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

    def test_make_target_only_applies_wrapper(self):
        chezmoi = self.binary.with_name("chezmoi")
        chezmoi.write_text("#!/usr/bin/python3\nimport json, sys\nprint(json.dumps(sys.argv[1:]))\n")
        chezmoi.chmod(0o755)
        result = subprocess.run(
            ["/usr/bin/make", "-s", "-f", str(ROOT / "Makefile"),
             "proton-drive-wrapper", f"HOME={self.home}"],
            env=self.environment, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [
            "--source", str(ROOT), "apply", "--include=files",
            "--refresh-externals=never", str(self.binary.with_name("proton-drive-ubuntu")),
        ])


if __name__ == "__main__":
    unittest.main()
