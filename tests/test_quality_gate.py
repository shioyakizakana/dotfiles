"""依存不足・予期しないskip・検証コマンド失敗を成功扱いしない。"""

import contextlib
import io
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import check


class QualityGateTests(unittest.TestCase):
    def case(self, skipped=False):
        class Fixture(unittest.TestCase):
            def runTest(self):
                if skipped:
                    self.skipTest("dummy dependency")

        return Fixture()

    def result(self, cases):
        return unittest.TextTestRunner(stream=io.StringIO()).run(unittest.TestSuite(cases))

    def status(self, result):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return check.unit_result_status(result)

    def test_missing_required_tool_stops_before_discovery(self):
        with mock.patch.object(check.shutil, "which", side_effect=lambda name: None if name == "chezmoi" else "/dummy/tool"), \
             mock.patch.object(check.unittest.defaultTestLoader, "discover") as discover:
            with self.assertRaisesRegex(RuntimeError, "chezmoi"):
                check.run_unit()
            discover.assert_not_called()

    def test_successful_tests_pass(self):
        self.assertEqual(self.status(self.result([self.case()])), 0)

    def test_unexpected_skip_fails(self):
        self.assertEqual(self.status(self.result([self.case(skipped=True)])), 1)

    def test_explicit_optional_skip_passes_and_is_reported(self):
        case = self.case(skipped=True)
        with mock.patch.object(check, "OPTIONAL_SKIPS", {case.id()}):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(check.unit_result_status(self.result([self.case(), case])), 0)
            self.assertIn("[任意検証skip]", output.getvalue())
            self.assertIn("dummy dependency", output.getvalue())

    def test_no_discovered_tests_fails(self):
        self.assertEqual(self.status(self.result([])), 1)

    def test_only_optional_skipped_tests_is_not_a_successful_run(self):
        case = self.case(skipped=True)
        with mock.patch.object(check, "OPTIONAL_SKIPS", {case.id()}):
            self.assertEqual(self.status(self.result([case])), 1)

    def test_main_returns_failure_when_validator_fails(self):
        for error in (subprocess.CalledProcessError(7, ["shellcheck"]),
                      subprocess.TimeoutExpired(["git"], 15)):
            with self.subTest(error=type(error).__name__), \
                 mock.patch.object(check, "run_lint", side_effect=error), \
                 contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(check.main(["lint"]), 1)

    def test_failed_test_is_not_accepted_with_optional_skip(self):
        result = self.result([self.case(skipped=True)])
        result.addFailure(self.case(), (AssertionError, AssertionError("dummy failure"), None))
        with mock.patch.object(check, "OPTIONAL_SKIPS", {test.id() for test, _ in result.skipped}):
            self.assertEqual(self.status(result), 1)

    def test_validator_failure_reaches_caller(self):
        with mock.patch.object(check.subprocess, "run", side_effect=subprocess.CalledProcessError(7, ["bats"])), \
             contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(subprocess.CalledProcessError):
                check.run_command(["bats", "tests/smoke.bats"])

    def test_lint_does_not_pass_unrendered_templates_to_shell_tools(self):
        calls = []
        with mock.patch.object(check, "require_tools"), \
             mock.patch.object(check, "run_command", side_effect=lambda args: calls.append(args)), \
             mock.patch.object(check, "load_mise_config") as load_config, \
             mock.patch.object(check, "render_template", return_value="#!/usr/bin/env bash\n"), \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(check.run_lint(), 0)
        load_config.assert_called_once_with()
        for arguments in calls:
            for argument in arguments[1:]:
                self.assertFalse(str(argument).endswith(".tmpl"), arguments)

    def test_lint_rejects_invalid_preview_html_python(self):
        with mock.patch.object(check, "require_tools"), \
             mock.patch.object(check, "run_command"), \
             mock.patch.object(check, "load_mise_config"), \
             mock.patch.object(check, "render_template", return_value=""), \
             mock.patch.object(Path, "read_bytes", return_value=b"if :\n"):
            with self.assertRaises(SyntaxError) as raised:
                check.run_lint()
        self.assertEqual(raised.exception.filename, "home/dot_local/bin/executable_preview-html")

    def test_staged_bash_checks_keep_file_specific_exceptions(self):
        for name in ("bootstrap/setup-proton-pass.sh", "home/dot_local/bin/executable_update-agent-skills",
                     ".lefthook/pre-commit/check.sh"):
            with self.subTest(name=name), mock.patch.object(check, "require_tools"), \
                 mock.patch.object(check, "run_command") as command, \
                 mock.patch.object(check.subprocess, "run", side_effect=[
                     subprocess.CompletedProcess([], 0, stdout=name.encode() + b"\0"),
                     subprocess.CompletedProcess([], 0, stdout=b"#!/usr/bin/env bash\nprintf ok\n"),
                 ]), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(check.run_commit(), 0)
                calls = [call.args[0] for call in command.call_args_list]
                shellcheck = next(args for args in calls if args[0] == "shellcheck")
                self.assertEqual("--exclude=SC2059" in shellcheck, name == "bootstrap/setup-proton-pass.sh")
                self.assertEqual(any(args[0] == "shfmt" for args in calls),
                                 name != "home/dot_local/bin/executable_update-agent-skills")

    def test_staged_source_validation(self):
        cases = (
            ("tests/example.py", b"value = 1\n", False, None),
            ("tests/example.py", b"if :\n", True, None),
            ("home/dot_local/bin/executable_preview-html", b"value = 1\n", False, None),
            ("home/dot_local/bin/executable_preview-html", b"if :\n", True, None),
            ("home/dot_config/yazi/example.toml", b"value = 1\n", False, None),
            ("home/dot_config/yazi/example.toml", b"value = [\n", True, None),
            ("home/dot_zsh/path.zsh", b"typeset value=1\n", False, "zsh"),
            ("home/dot_bashrc", b"printf ok\n", False, "bash"),
        )
        for name, content, fails, shell in cases:
            with self.subTest(name=name, fails=fails), mock.patch.object(check, "require_tools"), \
                 mock.patch.object(check, "run_command") as command, \
                 mock.patch.object(check.subprocess, "run", side_effect=[
                     subprocess.CompletedProcess([], 0, stdout=name.encode() + b"\0"),
                     subprocess.CompletedProcess([], 0, stdout=content),
                 ]), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(check.main(["commit"]), int(fails))
                self.assertEqual(len(command.call_args_list), 2 if shell else 1)
                if shell:
                    self.assertEqual(command.call_args.args[0][:-1],
                                     ["bash", "-n"] if shell == "bash" else ["zsh", "-dfn"])

    @unittest.skipUnless(shutil.which("make"), "makeが必要です")
    def test_make_verification_targets_only_dispatch_to_checker(self):
        result = subprocess.run(
            [shutil.which("make"), "--no-print-directory", "-n", "check", f"TEST_PYTHON={sys.executable}"],
            cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = result.stdout.splitlines()
        self.assertEqual(len(lines), 3)
        for line, mode in zip(lines, ("lint", "unit", "smoke")):
            self.assertIn("tests/check.py", line)
            self.assertTrue(line.endswith(" " + mode), line)

    @unittest.skipUnless(shutil.which("make"), "makeが必要です")
    def test_make_hook_targets_dispatch_without_setup(self):
        with tempfile.TemporaryDirectory(prefix="make push ") as directory:
            root = Path(directory)
            shutil.copyfile(Path(__file__).resolve().parents[1] / "Makefile", root / "Makefile")
            (root / "tests").mkdir()
            (root / "tests/check.py").write_text(
                'import sys\nprint(sys.argv[1])\nprint(sys.stdin.read(), end="")\n'
            )
            for mode in ("commit", "push"):
                with self.subTest(mode=mode):
                    result = subprocess.run(
                        [shutil.which("make"), "--no-print-directory", "-C", str(root),
                         f"check-{mode}", f"TEST_PYTHON={sys.executable}"], input="git hook input\n",
                        capture_output=True, text=True, timeout=10,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout, f"{mode}\ngit hook input\n")


if __name__ == "__main__":
    unittest.main()
