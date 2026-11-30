"""実キーリングに接続せず、手動起動とパスワードの受け渡し・後始末を確認する。"""

from contextlib import redirect_stderr
import fcntl
import io
import os
from pathlib import Path
import subprocess
import tempfile
import types
import unittest
from unittest import mock

from chezmoi_template import render_template


ROOT = Path(__file__).resolve().parents[1]


class TideftpKeyringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = render_template(ROOT / "home/dot_local/bin/executable_tideftp-keyring.tmpl")

    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="tideftp tests ")
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name)
        self.home = self.base / "home with spaces"
        self.bin = self.base / "bin"
        self.bin.mkdir()
        self.home.mkdir()
        (self.base / "tmp").mkdir()
        for name in ("tideftp", "dbus-daemon", "gnome-keyring-daemon", "gdbus"):
            path = self.bin / name
            path.write_text("fixture only; must not execute\n")
            path.chmod(0o700)
        self.module = types.ModuleType("tideftp_keyring_fixture")
        exec(compile(self.source, "tideftp-keyring", "exec"), self.module.__dict__)
        self.module.TOOLS_BIN = self.bin
        self.environment = {"HOME": str(self.home), "PATH": str(self.bin)}
        self.enterContext(mock.patch.dict(os.environ, self.environment, clear=True))
        self.enterContext(mock.patch.object(tempfile, "tempdir", str(self.base / "tmp")))
        self.enterContext(mock.patch.object(self.module.sys.stdin, "isatty", return_value=True))
        self.password = self.enterContext(mock.patch.object(self.module.getpass, "getpass", return_value="dummy-password"))
        self.error = io.StringIO()
        self.enterContext(redirect_stderr(self.error))
        self.umask = os.umask(0o077)
        self.addCleanup(os.umask, self.umask)

    def test_first_use_confirms_password_and_preserves_arguments(self):
        with mock.patch.object(self.module, "launch", return_value=23) as launch:
            self.assertEqual(self.module.main([str(self.bin / "tideftp"), "--demo"]), 23)
        launch.assert_called_once_with([str(self.bin / "tideftp"), "--demo"], b"dummy-password")
        self.assertEqual(self.password.call_count, 2)
        self.assertNotIn("dummy-password", self.error.getvalue())

    def test_no_arguments_resolve_tideftp_from_path(self):
        tools = self.base / "tools with spaces"
        tools.mkdir()
        binary = tools / "tideftp"
        binary.write_text("fixture selected from PATH; must not execute\n")
        binary.chmod(0o700)
        with mock.patch.dict(os.environ, {"PATH": str(tools) + os.pathsep + str(self.bin)}):
            with mock.patch.object(self.module, "launch", return_value=0) as launch:
                self.assertEqual(self.module.main([]), 0)
        launch.assert_called_once_with([str(binary)], b"dummy-password")

    def test_missing_tideftp_stops_before_password(self):
        (self.bin / "tideftp").unlink()
        with mock.patch.object(self.module, "launch") as launch:
            with self.assertRaisesRegex(RuntimeError, "PATH"):
                self.module.main([])
        launch.assert_not_called()
        self.password.assert_not_called()
        self.assertFalse((self.home / ".local").exists())

    def test_existing_keyring_is_not_replaced(self):
        data = self.home / "other data"
        keyring = data / "keyrings/login.keyring"
        keyring.parent.mkdir(parents=True)
        keyring.write_bytes(b"dummy encrypted keyring")
        with mock.patch.dict(os.environ, {"XDG_DATA_HOME": str(data)}):
            with mock.patch.object(self.module, "launch", return_value=0):
                self.assertEqual(self.module.main([]), 0)
        self.assertEqual(self.password.call_count, 1)
        self.assertEqual(keyring.read_bytes(), b"dummy encrypted keyring")

    def test_invalid_password_does_not_start_services(self):
        for values, error in (([""], RuntimeError), (["a\0b"], RuntimeError),
                              (["a" * 8192], RuntimeError), (["first", "different"], RuntimeError),
                              ([self.module.getpass.GetPassWarning("fixture")], RuntimeError),
                              ([EOFError()], EOFError)):
            with self.subTest(values=len(values)), mock.patch.object(self.module, "launch") as launch:
                self.password.side_effect = values
                with self.assertRaises(error):
                    self.module.main([])
                launch.assert_not_called()
        self.assertFalse((self.home / ".local/share/keyrings/login.keyring").exists())

    def test_missing_tool_and_nonterminal_stop_before_password(self):
        tool = self.bin / "gnome-keyring-daemon"
        tool.chmod(0o600)
        try:
            with self.assertRaisesRegex(RuntimeError, "導入手順"):
                self.module.main([])
        finally:
            tool.chmod(0o700)
        with mock.patch.object(self.module.sys.stdin, "isatty", return_value=False):
            with self.assertRaisesRegex(RuntimeError, "端末"):
                self.module.main([])
        self.password.assert_not_called()
        self.assertFalse((self.home / ".local").exists())

    def test_invalid_storage_paths_stop_before_password(self):
        with mock.patch.dict(os.environ, {"XDG_DATA_HOME": "relative"}):
            with self.assertRaisesRegex(RuntimeError, "絶対パス"):
                self.module.main([])
        directory = self.home / ".local/share/keyrings"
        directory.mkdir(parents=True)
        target = self.base / "preserved"
        target.write_text("fixture unchanged")
        (directory / ".tideftp.lock").symlink_to(target)
        with self.assertRaises(OSError):
            self.module.main([])
        self.assertEqual(target.read_text(), "fixture unchanged")
        self.password.assert_not_called()

    def test_second_launcher_cannot_open_same_keyring(self):
        directory = self.home / ".local/share/keyrings"
        directory.mkdir(parents=True)
        with (directory / ".tideftp.lock").open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaisesRegex(RuntimeError, "実行中"):
                self.module.main([])
        self.password.assert_not_called()

    def launch_processes(self):
        bus, daemon = mock.Mock(), mock.Mock()
        daemon.stdin = mock.MagicMock()
        for process in (bus, daemon):
            process.poll.return_value = None
        bus.stdout.readline.return_value = b"unix:path=fixture\n"
        self.enterContext(mock.patch.object(self.module.select, "select", return_value=([bus.stdout], [], [])))
        popen = self.enterContext(mock.patch.object(self.module.subprocess, "Popen", side_effect=[bus, daemon]))
        application = self.enterContext(mock.patch.object(self.module.subprocess, "call", return_value=17))
        ready = self.enterContext(mock.patch.object(self.module, "wait_unlocked"))
        return bus, daemon, popen, application, ready

    def test_private_bus_password_pipe_and_cleanup(self):
        bus, daemon, popen, application, ready = self.launch_processes()
        with mock.patch.dict(os.environ, {"DBUS_SESSION_BUS_ADDRESS": "old-bus",
                                         "GNOME_KEYRING_CONTROL": "old-control",
                                         "DBUS_STARTER_ADDRESS": "old-starter",
                                         "G_DBUS_DEBUG": "all"}):
            self.assertEqual(self.module.launch(["fixture-app", "--demo"], b"dummy-password"), 17)
            self.assertEqual(os.environ["DBUS_SESSION_BUS_ADDRESS"], "old-bus")
        daemon.stdin.write.assert_called_once_with(b"dummy-password")
        for call in popen.call_args_list:
            self.assertNotIn("dummy-password", repr(call))
        environment = application.call_args.kwargs["env"]
        self.assertNotEqual(environment["DBUS_SESSION_BUS_ADDRESS"], "old-bus")
        self.assertNotEqual(environment["GNOME_KEYRING_CONTROL"], "old-control")
        self.assertNotIn("DBUS_STARTER_ADDRESS", environment)
        self.assertNotIn("G_DBUS_DEBUG", environment)
        self.assertNotIn("dummy-password", repr(environment))
        self.assertFalse(Path(environment["GNOME_KEYRING_CONTROL"]).parent.exists())
        ready.assert_called_once_with(environment, daemon)
        application.assert_called_once_with(["fixture-app", "--demo"], env=environment)
        bus.terminate.assert_called_once()
        daemon.terminate.assert_called_once()

    def test_startup_failures_stop_owned_processes(self):
        for failure in ("bus", "password", "unlock", "application"):
            with self.subTest(failure=failure):
                bus, daemon, _popen, application, ready = self.launch_processes()
                if failure == "bus":
                    bus.stdout.readline.return_value = b""
                elif failure == "password":
                    daemon.stdin.write.side_effect = BrokenPipeError()
                elif failure == "unlock":
                    ready.side_effect = RuntimeError("fixture locked")
                else:
                    application.side_effect = OSError("fixture app failure")
                with self.assertRaises((OSError, RuntimeError)):
                    self.module.launch(["fixture-app"], b"dummy-password")
                bus.terminate.assert_called_once()
                if failure != "bus":
                    daemon.terminate.assert_called_once()
                if failure != "application":
                    application.assert_not_called()
        self.assertEqual(list((self.base / "tmp").iterdir()), [])

    def test_locked_collection_never_reports_ready(self):
        for value in ("(<false>,)", "(<true>,)"):
            with self.subTest(value=value):
                daemon = mock.Mock()
                daemon.poll.return_value = None
                replies = [subprocess.CompletedProcess([], 0, "(':1.4',)", ""),
                           subprocess.CompletedProcess([], 0, value, "")]
                with mock.patch.object(self.module.subprocess, "run", side_effect=replies) as run:
                    if value == "(<false>,)":
                        self.module.wait_unlocked({}, daemon)
                    else:
                        with self.assertRaisesRegex(RuntimeError, "解除できません"):
                            self.module.wait_unlocked({}, daemon)
                self.assertIn(":1.4", run.call_args.args[0])

    def test_dead_daemon_and_timeout_fail(self):
        daemon = mock.Mock()
        daemon.poll.return_value = 1
        with self.assertRaisesRegex(RuntimeError, "起動に失敗"):
            self.module.wait_unlocked({}, daemon)
        with mock.patch.object(self.module.time, "monotonic", side_effect=[0, 16]):
            with self.assertRaisesRegex(RuntimeError, "時間内"):
                self.module.wait_unlocked({}, daemon)

    def test_unresponsive_child_is_killed(self):
        process = mock.Mock()
        process.poll.return_value = None
        process.wait.side_effect = [subprocess.TimeoutExpired("fixture", 5), 0]
        self.module.stop(process)
        process.terminate.assert_called_once()
        process.kill.assert_called_once()
