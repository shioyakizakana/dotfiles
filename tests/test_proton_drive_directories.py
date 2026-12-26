"""偽CLIと隔離HOMEで、TOMLからの不足フォルダ作成を検証する。"""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "home/dot_local/bin/executable_setup-proton-drive-directories.py"
FAKE_CLI = r'''
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
with Path(os.environ["TRACE"]).open("a") as stream:
    stream.write(json.dumps(args) + "\n")
assert args[0] == "filesystem" and args[2:4] == ["--json", "--"]
file = Path(os.environ["FAKE_DRIVE_STATE"])
state = json.loads(file.read_text())
mode = os.environ.get("FAIL_LIST", "")
if args[1] == "list":
    assert len(args) == 5
    if os.environ.get("FAIL_LIST_PARENT") and args[4] != os.environ["FAIL_LIST_PARENT"]:
        mode = ""
    if mode == "error":
        print("dummy-secret-session-value", file=sys.stderr)
        sys.exit(41)
    if mode == "json":
        print("not-json dummy-secret-session-value")
        sys.exit(0)
    if mode == "schema":
        print(json.dumps([{"name": {"ok": False}, "type": "folder"}]))
        sys.exit(0)
    if mode == "unsafe":
        print(json.dumps([{"name": {"ok": True, "value": "../outside"}, "type": "folder"}]))
        sys.exit(0)
    parent = args[4]
    assert state.get(parent) == "folder"
    entries = [{"name": {"ok": True, "value": path.rpartition("/")[2]}, "type": kind}
               for path, kind in state.items() if path.rpartition("/")[0] == parent]
    if mode == "duplicate":
        entries = [{"name": {"ok": True, "value": "a"}, "type": "folder"}] * 2
    print(json.dumps(entries))
elif args[1] == "size":
    assert len(args) == 5
    if args[4] == os.environ.get("FAIL_SIZE_PARENT"):
        print("dummy-secret-session-value", file=sys.stderr)
        sys.exit(41)
    if "SIZE_RAW" in os.environ:
        print(os.environ["SIZE_RAW"])
    else:
        sizes = json.loads(Path(os.environ["FAKE_DRIVE_SIZES"]).read_text())
        print(json.dumps(sizes[args[4]]))
elif args[1] == "create-folder":
    assert len(args) == 6
    parent, name = args[4:]
    assert state.get(parent) == "folder"
    if name == os.environ.get("FAIL_CREATE"):
        print("dummy-secret-session-value", file=sys.stderr)
        sys.exit(42)
    path = parent + "/" + name
    if path in state:
        sys.exit(43)
    state[path] = "folder"
    file.write_text(json.dumps(state))
    print(json.dumps({"uid": "fixture-created-folder"}))
else:
    sys.exit(99)
'''


class ProtonDriveFixture(unittest.TestCase):
    script = SCRIPT

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="drive directories ")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.home = self.base / "home with spaces"
        self.home.mkdir()
        self.config = self.base / "config/directories.toml"
        self.config.parent.mkdir()
        self.cli = self.home / ".local/bin/proton-drive-ubuntu"
        self.cli.parent.mkdir(parents=True)
        self.cli.write_text(f"#!{sys.executable}\n" + FAKE_CLI)
        self.cli.chmod(0o755)
        self.state = self.base / "state.json"
        self.state.write_text(json.dumps({"/my-files": "folder"}))
        self.trace = self.base / "trace.jsonl"
        self.trace.write_text("")
        self.environment = {
            "HOME": str(self.home), "PATH": "/usr/bin:/bin",
            "TRACE": str(self.trace), "FAKE_DRIVE_STATE": str(self.state),
        }

    def configure(self, directories, root="/my-files"):
        text = "[drive]\nroot = " + json.dumps(root) + "\n\n[directories]\n"
        for parent, children in directories.items():
            text += json.dumps(parent, ensure_ascii=False) + " = " + json.dumps(children, ensure_ascii=False) + "\n"
        self.config.write_text(text)

    def run_script(self, *args, **env):
        return subprocess.run([sys.executable, "-B", str(self.script), "--config", str(self.config), *args],
                              capture_output=True, text=True, timeout=15,
                              env={**self.environment, **env})

    def calls(self):
        return [json.loads(line) for line in self.trace.read_text().splitlines()]


class ProtonDriveDirectoriesTests(ProtonDriveFixture):
    def test_eleven_roots_are_planned_without_creation(self):
        expected = ["00_inbox", "10_personal", "20_documents", "30_knowledge", "40_development",
                    "50_creative", "60_media", "70_backup", "80_shared", "90_archive", "99_system"]
        self.configure(dict.fromkeys(expected, []))
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), [["filesystem", "list", "--json", "--", "/my-files"]])
        self.assertEqual(json.loads(self.state.read_text()), {"/my-files": "folder"})
        self.assertIn("作成予定: 11件、既存: 0件", result.stdout)

    def test_apply_creates_parents_first_and_second_apply_skips(self):
        self.configure({"alpha": ["child/grandchild"], "--help": [], "空白 と日本語": []})
        result = self.run_script("--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = [call for call in self.calls() if call[1] == "create-folder"]
        self.assertEqual([call[4:] for call in calls], [
            ["/my-files", "--help"], ["/my-files", "alpha"], ["/my-files", "空白 と日本語"],
            ["/my-files/alpha", "child"], ["/my-files/alpha/child", "grandchild"],
        ])
        self.trace.write_text("")
        result = self.run_script("--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(any(call[1] == "create-folder" for call in self.calls()))
        self.assertIn("作成予定: 0件、既存: 5件", result.stdout)

    def test_nested_tables_produce_same_plan_and_support_apply_retry(self):
        self.configure({"00_inbox": ["downloads"], "10_personal": ["identity", "finance/banking", "finance/tax"],
                        "99_system": []})
        flat = self.run_script()
        self.config.write_text('''[drive]
root = "/my-files"
[directories]
"00_inbox" = ["downloads"]
[directories.10_personal]
identity = []
finance = ["banking", "tax"]
[directories.99_system]
''')
        nested = self.run_script()
        self.assertEqual((nested.returncode, nested.stdout, nested.stderr),
                         (flat.returncode, flat.stdout, flat.stderr))
        self.assertEqual(nested.returncode, 0, nested.stderr)
        applied = self.run_script('--apply')
        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assertEqual(set(json.loads(self.state.read_text())), {
            '/my-files', '/my-files/00_inbox', '/my-files/00_inbox/downloads',
            '/my-files/10_personal', '/my-files/10_personal/identity',
            '/my-files/10_personal/finance', '/my-files/10_personal/finance/banking',
            '/my-files/10_personal/finance/tax', '/my-files/99_system'})
        self.trace.write_text('')
        retry = self.run_script('--apply')
        self.assertEqual(retry.returncode, 0, retry.stderr)
        self.assertIn('作成予定: 0件、既存: 8件', retry.stdout)
        self.assertFalse(any(call[1] == 'create-folder' for call in self.calls()))

    def test_deep_tables_and_array_relative_paths_expand_intermediate_parents(self):
        self.config.write_text('''[drive]
root = "/my-files"
[directories.70_backup.configurations]
"proton-pass" = ["generations/2026-12"]
''')
        result = self.run_script('--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([call[5] for call in self.calls() if call[1] == 'create-folder'],
                         ['70_backup', 'configurations', 'proton-pass', 'generations', '2026-12'])

    def test_invalid_nested_paths_types_duplicates_and_collisions_stop_before_cli(self):
        header = '[drive]\nroot = "/my-files"\n'
        invalid = [
            '[directories.a]\nb = 1',
            '[directories.a]\nb = [1]',
            '[directories.a]\nb = ["child", "child"]',
            '[directories.a]\n"b/c" = []',
            '[directories.a]\n"" = []',
            '[directories.a]\nb = ["/outside"]',
            '[directories.a.".."]\nb = []',
            '[directories.a.CON]\nb = []',
            '[directories.a]\nb = ["x/../y"]',
            '[directories.a]\nb = []\nB = []',
            '[directories.a]\n"é" = []\n"e\u0301" = []',
            '[directories]\na = []\n[directories.a]\nb = []',
        ]
        for table in invalid:
            with self.subTest(table=table):
                self.config.write_text(header + table)
                result = self.run_script('--apply')
                self.assertNotEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.calls(), [])

    def test_invalid_config_stops_before_cli(self):
        bad_paths = ["", "/my-files/a", "a/", "a//b", ".", "..", "a/../b", "a/./b", "a\\b",
                     "bad\nname", "bad\x1bname", "a:b", "a*", "a?", "a\"", "a<", "a|", "a.", "a ",
                     "a\u3000", "a\u00a0", "CON.txt", "LPT1"]
        invalid = [{}, {"a": "wrong"}, {"a": [1]}, {"a": ["child", "child"]},
                   {"a": [], "A": []}, {"a": ["x", "X"]}, {"é": [], "e\u0301": []}]
        invalid += [{path: []} for path in bad_paths]
        invalid += [{"a": [path]} for path in bad_paths]
        for directories in invalid:
            with self.subTest(directories=directories):
                self.configure(directories)
                result = self.run_script("--apply")
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(self.calls(), [])
        for root in ("", "/", "/my-files/", "/my-files/a", "/devices", "../", 7):
            with self.subTest(root=root):
                self.configure({"a": []}, root=root)
                result = self.run_script("--apply")
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(self.calls(), [])
        for text in ['directories = [', 'directories = ["a"]', 'other = ["a"]',
                     '[drive]\nroot = "/my-files"\nextra = 1\n[directories]\na = []',
                     '[drive]\nroot = "/my-files"\n[directories]\na = []\na = []']:
            with self.subTest(text=text):
                self.config.write_text(text)
                result = self.run_script("--apply")
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(self.calls(), [])

    def test_existing_file_and_case_collision_stop_entire_plan(self):
        self.configure({"a": [], "z": []})
        for path, kind in (("z", "file"), ("Z", "folder")):
            with self.subTest(path=path, kind=kind):
                self.state.write_text(json.dumps({"/my-files": "folder", "/my-files/" + path: kind}))
                result = self.run_script("--apply")
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(any(call[1] == "create-folder" for call in self.calls()))

    def test_unrelated_folders_are_preserved(self):
        self.configure({"new": []})
        self.state.write_text(json.dumps({"/my-files": "folder", "/my-files/keep": "folder"}))
        result = self.run_script("--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(self.state.read_text()), {
            "/my-files": "folder", "/my-files/keep": "folder", "/my-files/new": "folder",
        })

    def test_list_failure_or_unknown_schema_stops_without_leaking_output(self):
        self.configure({"a": []})
        for mode in ("error", "json", "schema", "duplicate"):
            with self.subTest(mode=mode):
                result = self.run_script("--apply", FAIL_LIST=mode)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn("dummy-secret-session-value", result.stdout + result.stderr)
                self.assertFalse(any(call[1] == "create-folder" for call in self.calls()))

    def test_partial_failure_can_resume_without_deletion(self):
        self.configure({"a": [], "b": ["child"]})
        result = self.run_script("--apply", FAIL_CREATE="b")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("作成成功: 1件", result.stderr)
        self.assertNotIn("dummy-secret-session-value", result.stdout + result.stderr)
        self.assertEqual(json.loads(self.state.read_text()), {"/my-files": "folder", "/my-files/a": "folder"})
        self.trace.write_text("")
        result = self.run_script("--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([call[4:] for call in self.calls() if call[1] == "create-folder"], [
            ["/my-files", "b"], ["/my-files/b", "child"],
        ])

    def test_missing_cli_or_config_stops(self):
        result = self.run_script("--apply")
        self.assertNotEqual(result.returncode, 0)
        self.configure({"a": []})
        self.cli.unlink()
        result = self.run_script("--apply")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.calls(), [])

    def test_default_config_uses_xdg_directory(self):
        config_home = self.base / "xdg-config"
        path = config_home / "proton-drive/directories.toml"
        path.parent.mkdir(parents=True)
        path.write_text('[drive]\nroot = "/my-files"\n[directories]\nxdg = []\n')
        result = subprocess.run([sys.executable, "-B", str(SCRIPT)],
                                env={**self.environment, "XDG_CONFIG_HOME": str(config_home)},
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("/my-files/xdg", result.stdout)

    def test_grouped_children_create_intermediate_finance_folder(self):
        self.configure({
            "00_inbox": ["downloads", "scans", "imports", "transfers"],
            "10_personal": ["identity", "finance/banking", "finance/insurance", "finance/tax",
                            "healthcare", "housing", "employment", "contracts", "purchases"],
        })
        result = self.run_script("--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        state = json.loads(self.state.read_text())
        self.assertEqual(len(state) - 1, 16)
        for path in ("00_inbox/downloads", "10_personal/finance", "10_personal/finance/banking"):
            self.assertEqual(state["/my-files/" + path], "folder")
        calls = [call[4:] for call in self.calls() if call[1] == "create-folder"]
        self.assertLess(calls.index(["/my-files/10_personal", "finance"]),
                        calls.index(["/my-files/10_personal/finance", "banking"]))


if __name__ == "__main__":
    unittest.main()
