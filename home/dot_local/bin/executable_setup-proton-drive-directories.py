#!/usr/bin/env python3
"""TOMLの構成に従い、My filesの不足フォルダだけを作成する。Python 3.11以上。"""

import argparse
import os
from pathlib import Path
import sys
import tomllib


sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from proton_drive_directories import ROOT, SetupError, call_cli, list_children, load_directories, normalized


def build_plan(cli, directories):
    listings = {}
    missing = set()
    plan = []
    for path in directories:
        parent, _, name = path.rpartition("/")
        if parent in missing:
            missing.add(path)
            plan.append((path, True))
            continue
        if parent not in listings:
            remote_parent = f"{ROOT}/{parent}" if parent else ROOT
            listings[parent] = list_children(cli, remote_parent)
        existing = listings[parent].get(normalized(name))
        if existing:
            if existing != (name, "folder"):
                raise SetupError(f"同名ファイルまたは名前が衝突する項目があります: {ROOT}/{path}")
            plan.append((path, False))
        else:
            missing.add(path)
            plan.append((path, True))
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    default_config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    parser.add_argument("--config", type=Path, default=default_config / "proton-drive/directories.toml",
                        help="作成対象のTOML設定ファイル")
    parser.add_argument("--apply", action="store_true", help="不足フォルダを実際に作成する")
    arguments = parser.parse_args()
    created = 0
    try:
        directories = load_directories(arguments.config.expanduser())
        cli = Path.home() / ".local/bin/proton-drive-ubuntu"
        if not cli.is_file() or not os.access(cli, os.X_OK):
            raise SetupError("~/.local/bin/proton-drive-ubuntuを先に展開してください")
        plan = build_plan(cli, directories)
        for path, create in plan:
            print(f"{'作成予定' if create else '既存'}: {ROOT}/{path}", flush=True)
        pending = sum(create for _, create in plan)
        print(f"作成予定: {pending}件、既存: {len(plan) - pending}件", flush=True)
        if not arguments.apply:
            print("作成は行っていません。実行する場合は同じ設定で--applyを指定してください")
            return 0
        for path, create in plan:
            if not create:
                continue
            parent, _, name = path.rpartition("/")
            remote_parent = f"{ROOT}/{parent}" if parent else ROOT
            call_cli(cli, "filesystem", "create-folder", remote_parent, name)
            created += 1
            print(f"作成成功: {ROOT}/{path}", flush=True)
        print(f"作成完了: {created}件。既存フォルダは変更していません")
    except (OSError, UnicodeError, tomllib.TOMLDecodeError):
        print(f"設定の読み取りまたはCLIの起動に失敗しました。作成成功: {created}件。"
              "設定・ファイル・実行権限を確認してください", file=sys.stderr)
        return 1
    except SetupError as error:
        print(f"{error}\n作成成功: {created}件。既存データは削除していません。"
              "途中まで作成された可能性があるため、確認後に同じ設定で再実行してください", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("中断しました。作成済みフォルダは残ります。再実行前に状態を確認してください", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
