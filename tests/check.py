"""実環境への適用を呼ばない、ローカルとCI共通の検証入口。"""

import argparse
import ast
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest

from chezmoi_template import render_template
from mise_config import load_mise_config
import push_scope


ROOT = Path(__file__).resolve().parents[1]
PREVIEW_HTML_SOURCE = "home/dot_local/bin/executable_preview-html"
UNIT_TOOLS = ("bash", "zsh", "chezmoi", "lua", "make", "mkdir", "cat", "chmod", "dirname", "git", "lefthook")
OPTIONAL_SKIPS = {
    "test_yazi_config.YaziConfigTests.test_yazi_loads_keymap_in_isolated_terminal",
}
BASH_FILES = (
    ".lefthook/pre-commit/check.sh",
    ".lefthook/pre-push/check.sh",
    "bootstrap/bootstrap-tools.sh",
    "bootstrap/install-termux-nimlsp.sh",
    "bootstrap/setup-proton-pass.sh",
    "home/.chezmoiscripts/run_after_install-brew.sh",
    "home/.chezmoiscripts/run_after_install-mise.sh",
    "home/dot_config/shell/aliases.sh",
    "home/dot_config/shell/functions.sh",
    "home/dot_config/bash/completions/proton-pass.bash",
    "home/dot_local/bin/executable_update-agent-skills",
    "home/dot_local/bin/executable_textlint-ja",
    "home/dot_local/bin/executable_proton-drive-ubuntu",
)
TEMPLATE_BASH_FILES = (
    "home/.chezmoiscripts/run_after_install-apt.sh.tmpl",
    "home/dot_config/shell/env.sh.tmpl",
    "home/dot_local/bin/executable_update_apps.tmpl",
)


def require_tools(names):
    missing = [name for name in names if shutil.which(name) is None]
    if missing:
        raise RuntimeError("必須の検証ツールがありません: " + ", ".join(missing))


def unit_result_status(result):
    unexpected = []
    for test, reason in result.skipped:
        if test.id() in OPTIONAL_SKIPS:
            print(f"[任意検証skip] {test.id()}: {reason}", flush=True)
        else:
            unexpected.append(test.id())
            print(f"[必須検証skip] {test.id()}: {reason}", file=sys.stderr, flush=True)
    print(f"unittest: {result.testsRun}件、skip {len(result.skipped)}件", flush=True)
    if result.testsRun <= len(result.skipped):
        print("実行済みのテストがありません", file=sys.stderr)
    return int(not result.wasSuccessful() or bool(unexpected) or result.testsRun <= len(result.skipped))


def run_unit():
    require_tools(UNIT_TOOLS)
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern="test_*.py")
    return unit_result_status(unittest.TextTestRunner(verbosity=2).run(suite))


def run_command(arguments):
    print("+ " + " ".join(str(value) for value in arguments), flush=True)
    subprocess.run(arguments, cwd=ROOT, check=True)


def run_smoke():
    require_tools(("bats", "bash", "cat"))
    run_command(["bats", "tests/smoke.bats"])
    return 0


def run_push():
    require_tools(("git",))
    try:
        text = "" if sys.stdin.isatty() else sys.stdin.read()
        ranges = push_scope.document_ranges(text, ROOT)
    except (OSError, ValueError, subprocess.SubprocessError):
        ranges = None
    if ranges is None:
        print("文書限定と確認できないため、全テストを実行します", flush=True)
        run_command(["make", "test"])
    else:
        print("送信コミットは通常のMarkdown文書のみです。差分の空白を確認します", flush=True)
        for base, tip in ranges:
            try:
                push_scope.git(ROOT, "diff", "--check", "--no-ext-diff", "--no-textconv", base, tip, "--")
            except subprocess.CalledProcessError as error:
                print(error.stdout.decode(errors="replace"), end="", flush=True)
                raise
    return 0


def lint_bash(name, path):
    require_tools(("shellcheck",))
    arguments = ["shellcheck"]
    if name == "bootstrap/setup-proton-pass.sh":
        # ログ関数が受け取る固定の書式をprintfへ渡す仕様のため、このファイルだけ除外する。
        arguments.append("--exclude=SC2059")
    run_command([*arguments, str(path)])
    if name != "home/dot_local/bin/executable_update-agent-skills":
        # 既存の整形差分は別途扱い、実行される処理は変更しない。
        require_tools(("shfmt",))
        run_command(["shfmt", "-i", "2", "-d", str(path)])


def run_commit():
    require_tools(("git",))
    git = ["git", "--no-optional-locks", "-c", "core.fsmonitor=false"]
    run_command([*git, "diff", "--cached", "--check", "--no-ext-diff", "--no-textconv"])
    names = subprocess.run(
        [*git, "diff", "--cached", "--name-only", "--no-renames", "--no-ext-diff",
         "--no-textconv", "--diff-filter=ACM", "-z", "--"],
        cwd=ROOT, capture_output=True, check=True, timeout=15,
    ).stdout.split(b"\0")
    with tempfile.TemporaryDirectory(prefix="staged lint ") as directory:
        for raw_name in names:
            name = raw_name.decode("utf-8", errors="surrogateescape")
            path = Path(name)
            bash = name in (*BASH_FILES, "home/dot_bashrc", "home/dot_bash_aliases")
            zsh = (path.is_relative_to("home/dot_zsh") and path.suffix == ".zsh"
                   or name in ("home/dot_zsh/completions/_proton-pass", "home/dot_zsh/completions/_tideftp-keyring",
                               "home/dot_zsh/completions/_preview-html"))
            python = name == PREVIEW_HTML_SOURCE or (path.suffix == ".py" and path.parts[0] in ("tests", "home", "bootstrap"))
            toml = path.parent in (Path("home/dot_config/yazi"), Path("home/dot_config/proton-drive")) and path.suffix == ".toml"
            if not (bash or zsh or python or toml):
                continue
            # GIT_INDEX_FILEを継承し、部分stageやgit commit -aの対象をそのまま読む。
            content = subprocess.run(
                [*git, "show", "--no-ext-diff", "--no-textconv", f":{name}"],
                cwd=ROOT, capture_output=True, check=True, timeout=15,
            ).stdout
            print(f"ステージ済みファイル: {name}", flush=True)
            if python:
                ast.parse(content, filename=name)
            elif toml:
                tomllib.loads(content.decode("utf-8"))
            else:
                temporary = Path(directory) / path.name
                temporary.write_bytes(content)
                shell = "bash" if bash else "zsh"
                require_tools((shell,))
                run_command([shell, "-n" if bash else "-dfn", str(temporary)])
                if bash and name in BASH_FILES:
                    lint_bash(name, temporary)
    return 0


def run_lint():
    require_tools(("bash", "zsh", "chezmoi", "shellcheck", "shfmt", "git", "lefthook"))
    run_command([sys.executable, "-B", "tests/check_instruction_budget.py", "--global-source"])
    run_command(["lefthook", "validate"])
    for name in (*BASH_FILES, "home/dot_bashrc", "home/dot_bash_aliases"):
        run_command(["bash", "-n", name])
    for path in sorted((ROOT / "home/dot_zsh").rglob("*.zsh")):
        run_command(["zsh", "-dfn", str(path.relative_to(ROOT))])
    for name in ("_proton-pass", "_tideftp-keyring", "_preview-html"):
        run_command(["zsh", "-dfn", "home/dot_zsh/completions/" + name])
    for name in BASH_FILES:
        lint_bash(name, name)
    with tempfile.TemporaryDirectory(prefix="shell lint ") as directory:
        for proot in (False, True):
            base = Path(directory) / str(proot)
            base.mkdir()
            for name in TEMPLATE_BASH_FILES:
                path = base / Path(name).stem
                path.write_text(render_template(ROOT / name, {"prootUbuntu": proot}))
                run_command(["bash", "-n", str(path)])
                run_command(["shellcheck", str(path)])
                run_command(["shfmt", "-i", "2", "-d", str(path)])
    for directory in ("tests", "bootstrap"):
        for path in sorted((ROOT / directory).glob("*.py")):
            ast.parse(path.read_text(), filename=str(path))
    for name in ("home/.chezmoiscripts/run_after_install-termux-font.py.tmpl",
                 "home/dot_local/bin/executable_proton-pass-backup.py.tmpl",
                 "home/.chezmoiscripts/run_after_install-termux-tideftp.py.tmpl",
                 "home/dot_local/bin/executable_install-termux-tideftp.tmpl",
                 "home/dot_local/bin/executable_tideftp-keyring.tmpl"):
        ast.parse(render_template(ROOT / name), filename=name)
    ast.parse((ROOT / PREVIEW_HTML_SOURCE).read_bytes(), filename=PREVIEW_HTML_SOURCE)
    load_mise_config()
    ast.parse((ROOT / "home/dot_local/bin/executable_setup-proton-drive-directories.py").read_text())
    ast.parse((ROOT / "home/dot_local/bin/executable_audit-proton-drive-directories.py").read_text())
    ast.parse((ROOT / "home/dot_local/bin/executable_audit-proton-drive-names.py").read_text())
    ast.parse((ROOT / "home/dot_local/lib/proton_drive_directories.py").read_text())
    tomllib.loads((ROOT / "home/dot_config/proton-drive/directories.toml").read_text())
    tomllib.loads((ROOT / "home/dot_config/proton-drive/naming.toml").read_text())
    for path in sorted((ROOT / "home/dot_config/yazi").glob("*.toml")):
        tomllib.loads(path.read_text())
    # Go templateを静的検査へ直接渡さない。ダミー展開は既存unittestが担当する。
    run_command(["git", "diff", "--check"])
    print("Python構文・対象TOMLの解析: 成功", flush=True)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("unit", "smoke", "lint", "commit", "push"))
    arguments = parser.parse_args(argv)
    if sys.version_info < (3, 11):
        print("Python 3.11以上が必要です", file=sys.stderr)
        return 1
    try:
        return {"unit": run_unit, "smoke": run_smoke, "lint": run_lint,
                "commit": run_commit, "push": run_push}[arguments.mode]()
    except (RuntimeError, OSError, subprocess.SubprocessError, ValueError, SyntaxError) as error:
        print(f"検証失敗: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
