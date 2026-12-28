# ghを使うdotfilesの変更手順

変更ごとに最新の`main`から作業ブランチを作り、PRで差分と必須チェック`check`を確認して取り込む。マージ後は作業ブランチを削除する。

コマンドはリポジトリルートで実行する。以下の`docs/example-change`は作業内容に合う名前へ置き換える。

独立タスクと長期作業ブランチの使い分けは[Git運用の案内](../development/git-workflow.md)、mainへの反映後の取り込み・障害時の候補は[取り込み手順案](../development/main-merge-guide.md)を参照する。PR作成・マージ操作の正本は本書であり、取り込み手順案の参照を操作承認とみなさない。

## 初回の準備

GitHub CLIの`gh`と[Git hooks](git-hooks.md)、[検証ツール](checks.md)を準備する。Termux本体とproot Ubuntuでは、それぞれで動く実行ファイルを使用する。

```shell
gh --version
gh auth status
```

未認証なら、利用者が`gh auth login --hostname github.com`で認証する。トークンを文書やコマンド引数へ記載しない。認証済みの環境で再ログインする必要はない。

本リポジトリではPRと`check`の成功を必須にしている。Allow auto-mergeとブランチ自動削除は有効化済み。これらはGitHub側の設定であり、cloneだけでは再設定されない。

## 作業ブランチを作る

`git status --short --branch`で未コミット変更がないことを確認してから、次を実行する。変更が残っていれば、先に内容と保存先を判断する。

```shell
git switch main
git pull --ff-only origin main
git switch -c docs/example-change
```

`pull --ff-only`が失敗した場合は、ローカルとリモートの履歴が分岐していないか確認する。ローカルの変更やコミットを破棄して解消しない。

<a id="issue-templates-and-labels"></a>

## Issueテンプレートとラベル

作成前の重複確認、Issueに沿った実装、PR本文のクローズキーワードの条件は、共通スキルの[GitとIssueの作業手順](../../home/dot_agents/skills/coding-workflow/references/git-and-issues.md)を参照する。

不具合・機能追加・保守調査のテンプレートは[共通テンプレート](../../.github/ISSUE_TEMPLATE/)へまとめる。複数リポジトリで使う場合は、GitHubアカウントまたはOrganizationの共通 `.github` リポジトリに同じ構成を置く。空のIssueを許可する設定も共通にする。dotfiles側のテンプレートは、GitHub上で共通版を利用できることを確認してから切り替える。

[ラベル定義](../../.github/labels.json)の `shared` は共通テンプレートが指定するラベルで、共有先の各リポジトリに登録する。 `dotfiles` は担当領域の `area:` と対象環境の `env:` で、必要なIssueに付ける。複数環境にまたがる場合や専用ラベルのない環境は、Issue本文に対象と検証範囲を記す。ラベルのGitHubへの登録はテンプレートの公開とは別に行う。

## コミットしてPRを作る

変更に合う[検証](checks.md)と差分確認を行う。日本語文書は文章の確認も行う。変更するファイルを指定してstageし、`git diff --cached`で確認してからコミットする。

```shell
git diff --check
git diff
git add docs/example.md
git diff --cached
git commit -m 'docs: 変更の目的と理由を記す'
git push -u origin docs/example-change
gh pr create --base main --template .github/pull_request_template.md
```

`docs/example.md`とコミットメッセージも実際の変更に合わせる。PRの説明には、テンプレートに沿って変更理由・影響範囲・検証結果・適用操作を書く。`--fill`はコミットから説明を生成するため、テンプレートを使う手順では指定しない。[gh pr createの公式説明](https://cli.github.com/manual/gh_pr_create)

pre-commitは`make check-commit`でステージ済み差分の空白と対象ソースを静的検証する。pre-pushは`make check-push`で送信範囲を判定し、通常の文書変更だけなら差分を確認し、それ以外は`make test`を実行する。[対象と例外](git-hooks.md)を参照する。失敗した場合は出力を確認して修正する。作業ブランチへのpushだけでは、このリポジトリのPR用CIは開始されない。PR作成後にGitHub Actionsが`make check`で全体検証を実行する。

## 差分・チェックを確認する

作業ブランチ上では、次のコマンドがそのブランチのPRを対象にする。別のブランチから操作する場合はPR番号を指定する。

```shell
gh pr view
gh pr diff
gh pr checks --required --watch
```

`check`が登録されるまで表示されない場合は、少し待って再確認する。チェック失敗時はPR画面か`gh run view RUN_ID --log-failed`で原因を調べる。`RUN_ID`は`gh run list --branch docs/example-change`で確認できる。秘密情報を含むログをPRへ転記しない。[gh pr checksの公式説明](https://cli.github.com/manual/gh_pr_checks)

修正は同じ作業ブランチでコミットし、`git push`する。既存のPRが更新され、チェックが再実行される。

## 自動マージを予約する

差分と影響範囲を確認した後、作業ブランチ上で次を実行する。

```shell
gh pr merge --auto --merge
```

必須条件を満たすとマージされる。実行時点ですでに条件を満たしていれば、その場でマージされる場合もある。予約後に変更をpushする場合も、その内容を確認する。`--admin`で必須条件を迂回しない。[gh pr mergeの公式説明](https://cli.github.com/manual/gh_pr_merge)

ここでは個々のコミットを維持するマージコミット方式を例にする。他の方式を使った場合は、ローカル履歴の同期やブランチ削除の判定が変わる。

## マージ後に片付ける

`gh pr view --json state,url`で`MERGED`になったことと、未コミット変更がないことを確認する。GitHub上のブランチは自動削除されるが、ローカルのブランチは残る。

```shell
git switch main
git pull --ff-only origin main
git fetch --prune origin
git branch -d docs/example-change
```

`fetch --prune`は削除済みのリモートブランチに対応する追跡参照を整理する。ローカルの作業ブランチ自体は削除しない。`branch -d`が失敗した場合は未取り込みのコミットやマージ方式を確認し、強制削除へ置き換えない。次の変更は、更新した`main`から別のブランチを作る。

Codexに操作を依頼する場合、コミット・push・PR作成・マージは実施してほしい範囲を明示する。スキルや手順書の参照自体は、これらの操作への承認を意味しない。
