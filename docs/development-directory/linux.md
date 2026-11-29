# 開発ディレクトリ運用規約 — Linux固有規約

## 1. 目的・適用対象

[OS共通規約](common.md) をLinux上で実装する方法を定める。ネイティブLinux、WSL、仮想環境、コンテナ、proot等のLinuxユーザーランドを対象とする。Termuxネイティブ環境でも適用可能な範囲で準用する。分類・命名・Git管理・ライフサイクルは共通規約に従う。

## 2. ホームと配置

実際のホームは `$HOME` で参照し、`/home/<user>` を固定的に使用しない。

```text
$HOME/
├── repo/
├── workspace/
│   ├── scratch/
│   ├── sandbox/
│   └── experiments/
├── archive/
├── data/
└── tmp/
```

## 3. 初期化スクリプト

Bashを使用する実装例を以下に示す。既存ディレクトリを削除せず、繰り返し実行可能とする。

```bash
#!/usr/bin/env bash
set -euo pipefail

: "${HOME:?HOME is not set}"

mkdir -p \
  "$HOME/repo" \
  "$HOME/workspace/scratch" \
  "$HOME/workspace/sandbox" \
  "$HOME/workspace/experiments" \
  "$HOME/archive" \
  "$HOME/data" \
  "$HOME/tmp"
```

## 4. Git・ghq

ghqを利用する場合は、既存設定を確認した上でルートを設定する。ディレクトリ作成とは別の処理として管理する。

```bash
git config --global --get-all ghq.root
# 設定例（既存のルート設定が複数ある場合は個別に整理する）
git config --global ghq.root "$HOME/repo"
ghq root
```

## 5. XDG Base Directoryとの関係

以下はアプリケーション用領域であり、開発ツリーとは分離する。環境変数が設定されている場合はその値を優先する。

| 環境変数 | 未設定時の標準的な場所 |
|---|---|
| XDG_CONFIG_HOME | `$HOME/.config` |
| XDG_DATA_HOME | `$HOME/.local/share` |
| XDG_STATE_HOME | `$HOME/.local/state` |
| XDG_CACHE_HOME | `$HOME/.cache` |

アプリケーションの設定・キャッシュ等を開発ツリーへ無条件に移動しない。設定のソースをGitで管理する場合はrepoに置き、適用先とは区別する。

ただし、このdotfilesはchezmoiの管理ソースとして `$HOME/.local/share/chezmoi` を維持し、`$HOME/repo` への移行対象から除く。

## 6. 一時ディレクトリ

`/tmp`、`/var/tmp`、アプリケーションが使用する一時領域は本規約の管理対象外とする。環境によって実際の場所は異なる。

`$HOME/tmp` はユーザー管理の開発用一時領域とし、`TMPDIR` を恒久的に上書きすることは要求しない。必要な場合に限り、対応するコマンド単位で指定する。

```bash
TMPDIR="$HOME/tmp" some-command
```

このdotfilesの[共通シェル設定](../../home/dot_config/shell/env.sh.tmpl)では、`TMPDIR`が未設定または空の場合だけ `$HOME/tmp` を既定値として使う。既存の非空値は上書きしない。

## 7. 環境固有の注意

WSLでLinuxツールを中心に開発する場合は、原則としてLinux側のファイルシステムに配置する。Windows側のマウント領域を利用する場合は、権限、シンボリックリンク、大文字小文字、性能の違いを考慮する。

Termux・prootでは各環境の実際のホームを使用する。Android共有ストレージでは権限やリンク等に制約があるため、Gitリポジトリの配置先として無条件に使用しない。

別のディスクやマウント先を利用する場合も共通規約の分類を維持する。

## 8. 実装方針と優先関係

管理用スクリプトにはBashまたはPOSIXシェルを使用し、ユーザー固有の絶対パスを埋め込まない。Bash固有の構文を使う場合はBashを明示する。システム管理領域、パッケージ管理領域、アプリケーション管理領域は対象外とする。

本規約と共通規約が矛盾する場合は共通規約を優先する。
