"""手動導入と不完全な導入状態を、既存設定を変更せずに扱えることを確認する。"""

import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
INSTALL = runpy.run_path(str(ROOT / "bootstrap/install-ponytail.py"))["install"]


class PonytailTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        environment = patch.dict(os.environ, {"HOME": str(self.home), "GIT_CONFIG_NOSYSTEM": "1",
                                              "GIT_CONFIG_GLOBAL": os.devnull})
        environment.start()
        self.addCleanup(environment.stop)
        self.catalog = self.home / "catalog"
        self.cache = self.home / "plugins/cache/ponytail/ponytail/5.4.0"
        self.url = "https://example.invalid/ponytail.git"
        self.cache.mkdir(parents=True)
        manifest = self.cache / ".codex-plugin/plugin.json"
        manifest.parent.mkdir()
        manifest.write_text('{"name":"ponytail","version":"5.4.0"}')
        git = ["git", "-C", str(self.cache)]
        subprocess.run([*git, "init", "-q"], check=True)
        subprocess.run([*git, "add", "."], check=True)
        subprocess.run([*git, "-c", "user.name=test", "-c", "user.email=test@example.invalid",
                        "-c", "commit.gpgSign=false", "-c", "core.hooksPath=/dev/null",
                        "commit", "-qm", "fixture"], check=True)
        subprocess.run([*git, "remote", "add", "origin", self.url], check=True)
        ref = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
        catalog_file = self.catalog / ".agents/plugins/marketplace.json"
        catalog_file.parent.mkdir(parents=True)
        catalog_file.write_text(json.dumps({"plugins": [{"source": {"url": self.url, "ref": ref}}]}))
        self.config = self.home / "config.toml"
        self.config.write_text(f'[marketplaces.ponytail]\nsource_type="git"\nsource="{self.url}"\n'
                               '[plugins."ponytail@ponytail"]\nenabled=true\n')

    def test_manual_install_is_preserved(self):
        before = self.config.read_bytes()
        with patch("subprocess.run", wraps=subprocess.run) as calls:
            INSTALL(self.home, self.catalog)
        self.assertTrue(all(call.args[0][0] == "git" for call in calls.call_args_list))
        self.assertEqual(self.config.read_bytes(), before)

    def test_conflicts_stop_before_install(self):
        original = self.config.read_text()
        for config in (original.replace("true", "false"), original.replace(self.url, "other"), ""):
            with self.subTest(config=config):
                self.config.write_text(config)
                with self.assertRaises(ValueError), patch("subprocess.run") as run:
                    INSTALL(self.home, self.catalog)
                run.assert_not_called()
        self.config.write_text(original)
        (self.cache / "extra").touch()
        with self.assertRaises(ValueError):
            INSTALL(self.home, self.catalog)

    def test_different_pinned_commit_stops(self):
        catalog = self.catalog / ".agents/plugins/marketplace.json"
        manifest = json.loads(catalog.read_text())
        manifest["plugins"][0]["source"]["ref"] = "0" * 40
        catalog.write_text(json.dumps(manifest))
        with self.assertRaises(ValueError):
            INSTALL(self.home, self.catalog)

    def test_resume_registered_marketplace_after_interrupted_download(self):
        cached = self.cache.rename(self.home / "fixture")
        self.config.write_text(f'[marketplaces.ponytail]\nsource_type="local"\nsource="{self.catalog}"\n')
        real_run = subprocess.run

        def run(args, **kwargs):
            if args[0] != "codex":
                return real_run(args, **kwargs)
            self.assertEqual(args, ["codex", "plugin", "add", "ponytail@ponytail"])
            cached.rename(self.cache)
            with self.config.open("a") as stream:
                stream.write('[plugins."ponytail@ponytail"]\nenabled=true\n')
            return subprocess.CompletedProcess(args, 0)

        with patch("subprocess.run", side_effect=run):
            INSTALL(self.home, self.catalog)
        self.assertTrue(self.cache.is_dir())
