#!/usr/bin/env python3
"""Driveの名前を機械的に検査する。日本語名の意味・分かりやすさは判定しない。"""

import argparse
from collections import defaultdict
from datetime import datetime
import fnmatch
import json
import os
from pathlib import Path
import re
import sys
import tomllib
import unicodedata


sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from proton_drive_directories import (
    SetupError, WINDOWS_FORBIDDEN, WINDOWS_RESERVED, normalized, remote_path, scan_structure,
)


DATE_FORMATS = {
    "YYYY": (r"[0-9]{4}", "%Y", 4),
    "YYYY-MM-DD": (r"[0-9]{4}-[0-9]{2}-[0-9]{2}", "%Y-%m-%d", 10),
    "YYYY-MM": (r"[0-9]{4}-[0-9]{2}", "%Y-%m", 7),
    "YYYY-MM-DDTHHMMSSZ": (r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{6}Z", "%Y-%m-%dT%H%M%SZ", 18),
}


def quoted(value):
    # JSONがそのまま残す書式制御文字・サロゲート・改行区切りも端末へ送らない。
    return "".join(f"\\u{ord(char):04x}" if unicodedata.category(char).startswith("C")
                   or char in "\u2028\u2029" else char
                   for char in json.dumps(value, ensure_ascii=False))


def load_date_rules(path):
    with path.open("rb") as stream:
        config = tomllib.load(stream)
    if set(config) != {"dates"} or not isinstance(config["dates"], dict):
        raise SetupError("設定にはdatesテーブルを指定してください")
    rules = []
    patterns = set()

    def collect(table, parent=""):
        for key, value in table.items():
            pattern = f"{parent}/{key}" if parent else key
            if (any(part in ("", ".", "..") or "**" in part for part in key.split("/"))
                    or "\\" in key or any(unicodedata.category(c).startswith("C") for c in key)
                    or not isinstance(value, dict) or not value):
                raise SetupError("日時ルールには相対パスのパターンと空でないテーブルを指定してください")
            if all(isinstance(item, dict) for item in value.values()):
                collect(value, pattern)
                continue
            if not {"format"} <= set(value) <= {"format", "match"}:
                raise SetupError("日時ルールにはformatと任意のmatchだけを指定してください")
            format_name = value["format"]
            match = value.get("match", "name")
            if (not isinstance(format_name, str) or format_name not in DATE_FORMATS
                    or match not in ("name", "prefix")):
                raise SetupError("日時ルールのformatまたはmatchが不正です")
            if pattern in patterns:
                raise SetupError("階層を結合した日時ルールのパターンが重複しています")
            patterns.add(pattern)
            rules.append((pattern, format_name, match))

    collect(config["dates"])
    return rules


def matches_path(path, pattern):
    parts = unicodedata.normalize("NFC", path).split("/")
    patterns = unicodedata.normalize("NFC", pattern).split("/")
    return len(parts) == len(patterns) and all(fnmatch.fnmatchcase(p, q) for p, q in zip(parts, patterns))


def valid_date(name, format_name, match):
    regex, format_string, length = DATE_FORMATS[format_name]
    token = name if match == "name" else name[:length]
    if not re.fullmatch(regex, token):
        return False
    if match == "prefix" and len(name) > length and name[length] not in "_.":
        return False
    try:
        datetime.strptime(token, format_string)
    except ValueError:
        return False
    return True


def invalid_name_reasons(name):
    reasons = []
    if WINDOWS_FORBIDDEN.search(name):
        reasons.append("禁止文字")
    if any(unicodedata.category(char) in ("Cc", "Cf", "Cs") for char in name):
        reasons.append("制御文字・書式制御文字")
    if name[-1].isspace():
        reasons.append("末尾の空白")
    if name.endswith("."):
        reasons.append("末尾のピリオド")
    if name in (".", "..") or WINDOWS_RESERVED.fullmatch(name.split(".", 1)[0]):
        reasons.append("予約名")
    return reasons


def inspect_names(cli, rules):
    findings = {"不適切名": [], "衝突": [], "日時形式": []}
    checked = 0
    rule_matches = [0] * len(rules)

    def inspect(parent, children):
        nonlocal checked
        groups = defaultdict(list)
        for name, kind in children:
            checked += 1
            label = f"親={quoted(remote_path(parent))} 名前={quoted(name)} [{kind}]"
            reasons = invalid_name_reasons(name)
            if reasons:
                findings["不適切名"].append(f"{label}: {', '.join(reasons)}")
            groups[normalized(name)].append(name)
            path = f"{parent}/{name}" if parent else name
            for index, (pattern, format_name, match) in enumerate(rules):
                if "/" not in name and matches_path(path, pattern):
                    rule_matches[index] += 1
                    if not valid_date(name, format_name, match):
                        findings["日時形式"].append(f"{label}: {format_name} ({match})")
        for names in groups.values():
            if len(names) > 1:
                findings["衝突"].append(f"親={quoted(remote_path(parent))} 名前="
                                      + ", ".join(quoted(name) for name in names))

    _, incomplete = scan_structure(cli, inspect_children=inspect)
    return checked, findings, incomplete, rule_matches


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    config_home = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    parser.add_argument("--config", type=Path, default=config_home / "proton-drive/naming.toml",
                        help="日時検査の対象パスと形式を指定するTOML")
    arguments = parser.parse_args()
    try:
        rules = load_date_rules(arguments.config.expanduser())
        cli = Path.home() / ".local/bin/proton-drive-ubuntu"
        if not cli.is_file() or not os.access(cli, os.X_OK):
            raise SetupError("~/.local/bin/proton-drive-ubuntuを先に展開してください")
        checked, findings, incomplete, rule_matches = inspect_names(cli, rules)
        for category, entries in findings.items():
            for entry in entries:
                print(f"{category}: {entry}")
        for path, reason in incomplete.items():
            print(f"未確認: {quoted(remote_path(path))}: {reason}")
        print(f"検査した名前: {checked}件、" + "、".join(f"{key}: {len(value)}件" for key, value in findings.items())
              + f"、未確認: {len(incomplete)}件")
        print(f"日時ルール: {len(rules)}件" + ("（対象未設定のため日時形式は検査していません）" if not rules else ""))
        for (pattern, format_name, match), count in zip(rules, rule_matches):
            print(f"日時対象: {quoted(pattern)} ({format_name}, {match}): {count}件")
        print("Driveの作成・削除・移動・改名・共有設定は行っていません")
        if incomplete:
            print("命名監査は未完了です。未確認の配下を問題なしとは扱わないでください", file=sys.stderr)
            return 2
        return 1 if any(findings.values()) else 0
    except (OSError, UnicodeError, tomllib.TOMLDecodeError):
        print("設定の読み取りに失敗しました。命名監査は未完了です", file=sys.stderr)
        return 2
    except SetupError as error:
        print(f"{error}\n命名監査は未完了です", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("命名監査を中断しました。未確認の範囲が残っています", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
