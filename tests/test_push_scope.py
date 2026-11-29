"""送信対象のGitオブジェクトを一時領域に作り、文書限定の判定と失敗伝播を確認する。"""

import contextlib
import io
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

import check


GIT = shutil.which("git")


@unittest.skipUnless(GIT, "Gitが必要です")
class PushScopeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workspace = tempfile.TemporaryDirectory(prefix="push scope ")
        cls.addClassCleanup(cls.workspace.cleanup)
        cls.root = Path(cls.workspace.name)
        cls.environment = {
            "PATH": os.defpath, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
        }
        cls.command("init", "-q", str(cls.root))
        cls.base = cls.commit({"README.md": b"base\n", "code.py": b"base\n", "docs/old.md": b"old\n"})

    @classmethod
    def command(cls, *args, data=b""):
        return subprocess.run(
            [GIT, "-C", str(cls.root), *args], input=data, env=cls.environment,
            capture_output=True, check=True, timeout=10,
        ).stdout.strip()

    @classmethod
    def commit(cls, files, parent=None, mode="100644"):
        # 実commitやhookを使わず、テスト用のGitオブジェクトだけを作る。
        cls.command("read-tree", parent or "--empty")
        for name, content in files.items():
            if content is None:
                cls.command("update-index", "--force-remove", "--", name)
            else:
                blob = cls.command("hash-object", "-w", "--stdin", data=content).decode()
                cls.command("update-index", "--add", "--cacheinfo", mode, blob, name)
        tree = cls.command("write-tree").decode()
        previous = f"parent {parent}\n" if parent else ""
        raw = (f"tree {tree}\n{previous}author Fixture <fixture@example.invalid> 1 +0000\n"
               "committer Fixture <fixture@example.invalid> 1 +0000\n\nfixture\n")
        return cls.command("hash-object", "-w", "-t", "commit", "--stdin", data=raw.encode()).decode()

    def payload(self, tip, base=None, ref="refs/heads/feature"):
        return f"{ref} {tip} {ref} {base or self.base}\n"

    def dispatch(self, payload, test_error=None):
        with mock.patch.object(check, "ROOT", self.root), \
             mock.patch.object(check.sys, "stdin", io.StringIO(payload)), \
             mock.patch.object(check, "run_command", side_effect=test_error) as runner, \
             contextlib.redirect_stdout(io.StringIO()) as output, \
             contextlib.redirect_stderr(io.StringIO()):
            status = check.main(["push"])
        return status, runner.call_args_list, output.getvalue()

    def assert_all_tests(self, payload):
        status, calls, _ = self.dispatch(payload)
        self.assertEqual(status, 0)
        self.assertEqual(calls, [mock.call(["make", "test"])])

    def test_docs_with_unusual_paths_are_lightweight(self):
        tip = self.commit({"README.md": b"updated\n", "docs/日本語 space\nname.md": b"new\n"}, self.base)
        status, calls, output = self.dispatch(self.payload(tip))
        self.assertEqual(status, 0)
        self.assertEqual(calls, [])
        self.assertIn("Markdown文書のみ", output)

    def test_new_branch_uses_cached_origin_main_without_network(self):
        tip = self.commit({"docs/new.md": b"new\n"}, self.base)
        self.command("update-ref", "refs/remotes/origin/main", self.base)
        self.addCleanup(self.command, "update-ref", "-d", "refs/remotes/origin/main")
        status, calls, _ = self.dispatch(self.payload(tip, "0" * 40))
        self.assertEqual(status, 0)
        self.assertEqual(calls, [])

    def test_new_branch_without_cached_base_runs_all_tests(self):
        tip = self.commit({"README.md": b"new\n"}, self.base)
        self.assert_all_tests(self.payload(tip, "0" * 40))

    def test_code_and_machine_readable_markdown_are_not_skipped(self):
        for path in ("code.py", "docs/config.json", "docs/AGENTS.md", "docs/AGENTS.override.md",
                     "docs/SKILL.md", "home/README.md", "other.md"):
            with self.subTest(path=path):
                tip = self.commit({path: b"changed\n"}, self.base)
                self.assert_all_tests(self.payload(tip))

    def test_code_in_earlier_commit_is_checked_even_if_reverted_before_docs(self):
        code = self.commit({"code.py": b"changed\n"}, self.base)
        tip = self.commit({"code.py": b"base\n", "README.md": b"new\n"}, code)
        self.assert_all_tests(self.payload(tip))

    def test_document_rename_and_deletion_are_lightweight(self):
        tip = self.commit({"docs/old.md": None, "docs/new.md": b"old\n"}, self.base)
        self.assertEqual(self.dispatch(self.payload(tip))[:2], (0, []))

    def test_moving_code_into_docs_does_not_hide_code_deletion(self):
        tip = self.commit({"code.py": None, "docs/code.md": b"base\n"}, self.base)
        self.assert_all_tests(self.payload(tip))

    def test_symlink_and_executable_markdown_run_all_tests(self):
        for mode in ("120000", "100755"):
            with self.subTest(mode=mode):
                tip = self.commit({"docs/link.md": b"../code.py"}, self.base, mode=mode)
                self.assert_all_tests(self.payload(tip))

    def test_all_updated_refs_are_checked(self):
        docs = self.commit({"README.md": b"new\n"}, self.base)
        more_docs = self.commit({"docs/new.md": b"new\n"}, self.base)
        self.assertEqual(self.dispatch(self.payload(docs) + self.payload(more_docs, ref="refs/heads/other"))[:2], (0, []))
        code = self.commit({"code.py": b"changed\n"}, self.base)
        self.assert_all_tests(self.payload(docs) + self.payload(code, ref="refs/heads/other"))

    def test_empty_invalid_deleted_tag_and_missing_objects_run_all_tests(self):
        for payload in ("", "invalid\n", self.payload("not-an-oid"), self.payload("0" * 40),
                        self.payload(self.base, ref="refs/tags/v1"), self.payload("f" * 40),
                        self.payload(self.base), self.payload(self.base, "f" * 40)):
            with self.subTest(payload=payload):
                self.assert_all_tests(payload)

    def test_non_fast_forward_runs_all_tests(self):
        remote = self.commit({"README.md": b"remote\n"}, self.base)
        local = self.commit({"README.md": b"local\n"}, self.base)
        self.assert_all_tests(self.payload(local, remote))

    def test_worktree_changes_do_not_replace_the_sent_commit_range(self):
        tip = self.commit({"README.md": b"new\n"}, self.base)
        work = self.root / "README.md"
        work.write_bytes(b"unstaged whitespace \n")
        self.addCleanup(work.unlink)
        self.assertEqual(self.dispatch(self.payload(tip))[:2], (0, []))

    def test_committed_document_whitespace_failure_is_not_accepted(self):
        tip = self.commit({"README.md": b"bad \n"}, self.base)
        status, calls, output = self.dispatch(self.payload(tip))
        self.assertEqual(status, 1)
        self.assertEqual(calls, [])
        self.assertIn("README.md", output)

    def test_all_tests_failure_reaches_the_caller(self):
        status, calls, _ = self.dispatch("", subprocess.CalledProcessError(23, ["make", "test"]))
        self.assertEqual(status, 1)
        self.assertEqual(calls, [mock.call(["make", "test"])])

    def test_interactive_manual_run_does_not_wait_for_input(self):
        stream = mock.Mock()
        stream.isatty.return_value = True
        with mock.patch.object(check.sys, "stdin", stream), \
             mock.patch.object(check, "run_command") as runner, \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(check.run_push(), 0)
        stream.read.assert_not_called()
        runner.assert_called_once_with(["make", "test"])


if __name__ == "__main__":
    unittest.main()
