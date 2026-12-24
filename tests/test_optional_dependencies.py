"""任意依存の欠落・準備済み状態を、実プラグインを使わず検証する。"""

from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
ZSH = shutil.which("zsh")
BASH = shutil.which("bash")
LUA = shutil.which("lua")


class OptionalDependencyTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="optional dependencies ")
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name)
        self.home = self.base / "home with spaces"
        self.home.mkdir()
        self.bin = self.base / "bin"
        self.bin.mkdir()
        self.environment = {"HOME": str(self.home), "PATH": str(self.bin), "TERM": "dumb"}

    def stub(self, name, body="exit 0\n"):
        path = self.bin / name
        path.write_text(f"#!{BASH}\n{body}")
        path.chmod(0o755)

    def plugins(self):
        zdir = self.home / ".zsh"
        shutil.copytree(ROOT / "home/dot_zsh/plugin", zdir / "plugin")
        shutil.copyfile(ROOT / "home/dot_zsh/plugin.zsh", zdir / "plugin.zsh")
        self.environment["ZDIR"] = str(zdir)
        return zdir / "plugin/plugins"

    def zsh(self, command):
        return subprocess.run([ZSH, "-df", "-c", command], env=self.environment,
                              capture_output=True, text=True, timeout=10)

    def ready_zeno(self):
        plugins = self.plugins()
        for name in ("fzf", "deno"):
            self.stub(name)
        shell = plugins / "fzf/shell"
        shell.mkdir(parents=True)
        for name, counter in (("key-bindings.zsh", "FZF_KEYS_LOADS"),
                              ("completion.zsh", "FZF_COMPLETION_LOADS")):
            (shell / name).write_text(f"(( {counter} += 1 ))\n:\n")
        bootstrap = plugins / "zeno/zeno-bootstrap.zsh"
        bootstrap.parent.mkdir(parents=True)
        bootstrap.write_text('''ZENO_BOOTSTRAPPED=1
function _zeno_fixture_widget() { :; }
function zeno-register-lazy-widgets() {
  local widget
  for widget in "$@" zeno-insert-space zeno-toggle-auto-snippet; do
    zle -N "$widget" _zeno_fixture_widget
  done
}
''')
        (self.home / ".config/zeno").mkdir(parents=True)
        return plugins

    @unittest.skipUnless(ZSH and BASH, "ZshとBashが必要です")
    def test_missing_zsh_plugins_do_not_produce_source_errors(self):
        self.plugins()
        result = self.zsh('source "$ZDIR/plugin.zsh"; printf "READY\\n"')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "READY\n")
        self.assertEqual(result.stderr, "")

    @unittest.skipUnless(ZSH and BASH, "ZshとBashが必要です")
    def test_fzf_load_waits_for_binary_and_both_shell_files(self):
        plugins = self.plugins()
        shell = plugins / "fzf/shell"
        shell.mkdir(parents=True)
        (shell / "key-bindings.zsh").write_text('FZF_KEYS=loaded\n')
        (shell / "completion.zsh").write_text('FZF_COMPLETION=loaded\n')
        result = self.zsh('source "$ZDIR/plugin/fzf.zsh"; _fzf_lazy_load; printf "%s\\n" "${_FZF_LAZY_LOADED:-absent}"')
        self.assertEqual(result.stdout, "absent\n", result.stderr)
        self.stub("fzf")
        result = self.zsh('source "$ZDIR/plugin/fzf.zsh"; _fzf_lazy_load; printf "%s %s %s\\n" "$_FZF_LAZY_LOADED" "$FZF_KEYS" "$FZF_COMPLETION"')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "1 loaded loaded\n")
        (shell / "completion.zsh").unlink()
        result = self.zsh('source "$ZDIR/plugin/fzf.zsh"; _fzf_lazy_load; printf "%s\\n" "${_FZF_LAZY_LOADED:-absent}"')
        self.assertEqual(result.stdout, "absent\n", result.stderr)
        self.assertEqual(result.stderr, "")

    @unittest.skipUnless(ZSH and BASH, "ZshとBashが必要です")
    def test_zeno_bootstraps_only_when_runtime_and_fzf_integration_are_ready(self):
        plugins = self.ready_zeno()
        shell = plugins / "fzf/shell"
        completion = (shell / "completion.zsh").read_text()
        (shell / "completion.zsh").unlink()
        for name in ("fzf", "deno"):
            (self.bin / name).unlink()
        command = 'source "$ZDIR/plugin.zsh"; print -r -- "${ZENO_BOOTSTRAPPED:-absent} ${+widgets[zeno-auto-snippet]}"'
        for name in ("fzf", "deno"):
            self.stub(name)
            result = self.zsh(command)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "absent 0\n")
            self.assertEqual(result.stderr, "")
        (shell / "completion.zsh").write_text(completion)
        result = self.zsh(command)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "1 1\n")
        self.assertEqual(result.stderr, "")

    @unittest.skipUnless(ZSH and BASH, "ZshとBashが必要です")
    def test_zeno_bindings_and_fzf_single_load_with_optional_debug(self):
        self.ready_zeno()
        command = '''bindkey -e
source "$ZDIR/plugin.zsh"
_fzf_lazy_load
print -r -- "$FZF_KEYS_LOADS $FZF_COMPLETION_LOADS"
for key in ' ' '^m' '^i' '^r' '^xx' '^x ' '^x^m' '^x^z'; do
  bindkey "$key"
done
'''
        for debug in ("0", "1"):
            with self.subTest(debug=debug):
                self.environment["DOTFILES_DEBUG_ZENO"] = debug
                result = self.zsh(command)
                self.assertEqual(result.returncode, 0, result.stderr)
                lines = result.stdout.splitlines()
                self.assertEqual(lines[0], "1 1")
                self.assertEqual([line.rsplit(" ", 1)[-1] for line in lines[1:]], [
                    "zeno-auto-snippet", "zeno-auto-snippet-and-accept-line",
                    "zeno-completion", "zeno-history-selection", "zeno-insert-snippet",
                    "zeno-insert-space", "accept-line", "zeno-toggle-auto-snippet",
                ])
                if debug == "1":
                    self.assertIn("[zeno][INFO] Bootstrap setup completed", result.stderr)
                    self.assertIn("[fzf][INFO] Initialization completed", result.stderr)
                    self.assertIn("[fzf][DEBUG] Already loaded", result.stderr)
                else:
                    self.assertEqual(result.stderr, "")

    @unittest.skipUnless(ZSH and BASH, "ZshとBashが必要です")
    def test_zeno_initialization_failures_preserve_keys_and_report_stage(self):
        plugins = self.ready_zeno()
        bootstrap = plugins / "zeno/zeno-bootstrap.zsh"
        keys = plugins / "fzf/shell/key-bindings.zsh"
        completion = plugins / "fzf/shell/completion.zsh"
        originals = {path: path.read_text() for path in (bootstrap, keys, completion)}
        cases = (
            (keys, "return 11\n", "Key bindings failed (status=11)"),
            (completion, "return 12\n", "Completion failed (status=12)"),
            (bootstrap, "return 13\n", "Bootstrap failed (status=13)"),
            (bootstrap, ":\n", "ZENO_BOOTSTRAPPED is not set"),
            (bootstrap, originals[bootstrap] +
             "function zeno-register-lazy-widgets() { return 14; }\n",
             "Widget registration failed (status=14)"),
        )
        command = '''bindkey -e
before=$(bindkey ' '; bindkey '^m'; bindkey '^i'; bindkey '^r')
source "$ZDIR/plugin.zsh"
rc=$?
after=$(bindkey ' '; bindkey '^m'; bindkey '^i'; bindkey '^r')
print -r -- "$rc ${+widgets[zeno-auto-snippet]}"
[[ "$before" == "$after" ]]
'''
        for path, content, message in cases:
            for debug in ("0", "1"):
                with self.subTest(stage=message, debug=debug):
                    for target, original in originals.items():
                        target.write_text(original)
                    path.write_text(content)
                    self.environment["DOTFILES_DEBUG_ZENO"] = debug
                    result = self.zsh(command)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout, "0 0\n")
                    if debug == "1":
                        self.assertIn(message, result.stderr)
                        self.assertNotIn("Bootstrap setup completed", result.stderr)
                    else:
                        self.assertEqual(result.stderr, "")

    @unittest.skipUnless(ZSH and BASH, "ZshとBashが必要です")
    def test_fzf_source_failure_returns_status_and_allows_retry(self):
        plugins = self.ready_zeno()
        for name in ("key-bindings.zsh", "completion.zsh"):
            with self.subTest(file=name):
                target = plugins / "fzf/shell" / name
                original = target.read_text()
                target.write_text('[[ -n "${RETRY:-}" ]] || return 17\n' + original)
                result = self.zsh('''source "$ZDIR/plugin/fzf.zsh"
_fzf_lazy_load
print -r -- "$? ${_FZF_LAZY_LOADED:-absent}"
RETRY=1
_fzf_lazy_load
print -r -- "$? $_FZF_LAZY_LOADED"
''')
                target.write_text(original)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "17 absent\n0 1\n")
                self.assertEqual(result.stderr, "")

    @unittest.skipUnless(ZSH and BASH and shutil.which("grep"), "Zsh・Bash・grepが必要です")
    def test_zeno_doctor_reports_isolated_state_without_unrelated_variables(self):
        plugins = self.ready_zeno()
        for name in ("deno", "fzf", "mise"):
            self.stub(name, 'printf "fixture-version\\n"\n')
        self.stub("uname", 'printf "fixture-platform\\n"\n')
        self.stub("git", 'printf "fixture-revision\\n"\n')
        (self.bin / "grep").symlink_to(shutil.which("grep"))
        (plugins / "zeno/zeno.zsh").write_text(":\n")
        for name in ("git.yml", "snippets.yml", "cli-snippets.yml"):
            (self.home / ".config/zeno" / name).write_text("# fixture\n")
        cli_snippets = self.home / ".config/zeno/cli-snippets.yml"
        self.environment.update({
            "DOCTOR": str(ROOT / "home/dot_zsh/functions/zeno-doctor.zsh"),
            "DENO_SQLITE_PATH": "/dummy/sqlite.so",
            "UNRELATED_TOKEN": "dummy-canary-not-for-output",
        })
        command = 'source "$ZDIR/plugin.zsh"; source "$DOCTOR"; zeno-doctor'
        result = self.zsh(command)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertNotIn("[NG]", result.stdout)
        self.assertIn(f"[OK] {cli_snippets}", result.stdout)
        for value in (str(self.bin / "deno"), "fixture-version", "fixture-revision",
                      "/dummy/sqlite.so", "zeno-auto-snippet"):
            self.assertIn(value, result.stdout)
        self.assertNotIn("dummy-canary-not-for-output", result.stdout)

        self.stub("mise", "exit 23\n")
        (self.bin / "deno").unlink()
        (plugins / "zeno/zeno-bootstrap.zsh").unlink()
        cli_snippets.unlink()
        result = self.zsh(command)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        for value in ("[NG] deno not found", "[WARN] mise --version failed",
                      f"[NG] {plugins}/zeno/zeno-bootstrap.zsh",
                      f"[NG] {cli_snippets}",
                      "[WARN] No zeno widgets found"):
            self.assertIn(value, result.stdout)
        self.assertNotIn("dummy-canary-not-for-output", result.stdout)

    @unittest.skipUnless(ZSH, "Zshが必要です")
    def test_available_zsh_theme_loads_with_spaces_in_home(self):
        plugins = self.plugins()
        theme = plugins / "powerlevel10k/powerlevel10k.zsh-theme"
        theme.parent.mkdir(parents=True)
        theme.write_text('printf "theme-loaded\\n"\n')
        result = self.zsh('source "$ZDIR/plugin.zsh"')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "theme-loaded\n")
        self.assertEqual(result.stderr, "")

    @unittest.skipUnless(LUA, "Luaが必要です")
    def test_yazi_missing_plugins_are_reported_without_aborting_initialization(self):
        result = self.lua('''
require = function(name)
  if name == "zoxide" or name == "session" then return { setup = function() end } end
  error("dummy import failure: " .. name)
end
''')
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in ("git", "full-border", "bunny-private"):
            self.assertIn(name, result.stdout)
        self.assertIn("READY", result.stdout)
        self.assertNotIn("dummy import failure", result.stdout + result.stderr)

    @unittest.skipUnless(LUA, "Luaが必要です")
    def test_yazi_available_plugins_keep_setup_options(self):
        result = self.lua('''
require = function(name)
  return { setup = function(self, opts)
    if name == "zoxide" then assert(opts.update_db == true) end
    if name == "session" then assert(opts.sync_yanked == true) end
    if name == "full-border" then assert(opts.set == "rounded") end
    print("setup:" .. name)
  end }
end
''')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("warning:", result.stdout)
        self.assertEqual(result.stdout.splitlines(), [f"setup:{name}" for name in (
            "zoxide", "session", "git", "full-border", "bunny-private") ] + ["READY"])

    @unittest.skipUnless(LUA, "Luaが必要です")
    def test_yazi_setup_errors_are_not_silently_suppressed(self):
        result = self.lua('''
require = function(name)
  return { setup = function()
    if name == "git" then error("broken setup") end
  end }
end
''')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("broken setup", result.stderr)

    def lua(self, prelude):
        # require・UI・通知だけをモック化し、実プラグインや私的設定には触れない。
        code = 'ui = { Border = { ROUNDED = "rounded" } }\nya = { err = function(message) print("warning:" .. message) end }\n'
        code += prelude + "\n" + (ROOT / "home/dot_config/yazi/init.lua").read_text() + '\nprint("READY")\n'
        return subprocess.run([LUA, "-"], input=code, env=self.environment,
                              capture_output=True, text=True, timeout=10)

    @unittest.skipUnless(BASH, "Bashが必要です")
    def test_textlint_missing_dependency_gives_manual_preparation_path(self):
        result = subprocess.run([BASH, str(ROOT / "home/dot_local/bin/executable_textlint-ja")],
                                env=self.environment, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 1)
        self.assertIn("npm ci", result.stderr)
        self.assertIn(str(self.home / ".local/share/textlint-ja"), result.stderr)
        self.assertEqual(result.stdout, "")

    @unittest.skipUnless(BASH, "Bashが必要です")
    def test_textlint_passes_configuration_and_spaced_file_argument(self):
        tool_dir = self.home / ".local/share/textlint-ja"
        executable = tool_dir / "node_modules/.bin/textlint"
        executable.parent.mkdir(parents=True)
        executable.write_text(f'#!{BASH}\nprintf "%s\\n" "$@"\nexit 7\n')
        executable.chmod(0o755)
        result = subprocess.run([BASH, str(ROOT / "home/dot_local/bin/executable_textlint-ja"), "file with spaces.md"],
                                env=self.environment, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 7)
        self.assertEqual(result.stdout.splitlines(), ["--config", str(tool_dir / ".textlintrc.json"),
            "--rulesdir", str(tool_dir), "file with spaces.md"])


if __name__ == "__main__":
    unittest.main()
