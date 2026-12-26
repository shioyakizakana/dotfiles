"""Proton Driveの構成設定とCLI一覧取得を共有する。"""

from collections import defaultdict, deque
from contextlib import contextmanager
import json
import re
import subprocess
import sys
import threading
import time
import tomllib
import unicodedata


ROOT = "/my-files"
AUDIT_PROGRESS_INTERVAL = 5
WINDOWS_FORBIDDEN = re.compile(r'[\\/:*?"<>|]')
WINDOWS_RESERVED = re.compile(r"CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³]", re.IGNORECASE)


class SetupError(Exception):
    pass


def normalized(name):
    return unicodedata.normalize("NFC", name).casefold()


def load_directories(path):
    with path.open("rb") as stream:
        config = tomllib.load(stream)
    if set(config) != {"drive", "directories"} or config.get("drive") != {"root": ROOT}:
        raise SetupError("設定にはdrive.root = \"/my-files\"とdirectoriesテーブルを指定してください")
    groups = config["directories"]
    if not isinstance(groups, dict) or not groups:
        raise SetupError("directoriesテーブルには1件以上のフォルダを指定してください")
    directories = []
    def collect(table, parent=""):
        for name, children in table.items():
            if "/" in name or not isinstance(children, (list, dict)):
                raise SetupError("directoriesの各キーは直下の名前、値は相対パスの配列かテーブルにしてください")
            directory = f"{parent}/{name}" if parent else name
            if not name:
                raise SetupError("ディレクトリには空でない名前を指定してください")
            directories.append(directory)
            if isinstance(children, dict):
                collect(children, directory)
            else:
                for child in children:
                    if not isinstance(child, str) or not child:
                        raise SetupError("子フォルダには空でない相対パスを指定してください")
                    directories.append(f"{directory}/{child}")

    collect(groups)
    expanded = set()
    configured = set()
    for directory in directories:
        if not isinstance(directory, str) or not directory:
            raise SetupError("ディレクトリには空でない相対パスを指定してください")
        if directory in configured:
            raise SetupError("設定に同じ相対パスが重複しています")
        configured.add(directory)
        parts = directory.split("/")
        for part in parts:
            if (part in ("", ".", "..") or part[-1].isspace() or part.endswith(".")
                    or any(unicodedata.category(char).startswith("C") for char in part)
                    or WINDOWS_FORBIDDEN.search(part)
                    or WINDOWS_RESERVED.fullmatch(part.split(".", 1)[0])):
                raise SetupError("相対パスに禁止名・禁止文字・空の階層が含まれています")
        expanded.update("/".join(parts[:index]) for index in range(1, len(parts) + 1))
    canonical = [normalized(path) for path in expanded]
    if len(set(canonical)) != len(canonical):
        raise SetupError("大文字小文字またはUnicode正規化で衝突する相対パスがあります")
    return sorted(expanded, key=lambda path: (path.count("/"), path))


def call_cli(cli, *arguments):
    result = subprocess.run([str(cli), *arguments[:2], "--json", "--", *arguments[2:]],
                            capture_output=True, text=True)
    if result.returncode:
        # CLIの出力には認証URL・セッション情報などが含まれる可能性がある。
        raise SetupError(f"CLIの{arguments[1]}に失敗しました（終了コード{result.returncode}）。"
                         "ラッパー経由の認証・GPG解除・接続を別途確認してください")
    return result.stdout


def read_children(cli, parent):
    try:
        entries = json.loads(call_cli(cli, "filesystem", "list", parent))
    except json.JSONDecodeError:
        raise SetupError("CLIの一覧がJSON配列ではありません。導入版の出力形式を確認してください") from None
    if not isinstance(entries, list):
        raise SetupError("CLIの一覧がJSON配列ではありません")
    children = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise SetupError("CLIの一覧に不明な項目があります")
        name = entry.get("name")
        kind = entry.get("type")
        if (not isinstance(name, dict) or name.get("ok") is not True
                or not isinstance(name.get("value"), str) or not name["value"]
                or kind not in ("file", "folder")):
            raise SetupError("CLIの一覧の名前または種別を確認できません")
        children.append((name["value"], kind))
    return children


def list_children(cli, parent):
    children = {}
    for name, kind in read_children(cli, parent):
        key = normalized(name)
        if key in children:
            raise SetupError("一覧に同名または正規化で衝突する項目があり、処理を停止しました")
        children[key] = (name, kind)
    return children


def remote_path(path):
    return f"{ROOT}/{path}" if path else ROOT


@contextmanager
def report_progress(status):
    started = time.monotonic()
    stopped = threading.Event()

    def report():
        while not stopped.wait(AUDIT_PROGRESS_INTERVAL):
            elapsed = int(time.monotonic() - started)
            minutes, seconds = divmod(elapsed, 60)
            print(f"{status()}、経過 {elapsed}秒（{minutes}分{seconds:02d}秒）",
                  file=sys.stderr, flush=True)

    progress = threading.Thread(target=report, daemon=True)
    progress.start()
    try:
        yield
    finally:
        stopped.set()
        progress.join()


def scan_structure(cli, inspect_children=None):
    observed = defaultdict(list)
    incomplete = {}
    pending = deque([""])
    processed = 0
    print("監査を開始します。一覧取得の待機中も5秒ごとに進捗を表示します。", file=sys.stderr, flush=True)
    with report_progress(lambda: f"監査中: 一覧処理 {processed}件終了"):
        while pending:
            parent = pending.popleft()
            try:
                children = read_children(cli, remote_path(parent))
            except (SetupError, OSError, UnicodeError):
                incomplete[parent] = "一覧を取得・解析できません。認証・GPG解除・接続を確認してください"
                continue
            finally:
                processed += 1
            if inspect_children is not None:
                inspect_children(parent, children)
            groups = defaultdict(list)
            for name, kind in children:
                if (name in (".", "..") or "/" in name or "\\" in name
                        or any(unicodedata.category(char).startswith("C") for char in name)):
                    if kind == "folder":
                        incomplete[parent] = "CLIで安全に指定できない名前があり、その配下を走査していません"
                    continue
                path = f"{parent}/{name}" if parent else name
                observed[normalized(path)].append((path, kind))
                groups[normalized(name)].append((path, kind))
            for entries in groups.values():
                if len(entries) > 1:
                    if any(kind == "folder" for _, kind in entries):
                        incomplete[entries[0][0]] = "同名または正規化で衝突する項目があり、配下を走査していません"
                elif entries[0][1] == "folder":
                    pending.append(entries[0][0])
    return observed, incomplete
