"""実Driveに接続せず、最低限必要な構造との差分と監査未完了を確認する。"""

import json
import shutil
import subprocess
import sys

from test_proton_drive_directories import ProtonDriveFixture, ROOT


class ProtonDriveAuditTests(ProtonDriveFixture):
    script = ROOT / "home/dot_local/bin/executable_audit-proton-drive-directories.py"

    def set_state(self, entries):
        self.state.write_text(json.dumps({"/my-files": "folder", **entries}))

    def assert_read_only(self, before):
        self.assertEqual(self.state.read_text(), before)
        self.assertTrue(all(call[1] == "list" for call in self.calls()))

    def test_extra_folders_are_allowed_and_recursively_reported(self):
        self.configure({"a": []})
        self.set_state({"/my-files/a": "folder", "/my-files/a/extra": "folder",
                        "/my-files/a/note.txt": "file", "/my-files/extra": "folder",
                        "/my-files/extra/nested": "folder"})
        before = self.state.read_text()
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("必要フォルダの一致: 1件、不足: 0件、衝突: 0件、設定外: 3件、未確認: 0件", result.stdout)
        self.assertNotIn("note.txt", result.stdout)
        self.assertIn("設定外: /my-files/extra/nested", result.stdout)
        self.assert_read_only(before)

    def test_nested_tables_define_minimum_structure_without_drive_changes(self):
        self.config.write_text('''[drive]
root = "/my-files"
[directories]
"00_inbox" = []
[directories.10_personal.finance]
banking = []
''')
        self.set_state({"/my-files/00_inbox": "folder", "/my-files/10_personal": "folder",
                        "/my-files/10_personal/finance": "folder",
                        "/my-files/10_personal/finance/banking": "folder",
                        "/my-files/10_personal/extra": "folder"})
        before = self.state.read_text()
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('必要フォルダの一致: 4件、不足: 0件、衝突: 0件、設定外: 1件、未確認: 0件', result.stdout)
        self.assert_read_only(before)

    def test_missing_parent_and_descendants_are_missing_without_invalid_queries(self):
        self.configure({"a": ["child/grandchild"]})
        result = self.run_script()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("不足: 3件、衝突: 0件", result.stdout)
        self.assertIn("未確認: 0件", result.stdout)
        self.assertEqual(len(self.calls()), 1)

    def test_same_name_file_and_differently_cased_folder_are_conflicts(self):
        self.configure({"a": []})
        for path, kind in (("a", "file"), ("A", "folder")):
            with self.subTest(path=path, kind=kind):
                self.set_state({"/my-files/" + path: kind})
                before = self.state.read_text()
                result = self.run_script()
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("衝突: /my-files/a", result.stdout)
                self.assertIn("不足: 0件、衝突: 1件、設定外: 0件、未確認: 0件", result.stdout)
                self.assert_read_only(before)

    def test_descendant_of_conflicting_parent_is_not_reported_missing(self):
        self.configure({"a": ["child"]})
        self.set_state({"/my-files/a": "file"})
        result = self.run_script()
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("未確認: /my-files/a/child", result.stdout)
        self.assertIn("不足: 0件、衝突: 1件", result.stdout)

    def test_failed_branch_is_unknown_and_other_branch_is_still_checked(self):
        self.configure({"a": ["child"], "b": []})
        self.set_state({"/my-files/a": "folder", "/my-files/b": "folder"})
        result = self.run_script(FAIL_LIST="error", FAIL_LIST_PARENT="/my-files/a")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("必要フォルダの一致: 2件、不足: 0件", result.stdout)
        self.assertIn("未確認: /my-files/a/child", result.stdout)
        self.assertIn("/my-files/b", [call[4] for call in self.calls()])
        self.assertNotIn("dummy-secret-session-value", result.stdout + result.stderr)

    def test_failed_extra_branch_makes_audit_incomplete(self):
        self.configure({"a": []})
        self.set_state({"/my-files/a": "folder", "/my-files/extra": "folder"})
        result = self.run_script(FAIL_LIST="error", FAIL_LIST_PARENT="/my-files/extra")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("設定外: /my-files/extra", result.stdout)
        self.assertIn("未確認: /my-files/extra", result.stdout)

    def test_unreadable_or_ambiguous_listing_never_reports_missing(self):
        self.configure({"a": ["child"]})
        for mode in ("error", "json", "schema", "duplicate", "unsafe"):
            with self.subTest(mode=mode):
                before = self.state.read_text()
                result = self.run_script(FAIL_LIST=mode)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("不足: 0件", result.stdout)
                self.assertNotIn("dummy-secret-session-value", result.stdout + result.stderr)
                self.assertNotIn("/outside", result.stdout)
                self.assert_read_only(before)

    def test_invalid_config_and_apply_option_fail_before_cli(self):
        self.configure({"a": []}, root="/devices")
        result = self.run_script()
        self.assertEqual(result.returncode, 2)
        self.configure({"a": []})
        result = self.run_script("--apply")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(self.calls(), [])

    def test_installed_layout_supports_both_commands_with_shared_module(self):
        library = self.home / ".local/lib/proton_drive_directories.py"
        library.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / "home/dot_local/lib/proton_drive_directories.py", library)
        self.configure({"日本語": ["空白 と --help"]})
        for name, arguments in (("setup", ["--apply"]), ("audit", [])):
            script = self.home / f".local/bin/{name}-proton-drive-directories.py"
            shutil.copyfile(ROOT / f"home/dot_local/bin/executable_{name}-proton-drive-directories.py", script)
            result = subprocess.run([sys.executable, "-B", str(script), "--config", str(self.config), *arguments],
                                    env=self.environment, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            if name == "audit":
                self.assertIn("必要フォルダの一致: 2件、不足: 0件", result.stdout)
