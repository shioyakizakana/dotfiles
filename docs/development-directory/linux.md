# 開発ディレクトリ運用規約 — Linux固有規約

## 1. 目的・適用対象

[OS共通規約](common.md) をLinux上で実装する方法を定める。ネイティブLinux、WSL、仮想環境、コンテナ、proot等のLinuxユーザーランドを対象とする。Termuxネイティブ環境でも適用可能な範囲で準用する。分類・命名・Git管理・ライフサイクルは共通規約に従う。

## 2. ホームと配置

実際のホームは `$HOME` で参照し、`/home/<user>` を固定的に使用しない。

```text
$HOME/
├── 00-mydev/
│   ├── repo/
│   ├── workspace/
│   │   ├── scratch/
│   │   ├── sandbox/
│   │   └── experiments/
│   ├── archive/
│   └── data/
└── tmp/
```

## 3. 初期化スクリプト

Bashを使用する実装例を以下に示す。既存ディレクトリを削除せず、繰り返し実行可能とする。

```bash
#!/usr/bin/env bash
set -euo pipefail

: "${HOME:?HOME is not set}"

mkdir -p \
  "$HOME/00-mydev/repo" \
  "$HOME/00-mydev/workspace/scratch" \
  "$HOME/00-mydev/workspace/sandbox" \
  "$HOME/00-mydev/workspace/experiments" \
  "$HOME/00-mydev/archive" \
  "$HOME/00-mydev/data" \
  "$HOME/tmp"
```

<a id="git-ghq"></a>

## 4. Git・ghq

chezmoi管理の[Git設定](../../home/dot_gitconfig.tmpl)では、`~/00-mydev/repo` があれば最初のルートにする。既存の `~/repo` も見つかれば登録し、移行前のリポジトリを検索できるようにする。旧ルートだけがある環境は従来の設定を維持する。両方ともない新規環境では `~/00-mydev/repo` を指定する。

```bash
git config --global --get-all ghq.root
ghq root --all
```

適用前に既存のルートを確認し、適用後にghqが使う実体を確認する。Proot Ubuntuでは互換リンクが新ルートと同じ場所を指し、`ghq root --all` には実体が1件と表示された。旧パスに依存するツールを確認するまではリンクを残す。

<a id="xdg-base-directories"></a>

## 5. XDG Base Directoryとの関係

以下はアプリケーション用領域であり、開発ツリーとは分離する。環境変数が設定されている場合はその値を優先する。

| 環境変数 | 未設定時の標準的な場所 |
|---|---|
| XDG_CONFIG_HOME | `$HOME/.config` |
| XDG_DATA_HOME | `$HOME/.local/share` |
| XDG_STATE_HOME | `$HOME/.local/state` |
| XDG_CACHE_HOME | `$HOME/.cache` |

アプリケーションの設定・キャッシュ等を開発ツリーへ無条件に移動しない。設定のソースをGitで管理する場合はrepoに置き、適用先とは区別する。

ただし、このdotfilesはchezmoiの管理ソースとして `$HOME/.local/share/chezmoi` を維持し、`$HOME/00-mydev/repo` への移行対象から除く。

<a id="tmp-directory"></a>

## 6. 一時ディレクトリ

`/tmp`、`/var/tmp`、アプリケーションが使用する一時領域は本規約の管理対象外とする。環境によって実際の場所は異なる。

`$HOME/tmp` はユーザー管理の開発用一時領域とする。`TMPDIR` を個別に切り替える場合は、対象のコマンドに限って指定する。

```bash
TMPDIR="$HOME/tmp/tools" some-command
```

このdotfilesの[共通シェル設定](../../home/dot_config/shell/env.sh.tmpl)では、`TMPDIR` が未設定または空の場合だけ `$HOME/tmp/tools` を既定値として使い、ディレクトリがなければ作成する。既存の非空値は上書きしない。以前のシェルから `TMPDIR` を引き継ぐと、既定値は切り替わらない。

手作業の一時ファイルは `~/tmp/manual/`、解説HTMLなどの一時成果物は `~/tmp/work-logs/` に置く。既存のファイルと `TMPDIR` を参照しないツールの出力は、棚卸しで個別に確認する。

<a id="tmp-inventory"></a>

### 一時領域の棚卸し

`~/tmp` を使っている作業の状況を確認してから整理する。次は最終更新から30日を超えた項目を見直す例。日時は候補を絞る目安に使う。

```bash
find -P "$HOME/tmp" -mindepth 1 -maxdepth 1 -mtime +30 -print

logs="$HOME/tmp/work-logs"
if [ -d "$logs" ] && [ ! -L "$logs" ]; then
  find -P "$logs" -mindepth 2 -maxdepth 2 -type f -name '*.html' -mtime +30 -print
fi
```

1. 直下の項目は用途を確認する。作業中のファイル、ソケット、ロック、用途が分からない項目は保留する。
2. Gitの作業コピーは、元リポジトリの `git worktree list` と作業コピーの `git status --short --branch` を確認する。登録済みのworktreeはGitの管理手順で扱う。
3. 保存が必要な調査結果は[共通規約の開発データ](common.md#development-data)や対象プロジェクトの文書へ移す。削除してよいと確認できた項目だけを、個別に指定して整理する。

## 7. 環境固有の注意

WSLでLinuxツールを中心に開発する場合は、原則としてLinux側のファイルシステムに配置する。Windows側のマウント領域を利用する場合は、権限、シンボリックリンク、大文字小文字、性能の違いを考慮する。

Termux・prootでは各環境の実際のホームを使用する。Android共有ストレージでは権限やリンク等に制約があるため、Gitリポジトリの配置先として無条件に使用しない。

別のディスクやマウント先を利用する場合も共通規約の分類を維持する。

## 8. 実装方針と優先関係

管理用スクリプトにはBashまたはPOSIXシェルを使用し、ユーザー固有の絶対パスを埋め込まない。Bash固有の構文を使う場合はBashを明示する。システム管理領域、パッケージ管理領域、アプリケーション管理領域は対象外とする。

本規約と共通規約が矛盾する場合は共通規約を優先する。
