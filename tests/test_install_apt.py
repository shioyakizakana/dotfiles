"""APTとsudoをダミーにしてroot・非root・失敗時の動作を検証する。"""

from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from chezmoi_template import render_template


SOURCE = (
    Path(__file__).resolve().parents[1]
    / "home/.chezmoiscripts/run_after_install-apt.sh.tmpl"
)
BASH = shutil.which("bash")


class AptInstallTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = {
            (proot, termux): render_template(SOURCE, {"prootUbuntu": proot, "termux": termux})
            for proot in (False, True) for termux in (False, True)
        }

    def setUp(self):
        workspace = tempfile.TemporaryDirectory(prefix="apt policy ")
        self.addCleanup(workspace.cleanup)
        self.base = Path(workspace.name)
        self.bin = self.base / "bin"
        self.bin.mkdir()
        self.trace = self.base / "trace"
        self.trace.write_text("")
        self.command(
            "id", 'printf "%s\\n" "$TEST_UID"\n'
        )
        self.command(
            "apt",
            'printf "apt %s\\n" "$*" >> "$TRACE"\n'
            'if [[ "$1" == update ]]; then exit "${UPDATE_EXIT:-0}"; fi\n'
            'if [[ "$1" == install ]]; then\n'
            '  [[ "${INSTALL_EXIT:-0}" == 0 ]] || exit "$INSTALL_EXIT"\n'
            '  for package in "${@:2}"; do\n'
            '    [[ "$package" != "${FAIL_PACKAGE:-}" ]] || exit 17\n'
            '  done\n'
            '  for package in "${@:2}"; do\n'
            '    [[ "$package" == -* ]] || : > "$PACKAGE_STATE.$package"\n'
            '  done\n'
            'fi\n',
        )
        self.command(
            "dpkg-query",
            '[[ "${QUERY_EXIT:-0}" == 0 ]] || exit "$QUERY_EXIT"\n'
            'package="${@: -1}"\n'
            'if [[ "${ALL_INSTALLED:-0}" == 1 || -f "$PACKAGE_STATE.$package" ||\n'
            '  ( -n "${MISSING_ONLY:-}" && "$package" != "$MISSING_ONLY" ) ]]; then\n'
            '  printf "install ok installed"\n'
            'else exit 1; fi\n',
        )
        self.command(
            "sudo", 'printf "sudo %s\\n" "$*" >> "$TRACE"\n"$@"\n'
        )
        self.environment = {
            "HOME": str(self.base),
            "PATH": str(self.bin),
            "TRACE": str(self.trace),
            "TEST_UID": "1000",
            "PACKAGE_STATE": str(self.base / "package-state"),
        }

    def command(self, name, content):
        path = self.bin / name
        path.write_text(f"#!{BASH}\n" + content)
        path.chmod(0o755)

    def run_script(self, answers="y\n", *, proot=False, termux=False, **environment):
        script = self.base / "install-apt.sh"
        script.write_text(self.sources[(proot, termux)])
        return subprocess.run(
            [BASH, "-c", 'source "$1"; main', "--", str(script)],
            input=answers,
            capture_output=True,
            text=True,
            env={**self.environment, **environment},
            timeout=10,
        )

    def test_root_runs_apt_without_sudo(self):
        (self.bin / "sudo").unlink()
        result = self.run_script(TEST_UID="0")
        self.assertEqual(result.returncode, 0, result.stderr)
        trace = self.trace.read_text()
        self.assertIn("apt update -y\n", trace)
        self.assertNotIn("apt upgrade", trace)
        self.assertIn("apt install -y --no-upgrade ", trace)
        self.assertNotIn("sudo", trace)

    def test_non_root_uses_sudo_for_apt(self):
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        trace = self.trace.read_text()
        self.assertIn("sudo apt update -y\n", trace)
        self.assertNotIn("apt upgrade", trace)
        self.assertIn("sudo apt install -y --no-upgrade ", trace)

    def test_non_root_without_sudo_stops_before_apt(self):
        (self.bin / "sudo").unlink()
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("sudo", result.stderr)
        self.assertEqual(self.trace.read_text(), "")

    def test_missing_apt_stops_before_sudo(self):
        (self.bin / "apt").unlink()
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("apt", result.stderr)
        self.assertEqual(self.trace.read_text(), "")

    def test_failed_update_does_not_upgrade_or_install(self):
        result = self.run_script(UPDATE_EXIT="17")
        self.assertEqual(result.returncode, 17, result.stderr)
        self.assertNotIn("upgrade", self.trace.read_text())
        self.assertNotIn("install", self.trace.read_text())

    def test_decline_runs_no_package_commands(self):
        result = self.run_script("n\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.trace.read_text(), "")

    def test_eof_runs_no_package_commands(self):
        result = self.run_script("")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.trace.read_text(), "")

    def test_all_installed_needs_no_input_or_sudo(self):
        (self.bin / "sudo").unlink()
        result = self.run_script("", ALL_INSTALLED="1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.trace.read_text(), "")

    def test_only_missing_package_is_requested(self):
        result = self.run_script(MISSING_ONLY="curl")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("apt install -y --no-upgrade curl\n", self.trace.read_text())

    def test_query_error_does_not_install(self):
        result = self.run_script(QUERY_EXIT="2")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(self.trace.read_text(), "")

    def test_zlib_uses_installed_package_name(self):
        result = self.run_script(MISSING_ONLY="zlib1g-dev")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("apt install -y --no-upgrade zlib1g-dev\n", self.trace.read_text())

    def test_proot_installs_keyring_dependencies_without_recommends(self):
        for package in ("dbus", "gnome-keyring", "libglib2.0-bin"):
            with self.subTest(package=package):
                self.trace.write_text("")
                result = self.run_script(proot=True, MISSING_ONLY=package)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("apt install -y --no-upgrade --no-install-recommends " + package + "\n",
                              self.trace.read_text())

    def test_other_environments_do_not_add_keyring_dependencies(self):
        for proot, termux in ((False, False), (False, True), (True, True)):
            with self.subTest(proot=proot, termux=termux):
                result = self.run_script("", proot=proot, termux=termux, MISSING_ONLY="gnome-keyring")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.trace.read_text(), "")

    def test_proot_preserves_base_install_options_and_retries_keyring_failure(self):
        first = self.run_script(proot=True, FAIL_PACKAGE="gnome-keyring")
        self.assertEqual(first.returncode, 17, first.stderr)
        installs = [line for line in self.trace.read_text().splitlines() if line.startswith("apt install ")]
        self.assertEqual(len(installs), 2)
        self.assertNotIn("--no-install-recommends", installs[0])
        expected = "apt install -y --no-upgrade --no-install-recommends dbus gnome-keyring libglib2.0-bin"
        self.assertEqual(installs[1], expected)
        self.trace.write_text("")
        retried = self.run_script(proot=True)
        self.assertEqual(retried.returncode, 0, retried.stderr)
        installs = [line for line in self.trace.read_text().splitlines() if line.startswith("apt install ")]
        self.assertEqual(installs, [expected])
        self.trace.write_text("")
        self.assertEqual(self.run_script("", proot=True).returncode, 0)
        self.assertEqual(self.trace.read_text(), "")

    def test_successful_install_is_not_repeated(self):
        first = self.run_script()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.trace.write_text("")
        second = self.run_script("")
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(self.trace.read_text(), "")

    def test_decline_and_failure_can_be_retried(self):
        declined = self.run_script("n\n")
        self.assertEqual(declined.returncode, 0, declined.stderr)
        failed = self.run_script(INSTALL_EXIT="17")
        self.assertEqual(failed.returncode, 17)
        retried = self.run_script()
        self.assertEqual(retried.returncode, 0, retried.stderr)


if __name__ == "__main__":
    unittest.main()
