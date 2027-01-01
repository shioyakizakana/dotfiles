"""隔離HOMEとダミーツールでBash・Zshの起動設定を検証する。"""

import os
from functools import cache
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile
import unittest

from chezmoi_template import render_template


ROOT = Path(__file__).resolve().parents[1]
BASH = shutil.which("bash")
ZSH = shutil.which("zsh")
CHEZMOI = shutil.which("chezmoi")
MKDIR = shutil.which("mkdir")


@cache
def render_startup(proot, termux):
    # 可変のHOME・PATHやファイルは共有せず、フラグだけに依存する展開本文を再利用する。
    data = {"prootUbuntu": proot}
    if termux is not None:
        data["termux"] = termux
    return (
        render_template(ROOT / "home/dot_zshrc.tmpl", data),
        render_template(ROOT / "home/dot_config/shell/env.sh.tmpl", data),
    )


@unittest.skipUnless(BASH and ZSH and CHEZMOI and MKDIR, "Bash・Zsh・chezmoi・mkdirが必要です")
class ShellConfigTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="shell-startup ")
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name)
        self.home = self.base / "home with spaces"
        self.home.mkdir()
        self.bin = self.base / "commands"
        self.bin.mkdir()
        self.trace = self.base / "trace"
        self.trace.write_text("")
        self.environment = {
            "HOME": str(self.home), "PATH": str(self.bin), "TERM": "dumb",
            "LC_ALL": "C", "TRACE": str(self.trace), "SSH_AUTH_SOCK": "/dummy/existing.sock",
        }
        self.stub("mkdir", f'exec "{MKDIR}" "$@"\n')
        for name in ("mise", "zoxide", "atuin"):
            self.stub(name, f'printf "%s\\n" "{name} $*" >> "$TRACE"\nprintf ":\\n"\n')
        self.local_bin = self.home / ".local/bin"
        self.local_bin.mkdir(parents=True)
        update = self.local_bin / "update_apps"
        update.write_text(f'#!{BASH}\nprintf "update_apps %s\\n" "$*" >> "$TRACE"\n')
        update.chmod(0o755)
        self.write_startup_files()

    def stub(self, name, body):
        path = self.bin / name
        path.write_text(f"#!{BASH}\n{body}")
        path.chmod(0o755)
        return path

    def write_startup_files(self, proot=False, termux=None):
        zshrc, common_env = render_startup(proot, termux)
        for name, text in (
            (".bashrc", (ROOT / "home/dot_bashrc").read_text()),
            (".zshrc", zshrc),
        ):
            # システム補完や固定パスのHomebrewを実行せず、起動設定全体を読む。
            for host_path in (
                "/usr/bin/lesspipe", "/usr/bin/tput", "/usr/bin/dircolors",
                "/usr/share/bash-completion/bash_completion", "/etc/bash_completion",
                "/etc/debian_chroot", "/home/linuxbrew/.linuxbrew/bin/brew",
            ):
                replacement = shlex.quote(str(self.base / "disabled" / host_path.lstrip("/")))
                text = re.sub(
                    f'"{re.escape(host_path)}"|{re.escape(host_path)}',
                    lambda _: replacement, text,
                )
            (self.home / name).write_text(text)
        shutil.copyfile(ROOT / "home/dot_bash_aliases", self.home / ".bash_aliases")
        zdir = self.home / ".zsh"
        zdir.mkdir(exist_ok=True)
        for name in ("path.zsh", "alias.zsh"):
            shutil.copyfile(ROOT / "home/dot_zsh" / name, zdir / name)
        for name in ("operation.zsh", "completion.zsh", "plugin.zsh"):
            (zdir / name).write_text("# UI・補完・外部プラグインはこのテストの対象外。\n")
        (zdir / "functions").mkdir(exist_ok=True)
        (zdir / "functions/fixture.zsh").write_text(":\n")
        common = ROOT / "home/dot_config/shell"
        shutil.copytree(common, self.home / ".config/shell", dirs_exist_ok=True)
        environment = self.home / ".config/shell/env.sh"
        # ホストのsnap内のコマンドも探索対象へ入れない。
        environment.write_text(common_env.replace(
            "/snap/bin", str(self.base / "snap/bin")))

    def run_shell(self, shell, command, **environment):
        if shell == "bash":
            arguments = [BASH, "--noprofile", "--norc", "-ic"]
        else:
            arguments = [ZSH, "-df", "-ic"]
        # -c全体を先に解析するZshでも、対話入力と同様にalias定義後に解析する。
        return subprocess.run(
            [*arguments, f'. "$HOME/.{shell}rc"\nTEST_STARTUP_STATUS=$?\neval "$TEST_COMMAND"'],
            env={**self.environment, **environment, "TEST_COMMAND": command},
            capture_output=True, text=True, timeout=10,
        )

    def test_zeno_child_uses_termux_sqlite_only_for_termux_without_override(self):
        prefix = self.base / "termux prefix"
        library = prefix / "lib/libsqlite3.so"
        library.parent.mkdir(parents=True)
        library.write_text("dummy library; never loaded\n")
        self.environment["PREFIX"] = str(prefix)
        self.stub("deno", 'printf "%s\\n" "${DENO_SQLITE_PATH:-unset}"\n')
        for termux, proot, override, expected in (
            (True, False, None, str(library)),
            (True, False, "/custom/sqlite.so", "/custom/sqlite.so"),
            (False, False, None, "unset"),
            (False, True, None, "unset"),
            (None, False, None, "unset"),
        ):
            with self.subTest(termux=termux, proot=proot, override=override):
                self.write_startup_files(proot=proot, termux=termux)
                (self.home / ".zsh/plugin.zsh").write_text("deno\n")
                environment = {} if override is None else {"DENO_SQLITE_PATH": override}
                result = self.run_shell("zsh", ":", **environment)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, expected + "\n", result.stderr)

    def test_termux_does_not_select_missing_sqlite_or_relative_prefix(self):
        self.write_startup_files(termux=True)
        for prefix in ("", "relative/prefix", str(self.base / "absent prefix")):
            with self.subTest(prefix=prefix):
                result = self.run_shell("zsh", 'printf "%s\\n" "${DENO_SQLITE_PATH:-unset}"',
                                        PREFIX=prefix)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "unset\n")

    def test_snapshot_function_preserves_arguments_and_exit_status(self):
        script = self.local_bin / "nvim-snapshot.py"
        script.write_text("# fixture\n")
        self.stub("python3", 'printf "<%s>\n" "$@"\nexit 23\n')
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                result = self.run_shell(shell, "nvim_snapshot save --note 'spaces and $(literal)' ''")
                self.assertEqual(result.returncode, 23, result.stderr)
                self.assertEqual(result.stdout.splitlines(), [f"<{script}>", "<save>", "<--note>", "<spaces and $(literal)>", "<>"])

    def test_snapshot_function_handles_missing_python_or_script(self):
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                result = self.run_shell(shell, f'PATH={shlex.quote(str(self.bin))}\nprintf "%s\\n" "$TEST_STARTUP_STATUS"; nvim_snapshot list')
                self.assertEqual(result.returncode, 127)
                self.assertEqual(result.stdout.strip(), "0")
                self.assertIn("Python", result.stderr)
        self.stub("python3", 'exit 99\n')
        for shell in ("bash", "zsh"):
            result = self.run_shell(shell, 'nvim_snapshot list')
            self.assertEqual(result.returncode, 127)
            self.assertIn("nvim-snapshot.py", result.stderr)

    def test_repeated_snapshot_definition_has_no_side_effects(self):
        self.stub("python3", 'printf "UNEXPECTED\n" >> "$TRACE"\n')
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                self.trace.write_text("")
                result = self.run_shell(shell, 'before_pwd=$PWD; before_umask=$(umask); before_path=$PATH; before_options=$-\n. "$HOME/.config/shell/functions.sh"\n. "$HOME/.config/shell/functions.sh"\n[ "$PWD" = "$before_pwd" ] && [ "$(umask)" = "$before_umask" ] && [ "$PATH" = "$before_path" ] && [ "$-" = "$before_options" ]')
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn("同名", result.stderr)
                self.assertNotIn("UNEXPECTED", self.trace.read_text())

    def test_existing_legacy_snapshot_function_is_preserved(self):
        legacy = self.home / "scripts/shell/funciton.sh"
        legacy.parent.mkdir(parents=True)
        legacy.write_text('nvim_snapshot() { printf "legacy\\n"; }\n')
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                result = self.run_shell(shell, 'nvim_snapshot')
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "legacy")
                self.assertIn("同名", result.stderr)

    def test_missing_legacy_file_does_not_cause_startup_error(self):
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                result = self.run_shell(shell, 'printf "READY\\n"')
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "READY\n")
                self.assertNotIn("funciton.sh", result.stderr)
                self.assertNotIn("no such file", result.stderr.lower())

    def test_existing_legacy_extension_is_loaded_with_spaces_in_home(self):
        legacy = self.home / "scripts/shell/funciton.sh"
        legacy.parent.mkdir(parents=True)
        legacy.write_text('legacy_fixture() { printf "legacy-loaded\\n"; }\n')
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                result = self.run_shell(shell, "legacy_fixture")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "legacy-loaded\n")

    def test_common_environment_and_paths_are_available_in_both_shells(self):
        directories = [self.home / name for name in (
            ".local/bin", "bin", ".zsh/plugin/plugins/fzf/bin", ".cargo/bin",
            "go", "go/bin", ".local/share/pnpm/bin",
        )]
        for path in directories:
            path.mkdir(parents=True, exist_ok=True)
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                result = self.run_shell(shell, 'printf "%s\\n" "$TMPDIR" "$GOPATH" "$PNPM_HOME" "$FZF_INSTALL" "$EDITOR" "$LANG" "$LANGUAGE" "$PATH"')
                self.assertEqual(result.returncode, 0, result.stderr)
                lines = result.stdout.splitlines()
                self.assertEqual(lines[:7], [str(self.home / "tmp/tools"), str(self.home / "go"),
                    str(self.home / ".local/share/pnpm"), str(self.home / ".zsh/plugin/plugins/fzf"),
                    "vim", "ja_JP.UTF-8", "ja_JP:ja"])
                self.assertTrue((self.home / "tmp/tools").is_dir())
                paths = lines[7].split(":")
                expected = [str(path) for path in directories]
                self.assertEqual(paths[0], str(self.bin))
                self.assertEqual([path for path in paths if path in expected], expected)

    def test_gpg_tty_updates_on_success_and_preserves_inherited_value_on_failure(self):
        for shell in ("bash", "zsh"):
            for status, expected in ((0, "/dev/pts/fixture"), (1, "/dev/pts/inherited")):
                with self.subTest(shell=shell, status=status):
                    self.stub("tty", f'printf "/dev/pts/fixture\\n"\nexit {status}\n')
                    result = self.run_shell(shell,
                        f'"{BASH}" -c \'printf "%s\\n" "$GPG_TTY"\'',
                        GPG_TTY="/dev/pts/inherited")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout, expected + "\n")

    def test_gpg_tty_stays_unset_without_terminal_or_tty_command(self):
        for shell in ("bash", "zsh"):
            for available in (False, True):
                with self.subTest(shell=shell, available=available):
                    if available:
                        self.stub("tty", 'printf "not a tty\\n"\nexit 1\n')
                    else:
                        (self.bin / "tty").unlink(missing_ok=True)
                    result = self.run_shell(shell, 'printf "%s\\n" "${GPG_TTY-unset}"')
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout, "unset\n")
                    self.assertNotIn("not a tty", result.stderr)
                    self.assertNotIn("command not found", result.stderr)

    def test_reloading_common_environment_does_not_duplicate_paths(self):
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                result = self.run_shell(shell, '. "$HOME/.config/shell/env.sh"\n. "$HOME/.config/shell/env.sh"\nprintf "%s\\n" "$PATH"')
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn("no such file", result.stderr.lower())
                paths = result.stdout.strip().split(":")
                self.assertEqual(paths.count(str(self.local_bin)), 1)

    def test_proot_prefers_local_mise_for_startup_and_child_commands(self):
        self.write_startup_files(proot=True)
        local_mise = self.local_bin / "mise"
        local_mise.write_text(
            f'#!{BASH}\nprintf "%s\\n" "linux-mise $*" >> "$TRACE"\nprintf ":\\n"\n'
        )
        local_mise.chmod(0o755)
        self.environment["PATH"] += ":" + str(self.local_bin)
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                self.trace.write_text("")
                result = self.run_shell(shell,
                    '. "$HOME/.config/shell/env.sh"\n'
                    '. "$HOME/.config/shell/env.sh"\n'
                    f'"{BASH}" -c \'mise --version\'\n'
                    'printf "%s\\n" "$PATH"')
                self.assertEqual(result.returncode, 0, result.stderr)
                trace = self.trace.read_text().splitlines()
                self.assertIn(f"linux-mise activate {shell}", trace)
                self.assertIn("linux-mise --version", trace)
                self.assertFalse(any(line.startswith("mise ") for line in trace), trace)
                self.assertEqual(result.stdout.splitlines()[-1].split(":").count(str(self.local_bin)), 1)

    def test_proot_tmux_uses_its_own_server_and_clears_outer_pane_on_failure(self):
        self.write_startup_files(proot=True)
        self.stub("readlink", """
if [ "$3" = ../commands/nvim ] && [ "${TEST_TERMUX_NVIM:-}" = 1 ]; then
  printf '%s\\n' /data/data/com.termux/files/usr/bin/nvim
else
  printf '%s\\n' "$3"
fi
""")
        self.stub("env", """
[ "$1 $2 $3 $4" = "-u TMUX -u TMUX_PANE" ] || exit 90
shift 4
unset TMUX TMUX_PANE
exec "$@"
""")
        self.stub("tmux", """
case "$1" in
  set-option) printf '%s|%s\\n' "$TMUX" "$*" >> "$TRACE" ;;
  -L)
    [ -z "${TMUX:-}${TMUX_PANE:-}" ] || exit 91
    printf '%s\\n' "$*" >> "$TRACE"
    exit 23
    ;;
esac
""")
        for name in ("nvim", "editprompt"):
            self.stub(name, "exit 92\n")
        command = 'cd "$HOME" && PATH=../commands:$PATH && tmux_proot'
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                self.trace.write_text("")
                result = self.run_shell(shell, command, TMUX="/outer,123,0", TMUX_PANE="%2")
                self.assertEqual(result.returncode, 23, result.stderr)
                self.assertEqual(self.trace.read_text().splitlines()[-3:], [
                    "/outer,123,0|set-option -p -t %2 @dotfiles-proot-tmux on",
                    f"-L dotfiles-proot -f {self.home}/.config/tmux/tmux.conf new-session -A -s main",
                    "/outer,123,0|set-option -puq -t %2 @dotfiles-proot-tmux",
                ])
                self.trace.write_text("")
                result = self.run_shell(shell, command, TEST_TERMUX_NVIM="1", TMUX="/outer,123,0", TMUX_PANE="%2")
                self.assertEqual(result.returncode, 127)
                self.assertIn("Proot Ubuntu側の nvim", result.stderr)
                self.assertNotIn("@dotfiles-proot-tmux", self.trace.read_text())

    def test_non_proot_and_termux_keep_mise_path_priority(self):
        local_mise = self.local_bin / "mise"
        local_mise.write_text(f'#!{BASH}\nprintf "forbidden:local-mise\\n" >> "$TRACE"\nexit 91\n')
        local_mise.chmod(0o755)
        self.environment["PATH"] += ":" + str(self.local_bin)
        for proot, termux in ((False, False), (False, True), (True, True)):
            self.write_startup_files(proot=proot, termux=termux)
            for shell in ("bash", "zsh"):
                with self.subTest(proot=proot, termux=termux, shell=shell):
                    self.trace.write_text("")
                    result = self.run_shell(shell, ":")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn(f"mise activate {shell}", self.trace.read_text())
                    self.assertNotIn("forbidden:local-mise", self.trace.read_text())

    def test_proot_path_groups_keep_order_and_do_not_affect_other_environments(self):
        termux_root = "/data/data/com.termux/files/usr"
        termux_paths = [termux_root + "/bin", termux_root, termux_root + "/local/bin"]
        native_extra = self.base / "native tools [extra]"
        native_extra.mkdir()
        # 同じ文字列で始まる別ディレクトリまでTermux側として扱わない。
        # Termuxでは一時領域もtermux_root配下なので、Ubuntu側の模擬パスは相対指定する。
        native_paths = [self.bin.name, termux_root + "-other/bin", native_extra.name]
        original = [termux_paths[0], native_paths[0], "", native_paths[1],
                    termux_paths[1], native_paths[2], termux_paths[2],
                    native_paths[0], termux_paths[0], ""]
        (self.home / "tmp").mkdir(exist_ok=True)
        self.stub("fzf", 'printf "ubuntu-fzf %s\\n" "$*"\n')
        command = '''. "$HOME/.config/shell/env.sh"
first_path=$PATH
. "$HOME/.config/shell/env.sh"
[[ "$first_path" = "$PATH" ]] || exit 91
printf '%s\\n' "$PATH"
if [ "$TEST_PROOT_NORMALIZED" = 1 ]; then
  command fzf --version
fi
'''
        for proot, termux in ((True, False), (False, False), (False, True), (True, True)):
            self.write_startup_files(proot=proot, termux=termux)
            for shell, executable in (("bash", BASH), ("zsh", ZSH)):
                with self.subTest(proot=proot, termux=termux, shell=shell):
                    # シェル別のmise activateより前の共通設定だけを検査する。
                    result = subprocess.run(
                        [executable, "--noprofile", "--norc", "-c", command]
                        if shell == "bash" else [executable, "-df", "-c", command],
                        cwd=self.base,
                        env={**self.environment, "HOME": self.home.name, "PATH": ":".join(original),
                             "TEST_PROOT_NORMALIZED": str(int(proot and not termux))},
                        capture_output=True, text=True, timeout=10,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stderr, "")
                    lines = result.stdout.splitlines()
                    entries = lines[0].split(":")
                    if proot and not termux:
                        self.assertEqual(lines[1:], ["ubuntu-fzf --version"])
                        self.assertEqual(entries[:4], [native_paths[0], "", *native_paths[1:]])
                        self.assertEqual(entries[-3:], termux_paths)
                        self.assertEqual(len(entries), len(set(entries)))
                    else:
                        self.assertEqual(len(lines), 1)
                        self.assertEqual(entries[:len(original)], original)

    def test_startup_without_npm_does_not_add_an_implicit_bin_path(self):
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                result = self.run_shell(shell,
                    'printf "%s\\n" "${NPM_GLOBAL_PREFIX-unset}" "$PATH"')
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn("npm", result.stderr)
                prefix, path = result.stdout.splitlines()
                self.assertEqual(prefix, "unset")
                self.assertNotIn("/bin", path.split(":"))

    def test_explicit_npm_prefix_and_bin_validation(self):
        prefix = self.base / "npm prefix with spaces"
        (prefix / "bin").mkdir(parents=True)
        # 存在する相対パスも候補にし、存在確認だけで追加されないことを確かめる。
        relative = os.path.relpath(prefix)
        self.stub("npm", 'printf "forbidden:npm\\n" >> "$TRACE"\nexit 91\n')
        for shell in ("bash", "zsh"):
            for value, expected in (
                (str(prefix), True), (str(prefix) + "/", True),
                ("", False), (relative, False), (str(self.base / "missing prefix"), False),
            ):
                with self.subTest(shell=shell, prefix=value):
                    self.trace.write_text("")
                    result = self.run_shell(shell,
                        '. "$HOME/.config/shell/env.sh"\n'
                        'printf "<%s>\\n%s\\n" "$NPM_GLOBAL_PREFIX" "$PATH"',
                        NPM_GLOBAL_PREFIX=value)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertNotIn("forbidden:npm", self.trace.read_text())
                    value_line, path = result.stdout.splitlines()
                    self.assertEqual(value_line, f"<{value}>")
                    self.assertEqual(path.split(":").count(str(prefix / "bin")), int(expected))
                    self.assertNotIn("/bin", path.split(":"))
                    self.assertNotIn(relative + "/bin", path.split(":"))

    def test_common_path_keeps_termux_and_mise_paths_without_querying_npm(self):
        native_bin = self.base / "termux prefix/bin"
        runtime_bin = self.base / "mise runtime/bin"
        native_bin.mkdir(parents=True)
        runtime_bin.mkdir(parents=True)
        self.environment["PATH"] += ":" + str(native_bin)
        self.environment["PREFIX"] = str(native_bin.parent)
        self.stub("npm", 'printf "forbidden:npm\\n" >> "$TRACE"\nexit 91\n')
        activation = f'export PATH={shlex.quote(str(runtime_bin))}:"$PATH"'
        self.stub("mise", f"printf '%s\\n' {shlex.quote(activation)}\n")
        for termux in (False, True):
            self.write_startup_files(proot=not termux, termux=termux)
            for shell in ("bash", "zsh"):
                with self.subTest(shell=shell, termux=termux):
                    self.trace.write_text("")
                    result = self.run_shell(shell,
                        '. "$HOME/.config/shell/env.sh"\nprintf "%s\\n" "$PATH"')
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertNotIn("forbidden:npm", self.trace.read_text())
                    paths = result.stdout.strip().split(":")
                    self.assertEqual(paths[0], str(runtime_bin))
                    self.assertEqual(paths.count(str(runtime_bin)), 1)
                    self.assertEqual(paths.count(str(native_bin)), 1)
                    self.assertLess(paths.index(str(native_bin)), paths.index(str(self.local_bin)))

    def test_explicit_tmpdir_and_available_editor_are_respected(self):
        self.stub("nvim", ":\n")
        tmpdir = self.base / "custom tmp"
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                result = self.run_shell(shell, 'printf "%s\\n" "$TMPDIR" "$EDITOR"', TMPDIR=str(tmpdir))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.splitlines(), [str(tmpdir), "nvim"])
                self.assertTrue(tmpdir.is_dir())

    def test_common_aliases_use_managed_update_command_and_keep_shell_reload(self):
        self.stub("chezmoi", ":\n")
        self.stub("nvim", ":\n")
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                self.trace.write_text("")
                result = self.run_shell(shell, 'upd apt\nalias reload\nalias cmlg\nalias nvlg')
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("update_apps apt\n", self.trace.read_text())
                self.assertIn(f"~/.{shell}rc", result.stdout)
                self.assertIn("nvim +LazyGit", result.stdout)

    def test_drive_alias_requires_wrapper_and_preserves_arguments_and_exit_status(self):
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell, available=False):
                result = self.run_shell(shell, "alias pdrive")
                self.assertNotEqual(result.returncode, 0)
        self.stub("proton-drive-ubuntu", 'printf "<%s>\\n" "$@"\nexit 42\n')
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell, available=True):
                result = self.run_shell(shell, 'pdrive filesystem list "/my-files/space and 日本語" ""')
                self.assertEqual(result.returncode, 42, result.stderr)
                self.assertEqual(result.stdout.splitlines(), [
                    "<filesystem>", "<list>", "</my-files/space and 日本語>", "<>",
                ])

    def test_missing_replacement_tools_leave_standard_commands_available(self):
        for name in ("cat", "rm", "grep", "man", "find", "ls"):
            self.stub(name, f'printf "standard-{name}\\n"\n')
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                result = self.run_shell(shell, "cat\nrm\ngrep\nman\nfind\nls")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.splitlines(), [
                    f"standard-{name}" for name in ("cat", "rm", "grep", "man", "find", "ls")
                ])

    def test_available_modern_tools_keep_standard_commands_and_use_gomi(self):
        for name in ("bat", "gomi", "rg", "tldr", "fd", "eza"):
            self.stub(name, f'printf "{name} %s\\n" "$*"\n')
        for name in ("cat", "grep", "man", "find", "ls"):
            self.stub(name, f'printf "standard-{name} %s\\n" "$*"\n')
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                result = self.run_shell(shell, "cat sample\nrm sample\ngrep word\nman topic\nfind dir\nls dir")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.splitlines(), [
                    "standard-cat sample", "gomi sample", "standard-grep word",
                    "standard-man topic", "standard-find dir", "standard-ls dir",
                ])

    def test_bash_eza_aliases_receive_arguments(self):
        self.stub("eza", 'printf "eza %s\\n" "$*"\n')
        result = self.run_shell("bash", "el dir\nll dir\nla dir\nl dir\nlt dir\nlta dir")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "eza --group-directories-first dir",
            "eza -alhF --group-directories-first dir",
            "eza -a --group-directories-first dir",
            "eza -lhF --group-directories-first dir",
            "eza --tree --level=2 --group-directories-first dir",
            "eza --tree --level=2 -a --group-directories-first dir",
        ])

    def test_tldr_follows_path_when_switching_from_tealdeer_to_tlrc(self):
        self.stub("tldr", 'printf "tealdeer %s\\n" "$*"\n')
        tlrc_bin = self.base / "tlrc/bin"
        tlrc_bin.mkdir(parents=True)
        executable = tlrc_bin / "tldr"
        executable.write_text(f'#!{BASH}\nprintf "tlrc %s\\n" "$*"\n')
        executable.chmod(0o755)
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                result = self.run_shell(
                    shell, 'tldr topic\nPATH="$TLRC_BIN:$PATH"\ntldr topic\ntldr --version',
                    TLRC_BIN=str(tlrc_bin),
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.splitlines(), [
                    "tealdeer topic", "tlrc topic", "tlrc --version",
                ])

    def test_tool_initializers_receive_the_matching_shell(self):
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                self.trace.write_text("")
                result = self.run_shell(shell, ":")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.trace.read_text().splitlines(), [
                    f"mise activate {shell}", f"zoxide init {shell} --cmd cd", f"atuin init {shell}",
                ])

    def test_existing_ssh_socket_behavior_is_preserved(self):
        for shell, expected in (("bash", "/dummy/existing.sock"), ("zsh", str(self.home / ".ssh/proton-pass-agent.sock"))):
            with self.subTest(shell=shell):
                result = self.run_shell(shell, 'printf "%s\\n" "$SSH_AUTH_SOCK"')
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), expected)

    def test_optional_fzf_settings_keep_success_and_support_spaces_in_home(self):
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                result = self.run_shell(shell, 'printf "%s\\n" "$TEST_STARTUP_STATUS"')
                self.assertEqual(result.stdout.strip(), "0", result.stderr)
                (self.home / f".fzf.{shell}").write_text("FZF_FIXTURE=loaded\n")
                result = self.run_shell(shell, 'printf "%s %s\\n" "$TEST_STARTUP_STATUS" "$FZF_FIXTURE"')
                self.assertEqual(result.stdout.strip(), "0 loaded", result.stderr)

    def test_zsh_legacy_fzf_only_loads_before_managed_initialization(self):
        legacy = self.home / ".fzf.zsh"
        for proot, termux in ((True, False), (False, True)):
            for loaded in (None, "", "1"):
                for present in (False, True):
                    with self.subTest(proot=proot, termux=termux, loaded=loaded, present=present):
                        self.write_startup_files(proot=proot, termux=termux)
                        plugin = self.home / ".zsh/plugin.zsh"
                        plugin.write_text('''bindkey -e
function fixture_widget() { :; }
for widget in zeno-completion zeno-history-selection _fzf_stub_file; do
  zle -N "$widget" fixture_widget
done
bindkey '^I' zeno-completion
bindkey '^R' zeno-history-selection
bindkey '^T' _fzf_stub_file
''')
                        with plugin.open("a") as stream:
                            stream.write("unset _FZF_LAZY_LOADED\n" if loaded is None
                                         else f"_FZF_LAZY_LOADED={shlex.quote(loaded)}\n")
                        if present:
                            legacy.write_text('''(( LEGACY_FZF_LOADS += 1 ))
bindkey '^I' expand-or-complete
bindkey '^R' history-incremental-search-backward
bindkey '^T' self-insert
''')
                        else:
                            legacy.unlink(missing_ok=True)
                        result = self.run_shell("zsh", '''printf '%s %s\\n' "$TEST_STARTUP_STATUS" "${LEGACY_FZF_LOADS:-0}"
bindkey '^I'
bindkey '^R'
bindkey '^T'
''')
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertEqual(result.stderr, "")
                        lines = result.stdout.splitlines()
                        fallback = present and not loaded
                        self.assertEqual(lines[0], f"0 {int(fallback)}")
                        self.assertEqual([line.rsplit(" ", 1)[-1] for line in lines[1:]],
                            ["expand-or-complete", "history-incremental-search-backward", "self-insert"]
                            if fallback else ["zeno-completion", "zeno-history-selection", "_fzf_stub_file"])

    def test_zsh_final_binding_diagnostics_require_debug_and_follow_legacy_settings(self):
        for proot, termux in ((True, False), (False, True)):
            self.write_startup_files(proot=proot, termux=termux)
            (self.home / ".fzf.zsh").write_text('''bindkey '^I' expand-or-complete
bindkey '^R' history-incremental-search-backward
bindkey '^T' self-insert
''')
            for debug in (None, "0", "1"):
                with self.subTest(proot=proot, termux=termux, debug=debug):
                    environment = {} if debug is None else {"DOTFILES_DEBUG_ZENO": debug}
                    result = self.run_shell("zsh", 'printf "READY\\n"', **environment)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout, "READY\n")
                    if debug == "1":
                        lines = result.stderr.splitlines()
                        self.assertEqual(lines[0], "[zshrc][DEBUG] Final key bindings:")
                        self.assertEqual([line.rsplit(" ", 1)[-1] for line in lines[1:]], [
                            "expand-or-complete", "history-incremental-search-backward", "self-insert",
                        ])
                    else:
                        self.assertEqual(result.stderr, "")

    def test_proot_alias_is_available_when_proot_template_flag_and_runtime_match(self):
        self.write_startup_files(proot=True)
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                result = self.run_shell(shell, 'alias cd_android', PROOT_L2S_DIR="/dummy/proot")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("cd /sdcard", result.stdout)

    def test_rendered_zsh_template_is_valid_with_both_proot_flags(self):
        for proot in (False, True):
            with self.subTest(proot=proot):
                self.write_startup_files(proot=proot)
                result = subprocess.run(
                    [ZSH, "-dfn", str(self.home / ".zshrc")], env=self.environment,
                    capture_output=True, text=True, timeout=10,
                )
                self.assertEqual(result.returncode, 0, result.stderr)


@unittest.skipUnless(shutil.which("git"), "Gitが必要です")
class ShellGitIgnoreTests(unittest.TestCase):
    def test_snapshot_git_ignore_is_explicit_without_ignoring_cli(self):
        result = subprocess.run(
            [shutil.which("git"), "check-ignore", "--no-index", "--stdin"], cwd=ROOT,
            input="home/dot_config/nvim/lazy-lock.json\nhome/dot_local/bin/executable_nvim-snapshot.py\n",
            capture_output=True, text=True, timeout=5,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), ["home/dot_config/nvim/lazy-lock.json"])


if __name__ == "__main__":
    unittest.main()
