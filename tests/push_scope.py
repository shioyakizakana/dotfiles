"""Gitのpre-push入力とローカルのコミットだけで、文書限定の変更を識別する。"""

import os
import re
import subprocess


OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")


def git(root, *arguments):
    return subprocess.run(
        ["git", "--no-pager", "--no-optional-locks", "-c", "core.fsmonitor=false",
         "-c", "core.hooksPath=" + os.devnull, "-C", str(root), *arguments],
        env={"PATH": os.environ.get("PATH", os.defpath), "LC_ALL": "C",
             "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
             "GIT_NO_LAZY_FETCH": "1"},
        capture_output=True, check=True, timeout=15,
    ).stdout


def documents_only(raw):
    records = iter(raw.split(b"\0"))
    found = False
    for metadata in records:
        if not metadata.strip(b"\n"):
            continue
        fields = metadata.split()
        path = next(records, b"")
        # リネームは削除・追加の両方で評価する。リンクや実行ファイルは省略しない。
        if (len(fields) != 5 or fields[4] not in (b"A", b"M", b"D")
                or fields[0] not in (b":100644", b":000000")
                or fields[1] not in (b"100644", b"000000")):
            return False
        if path.rsplit(b"/", 1)[-1] in (b"AGENTS.md", b"AGENTS.override.md", b"SKILL.md"):
            return False
        if path != b"README.md" and not (path.startswith(b"docs/") and path.endswith(b".md")):
            return False
        found = True
    return found


def document_ranges(text, root):
    ranges = []
    for line in text.splitlines():
        fields = line.split()
        if len(fields) != 4:
            return None
        local_ref, local_oid, remote_ref, remote_oid = fields
        if (not local_ref.startswith("refs/heads/") or not remote_ref.startswith("refs/heads/")
                or not OID.fullmatch(local_oid) or not OID.fullmatch(remote_oid)
                or set(local_oid) == {"0"}):
            return None
        if set(remote_oid) == {"0"}:
            # 初回pushで通信はしない。追跡済みmainがなければ呼び出し側で全テストを実行する。
            base = git(root, "merge-base", local_oid, "refs/remotes/origin/main").strip().decode("ascii")
        else:
            base = remote_oid
        git(root, "merge-base", "--is-ancestor", base, local_oid)
        raw = git(root, "log", "--format=", "--raw", "--no-abbrev", "--no-renames",
                  "--no-ext-diff", "--no-textconv", "-m", "-z", f"{base}..{local_oid}", "--")
        if not documents_only(raw):
            return None
        ranges.append((base, local_oid))
    return ranges or None
