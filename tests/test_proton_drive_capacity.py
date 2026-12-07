"""契約使用量を推定せず、公式CLIの容量結果だけを集計する。"""

from contextlib import redirect_stderr, redirect_stdout
import importlib.util
import io
import json
import shutil
import subprocess
import sys
from unittest.mock import patch

from test_proton_drive_directories import ProtonDriveFixture, ROOT


GIB = 1024**3


class ProtonDriveCapacityTests(ProtonDriveFixture):
    script = ROOT / "home/dot_local/bin/executable_audit-proton-drive-capacity.py"

    def setUp(self):
        super().setUp()
        self.sizes = self.base / "sizes.json"
        self.environment["FAKE_DRIVE_SIZES"] = str(self.sizes)
        self.set_sizes({"/my-files": (0, 0)})

    def set_sizes(self, entries):
        self.sizes.write_text(json.dumps({path: {"size": size, "numberOfDescendants": count}
                                        for path, (size, count) in entries.items()}))

    def run_script(self, *args, **environment):
        return subprocess.run([sys.executable, "-B", str(self.script), *args],
                              env={**self.environment, **environment},
                              capture_output=True, text=True, timeout=15)

    def test_folder_sizes_are_not_account_usage_and_extra_roots_are_included(self):
        self.state.write_text(json.dumps({"/my-files": "folder", "/my-files/00_inbox": "folder",
                                          "/my-files/extra": "folder", "/my-files/note.txt": "file"}))
        self.set_sizes({"/my-files": (8 * GIB, 4), "/my-files/00_inbox": (2 * GIB, 1),
                        "/my-files/extra": (3 * GIB, 0)})
        before = self.state.read_bytes()
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("契約容量（指定値）: 500 GiB", result.stdout)
        self.assertIn("契約使用量: 未取得", result.stdout)
        self.assertIn("契約使用率・残容量・70%/80%判定: 算出不可", result.stdout)
        self.assertIn("My filesの参考比: 1.60%", result.stdout)
        self.assertIn('フォルダ "/my-files/extra":', result.stdout)
        self.assertIn(f"内訳合計の差: {3 * GIB} bytes", result.stdout)
        self.assertEqual([call[4] for call in self.calls() if call[1] == "size"],
                         ["/my-files", "/my-files/00_inbox", "/my-files/extra"])
        self.assertTrue(all(call[1] in ("size", "list") for call in self.calls()))
        self.assertEqual(self.state.read_bytes(), before)

    def test_zero_drive_size_does_not_make_contract_usage_zero(self):
        self.state.write_text(json.dumps({"/my-files": "folder", "/my-files/empty": "folder"}))
        self.set_sizes({"/my-files": (0, 69), "/my-files/empty": (0, 0)})
        result = self.run_script("--capacity-gib", "1000")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("契約容量（指定値）: 1000 GiB", result.stdout)
        self.assertIn("My files合計: 0 bytes", result.stdout)
        self.assertIn("子孫項目数: 69件", result.stdout)
        self.assertIn("未取得: 0件", result.stdout)
        self.assertIn("契約使用量: 未取得", result.stdout)
        self.assertNotIn("契約使用量: 0", result.stdout)

    def test_failed_folder_stays_unknown_and_other_folders_are_still_read(self):
        self.state.write_text(json.dumps({"/my-files": "folder", "/my-files/a": "folder",
                                          "/my-files/b": "folder"}))
        self.set_sizes({"/my-files": (3 * GIB, 2), "/my-files/b": (GIB, 0)})
        result = self.run_script(FAIL_SIZE_PARENT="/my-files/a")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn('フォルダ "/my-files/a": 未取得', result.stdout)
        self.assertIn('フォルダ "/my-files/b":', result.stdout)
        self.assertIn("未取得: 1件", result.stdout)
        self.assertNotIn("dummy-secret-session-value", result.stdout + result.stderr)
        self.assertNotIn("内訳合計の差:", result.stdout)

    def test_invalid_size_data_is_never_reported_as_zero(self):
        for data in ({}, [], {"size": 0}, {"size": False, "numberOfDescendants": 0},
                     {"size": -1, "numberOfDescendants": 0}, {"size": 1.5, "numberOfDescendants": 0},
                     {"size": "0", "numberOfDescendants": 0},
                     {"size": 2**53, "numberOfDescendants": 0},
                     {"size": 0, "numberOfDescendants": -1}):
            with self.subTest(data=data):
                self.sizes.write_text(json.dumps({"/my-files": data}))
                result = self.run_script()
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertNotIn("My files合計:", result.stdout)
        for raw in ("not-json dummy-secret", '{"size": ' + "9" * 5000 + '}'):
            result = self.run_script(SIZE_RAW=raw)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertNotIn("dummy-secret", result.stdout + result.stderr)

    def test_invalid_capacity_stops_before_cli(self):
        for capacity in ("0", "-1", "not-a-number"):
            result = self.run_script("--capacity-gib", capacity)
            self.assertEqual(result.returncode, 2)
        self.assertEqual(self.calls(), [])

    def test_inconsistent_totals_make_report_incomplete(self):
        self.state.write_text(json.dumps({"/my-files": "folder", "/my-files/a": "folder"}))
        self.set_sizes({"/my-files": (1, 1), "/my-files/a": (2, 0)})
        result = self.run_script()
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("内訳合計がMy files合計を超えています", result.stderr)
        self.assertNotIn("内訳合計の差:", result.stdout)

    def test_unsafe_folder_is_escaped_and_not_queried(self):
        name = "\x1bprivate-folder"
        self.state.write_text(json.dumps({"/my-files": "folder", "/my-files/" + name: "folder"}))
        result = self.run_script()
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertNotIn("\x1b", result.stdout + result.stderr)
        self.assertEqual([call[4] for call in self.calls() if call[1] == "size"], ["/my-files"])

    def test_installed_layout_uses_shared_module(self):
        library = self.home / ".local/lib/proton_drive_directories.py"
        library.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / "home/dot_local/lib/proton_drive_directories.py", library)
        installed = self.home / ".local/bin/audit-proton-drive-capacity.py"
        shutil.copyfile(self.script, installed)
        self.script = installed
        self.assertEqual(self.run_script().returncode, 0)

    def test_interrupt_returns_130(self):
        spec = importlib.util.spec_from_file_location("capacity_interrupt", self.script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        errors = io.StringIO()
        with patch.object(module.Path, "home", return_value=self.home), \
                patch.object(sys, "argv", [str(self.script)]), \
                patch.object(module, "read_size", side_effect=KeyboardInterrupt), \
                redirect_stdout(io.StringIO()), redirect_stderr(errors):
            self.assertEqual(module.main(), 130)
        self.assertIn("容量集計を中断しました", errors.getvalue())
