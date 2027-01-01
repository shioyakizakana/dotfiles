# dotfilesのGit hooks

リポジトリルートの`lefthook.yml`を共通設定とする。ホームへ展開するファイルではなく、各作業コピーでhookをインストールする。検証版はlefthook 2.2.2で、mise管理設定とCIの取得版をそろえている。

| hook | 実行内容 |
| --- | --- |
| pre-commit | `make check-commit`でステージ済み差分の空白と対象ソースを静的検証 |
| pre-push | `make check-push`で送信コミットを判定し、文書のみなら差分の空白確認、それ以外は`make test`を実行 |
| CI・手動確認 | `make check`でテンプレート展開・規約チェック・静的検証と全テストを実行 |

自動整形やstage_fixedは設定しない。文書限定の判定と空白確認には送信するGitオブジェクトを使う。動作テストの実行対象は現在の作業ツリーであり、未コミット変更や別refのpush対象とは一致しない場合がある。PRの必須CIも引き続き利用する。

## ステージ済みソースの確認

`make check-commit`は空白確認の後、追加・変更された対象ファイルの内容をindexから読み、一時ファイルまたはメモリ上で検証する。未ステージ差分やindexは書き換えず、`GIT_INDEX_FILE`も継承する。削除済みファイルは内容を読まない。

| 対象 | 検証 |
| --- | --- |
| `tests/check.py`の`BASH_FILES` | Bash構文・ShellCheck・shfmt。全体検証と同じファイル別の例外を維持 |
| `home/dot_bashrc`・`home/dot_bash_aliases` | Bash構文 |
| `home/dot_zsh/`の`.zsh`と`completions/_proton-pass` | Zsh構文 |
| `tests/`・`home/`配下の`.py`と`home/dot_local/bin/executable_preview-html` | Python構文 |
| `home/dot_config/yazi/`直下の`.toml` | TOML解析 |

通常の文書変更はPythonとGitで確認する。Go templateを含むファイルは直接構文検証へ渡さず、展開後の静的検証は`make lint`とCIで行う。全ファイルを対象にした規約チェックやlefthook設定の検証も同じ扱いとする。pre-commitを省略した操作や別環境からのコミットもあるため、PRでは全体検証の成功を確認する。

単体テストや結合テストはpre-commitへ移さない。認証・復旧・外部コマンド連携を含む動作検証はpre-pushでまとめて実行し、コミットごとの待ち時間を抑える。

## 文書変更だけのpush

`README.md`と`docs/`配下の通常の`.md`ファイルだけを変更した場合、全テストを省き、送信する差分へ`git diff --check`を実行する。日本語文書のnatural-japanese・textlintによる確認は、従来どおり文書変更時に別途行う。

Gitが標準入力へ渡す全refを調べ、送信範囲の全コミットに含まれるファイルを確認する。最後のコミットだけが文書でも、途中にコード変更があれば全テストを実行する。リネームは削除と追加の両方を確認する。`AGENTS.md`・`AGENTS.override.md`・`SKILL.md`、リンクや実行属性を持つMarkdownは文書限定の対象にしない。

初回pushはローカルの`origin/main`との共通祖先を基点にする。追跡参照がない、履歴やオブジェクトを確認できない、non-fast-forward、タグや削除を含む場合は全テストを実行する。判定のためのfetchや依存の導入は行わない。

標準入力の伝達にはlefthookの[`use_stdin: true`](https://lefthook.dev/configuration/use_stdin/)を指定し、受信するジョブは1つにまとめる。候補ファイルのない場合にも判定処理を起動するため、script形式で`.lefthook/pre-push/check.sh`から`make check-push`を実行する。入力なしの手動実行も全テストを実行する。文書限定でも、空白エラーは失敗として伝える。GitHub Actionsは変更内容にかかわらず`make check`を実行する。

<a id="pre-push-tmpdir"></a>

## pre-pushが一時領域の条件で失敗したとき

全体テストを実行するpre-pushでは、一部のテストが `TMPDIR` にダミーのホームや保存先を作る。「リポジトリ内に保存できません」「保存先の親が他者から書き込み可能です」などで失敗した場合は、一時領域とその親の状態を確認する。たとえば `$HOME/tmp` 自体がGit管理下にあると、ダミーの保存先もリポジトリ内と判定される。

再試行には、Git管理外で、親の権限が保存先の検証条件を満たす短いパスを使う。親に `.git` や `.chezmoiroot` がある場所は避ける。Proot Ubuntuでホーム直下が条件を満たし、同じpushを `git push` で再試行できる場合は、次のようにそのコマンドだけに `TMPDIR` を指定する。

```sh
push_tmp=$(mktemp -d "$HOME/.pp.XXXXXX") &&
  TMPDIR="$push_tmp" git push
```

先に送信せずテストだけを確認する場合は、同じ一時領域で `TMPDIR="$push_tmp" make test` を実行する。作成した一時領域は、検証後に空であることを確認して `rmdir "$push_tmp"` で片付ける。

## 共通の導入手順

最初に、利用する環境でlefthook 2.2.2と[make checkの依存](checks.md)を準備する。Ubuntu・WSL・proot Ubuntuでは、既存のmiseを使うなら`mise install lefthook@2.2.2`で準備できる。これは利用者が選択して実行する導入操作であり、hookからは呼ばない。

リポジトリのルートで次を確認する。

```shell
command -v lefthook
lefthook version
git config --show-origin --get-all core.hooksPath
git rev-parse --git-path hooks
```

core.hooksPathが未設定なら、その確認コマンドは出力なし・終了状態1になる。設定がある場合や有効な既存hookがある場合は、その用途を確認してから統合方法を決める。`--force`や`--reset-hooks-path`で既存設定を自動変更しない。

競合がないことを確認した後、次を実行する。[公式のインストール手順](https://lefthook.dev/usage/commands/install/)

```shell
lefthook validate
lefthook install pre-commit pre-push
```

生成hookは`.git/hooks`などGitが指定する場所に置かれ、Git管理には含めない。作業コピーを変えた場合はその環境で再生成する。設定の反映・同期によってhookが更新されることもあるため、端末固有の補正が必要な場合は更新後に確認する。

## Termux本体の確認

Termux本体へのUbuntu用mise設定の展開除外は維持する。Termuxで実行できるlefthook 2.2.2を別途準備し、`lefthook version`と`lefthook validate`で起動できることを確認する。Ubuntuゲストの実行ファイルや、Linux向け配布物をそのままTermuxで使えるとは扱わない。

TermuxネイティブのGoからビルドする場合は、次が候補になる。これは実機未検証の手順であり、現在の作業環境からは実行していない。事前にTermux用のGo・必要なビルド環境を準備する。[v2.2.2のgo.mod](https://github.com/evilmartians/lefthook/blob/v2.2.2/go.mod)はGo 1.27.0以上を要求する。`go env GOOS`がandroidであることを確認し、GOTOOLCHAIN=localで自動的な別版Goの取得を防ぐ。

```shell
go version
go env GOOS
mkdir -p "$HOME/.local/bin"
GOTOOLCHAIN=local GOBIN="$HOME/.local/bin" go install github.com/evilmartians/lefthook/v2@v2.2.2
export PATH="$HOME/.local/bin:$PATH"
lefthook version
```

標準の生成hookは`#!/bin/sh`を使う。Termuxではtermux-execによる変換で実行できる場合もあるが、`/bin/sh`がない環境では、共通のインストール後に生成hookだけを補正する。[Termux公式のシバン補正ツール](https://github.com/termux/termux-fix-shebang)

```shell
command -v termux-fix-shebang
termux-fix-shebang "$(git rev-parse --git-path hooks/pre-commit)"
termux-fix-shebang "$(git rev-parse --git-path hooks/pre-push)"
```

再インストール・同期後もシバンを確認する。Termux本体とproot Ubuntuでは、それぞれの作業コピーで生成することを推奨する。環境が異なる同じ.gitを共用する場合は、実行ファイルのPATHとシバンの違いに注意する。

## PATHとローカル設定

共通設定の`lefthook: lefthook`はPATH上の実行ファイルを指定する。見つからなければ失敗させ、生成hookの別パッケージマネージャーによる探索・導入へは進ませない。[実行ファイルの指定](https://lefthook.dev/configuration/lefthook/)

GitをGUIや非ログインシェルから起動する場合も、lefthookと検証ツールがPATHに必要になる。shimの自動導入などへ依存せず、既存ツールを見つけられる環境を用意する。端末固有の設定は`lefthook-local.yml`へ分離できる。作業コピー直下の`lefthook-local`と`.lefthook-local`のYAML・TOML・JSON・JSONCは`.gitignore`で除外し、実際のホームパスや端末固有設定は共有しない。独自の実行ファイルを指定した場合はhookを再生成して確認する。[ローカル設定](https://lefthook.dev/usage/features/local/)

## 動作確認と限界

```shell
lefthook validate
lefthook run pre-commit
lefthook run pre-push --force </dev/null
```

検証時の`--force`はジョブを実行させる指定であり、インストール時の`--force`とは異なる。手動実行では`/dev/null`から入力し、Gitの入力待ちを避ける。この場合は全テストを実行するため時間がかかる。

`tests/test_git_hooks.py`は一時リポジトリで設定・生成hook・ステージ済み差分を確認する。pre-commitは実際の検証処理を実行し、部分stageと別indexの保持も確認する。pre-pushのmakeはダミーを使い、標準入力と失敗の伝播を確認する。lefthook不足時の停止とTermux相当パスのシバンも検証する。`tests/test_push_scope.py`は送信範囲・初回push・複数ref・規約ファイルの除外・空白エラーをテスト用Gitオブジェクトで確認する。実リポジトリの履歴やindexは変更しない。CIでも同じlefthook 2.2.2を取得して実行する。

利用者がTermux本体でlefthook 2.2.2の直接起動と、通常commit・pushからの生成hook起動を確認した。[実機結果](termux-checklist.md#結果の記録欄)を参照する。この結果をBionic上の全動作やWSL・ネイティブLinuxの確認へ一般化しない。hookを使わない操作も可能なので、main-ciの必須チェックとPR必須の設定は維持する。
