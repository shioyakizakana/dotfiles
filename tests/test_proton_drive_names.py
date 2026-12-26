"""偽CLIのメタデータで命名検査と日時対象の明示指定を確認する。"""

import json
import shutil
import subprocess
import sys

from test_proton_drive_directories import ProtonDriveFixture, ROOT


class ProtonDriveNamesTests(ProtonDriveFixture):
    script = ROOT / "home/dot_local/bin/executable_audit-proton-drive-names.py"

    def setUp(self):
        super().setUp()
        self.config.write_text("[dates]\n")

    def set_state(self, entries):
        self.state.write_text(json.dumps({"/my-files": "folder", **entries}))

    def dates(self, rules):
        self.config.write_text("[dates]\n" + "\n".join(
            json.dumps(pattern, ensure_ascii=False) + " = { " + ", ".join(
                key + " = " + json.dumps(value) for key, value in rule.items()) + " }"
            for pattern, rule in rules.items()))

    def assert_read_only(self, before):
        self.assertEqual(self.state.read_text(), before)
        self.assertTrue(all(call[1] == "list" for call in self.calls()))

    def test_japanese_names_are_allowed_without_implicit_date_requirement(self):
        self.set_state({"/my-files/資料": "folder", "/my-files/資料/契約 書.pdf": "file",
                        "/my-files/12345678.txt": "file", "/my-files/2026-99-99.txt": "file"})
        before = self.state.read_text()
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("検査した名前: 4件、不適切名: 0件、衝突: 0件、日時形式: 0件", result.stdout)
        self.assertIn("対象未設定のため日時形式は検査していません", result.stdout)
        self.assert_read_only(before)

    def test_forbidden_reserved_and_trailing_characters_are_reported_safely(self):
        names = ['a:b', 'a*b', 'a?b', 'a"b', 'a<b', 'a>b', 'a|b', 'a\\b',
                 'a\x1bb', 'a\nb', 'a\u202eb', 'a ', 'a\u3000', 'a.',
                 'CON', 'nul.txt', 'PrN.pdf', 'AUX', 'COM9.zip', 'LPT1', 'COM¹.txt']
        self.set_state({"/my-files/" + name: "file" for name in names})
        before = self.state.read_text()
        result = self.run_script()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(f"不適切名: {len(names)}件", result.stdout)
        self.assertNotIn('\x1b', result.stdout)
        self.assertNotIn('\u202e', result.stdout)
        self.assertIn(r'a\u001bb', result.stdout)
        self.assertIn(r'a\nb', result.stdout)
        self.assertIn(r'a\u202eb', result.stdout)
        self.assert_read_only(before)

    def test_case_and_unicode_collisions_are_per_parent(self):
        self.set_state({"/my-files/a": "folder", "/my-files/b": "folder",
                        "/my-files/a/Foo.txt": "file", "/my-files/a/foo.txt": "file",
                        "/my-files/a/é.txt": "file", "/my-files/a/e\u0301.txt": "file",
                        "/my-files/b/Foo.txt": "file"})
        result = self.run_script()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("衝突: 2件", result.stdout)
        self.assertIn("未確認: 0件", result.stdout)

    def test_folder_collision_leaves_subtrees_unknown(self):
        self.set_state({"/my-files/A": "folder", "/my-files/a": "folder"})
        result = self.run_script()
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("衝突: 1件", result.stdout)
        self.assertIn("未確認: 1件", result.stdout)
        self.assertEqual(len(self.calls()), 1)

    def test_date_calendar_width_prefix_and_utc_forms(self):
        cases = [
            ("YYYY", "name", ["0001", "2026", "9999"], ["0000", "26", "02026", "2026-12", "２０２６"]),
            ("YYYY", "prefix", ["2026_写真", "2026.txt"], ["2026-12", "20260", "2026写真"]),
            ("YYYY-MM-DD", "name", ["2024-02-29"], ["2026-02-29", "2026-13-01", "2026-1-01", "0000-01-01"]),
            ("YYYY-MM", "name", ["2026-12"], ["2026-00", "2026-12-01"]),
            ("YYYY-MM-DDTHHMMSSZ", "name", ["2026-12-06T235959Z"],
             ["2026-12-06T240000Z", "2026-12-06T053500", "2026-12-06t053500z", "2026-12-06T05:35:00Z"]),
            ("YYYY-MM-DD", "prefix", ["2026-12-06", "2026-12-06_書類.pdf", "2026-12-06.pdf"],
             ["2026-12-06続き.pdf", "2026-02-30_書類.pdf"]),
            ("YYYY-MM", "prefix", ["2026-12_利用明細.pdf"], ["2026-12-06.pdf"]),
            ("YYYY-MM-DDTHHMMSSZ", "prefix", ["2026-12-06T053500Z_backup.tar.gz"],
             ["2026-12-06T053560Z_backup.tar.gz"]),
        ]
        for form, match, valid, invalid in cases:
            with self.subTest(form=form, match=match):
                self.dates({"target/*": {"format": form, "match": match}})
                self.set_state({"/my-files/target": "folder", **{
                    "/my-files/target/" + name: "file" for name in valid + invalid}})
                result = self.run_script()
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn(f"日時形式: {len(invalid)}件", result.stdout)
                self.assertIn(f"({form}, {match}): {len(valid) + len(invalid)}件", result.stdout)

    def test_year_and_month_photo_rules_match_one_folder_each(self):
        self.dates({"60_media/photos/*": {"format": "YYYY", "match": "name"},
                    "60_media/photos/*/*": {"format": "YYYY-MM", "match": "name"},
                    "70_backup/configurations/proton-pass/*": {
                        "format": "YYYY-MM-DDTHHMMSSZ", "match": "name"}})
        self.set_state({"/my-files/60_media": "folder", "/my-files/60_media/photos": "folder",
                        "/my-files/60_media/photos/2026": "folder",
                        "/my-files/60_media/photos/2026/2026-12": "folder"})
        before = self.state.read_text()
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('"60_media/photos/*" (YYYY, name): 1件', result.stdout)
        self.assertIn('"60_media/photos/*/*" (YYYY-MM, name): 1件', result.stdout)
        self.assertIn('"70_backup/configurations/proton-pass/*" (YYYY-MM-DDTHHMMSSZ, name): 0件',
                      result.stdout)
        self.assertIn("日時形式: 0件、未確認: 0件", result.stdout)
        self.assert_read_only(before)

    def test_path_patterns_do_not_cross_levels_and_normalize_unicode(self):
        self.dates({"é/*/*.pdf": {"format": "YYYY-MM-DD", "match": "prefix"},
                    "unused/*": {"format": "YYYY-MM"}})
        self.set_state({"/my-files/e\u0301": "folder", "/my-files/e\u0301/2026": "folder",
                        "/my-files/e\u0301/2026/2026-12-06_契約.pdf": "file",
                        "/my-files/e\u0301/日付なし.pdf": "file",
                        "/my-files/e\u0301/2026/資料.txt": "file"})
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('(YYYY-MM-DD, prefix): 1件', result.stdout)
        self.assertIn('(YYYY-MM, name): 0件', result.stdout)

    def test_nested_tables_match_flat_rules_and_keep_full_patterns_in_report(self):
        self.set_state({"/my-files/60_media": "folder", "/my-files/60_media/photos": "folder",
                        "/my-files/60_media/photos/2026": "folder",
                        "/my-files/60_media/photos/2026/2026-12": "folder",
                        "/my-files/60_media/photos/2026/202612": "folder",
                        "/my-files/70_backup": "folder", "/my-files/70_backup/configurations": "folder",
                        "/my-files/70_backup/configurations/proton-pass": "folder",
                        "/my-files/70_backup/configurations/proton-pass/2026-12-06T053500Z": "folder"})
        self.dates({"60_media/photos/*/*": {"format": "YYYY-MM", "match": "name"},
                    "70_backup/configurations/proton-pass/*": {"format": "YYYY-MM-DDTHHMMSSZ"}})
        flat = self.run_script()
        self.config.write_text('''[dates]
[dates.60_media]
"photos/*/*" = { format = "YYYY-MM", match = "name" }
[dates.70_backup.configurations]
"proton-pass/*" = { format = "YYYY-MM-DDTHHMMSSZ" }
''')
        before = self.state.read_text()
        nested = self.run_script()
        self.assertEqual(nested.returncode, 1, nested.stderr)
        self.assertEqual((nested.returncode, nested.stdout), (flat.returncode, flat.stdout))
        self.assertIn('日時形式: 1件', nested.stdout)
        self.assert_read_only(before)

    def test_nested_and_flat_rules_can_coexist(self):
        self.config.write_text('''[dates]
"a/*" = { format = "YYYY-MM" }
[dates.b]
"*" = { format = "YYYY-MM-DD" }
''')
        self.set_state({"/my-files/a": "folder", "/my-files/a/2026-12": "folder",
                        "/my-files/b": "folder", "/my-files/b/2026-12-06": "folder"})
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('日時ルール: 2件', result.stdout)

    def test_invalid_nested_rules_and_flattened_duplicates_stop_before_cli(self):
        configs = [
            '''[dates]
"a/*" = { format = "YYYY-MM" }
[dates.a]
"*" = { format = "YYYY-MM-DD" }
''',
            '''[dates."/outside"]
"*" = { format = "YYYY-MM" }
''',
            '''[dates.a.".."]
"*" = { format = "YYYY-MM" }
''',
            '''[dates.a]
"*" = { format = "unknown" }
''',
            '''[dates.a]
"*" = { format = "YYYY-MM", extra = 1 }
''',
            '''[dates.a]
''',
        ]
        for config in configs:
            with self.subTest(config=config):
                self.config.write_text(config)
                result = self.run_script()
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(self.calls(), [])

    def test_bad_config_and_apply_option_fail_before_cli(self):
        for pattern, rule in [('/root/*', {'format': 'YYYY-MM'}),
                              ('a/**', {'format': 'YYYY-MM'}), ('a/../*', {'format': 'YYYY-MM'}),
                              ('a/*', {'format': 'unknown'}), ('a/*', {'format': []}),
                              ('a/*', {'format': 'YYYY-MM', 'match': 'unknown'}),
                              ('a/*', {'format': 'YYYY-MM', 'extra': True}), ('a/*', {})]:
            with self.subTest(pattern=pattern, rule=rule):
                # JSONの配列・真偽値もTOMLに有効な値として書き込む。
                self.dates({pattern: rule})
                result = self.run_script()
                self.assertEqual(result.returncode, 2)
                self.assertEqual(self.calls(), [])
        for text in ('[dates', '[other]\n', 'dates = []\n'):
            self.config.write_text(text)
            self.assertEqual(self.run_script().returncode, 2)
        self.config.write_text('[dates]\n')
        self.assertEqual(self.run_script('--apply').returncode, 2)
        self.assertEqual(self.calls(), [])

    def test_failed_branch_does_not_hide_findings_elsewhere_or_cli_secrets(self):
        self.set_state({"/my-files/a": "folder", "/my-files/b": "folder",
                        "/my-files/b/CON.txt": "file"})
        for mode in ('error', 'json', 'schema'):
            result = self.run_script(FAIL_LIST=mode, FAIL_LIST_PARENT='/my-files/a')
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn('不適切名: 1件', result.stdout)
            self.assertIn('未確認: 1件', result.stdout)
            self.assertNotIn('dummy-secret-session-value', result.stdout + result.stderr)

    def test_unsafe_folder_is_reported_but_not_followed(self):
        result = self.run_script(FAIL_LIST='unsafe')
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn('禁止文字', result.stdout)
        self.assertEqual(len(self.calls()), 1)

    def test_installed_layout_and_default_xdg_config(self):
        library = self.home / '.local/lib/proton_drive_directories.py'
        library.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / 'home/dot_local/lib/proton_drive_directories.py', library)
        script = self.home / '.local/bin/audit-proton-drive-names.py'
        shutil.copyfile(self.script, script)
        config = self.base / 'xdg/proton-drive/naming.toml'
        config.parent.mkdir(parents=True)
        config.write_text('[dates.fixture]\n"*" = { format = "YYYY-MM" }\n')
        result = subprocess.run([sys.executable, '-B', str(script)], capture_output=True, text=True,
                                env={**self.environment, 'XDG_CONFIG_HOME': str(config.parent.parent)}, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('日時ルール: 1件', result.stdout)
        self.assertIn('日時対象: "fixture/*" (YYYY-MM, name): 0件', result.stdout)
