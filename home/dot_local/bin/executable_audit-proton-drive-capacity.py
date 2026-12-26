#!/usr/bin/env python3
"""My filesの容量と直下フォルダ別の内訳を、契約使用量と区別して表示する。"""

import argparse
import json
import os
from pathlib import Path
import sys
import unicodedata


sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from proton_drive_directories import ROOT, SetupError, call_cli, list_children, remote_path, report_progress


def read_size(cli, path):
    try:
        data = json.loads(call_cli(cli, "filesystem", "size", path))
    except ValueError:
        raise SetupError("CLIの容量結果がJSONではありません") from None
    if (not isinstance(data, dict)
            or any(type(data.get(key)) is not int or not 0 <= data[key] <= 2**53 - 1
                   for key in ("size", "numberOfDescendants"))):
        raise SetupError("CLIの容量または項目数が不正です。導入版の出力形式を確認してください")
    return data["size"], data["numberOfDescendants"]


def formatted_size(size):
    return f"{size} bytes（{size / 1024**3:.3f} GiB）"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capacity-gib", type=int, default=500,
                        help="契約容量の指定値（GiB）。既定値500。サービスから取得した上限ではありません")
    arguments = parser.parse_args()
    if arguments.capacity_gib <= 0:
        parser.error("契約容量は正の整数で指定してください")
    capacity = arguments.capacity_gib * 1024**3
    processed = 0
    try:
        cli = Path.home() / ".local/bin/proton-drive-ubuntu"
        if not cli.is_file() or not os.access(cli, os.X_OK):
            raise SetupError("~/.local/bin/proton-drive-ubuntuを先に展開してください")
        print(f"契約容量（指定値）: {arguments.capacity_gib} GiB（{capacity} bytes）", flush=True)
        print("契約使用量: 未取得（本コマンドは公式CLIから契約全体の使用量を取得しません）", flush=True)
        print("契約使用率・残容量・70%/80%判定: 算出不可（My filesの容量で代用しません）", flush=True)
        print("Drive全体の使用量: 未取得（集計範囲はMy filesだけです）", flush=True)
        print("容量集計を開始します。待機中も5秒ごとに進捗を表示します。", file=sys.stderr, flush=True)
        with report_progress(lambda: f"容量集計中: 容量取得 {processed}件終了"):
            total, descendants = read_size(cli, ROOT)
            processed += 1
            print(f"My files合計: {formatted_size(total)}、子孫項目数: {descendants}件", flush=True)
            print(f"契約容量に対するMy filesの参考比: {total / capacity * 100:.2f}%（契約使用率ではありません）",
                  flush=True)
            children = list_children(cli, ROOT)
            subtotal = 0
            unknown = 0
            for name, kind in sorted(children.values()):
                if kind != "folder":
                    continue
                label = json.dumps(remote_path(name), ensure_ascii=True)
                try:
                    if (name in (".", "..") or "/" in name or "\\" in name
                            or any(unicodedata.category(char).startswith("C") for char in name)):
                        raise SetupError("安全にパス指定できない名前です")
                    size, _ = read_size(cli, remote_path(name))
                except (SetupError, OSError, UnicodeError):
                    unknown += 1
                    print(f"フォルダ {label}: 未取得（名前・認証・接続・出力形式を確認してください）", flush=True)
                else:
                    subtotal += size
                    print(f"フォルダ {label}: {formatted_size(size)}、契約容量に対する参考比: "
                          f"{size / capacity * 100:.2f}%", flush=True)
                finally:
                    processed += 1
            print(f"取得できたフォルダ内訳合計: {formatted_size(subtotal)}、未取得: {unknown}件", flush=True)
            if not unknown and subtotal <= total:
                print(f"My files合計と内訳合計の差: {formatted_size(total - subtotal)}"
                      "（直下ファイル・一覧にない項目・集計中の変更等を含み得ます）", flush=True)
            elif not unknown:
                unknown += 1
                print("内訳合計がMy files合計を超えています。更新・移動を止めて再確認してください", file=sys.stderr)
        print("容量はCLIのfilesystem sizeによる値で、通常・ゴミ箱内の子孫を含みます。"
              "履歴の算入と契約使用量との一致は未確認です")
        print("Driveの作成・削除・移動・改名・共有設定は行っていません")
        if unknown:
            print("フォルダ別集計は未完了です。未取得を0バイトとは扱わないでください", file=sys.stderr)
            return 2
        return 0
    except (OSError, UnicodeError):
        print("CLIの起動または出力の読み取りに失敗しました。容量集計は未完了です", file=sys.stderr)
        return 2
    except SetupError as error:
        print(f"{error}\n容量集計は未完了です", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("容量集計を中断しました。結果は未完了です", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
