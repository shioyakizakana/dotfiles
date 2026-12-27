# main の変更取り込み手順案

- 版: 1.1.0
- 作成日: 2026-12-18
- 対象: chezmoi管理のdotfiles。Termuxネイティブ・proot Ubuntuを中心に、WSL2・ネイティブLinuxも想定する。本書全体の実機確認は未実施。
- 前提: GitHub の main 保護ルール、PR、必須チェック `check`、既存の pre-push 検証を維持する。

関連文書: [Git運用規約の案内](./git-workflow.md)。操作権限は[AGENTS.md](../../AGENTS.md)、検証・フック・PRの正本は[文書案内](../README.md#情報の正本管理表)に従う。

**今回の`failed: stash failed`の根本原因は未特定。本書のマージ・復旧操作は今回実行していない。** コードブロックは利用者向けの操作例であり、コミット・push・マージ・chezmoi適用等の承認を意味しない。

## 1. 目的と基本方針

独立した修正タスクを PR 経由で main に反映した後、長期作業ブランチにその変更を安全に取り込む。作業ブランチに蓄積したコミットを失わず、既存の履歴を書き換えないことを優先する。

ブランチ管理、PR、品質保証の参照先は[Git運用規約の案内](./git-workflow.md)から確認する。本書では、取得済みの `origin/main` を固定して取り込む操作と、異常時の復旧を扱う。

## 2. 作業フロー

```mermaid
flowchart TD
    A["独立タスクの PR を main にマージ"] --> B["fetch・作業状態の確認"]
    B --> C["取り込み元と作業ブランチの履歴を確認"]
    C --> D{"main は取り込み済みか"}
    D -->|はい| Z["追加マージ不要"]
    D -->|いいえ| E["バックアップブランチ作成"]
    E --> F["マージ結果の事前確認"]
    F --> G{"取り込み方法"}
    G -->|Fast-forward可能| H["ff-only で取り込む"]
    G -->|履歴が分岐| I["通常のマージ・コミット前に停止"]
    I -->|成功| J["差分確認・マージコミット"]
    I -->|競合| K["競合解決または中断"]
    K -->|解決| J
    I -->|stash failed など| L["状態確認・別Worktreeで復旧を試す"]
    L -->|成功| M["元のブランチへ ff-only"]
    L -->|失敗| N["元のブランチを維持し環境別調査"]
    H --> O["履歴・差分・テスト確認"]
    J --> O
    M --> O
    O -->|成功| P["作業ブランチを push"]
    O -->|失敗| Q["push せず原因調査"]
    P --> R["リモート反映確認・必要時のみ chezmoi 適用"]
```

## 3. 標準手順

以下では作業ブランチを `security/proton-pass-post-quantum` とする。他の作業ブランチでは読み替える。Bash/Zsh を想定し、各コードブロックを順番に実行する。エラー、想定外の出力、確認条件の不成立があれば次へ進まない。

### 3.1 作業状態とリモートを確認

Codex や別ターミナルによる同じ作業ツリーへの変更を一時停止する。

```bash
git status
git branch --show-current
git remote -v
git worktree list
git status --porcelain=v1 --untracked-files=all
```

- 作業ツリーが clean であること（最後のコマンドの出力が空であること）。
- マージ、rebase、cherry-pick などが進行中でないこと。
- `origin` が意図したリポジトリを指すこと。
- 未コミット変更があれば、適切なコミットまたは明示的な退避を別途行い、内容の保全を確認する。秘密情報をコミットしない。

```bash
git switch security/proton-pass-post-quantum
git fetch origin
git status
git branch -vv
git rev-list --left-right --count HEAD..."@{upstream}"
```

最後は左がローカルのみ、右が upstream のみのコミット数。upstream が存在しなければ設定を確認する。右が 1 以上の場合はリモート側の作業を先に確認し、必要な同期を済ませる。安易に強制 push しない。ローカルのみのコミットは意図したものか確認する。

### 3.2 取り込み対象を固定し、差分を確認

同じシェルで後続の手順を実施する。変数を失った場合は、記録したブランチ・パス・ハッシュを再設定し、現在の状態と照合する。想定外の状態から手順の途中だけを再開しない。

```bash
WORK_BRANCH="$(git branch --show-current)"
ORIGINAL_HEAD="$(git rev-parse HEAD)"
MAIN_COMMIT="$(git rev-parse --verify origin/main)"
ROOT="$(git rev-parse --show-toplevel)"

printf 'Branch: %s\nBefore: %s\nMain: %s\nRoot: %s\n' \
  "$WORK_BRANCH" "$ORIGINAL_HEAD" "$MAIN_COMMIT" "$ROOT"
git log --oneline --left-right HEAD..."$MAIN_COMMIT"
git diff --stat HEAD..."$MAIN_COMMIT"
git diff HEAD..."$MAIN_COMMIT"
```

ブランチ名が意図した作業ブランチであり、空文字列・main・backup/*・recovery/* ではないこと、各ハッシュの取得が成功したことを確認する。三点リーダーによる差分は共通祖先から main 側への変更であり、最終的に取り込まれる差分そのものではない。

```bash
git merge-base --is-ancestor "$MAIN_COMMIT" HEAD
echo "Exit status: $?"
```

- 0: 既に取り込み済み。追加マージ不要。
- 1: 未取り込み。次へ進む。
- その他: エラー。中断する。

### 3.3 バックアップブランチを作成

```bash
STAMP="$(date +%Y%m%d-%H%M%S)"
BACKUP_BRANCH="backup/pre-main-merge-$STAMP"
git branch "$BACKUP_BRANCH" "$ORIGINAL_HEAD"
git rev-parse "$BACKUP_BRANCH"
```

出力が `ORIGINAL_HEAD` と一致すること。これはコミットの参照を保存するローカルのバックアップであり、未コミット変更や未追跡ファイル、ストレージ故障までは保護しない。バックアップブランチを不用意にリモートへ公開しない。

### 3.4 マージの事前確認（分岐時に推奨）

使用するGitが`merge-tree --write-tree`に対応することをヘルプで確認してから使う。作業ツリー・インデックス・ブランチ参照を変えずにマージ結果を計算する（Git オブジェクトの生成はあり得る）。

```bash
EXPECTED_TREE="$(git merge-tree --write-tree "$ORIGINAL_HEAD" "$MAIN_COMMIT")"
MERGE_TREE_RC=$?
printf 'Exit status: %s\n%s\n' "$MERGE_TREE_RC" "$EXPECTED_TREE"
```

- 0: 競合なし。ツリーハッシュを記録する。
- 1: 競合あり。出力を調べ、解決方針を決める。ハッシュの一致検証は行わない。
- その他: シミュレーション自体の失敗。原因調査へ進む。

このシミュレーションは実際のチェックアウト、stash、フック、全体テストまで保証するものではない。

### 3.5 マージ実行

```bash
git merge-base --is-ancestor HEAD "$MAIN_COMMIT"
echo "Exit status: $?"
```

終了コードに応じ、次のいずれか一方を実行する。

**0: Fast-forward が可能**

```bash
git merge --no-autostash --ff-only "$MAIN_COMMIT"
```

マージコミットは作成されない。成功したら 3.7 へ進む。

**1: 履歴が分岐している**

```bash
git merge --no-autostash --no-ff --no-commit "$MAIN_COMMIT"
```

成功時はコミットせず停止する。その他の終了コードは中断する。マージコマンドが失敗した場合は 4 へ進む。

### 3.6 マージ結果を確認してコミット（分岐時のみ）

```bash
git status
git rev-parse --verify MERGE_HEAD
git diff --cached --check
git diff --cached --stat
git diff --cached
git write-tree
```

- MERGE_HEAD が MAIN_COMMIT と一致し、未解決の競合がないこと。
- 事前計算が成功し、その後に手動修正を加えていない場合、`git write-tree` の結果が EXPECTED_TREE と一致すること。
- 意図しないファイル、秘密情報、環境固有の変更が含まれないこと。
- 不一致があればコミットせずに差分を調査する。

```bash
git commit -m "Merge main into $WORK_BRANCH"
```

既存の署名設定・フックを維持する。失敗時は状態を確認し、フックを安易に無効化しない。

### 3.7 履歴とテストを確認

```bash
git status
git log --oneline --graph --decorate -12
git diff --stat "$ORIGINAL_HEAD" HEAD
git diff --check "$ORIGINAL_HEAD" HEAD

git merge-base --is-ancestor "$ORIGINAL_HEAD" HEAD
echo "Original history preserved: $?"

git merge-base --is-ancestor "$MAIN_COMMIT" HEAD
echo "Main incorporated: $?"
```

両方の祖先確認が0で、差分の内容が意図したものであること。[共通検証](../testing/checks.md)に従って変更に必要な検証を選び、`make check`を実行した場合はその結果を記録する。変更に応じ、対象環境での追加確認を実施する。テスト未実施・skip は理由を記録する。テスト後にもう一度 `git status` を確認する。

### 3.8 リモートへ反映

```bash
git branch --show-current
git status
git push -u origin "$WORK_BRANCH"
```

現在のブランチが WORK_BRANCH と一致し、main ではないことを確認して実行する。pre-push フックを維持する。SSH接続が切断される場合に限り、次の一時設定を候補として検討する。今回の調査では接続や再試行を検証していない。

```bash
GIT_SSH_COMMAND="ssh -o ServerAliveInterval=15 -o ServerAliveCountMax=3" \
  git push -u origin "$WORK_BRANCH"
```

既存の SSH 固有設定を利用している場合は、上書きの影響を確認する。成功後にリモートと照合する。

```bash
git rev-parse HEAD
git ls-remote origin "refs/heads/$WORK_BRANCH"
```

ハッシュが一致すること。リモート側の更新により拒否された場合は fetch して差分を確認する。main に直接 push しない。

## 4. 異常時の対応

### 4.1 マージ競合

```bash
git status
git diff --name-only --diff-filter=U
git rev-parse -q --verify MERGE_HEAD
```

競合を解決する場合はファイルの内容を確認・修正し、対象を明示して `git add -- <file>` で登録する。その後、3.6 に戻る。競合解決で内容を変更した場合は事前のツリーハッシュとの一致を必須とせず、差分とテストによって検証する。

作業を継続できない場合、MERGE_HEAD が存在し、マージ開始前が clean だったことを確認してから `git merge --abort` を実行する。中断後は `git status` と `git rev-parse HEAD` で元の状態を確認する。

### 4.2 fatal: stash failed などの異常

```bash
git status
git rev-parse HEAD
git rev-parse -q --verify MERGE_HEAD
git rev-parse -q --verify MERGE_AUTOSTASH
git stash list
git diff --cached --stat
```

- HEAD が ORIGINAL_HEAD のままか確認する。
- 作業ツリーの変更や退避データが残っている場合は保全を優先する。
- MERGE_HEAD がない場合、`git merge --abort` を無条件に実行する必要はない。
- `git reset --hard`、`git clean -fd`、`git stash clear`、インデックスやロックの強制削除は標準復旧手順としない。
- Git 2.53.0の[merge実装](https://github.com/git/git/blob/v2.53.0/builtin/merge.c)では、自動stashとは別の状態保存処理でも`stash create`を呼び出す。この実装の確認だけでは、今回の失敗原因やWorktreeでの成功を断定できない。

元の HEAD が維持され、clean で、マージ途中の状態が存在しない場合、次の Worktree 復旧へ進む。

## 5. Worktreeによる復旧候補

既存のソースディレクトリを変更せず、新しい作業ツリーとインデックスでマージする。Git オブジェクト・ブランチ参照・通常のリポジトリ設定は共有されるため、完全に独立した環境ではない。

### 5.1 復旧用ブランチ・Worktree を作成

3.2・3.3 で記録した変数を引き続き利用する。元のリポジトリで実行する。

```bash
RECOVERY_BRANCH="recovery/main-merge-$STAMP"
RECOVERY_DIR="$HOME/dotfiles-merge-$STAMP"

git worktree add -b "$RECOVERY_BRANCH" "$RECOVERY_DIR" "$ORIGINAL_HEAD"
git worktree list

cd "$RECOVERY_DIR"
git status
git rev-parse HEAD
```

新しい作業ツリーが clean で、HEAD が ORIGINAL_HEAD と一致すること。既存のブランチ・ディレクトリと名前が衝突する場合は別の名前を使用する。

### 5.2 復旧用 Worktree でマージ

分岐している場合の例。Fast-forward 可能な場合は 3.5 の ff-only を用いる。

```bash
git merge --no-autostash --no-ff --no-commit "$MAIN_COMMIT"
```

成功した場合、3.6 と同じ要領で MERGE_HEAD、差分、ツリーハッシュを検証してからコミットする。

```bash
git commit -m "Merge main into $WORK_BRANCH"
```

ここで再度失敗した場合は無理に進めず、新しい Worktree を調査用に残す。6 の環境比較へ進む。

### 5.3 元の作業ブランチへ Fast-forward で反映

```bash
git status
git merge-base --is-ancestor "$ORIGINAL_HEAD" HEAD
echo "Original history preserved: $?"
git merge-base --is-ancestor "$MAIN_COMMIT" HEAD
echo "Main incorporated: $?"
```

両方が0であることに加え、3.7の差分確認と必要な検証を復旧用Worktreeで完了してから元のディレクトリへ戻る。同じコミットを同じ環境で検証済みなら結果を再利用し、パス・フック等の条件が変わる部分だけ追加確認する。

```bash
cd "$ROOT"
git status
git branch --show-current
git rev-parse HEAD
```

ブランチが WORK_BRANCH、HEAD が ORIGINAL_HEAD のまま、作業ツリーが clean である場合に限り実行する。

```bash
git merge --no-autostash --ff-only "$RECOVERY_BRANCH"
```

新たな三方向マージを行わずに、検証済みコミットへブランチを進める。元の作業ブランチが別途更新されていた場合や、この操作に失敗した場合は中断する。3.7・3.8 の最終検証と push を完了する。

### 5.4 後片付け

リモート反映・テストが成功した後、復旧用 Worktree が clean か確認する。

```bash
git -C "$RECOVERY_DIR" status
git merge-base --is-ancestor "$RECOVERY_BRANCH" HEAD
echo "Recovery history preserved: $?"
```

終了コードが 0 で、元の作業ツリーにいる場合のみ実行する。

```bash
git worktree remove "$RECOVERY_DIR"
git branch -d "$RECOVERY_BRANCH"
git worktree list
```

削除に失敗した場合は原因を確認し、強制削除は行わない。バックアップブランチは動作確認が済むまで保持し、不要になった段階で `git branch -d "$BACKUP_BRANCH"` により削除する。

## 6. Worktree でも復旧できない場合

同一リポジトリに別環境から同時アクセスするのではなく、独立した一時リポジトリで Termux ネイティブと proot Ubuntu を比較する。

```bash
(
    set -e
    export GIT_CONFIG_GLOBAL=/dev/null
    export GIT_CONFIG_NOSYSTEM=1
    TEST_DIR="$(mktemp -d)"
    printf 'Test repository: %s\n' "$TEST_DIR"
    git --version
    git init -b main "$TEST_DIR"
    cd "$TEST_DIR"
    git config user.name "Merge Test"
    git config user.email "merge-test@example.invalid"
    git config commit.gpgsign false

    printf 'base\n' > base.txt
    git add base.txt
    git commit -m "Initial commit"

    git switch -c feature
    printf 'feature\n' > feature.txt
    git add feature.txt
    git commit -m "Feature change"

    git switch main
    printf 'main\n' > main.txt
    git add main.txt
    git commit -m "Main change"

    git switch feature
    git merge --no-autostash --no-ff --no-commit main
    git status
    git commit -m "Merge main into feature"
    git merge-base --is-ancestor main HEAD
)
echo "Exit status: $?"
```

署名の無効化は、この例で新しく作るダミーリポジトリのローカル設定に限定する。実リポジトリの署名・フック設定は変更しない。

この例は今回実行していない。ユーザー固有のグローバル設定とシステム設定を除外する簡易テストであり、既存 dotfiles の状態を再現するものではない。検証用リポジトリは結果確認後に必要に応じて削除する。

| 結果 | 判断 |
| --- | --- |
| 両環境で成功 | Git の基本マージ機能はテスト条件下で動作。既存リポジトリ、設定、作業ツリー固有の条件を調べる。 |
| proot のみ失敗 | proot や Ubuntu 版 Git のビルド、ファイル属性処理などを調査する。 |
| Termux のみ失敗 | Termux 版 Git やネイティブ環境固有の条件を調査する。 |
| 両環境で失敗 | 共通する Git バージョン、環境変数、ファイルシステム等を調査する。 |

Git バージョンが異なる場合は環境差だけが原因と断定しない。必要なら既存の正常な実行環境に独立したクローンを用意し、正確な取り込み対象と履歴を確認したうえで通常のマージを行う。元のリポジトリへの反映は Fast-forward のみとし、強制 push や履歴の書き換えを避ける。

## 7. chezmoi の実環境への適用

Git のマージだけでは、ホームディレクトリへ設定が反映されるとは限らない。逆に chezmoi の適用は他の設定変更やスクリプト実行を伴い得る。

- 復旧用 Worktree から直接 `chezmoi apply` しない。
- 実際に使用したい安定版・作業ブランチのソースを明示的に確認する。
- `chezmoi source-path`、リポジトリ内のブランチ、`chezmoi diff` を確認する。
- マージに含まれる他の変更も確認し、必要なときだけ対象を限定するか、全体適用を意図して `chezmoi apply` を実行する。
- シェルを再起動し、変更したエイリアス等を確認する。
- 認証・バックアップ・パッケージ更新などをテスト結果と混同しない。秘密情報をログや PR に記載しない。

ローカル main を別途更新したい場合は、作業状態が clean、main に未公開コミットがなく、別 Worktree で使用中でないことを確認してから次を実行する。

```bash
git switch main
git pull --ff-only origin main
```

失敗したら状態を調べる。保護ルールに従い、main の直接 push や強制リセットは行わない。

## 8. 原案の障害記録と今回の確認範囲

以下は持ち込まれた原案の記載であり、今回の調査で再現・追認した結果ではない。PR番号・HEAD・環境等が今回の障害と同じであるとも確認していない。

| 項目 | 原案の記載（今回未検証） |
| --- | --- |
| PR | #40、main 側のマージコミット 4a730a8 |
| 元の作業ブランチ | security/proton-pass-post-quantum（当時 HEAD: 8842370） |
| Git / 環境 | 2.53.0 / proot Ubuntu aarch64 |
| 症状 | ローカル main の更新成功後、通常マージが fatal: stash failed で失敗 |
| 作業ツリー | clean、残留 MERGE_HEAD・MERGE_AUTOSTASH・index.lock なし |
| 単独 stash | git stash create は終了コード 0 |
| マージシミュレーション | 競合なし、ツリー ad061ed9dfde776718f8f3458495912908d67f7a |
| トレース | merge から呼ばれた stash が終了コード 1、親 merge が 128 |
| refresh | git update-index --refresh 成功後もマージ失敗 |
| 並列プリロード無効化 | core.preloadIndex=false でも終了コード 128。最後の詳細ログは未確認 |
| 環境別確認 | ユーザー報告により proot Ubuntu・Termux ネイティブの双方でマージ成功を確認 |

最後の成功報告が実際の dotfiles の Worktree 復旧か最小構成の再現テストか、また元の作業ブランチへの最終反映・push が済んだかは、今回の報告だけからは区別できない。根本原因の解消を断定しない。

今回の利用者報告は、PR #42の確認・main更新・作業ブランチ削除後、長期作業ブランチへの取り込みが`failed: stash failed`で失敗したというもの。マージやWorktree復旧の成功は今回報告されていない。

文書調査開始時点の読み取り調査では、作業ブランチが`security/proton-pass-post-quantum`、HEADが`b33fbdf`、Gitが2.53.0であることを確認した。既存の`lefthook.yml`・GitHub Actions定義・PRテンプレートを照合し、Git設定はautostash・pull方式・hooksPath・署名・stashエイリアスに絞って確認した。照合した設定項目は出力なしで、未設定を示す終了コード1だった。設定値全体や秘密情報は取得していない。

調査開始時点のsecurityブランチの`home/dot_gitconfig.tmpl`には`alias.stash`等の旧定義が残る一方、今回確認した有効な設定に`alias.stash`はなかった。管理ソースと適用済み設定の相違はあり得るが、今回のエラーとの因果関係は未特定である。GitHub側の保護設定は今回取得しておらず、既存文書の説明と現在の実設定を同一視しない。

<a id="main-merge-results"></a>

### PR #43・#44取り込み時の後続記録

PR #43を含むmainの取り込みで `stash failed` が再発した。PR #43・#44を取り込んだコミットはそれぞれ `685e79d` と `92fb1ae` で、別Worktreeで結果を確認した後、元の作業ツリーへfast-forwardした。障害の原因は未特定。[当時の経緯と検証結果](https://github.com/shioyakizakana/dotfiles/blob/09101ae586bfc7aa5be8c46807ec94cf47458670/docs/CODEX_HANDOFF.md?plain=1#L17-L24)

## 9. 実施チェックリスト

- [ ] 独立タスクの PR が main にマージ済み
- [ ] 作業ブランチ・origin・作業ツリー・中断中の操作を確認
- [ ] fetch して main と作業ブランチの履歴を確認
- [ ] 取り込み元のハッシュと元の HEAD を記録
- [ ] バックアップブランチ作成
- [ ] 競合の有無を確認し、適切なマージ方法を選択
- [ ] 異常時は状態を維持し、Worktree で復旧
- [ ] 差分と双方の祖先関係を確認
- [ ] 変更に必要な検証を実施し、make checkの実施・未実施と理由を記録
- [ ] 作業ブランチへの push とリモート反映を確認
- [ ] 必要な場合のみ chezmoi を適用し、実機確認
- [ ] 復旧用 Worktree と一時ブランチを整理

## 参考

- [Git: git-merge](https://git-scm.com/docs/git-merge)
- [Git: git-merge-tree](https://git-scm.com/docs/git-merge-tree)
- [Git: git-worktree](https://git-scm.com/docs/git-worktree)
- [Git: git-merge-base](https://git-scm.com/docs/git-merge-base)
- [Git: git-stash](https://git-scm.com/docs/git-stash)
- [Git v2.53.0 の merge 実装](https://github.com/git/git/blob/v2.53.0/builtin/merge.c)
- [Git v2.53.0 の stash 実装](https://github.com/git/git/blob/v2.53.0/builtin/stash.c)

原案には、Git 2.56.1の一時リポジトリでWorktreeの作成・マージ・ツリー照合・Fast-forward・祖先確認・後片付けが成功したと記載されている。この記載は原案の報告として保持し、今回の検証結果とは扱わない。今回行うのは文書・リンク・図・構文の確認であり、本リポジトリのマージや実機での復旧、設定変更は実施していない。
