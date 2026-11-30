"""隔離Zshの補完ウィジェットで候補を確認し、アプリや認証処理を実行しない。"""

import errno
import fcntl
import os
from pathlib import Path
import pty
import select
import shlex
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import termios
import time
import unittest


ROOT = Path(__file__).resolve().parents[1]
ZSH = shutil.which("zsh")
COMPLETION = ROOT / "home/dot_zsh/completions/_tideftp-keyring"
WRAPPERS = ("tideftp-proot", "tideftp-termux", "tideftp-keyring")


@unittest.skipUnless(ZSH, "Zshが必要です")
class TideftpCompletionTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="tideftp completion ")
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name)
        self.home = self.base / "home"
        self.home.mkdir()
        self.zdir = self.home / ".zsh"
        (self.zdir / "completions").mkdir(parents=True)
        self.bin = self.base / "bin"
        self.bin.mkdir()
        self.work = self.base / "work"
        self.work.mkdir()
        self.results = self.base / "results"
        self.results.mkdir()
        self.trace = self.base / "unexpected-command"
        self.environment = {
            "HOME": str(self.home), "PATH": str(self.bin),
            "ZDIR": str(self.zdir), "BREW_PREFIX": str(self.base / "absent-brew"),
            "XDG_CACHE_HOME": str(self.base / "cache"), "TERM": "xterm-256color",
            "LC_ALL": "C.UTF-8", "RESULTS": str(self.results), "PS1": "fixture> ",
        }
        cache = self.base / "cache/zsh/zcompdump"
        cache.parent.mkdir(parents=True)
        # 追加前のキャッシュを再現し、標準補完はファイル名だけからautoloadする。
        cache.write_text(r'''
_comps=( '-command-' _command_names '-default-' _default )
local -a fixture_completions=( ${^fpath}/_*(N:t) )
fixture_completions=( ${fixture_completions:#_tideftp-keyring} )
autoload -Uz "${fixture_completions[@]}"
typeset -g TEST_CACHE_LOADED=1
''')
        for name in ("mkdir", "date", "stat"):
            (self.bin / name).symlink_to(shutil.which(name))
        for name in (*WRAPPERS, "tideftp", "tideftp-fixture", "gnome-keyring-daemon", "gdbus", "dbus-daemon", "pass-cli"):
            path = self.bin / name
            path.write_text(f"#!{sys.executable}\nfrom pathlib import Path\n"
                            f"Path({str(self.trace)!r}).write_text('unexpected')\nraise SystemExit(99)\n")
            path.chmod(0o700)
        config = self.home / ".config/tideftp/config.toml"
        config.parent.mkdir(parents=True)
        os.mkfifo(config, 0o600)

    def install_completion(self):
        shutil.copyfile(COMPLETION, self.zdir / "completions/_tideftp-keyring")

    def complete(self, lines):
        self.install_completion()
        script = self.base / "complete.zsh"
        script.write_text('source ' + shlex.quote(str(ROOT / "home/dot_zsh/completion.zsh")) + "\n"
                          + 'fixture_lines=(' + shlex.join(lines) + ")\n" + r'''
integer fixture_index=1
_fixture_next() {
  BUFFER=${fixture_lines[fixture_index]}
  CURSOR=${#BUFFER}
  zle -U $'\t\x18'
}
_fixture_capture() {
  print -r -- "$BUFFER" > "$RESULTS/$(( fixture_index - 1 ))"
  (( fixture_index++ ))
  (( fixture_index > ${#fixture_lines} )) && exit 0
  _fixture_next
}
zle -N zle-line-init _fixture_next
zle -N _fixture_capture
bindkey '^I' complete-word
bindkey '^X' _fixture_capture
''')
        pid, terminal = pty.fork()
        if pid == 0:
            try:
                os.chdir(self.work)
                os.execve(ZSH, [ZSH, "-dfi"], self.environment)
            except BaseException:
                os._exit(99)
        os.write(terminal, ("source " + shlex.quote(str(script)) + "\n").encode())
        output = bytearray()
        status = None
        try:
            fcntl.ioctl(terminal, termios.TIOCSWINSZ, struct.pack("HHHH", 30, 120, 0, 0))
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline:
                if select.select([terminal], [], [], 0.1)[0]:
                    try:
                        output.extend(os.read(terminal, 65536))
                    except OSError as error:
                        if error.errno != errno.EIO:
                            raise
                child, result = os.waitpid(pid, os.WNOHANG)
                if child:
                    status = result
                    break
        finally:
            if status is None:
                try:
                    os.killpg(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                os.waitpid(pid, 0)
            os.close(terminal)
        detail = output.decode(errors="replace")[-2000:]
        self.assertIsNotNone(status, "補完が20秒以内に終了しませんでした: " + detail)
        self.assertEqual(os.waitstatus_to_exitcode(status), 0, detail)
        self.assertFalse(self.trace.exists(), detail)
        self.assertFalse((self.home / ".local/share/keyrings").exists())
        return [shlex.split((self.results / str(index)).read_text()) for index in range(len(lines))]

    def test_wrappers_complete_help_executable_and_tideftp_options(self):
        lines, expected = [], []
        for wrapper in WRAPPERS:
            for suffix, result in (
                ("--he", ["--help"]),
                ("tideftp-fi", ["tideftp-fixture"]),
                ("tideftp --prot", ["tideftp", "--protocol="]),
                ("tideftp --protocol=sft", ["tideftp", "--protocol=sftp"]),
                ("tideftp --ver", ["tideftp", "--version"]),
            ):
                lines.append(wrapper + " " + suffix)
                expected.append([wrapper, *result])
        self.assertEqual(self.complete(lines), expected)

    def test_executable_and_file_paths_with_spaces(self):
        candidate = self.work / "custom tideftp"
        candidate.write_text("fixture executable; must not execute\n")
        candidate.chmod(0o700)
        certificate = self.work / "server certificate.pem"
        certificate.write_text("fixture certificate; completion must not read contents\n")
        lines, expected = [], []
        for wrapper in WRAPPERS:
            lines.extend((wrapper + " ./cust", wrapper + " ./custom\\ tideftp --ftps-ca=serv"))
            expected.extend(([wrapper, "./custom tideftp"],
                             [wrapper, "./custom tideftp", "--ftps-ca=server certificate.pem"]))
        self.assertEqual(self.complete(lines), expected)

    def test_existing_cache_registers_new_completions_without_rescan(self):
        self.install_completion()
        result = subprocess.run([ZSH, "-dfc", 'source "$1"; print -r -- "$TEST_CACHE_LOADED"; '
                                 'for name in tideftp-proot tideftp-termux tideftp-keyring; do '
                                 'print -r -- "${_comps[$name]}"; done',
                                 "fixture", str(ROOT / "home/dot_zsh/completion.zsh")],
                                env=self.environment, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), ["1", *["_tideftp-keyring"] * len(WRAPPERS)])
        self.assertFalse(self.trace.exists())
