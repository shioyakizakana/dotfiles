"""隔離したchezmoiソースで環境別の対象とTermuxのパスを再現する。"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import tomllib
import unittest

from mise_config import load_mise_config


ROOT = Path(__file__).resolve().parents[1]
CHEZMOI = shutil.which("chezmoi")
GIT_PROMPTS = [
    "--promptString", "Git user.name=Example User",
    "--promptString", "Git user.email=user@example.invalid",
    "--promptString", "Git user.signingkey=TEST_SIGNING_KEY_ID",
]
GIT_DATA = {
    "gitUserName": "Example User",
    "gitUserEmail": "user@example.invalid",
    "gitSigningKey": "TEST_SIGNING_KEY_ID",
}


@unittest.skipUnless(CHEZMOI, "chezmoiが必要です")
class EnvironmentPolicyTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="chezmoi environment ")
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name)
        self.source = self.base / "source"
        self.source.mkdir()
        shutil.copyfile(ROOT / "home/.chezmoiignore", self.source / ".chezmoiignore")
        scripts = self.source / ".chezmoiscripts"
        scripts.mkdir()
        for name in ("apt", "brew", "mise"):
            # managedはスクリプトを実行しない。実スクリプトは持ち込まない。
            suffix = ".sh.tmpl" if name == "apt" else ".sh"
            (scripts / f"run_after_install-{name}{suffix}").write_text(
                "#!/usr/bin/env bash\nexit 99\n"
            )
        (scripts / "run_after_install-termux-font.py.tmpl").write_text("raise SystemExit(99)\n")
        (scripts / "run_after_install-termux-tideftp.py.tmpl").write_text("raise SystemExit(99)\n")
        tideftp = self.source / "dot_local/bin/executable_tideftp-keyring.tmpl"
        tideftp.parent.mkdir(parents=True)
        tideftp.write_text("raise SystemExit(99)\n")
        for name in ("termux", "proot"):
            shutil.copyfile(ROOT / f"home/dot_local/bin/symlink_tideftp-{name}",
                            tideftp.with_name(f"symlink_tideftp-{name}"))
        tideftp.with_name("executable_install-termux-tideftp.tmpl").write_text("raise SystemExit(99)\n")
        tideftp.with_name("executable_tideftp").write_text("fixture binary; must not execute\n")
        shutil.copyfile(ROOT / "home/dot_local/bin/executable_proton-drive-ubuntu",
                        tideftp.with_name("executable_proton-drive-ubuntu"))
        shutil.copyfile(ROOT / "home/dot_local/bin/executable_setup-proton-drive-directories.py",
                        tideftp.with_name("executable_setup-proton-drive-directories.py"))
        shutil.copyfile(ROOT / "home/dot_local/bin/executable_audit-proton-drive-directories.py",
                        tideftp.with_name("executable_audit-proton-drive-directories.py"))
        shared_drive = self.source / "dot_local/lib/proton_drive_directories.py"
        shared_drive.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / "home/dot_local/lib/proton_drive_directories.py", shared_drive)
        shutil.copyfile(ROOT / "home/dot_local/bin/executable_audit-proton-drive-names.py",
                        tideftp.with_name("executable_audit-proton-drive-names.py"))
        shutil.copyfile(ROOT / "home/dot_local/bin/executable_audit-proton-drive-capacity.py",
                        tideftp.with_name("executable_audit-proton-drive-capacity.py"))
        drive = self.source / "dot_config/proton-drive/directories.toml"
        drive.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / "home/dot_config/proton-drive/directories.toml", drive)
        shutil.copyfile(ROOT / "home/dot_config/proton-drive/naming.toml", drive.with_name("naming.toml"))
        mise = self.source / "dot_config/mise/config.toml.tmpl"
        mise.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / "home/dot_config/mise/config.toml.tmpl", mise)
        self.prefix = self.base / "data/data/com.termux/files/usr"
        (self.prefix / "bin").mkdir(parents=True)
        self.environment = {
            "HOME": str(self.base / "home"),
            "PATH": str(self.prefix / "bin"),
            # prootに引き継がれたPREFIXでもAndroidとは限らない。
            "PREFIX": str(self.prefix),
        }
        self.config = self.base / "config.json"

    def run_chezmoi(self, arguments, flags=None, os_name="linux", text=None):
        self.config.write_text(json.dumps({"data": flags or {}}))
        return subprocess.run(
            [
                CHEZMOI,
                "--config", str(self.config),
                "--source", str(self.source),
                "--destination", str(self.base / "home"),
                "--cache", str(self.base / "cache"),
                "--persistent-state", str(self.base / "state.db"),
                "--refresh-externals=never", "--no-tty",
                "--override-data", json.dumps(
                    {"chezmoi": {"os": os_name, "arch": "arm64"}}
                ),
                *arguments,
            ],
            input=text,
            capture_output=True,
            text=True,
            env=self.environment,
            timeout=10,
        )

    def managed(self, flags, os_name="linux"):
        result = self.run_chezmoi(
            ["managed", "--path-style=source-relative"], flags, os_name
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return set(result.stdout.splitlines())

    def installer_names(self, entries):
        entries = {entry.removesuffix(".tmpl") for entry in entries}
        return {
            name for name in ("apt", "brew", "mise")
            if f".chezmoiscripts/run_after_install-{name}.sh" in entries
        }

    def test_supported_ubuntu_environments_keep_all_installers(self):
        for flag in ("nativeUbuntu", "wslUbuntu", "qemuUbuntu"):
            with self.subTest(flag=flag):
                entries = self.managed({flag: True})
                self.assertEqual(self.installer_names(entries), {"apt", "brew", "mise"})
                self.assertIn("dot_config/mise/config.toml.tmpl", entries)
        entries = self.managed({"qemuUbuntu": True}, "android")
        self.assertEqual(self.installer_names(entries), {"apt", "brew", "mise"})

    def test_proot_keeps_apt_and_mise_with_inherited_termux_prefix(self):
        for os_name in ("linux", "android"):
            with self.subTest(os_name=os_name):
                entries = self.managed({"prootUbuntu": True}, os_name)
                self.assertEqual(self.installer_names(entries), {"apt", "mise"})
                self.assertIn("dot_config/mise/config.toml.tmpl", entries)

    def test_termux_excludes_ubuntu_installers_and_mise_configuration(self):
        for os_name in ("linux", "android"):
            with self.subTest(os_name=os_name):
                entries = self.managed({"termux": True}, os_name)
                self.assertEqual(self.installer_names(entries), set())
                self.assertNotIn("dot_config/mise/config.toml.tmpl", entries)

    def test_termux_helpers_are_only_managed_for_termux_flag(self):
        for flags in ({"termux": True}, {"termux": True, "nativeUbuntu": True},
                      {"prootUbuntu": True}, {"qemuUbuntu": True},
                      {"nativeUbuntu": True}, {"wslUbuntu": True}, {}):
            for os_name in ("linux", "android"):
                with self.subTest(flags=flags, os_name=os_name):
                    entries = self.managed(flags, os_name)
                    self.assertEqual(
                        ".chezmoiscripts/run_after_install-termux-font.py.tmpl" in entries,
                        flags.get("termux", False),
                    )
                    self.assertEqual(
                        ".chezmoiscripts/run_after_install-termux-tideftp.py.tmpl" in entries,
                        flags.get("termux", False),
                    )
                    self.assertEqual(
                        "dot_local/bin/symlink_tideftp-termux" in entries,
                        flags.get("termux", False),
                    )
                    self.assertEqual(
                        "dot_local/bin/executable_install-termux-tideftp.tmpl" in entries,
                        flags.get("termux", False),
                    )
                    self.assertNotIn("dot_local/bin/executable_tideftp", entries)

    def test_proot_keyring_commands_follow_environment_flags(self):
        for name in ("termux", "proot"):
            self.assertEqual((ROOT / f"home/dot_local/bin/symlink_tideftp-{name}").read_text().strip(),
                             "tideftp-keyring")
        for flags in ({"prootUbuntu": True}, {"termux": True},
                      {"termux": True, "prootUbuntu": True}, {"nativeUbuntu": True},
                      {"wslUbuntu": True}, {"qemuUbuntu": True}, {}):
            for os_name in ("linux", "android"):
                with self.subTest(flags=flags, os_name=os_name):
                    entries = self.managed(flags, os_name)
                    proot = flags.get("prootUbuntu", False) and not flags.get("termux", False)
                    shared = proot or flags.get("termux", False)
                    self.assertEqual("dot_local/bin/executable_tideftp-keyring.tmpl" in entries, shared)
                    self.assertEqual("dot_local/bin/symlink_tideftp-proot" in entries, proot)
                    self.assertEqual("dot_local/bin/executable_proton-drive-ubuntu" in entries, proot)
                    self.assertEqual("dot_local/bin/executable_setup-proton-drive-directories.py" in entries, proot)
                    self.assertEqual("dot_local/bin/executable_audit-proton-drive-directories.py" in entries, proot)
                    self.assertEqual("dot_local/bin/executable_audit-proton-drive-names.py" in entries, proot)
                    self.assertEqual("dot_local/bin/executable_audit-proton-drive-capacity.py" in entries, proot)
                    self.assertEqual("dot_config/proton-drive/naming.toml" in entries, proot)
                    self.assertEqual("dot_local/lib/proton_drive_directories.py" in entries, proot)
                    self.assertEqual("dot_config/proton-drive/directories.toml" in entries, proot)
        for os_name in ("darwin", "windows"):
            entries = self.managed({"prootUbuntu": True}, os_name)
            self.assertNotIn("dot_local/bin/symlink_tideftp-proot", entries)
            self.assertNotIn("dot_local/bin/executable_proton-drive-ubuntu", entries)
            self.assertNotIn("dot_local/bin/executable_setup-proton-drive-directories.py", entries)
            self.assertNotIn("dot_local/bin/executable_audit-proton-drive-directories.py", entries)
            self.assertNotIn("dot_local/bin/executable_audit-proton-drive-names.py", entries)
            self.assertNotIn("dot_local/bin/executable_audit-proton-drive-capacity.py", entries)
            self.assertNotIn("dot_config/proton-drive/naming.toml", entries)
            self.assertNotIn("dot_local/lib/proton_drive_directories.py", entries)
            self.assertNotIn("dot_config/proton-drive/directories.toml", entries)
            self.assertNotIn("dot_local/bin/executable_tideftp-keyring.tmpl", entries)

    def test_proot_keyring_uses_ubuntu_binaries_with_inherited_prefix(self):
        template = (ROOT / "home/dot_local/bin/executable_tideftp-keyring.tmpl").read_text()
        for termux, os_name in ((False, "linux"), (False, "android"), (True, "android")):
            with self.subTest(termux=termux, os_name=os_name):
                result = self.run_chezmoi(["execute-template"], {"prootUbuntu": True, "termux": termux},
                                         os_name, template)
                self.assertEqual(result.returncode, 0, result.stderr)
                namespace = {"__name__": "fixture"}
                exec(compile(result.stdout, "tideftp-keyring", "exec"), namespace)
                self.assertEqual(namespace["TOOLS_BIN"], self.prefix / "bin" if termux else Path("/usr/bin"))

    def test_termux_python_shebang_uses_prefix_env(self):
        for name in ("home/.chezmoiscripts/run_after_install-termux-font.py.tmpl",
                     "home/.chezmoiscripts/run_after_install-termux-tideftp.py.tmpl",
                     "home/dot_local/bin/executable_install-termux-tideftp.tmpl",
                     "home/dot_local/bin/executable_tideftp-keyring.tmpl"):
            template = (ROOT / name).read_text()
            for os_name in ("linux", "android"):
                with self.subTest(name=name, os_name=os_name):
                    result = self.run_chezmoi(["execute-template"], {"termux": True}, os_name, template)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout.splitlines()[0], f"#!{self.prefix}/bin/env python3")
                    compile(result.stdout, name, "exec")
            for prefix in ("", "relative/path"):
                with self.subTest(name=name, prefix=prefix):
                    original = self.environment["PREFIX"]
                    self.environment["PREFIX"] = prefix
                    try:
                        result = self.run_chezmoi(["execute-template"], {"termux": True}, "android", template)
                    finally:
                        self.environment["PREFIX"] = original
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("PREFIXには絶対パス", result.stderr)

    def test_mise_npm_settings_are_only_added_for_proot(self):
        default = load_mise_config()
        self.assertNotIn("npm", default["settings"])
        for flag in ("nativeUbuntu", "wslUbuntu", "qemuUbuntu", "prootUbuntu"):
            for os_name in ("linux", "android"):
                with self.subTest(flag=flag, os_name=os_name):
                    result = self.run_chezmoi(
                        ["execute-template"], {flag: True}, os_name,
                        (ROOT / "home/dot_config/mise/config.toml.tmpl").read_text(),
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    config = tomllib.loads(result.stdout)
                    settings = dict(default["settings"])
                    if flag == "prootUbuntu":
                        settings["npm"] = {"package_manager": "npm", "shell_out": True}
                    self.assertEqual(config["settings"], settings)
                    self.assertEqual(
                        {name: config["tools"][name] for name in default["tools"]},
                        default["tools"],
                    )

    def test_tideftp_uses_linux_releases_only_in_ubuntu_environments(self):
        for flags in ({"nativeUbuntu": True}, {"wslUbuntu": True}, {"qemuUbuntu": True},
                      {"prootUbuntu": True}, {"termux": True},
                      {"termux": True, "prootUbuntu": True}, {}):
            with self.subTest(flags=flags):
                tools = load_mise_config(flags)["tools"]
                enabled = bool(flags) and not flags.get("termux", False)
                self.assertEqual("github:allisonhere/TideFTP" in tools, enabled)
                if enabled:
                    self.assertEqual(tools["github:allisonhere/TideFTP"], {
                        "version": "latest", "rename_exe": "tideftp", "os": ["linux"],
                        "platforms": {
                            "linux-arm64": {"asset_pattern": "tideftp-linux-aarch64.tar.gz"},
                            "linux-x64": {"asset_pattern": "tideftp-linux-x86_64.tar.gz"},
                        },
                    })

    def test_mise_release_delays(self):
        for flags in ({}, {"prootUbuntu": True}, {"nativeUbuntu": True}):
            with self.subTest(flags=flags):
                config = load_mise_config(flags)
                self.assertEqual(config["settings"]["minimum_release_age"], "24h")
                tools = config["tools"]
                expected = {name for name in tools if name.startswith("npm:")} | {"node", "npm", "pnpm", "bun"}
                delays = {
                    name: options["minimum_release_age"]
                    for name, options in tools.items()
                    if isinstance(options, dict) and "minimum_release_age" in options
                }
                self.assertEqual(delays, dict.fromkeys(expected, "3d"))
                for name in expected:
                    self.assertEqual(tools[name]["version"], "latest")

    def test_cli_tools_and_tldr_provider_follow_environment_policy(self):
        common = {
            "sd", "jnv", "cargo:du-dust", "xh", "doggo", "github:tldr-pages/tlrc",
            "github:sharkdp/hyperfine", "cargo:navi", "github:abhinav/git-spice",
            "aqua:noborus/ov", "aqua:walles/moor", "glow", "npm:@mermaid-js/mermaid-cli", "npm:opensrc",
        }
        restricted = {
            "btop", "duf", "github:dalance/procs", "aqua:fujiapple852/trippy",
            "npm:@playwright/cli",
        }
        for flags, enabled in (
            ({"nativeUbuntu": True}, True),
            ({"wslUbuntu": True}, True),
            ({"qemuUbuntu": True}, True),
            ({"prootUbuntu": True}, False),
            ({"termux": True}, False),
            ({"nativeUbuntu": True, "termux": True}, False),
            ({"nativeUbuntu": True, "prootUbuntu": True}, False),
            ({}, False),
        ):
            for os_name in ("linux", "android"):
                with self.subTest(flags=flags, os_name=os_name):
                    result = self.run_chezmoi(
                        ["execute-template"], flags, os_name,
                        (ROOT / "home/dot_config/mise/config.toml.tmpl").read_text(),
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    tools = tomllib.loads(result.stdout)["tools"]
                    self.assertTrue(common <= tools.keys())
                    self.assertNotIn("tealdeer", tools)
                    self.assertEqual(restricted & tools.keys(), restricted if enabled else set())
                    for name in ("cargo:worktrunk", "github:asheshgoplani/agent-deck"):
                        self.assertEqual(tools[name], {"version": "latest", "os": ["linux"]})

    def test_yazi_svg_uses_magick_only_on_termux_and_preserves_git_fetchers(self):
        template = (ROOT / "home/dot_config/yazi/yazi.toml.tmpl").read_text()
        for flags in ({"termux": True}, {"prootUbuntu": True}, {}):
            with self.subTest(flags=flags):
                result = self.run_chezmoi(["execute-template"], flags, "android", template)
                self.assertEqual(result.returncode, 0, result.stderr)
                plugin = tomllib.loads(result.stdout)["plugin"]
                self.assertEqual(plugin["prepend_fetchers"], [
                    {"group": "git", "url": "*", "run": "git"},
                    {"group": "git", "url": "*/", "run": "git"},
                ])
                svg = [{"mime": "image/svg+xml", "run": "magick"}] if flags.get("termux") else []
                self.assertEqual(plugin.get("prepend_previewers", []), svg)
                self.assertEqual(plugin.get("prepend_preloaders", []), svg)

    def test_yazi_manifest_is_managed_without_public_or_private_package_bodies(self):
        yazi = self.source / "dot_config/yazi"
        yazi.mkdir(parents=True)
        shutil.copyfile(ROOT / "home/dot_config/yazi/package.toml", yazi / "package.toml")
        for name in ("plugins/git.yazi/main.lua", "plugins/bunny-private.yazi/main.lua",
                     "flavors/catppuccin-mocha.yazi/flavor.toml"):
            path = yazi / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("dummy\n")
        for flags, os_name in (({"nativeUbuntu": True}, "linux"),
                               ({"wslUbuntu": True}, "linux"),
                               ({"prootUbuntu": True}, "android"),
                               ({"termux": True}, "android"), ({}, "linux")):
            with self.subTest(flags=flags, os_name=os_name):
                entries = self.managed(flags, os_name)
                self.assertIn("dot_config/yazi/package.toml", entries)
                self.assertFalse(any(entry.startswith(("dot_config/yazi/plugins/",
                                                       "dot_config/yazi/flavors/"))
                                     for entry in entries))

    def test_unknown_environment_excludes_installers(self):
        entries = self.managed({})
        self.assertEqual(self.installer_names(entries), set())

    def test_source_local_rules_are_not_deployed_but_shared_rules_are(self):
        shutil.copyfile(ROOT / "home/AGENTS.md", self.source / "AGENTS.md")
        shared = self.source / "dot_config/ai-agents/AGENTS.md"
        shared.parent.mkdir(parents=True)
        shared.write_text("shared instruction fixture\n")
        for flags in ({"termux": True}, {"prootUbuntu": True}, {"nativeUbuntu": True}):
            with self.subTest(flags=flags):
                entries = self.managed(flags)
                self.assertNotIn("AGENTS.md", entries)
                self.assertIn("dot_config/ai-agents/AGENTS.md", entries)

    def test_android_without_guest_flag_excludes_ubuntu_installers(self):
        entries = self.managed({"nativeUbuntu": True}, "android")
        self.assertEqual(self.installer_names(entries), set())

    def test_termux_flag_overrides_conflicting_ubuntu_flag(self):
        entries = self.managed({"termux": True, "nativeUbuntu": True})
        self.assertEqual(self.installer_names(entries), set())

    def test_non_linux_os_does_not_run_ubuntu_installers(self):
        entries = self.managed({"nativeUbuntu": True}, "darwin")
        self.assertEqual(self.installer_names(entries), set())

    def test_project_skills_stay_in_repository_while_common_skills_are_managed(self):
        checkout = self.base / "checkout"
        checkout.mkdir()
        self.source.rename(checkout / "home")
        self.source = checkout
        shutil.copyfile(ROOT / ".chezmoiroot", checkout / ".chezmoiroot")
        shutil.copytree(ROOT / ".agents/skills", checkout / ".agents/skills")
        common = checkout / "home/dot_agents/skills/common-fixture/SKILL.md"
        common.parent.mkdir(parents=True)
        common.write_text("common skill fixture\n")

        result = self.run_chezmoi(["managed", "--path-style=absolute"])
        self.assertEqual(result.returncode, 0, result.stderr)
        targets = set(result.stdout.splitlines())
        destination = self.base / "home/.agents/skills"
        self.assertIn(str(destination / "common-fixture/SKILL.md"), targets)
        for skill in (ROOT / ".agents/skills").iterdir():
            with self.subTest(skill=skill.name):
                self.assertFalse(any(
                    path == str(destination / skill.name)
                    or path.startswith(str(destination / skill.name) + "/")
                    for path in targets
                ))

    def test_visual_explainer_link_requires_installed_skill(self):
        source = self.source / "dot_agents/skills/symlink_visual-explainer.tmpl"
        source.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / "home" / source.relative_to(self.source), source)
        home = self.base / "home"
        link = home / ".agents/skills/visual-explainer"
        skill = home / ".local/share/agent-skills/visual-explainer"
        before = self.run_chezmoi(["managed", "--path-style=absolute"])
        self.assertEqual(before.returncode, 0, before.stderr)
        self.assertNotIn(str(link), before.stdout.splitlines())

        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("visual-explainer fixture\n")
        after = self.run_chezmoi(["managed", "--path-style=absolute"])
        self.assertEqual(after.returncode, 0, after.stderr)
        self.assertIn(str(link), after.stdout.splitlines())
        target = self.run_chezmoi(["execute-template"], text=source.read_text())
        self.assertEqual(target.returncode, 0, target.stderr)
        self.assertEqual(target.stdout, str(skill))

    def test_shared_shell_configuration_is_managed_across_environments(self):
        for source, destination in (
            ("dot_config/shell/env.sh.tmpl", "dot_config/shell/env.sh.tmpl"),
            ("dot_local/bin/executable_update_apps.tmpl", "dot_local/bin/executable_update_apps.tmpl"),
            ("dot_config/shell/aliases.sh", "dot_config/shell/aliases.sh"),
            ("dot_bashrc", "dot_bashrc"),
            ("dot_bash_aliases", "dot_bash_aliases"),
            ("dot_zshrc.tmpl", "dot_zshrc.tmpl"),
            ("dot_zsh/path.zsh", "dot_zsh/path.zsh"),
            ("dot_zsh/alias.zsh", "dot_zsh/alias.zsh"),
        ):
            target = self.source / destination
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / "home" / source, target)
        expected = {
            ".config/shell/env.sh", ".config/shell/aliases.sh", ".bashrc",
            ".bash_aliases", ".zshrc", ".zsh/path.zsh", ".zsh/alias.zsh", ".local/bin/update_apps",
        }
        for flag, os_name in (
            ("termux", "linux"), ("termux", "android"),
            ("prootUbuntu", "linux"), ("prootUbuntu", "android"),
            ("nativeUbuntu", "linux"), ("wslUbuntu", "linux"),
            ("qemuUbuntu", "linux"), ("qemuUbuntu", "android"),
        ):
            with self.subTest(flag=flag, os_name=os_name):
                result = self.run_chezmoi(
                    ["managed", "--path-style=absolute"],
                    {"prootUbuntu": False, flag: True}, os_name,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                targets = set(result.stdout.splitlines())
                self.assertTrue({str(self.base / "home" / path) for path in expected} <= targets)

    def test_init_discovers_config_template_below_chezmoiroot(self):
        checkout = self.base / "init-checkout"
        (checkout / "home").mkdir(parents=True)
        shutil.copyfile(ROOT / ".chezmoiroot", checkout / ".chezmoiroot")
        # 実際の配置を保ち、外部取得設定・実スクリプト・秘密情報は持ち込まない。
        for relative in (".chezmoi.toml.tmpl", "home/.chezmoi.toml.tmpl"):
            if (ROOT / relative).exists():
                shutil.copyfile(ROOT / relative, checkout / relative)
        destination = self.base / "init-home"
        destination.mkdir()
        config = self.base / "init-config/chezmoi.toml"
        result = subprocess.run(
            [CHEZMOI, "--source", str(checkout),
             "--destination", str(destination), "--config", str(config),
             "--cache", str(self.base / "init-cache"),
             "--persistent-state", str(self.base / "init-state.db"),
             "--refresh-externals=never", "--no-tty", "--use-builtin-git=true",
             "init", "--apply=false", "--data=false", *GIT_PROMPTS,
             "--promptString", "Machine type (personal/work)=personal",
             "--promptString", "Execute Linux Environment (native-ubuntu/wsl-ubuntu/qemu-ubuntu/proot-ubuntu/termux)=termux",
             "--promptString", "Execute Linux Environment (termux/qemu-ubuntu/proot-ubuntu)=termux"],
            env={"HOME": str(destination), "PATH": str(self.prefix / "bin"),
                 "XDG_CONFIG_HOME": str(self.base / "init-config"),
                 "XDG_CACHE_HOME": str(self.base / "init-cache"),
                 "XDG_DATA_HOME": str(self.base / "init-data")},
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(config.is_file(), "initが設定テンプレートを発見できていません")
        generated = tomllib.loads(config.read_text())
        self.assertTrue(generated["data"]["termux"])
        for key, value in GIT_DATA.items():
            self.assertEqual(generated["data"][key], value)
        self.assertEqual(generated["data"]["protonPassProvider"], "env")
        self.assertEqual(generated["protonPass"]["command"],
                         str(destination / ".local/bin/proton-pass"))
        self.assertEqual(list(destination.iterdir()), [])

    def test_init_data_selects_termux_and_proot_policies(self):
        for linux_env, os_name, expected in (
            ("termux", "linux", set()),
            ("termux", "android", set()),
            ("proot-ubuntu", "linux", {"apt", "mise"}),
            ("proot-ubuntu", "android", {"apt", "mise"}),
        ):
            with self.subTest(linux_env=linux_env, os_name=os_name):
                prompt = (
                    "Execute Linux Environment (native-ubuntu/wsl-ubuntu/qemu-ubuntu/proot-ubuntu/termux)"
                    if os_name == "linux"
                    else "Execute Linux Environment (termux/qemu-ubuntu/proot-ubuntu)"
                )
                result = self.run_chezmoi(
                    [
                        "execute-template", "--init", *GIT_PROMPTS,
                        "--promptString", "Machine type (personal/work)=personal",
                        "--promptString", f"{prompt}={linux_env}",
                    ],
                    os_name=os_name,
                    text=(ROOT / "home/.chezmoi.toml.tmpl").read_text(),
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                data = tomllib.loads(result.stdout)["data"]
                self.assertEqual(data["protonPassProvider"], "env")
                self.assertEqual(data["termux"], linux_env == "termux")
                self.assertEqual(data["prootUbuntu"], linux_env == "proot-ubuntu")
                entries = self.managed(data, os_name)
                self.assertEqual(self.installer_names(entries), expected)

    def render_init(self, linux_env, provider="env", flags=None):
        return self.run_chezmoi(
            ["execute-template", "--init", *GIT_PROMPTS,
             "--promptString", "Machine type (personal/work)=personal",
             "--promptString",
             "Execute Linux Environment (native-ubuntu/wsl-ubuntu/qemu-ubuntu/proot-ubuntu/termux)=" + linux_env,
             "--promptString", "Proton Pass provider (env/keyring)=" + provider],
            flags=flags, text=(ROOT / "home/.chezmoi.toml.tmpl").read_text(),
        )

    def test_ubuntu_init_accepts_both_providers(self):
        for linux_env in ("native-ubuntu", "wsl-ubuntu", "qemu-ubuntu"):
            for provider in ("env", "keyring"):
                with self.subTest(linux_env=linux_env, provider=provider):
                    result = self.render_init(linux_env, provider)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(tomllib.loads(result.stdout)["data"]["protonPassProvider"], provider)

    def test_reinit_preserves_git_values_instead_of_prompt_answers(self):
        saved = {
            "gitUserName": 'Example "User" \\ 研究',
            "gitUserEmail": "saved@example.invalid",
            "gitSigningKey": "SAVED_KEY_ID!",
        }
        result = self.render_init("proot-ubuntu", flags=saved)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = tomllib.loads(result.stdout)["data"]
        for key, value in saved.items():
            self.assertEqual(data[key], value)

    def test_init_rejects_empty_and_control_characters_in_git_values(self):
        for key in GIT_DATA:
            for value in ("", "  ", "value\n[user]", "value\tother"):
                with self.subTest(key=key, value=value):
                    result = self.render_init("proot-ubuntu", flags={**GIT_DATA, key: value})
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(key, result.stderr)

    def test_git_config_uses_local_values_without_proton_pass(self):
        for name in ("pass-cli", "proton-pass"):
            command = self.prefix / "bin" / name
            command.write_text("#!/bin/sh\nexit 99\n")
            command.chmod(0o755)
        values = {**GIT_DATA, "gitUserName": 'Example "User" \\ 研究'}
        result = self.run_chezmoi(
            ["execute-template"], values, text=(ROOT / "home/dot_gitconfig.tmpl").read_text(),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        config = self.base / "gitconfig"
        config.write_text(result.stdout)
        expected_settings = {
            "user.name": values["gitUserName"],
            "user.email": values["gitUserEmail"],
            "user.signingkey": values["gitSigningKey"],
            "commit.template": "~/.config/git/commit-message.txt",
        }
        self.assertTrue((ROOT / "home/dot_config/git/commit-message.txt").is_file())
        for key, expected in expected_settings.items():
            read = subprocess.run(
                [shutil.which("git"), "config", "--file", str(config), "--get", key],
                env=self.environment, capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(read.returncode, 0, read.stderr)
            self.assertEqual(read.stdout.rstrip("\n"), expected)

    def test_ghq_prefers_new_root_and_preserves_existing_legacy_root(self):
        home = self.base / "home"
        old = home / "repo"
        new = home / "00-mydev/repo"
        template = (ROOT / "home/dot_gitconfig.tmpl").read_text()
        config = self.base / "gitconfig"
        for case, expected in (
            ("fresh", ["~/00-mydev/repo"]),
            ("legacy", ["~/repo"]),
            ("both", ["~/00-mydev/repo", "~/repo"]),
            ("new", ["~/00-mydev/repo"]),
        ):
            with self.subTest(case=case):
                if case == "legacy":
                    old.mkdir(parents=True)
                if case == "both":
                    new.mkdir(parents=True)
                if case == "new":
                    old.rmdir()
                result = self.run_chezmoi(["execute-template"], GIT_DATA, text=template)
                self.assertEqual(result.returncode, 0, result.stderr)
                config.write_text(result.stdout)
                roots = subprocess.run(
                    [shutil.which("git"), "config", "--file", str(config), "--get-all", "ghq.root"],
                    env=self.environment, capture_output=True, text=True, timeout=10,
                )
                self.assertEqual(roots.returncode, 0, roots.stderr)
                self.assertEqual(roots.stdout.splitlines(), expected)

    def test_git_config_rejects_missing_or_invalid_local_values(self):
        cases = [({}, "gitUserName")]
        for key in GIT_DATA:
            for value in ("", "value\n[user]", 123):
                cases.append(({**GIT_DATA, key: value}, key))
        for values, key in cases:
            with self.subTest(values=values):
                result = self.run_chezmoi(
                    ["execute-template"], values, text=(ROOT / "home/dot_gitconfig.tmpl").read_text(),
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(key, result.stderr)

    def test_init_rejects_invalid_provider(self):
        result = self.render_init("native-ubuntu", "invalid")
        self.assertNotEqual(result.returncode, 0)

    def test_reinit_retains_environment_and_provider(self):
        result = self.render_init("native-ubuntu", "keyring", {
            "linuxEnv": True, "wslUbuntu": True, "protonPassProvider": "env",
        })
        self.assertEqual(result.returncode, 0, result.stderr)
        data = tomllib.loads(result.stdout)["data"]
        self.assertTrue(data["wslUbuntu"])
        self.assertEqual(data["protonPassProvider"], "env")

    def test_first_init_uses_wrapper_destination_without_path_entry(self):
        result = self.render_init("termux")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(tomllib.loads(result.stdout)["protonPass"]["command"],
                         str(self.base / "home/.local/bin/proton-pass"))

    def test_init_keeps_managed_wrapper_destination_with_other_wrapper_on_path(self):
        wrapper = self.prefix / "bin/proton-pass"
        wrapper.write_text("not executed: foreign wrapper\n")
        wrapper.chmod(0o755)
        self.test_first_init_uses_wrapper_destination_without_path_entry()

    def test_reinit_termux_flag_takes_priority(self):
        result = self.render_init("wsl-ubuntu", "keyring", {
            "linuxEnv": True, "wslUbuntu": True, "termux": True,
        })
        self.assertEqual(result.returncode, 0, result.stderr)
        data = tomllib.loads(result.stdout)["data"]
        self.assertTrue(data["termux"])
        self.assertFalse(data["wslUbuntu"])
        self.assertEqual(data["protonPassProvider"], "env")

    def render_tmux(self, flags=None, os_name="linux"):
        source = ROOT / "home/dot_config/tmux/tmux.conf.tmpl"
        if not source.exists():
            source = ROOT / "home/dot_config/tmux/tmux.conf"
        result = self.run_chezmoi(
            ["execute-template"], flags, os_name, source.read_text()
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_termux_tmux_uses_zsh_from_prefix_without_system_bin(self):
        zsh = self.prefix / "bin/zsh"
        zsh.write_text("not executed: zsh fixture\n")
        zsh.chmod(0o755)
        rendered = self.render_tmux({"termux": True}, "android")
        self.assertIn(f'set-option -g default-shell "{zsh}"', rendered)
        self.assertNotIn("default-shell /bin/zsh", rendered)

    def test_tmux_keeps_default_shell_when_zsh_is_missing(self):
        rendered = self.render_tmux({"termux": True}, "android")
        self.assertNotIn("set-option -g default-shell", rendered)

    def test_tmux_optional_bindings_follow_available_helper_commands(self):
        helpers = {"m": "tmux-session-manager", "M": "tmux-move-window", "w": "tmux-ghq"}
        for flags, os_name in (({"termux": True}, "android"), ({"prootUbuntu": True}, "linux")):
            with self.subTest(flags=flags):
                rendered = self.render_tmux(flags, os_name)
                for key in helpers:
                    self.assertNotIn(f"bind-key {key} ", rendered)
                for key, helper in helpers.items():
                    path = self.prefix / "bin" / helper
                    # lookPathで存在のみ確認し、補助コマンドを実行しない。
                    path.write_text("not executed: helper fixture\n")
                    path.chmod(0o755)
                    rendered = self.render_tmux(flags, os_name)
                    self.assertIn(f"bind-key {key} ", rendered)
                    self.assertIn(helper, rendered)
                for helper in helpers.values():
                    (self.prefix / "bin" / helper).unlink()


if __name__ == "__main__":
    unittest.main()
