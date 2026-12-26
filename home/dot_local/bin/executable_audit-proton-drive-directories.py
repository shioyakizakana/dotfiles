#!/usr/bin/env python3
"""TOMLを最低限必要な構成として、Driveのフォルダ構造を読み取り専用で監査する。"""

import argparse
import os
from pathlib import Path
import sys
import tomllib


sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from proton_drive_directories import ROOT, SetupError, load_directories, normalized, remote_path, scan_structure


def compare_structure(expected, observed, incomplete):
    result = {"不足": {}, "衝突": {}, "設定外": {}, "未確認": dict(incomplete)}
    status = {}
    failures = {normalized(path) for path in incomplete}
    required = {normalized(path) for path in expected}
    matched = 0
    for path in expected:
        key = normalized(path)
        entries = observed.get(key, [])
        if entries:
            if entries == [(path, "folder")]:
                status[key] = "一致"
                matched += 1
            else:
                status[key] = "衝突"
                actual = ", ".join(f"{remote_path(name)} [{kind}]" for name, kind in entries)
                result["衝突"][path] = f"必要なフォルダと名前・種別・件数が一致しません: {actual}"
            continue
        parts = path.split("/")
        ancestors = ["", *(normalized("/".join(parts[:i])) for i in range(1, len(parts)))]
        if any(parent in failures or status.get(parent) in ("衝突", "未確認") for parent in ancestors):
            status[key] = "未確認"
            result["未確認"][path] = "親の衝突または一覧取得・解析の失敗により確認できません"
        else:
            status[key] = "不足"
            result["不足"][path] = "最低限必要な構成に含まれますが存在しません"
    for key, entries in observed.items():
        if key not in required:
            for path, kind in entries:
                if kind == "folder":
                    result["設定外"][path] = "TOMLにない追加フォルダです。規約違反とは扱いません"
    return matched, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    config_home = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    parser.add_argument("--config", type=Path, default=config_home / "proton-drive/directories.toml",
                        help="最低限必要なフォルダ構成のTOML")
    arguments = parser.parse_args()
    try:
        expected = load_directories(arguments.config.expanduser())
        cli = Path.home() / ".local/bin/proton-drive-ubuntu"
        if not cli.is_file() or not os.access(cli, os.X_OK):
            raise SetupError("~/.local/bin/proton-drive-ubuntuを先に展開してください")
        observed, incomplete = scan_structure(cli)
        matched, result = compare_structure(expected, observed, incomplete)
        for category, paths in result.items():
            for path, reason in sorted(paths.items()):
                print(f"{category}: {remote_path(path)} ({reason})")
        counts = "、".join(f"{category}: {len(paths)}件" for category, paths in result.items())
        print(f"必要フォルダの一致: {matched}件、{counts}")
        print("Driveの作成・削除・移動・改名・共有設定は行っていません")
        if result["未確認"]:
            print("監査は未完了です。未確認の範囲を問題なしとは扱わないでください", file=sys.stderr)
            return 2
        return 1 if result["不足"] or result["衝突"] else 0
    except (OSError, UnicodeError, tomllib.TOMLDecodeError):
        print("設定の読み取りに失敗しました。監査は未完了です", file=sys.stderr)
        return 2
    except SetupError as error:
        print(f"{error}\n監査は未完了です", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("監査を中断しました。未確認の範囲が残っています", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
