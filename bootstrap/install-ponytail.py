"""固定コミットのPonytailをCodexに登録する。フックの信頼は利用者が判断する。"""

import fcntl
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tomllib

CATALOG = Path(__file__).resolve().with_name("ponytail")
PLUGIN = "ponytail@ponytail"


def check_install(cache, plugin, source):
    versions = list(cache.iterdir()) if cache.exists() else []
    if not versions and plugin is None:
        return False
    if len(versions) != 1 or not plugin or plugin.get("enabled") is not True:
        raise ValueError("既存の版・有効化状態を確認してください。")
    root = versions[0]
    if not (root / ".git").is_dir():
        raise ValueError("既存のプラグインで取得元を確認できません。")

    def git(*args):
        return subprocess.check_output(
            ["git", "--no-optional-locks", "-C", root, "-c", "core.fsmonitor=false", *args],
            text=True,
        ).strip()

    if (git("rev-parse", "HEAD") != source["ref"]
            or git("config", "--local", "--get", "remote.origin.url") != source["url"]
            or git("status", "--porcelain", "--untracked-files=all")):
        raise ValueError("既存のプラグインの版・取得元・作業ツリーが指定内容と異なります。")
    manifest = json.loads((root / ".codex-plugin/plugin.json").read_text())
    if manifest["name"] != "ponytail" or manifest["version"] != root.name:
        raise ValueError("プラグインの名前または版がキャッシュと一致しません。")
    print(f"Ponytail {root.name} ({source['ref'][:12]}) を確認しました。")
    return True


def install(home, catalog):
    manifest = json.loads((catalog / ".agents/plugins/marketplace.json").read_text())
    source = manifest["plugins"][0]["source"]
    if not re.fullmatch(r"[0-9a-f]{40}", source["ref"]):
        raise ValueError("カタログには本体の完全なコミットIDを指定してください。")
    config_file = home / "config.toml"
    cache = home / "plugins/cache/ponytail/ponytail"

    def settings():
        if not config_file.exists():
            return {}
        with config_file.open("rb") as stream:
            return tomllib.load(stream)

    config = settings()
    market = config.get("marketplaces", {}).get("ponytail")
    plugin = config.get("plugins", {}).get(PLUGIN)
    registered = (market or {}).get("source_type"), (market or {}).get("source")
    local_market = registered == ("local", str(catalog))
    upstream = registered == ("git", source["url"])
    if market is not None and not (local_market or upstream):
        raise ValueError("同名の別のマーケットプレイスが登録されています。")
    if market is None and (cache.exists() or plugin is not None):
        raise ValueError("既存のプラグインに対応するマーケットプレイスがありません。")
    if check_install(cache, plugin, source):
        return
    if upstream:
        raise ValueError("手動登録済みの配布元は本体の版を固定しないため、登録内容を確認してください。")
    if market is None:
        subprocess.run(["codex", "plugin", "marketplace", "add", catalog], check=True)
    subprocess.run(["codex", "plugin", "add", PLUGIN], check=True)
    if not check_install(cache, settings().get("plugins", {}).get(PLUGIN), source):
        raise ValueError("導入後のキャッシュと有効化状態を確認できません。")
    print("Codexの /hooks でフックを確認し、信頼するものを選んでください。")


def main():
    for tool in ("git", "node", "codex"):
        if not shutil.which(tool):
            raise ValueError(f"{tool} がPATHにありません。")
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").resolve()
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    lock = os.open(home, os.O_RDONLY)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        install(home, CATALOG)
    finally:
        os.close(lock)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"Ponytailを設定できませんでした: {error}")
