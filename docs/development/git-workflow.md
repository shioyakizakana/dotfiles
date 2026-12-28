# Git 運用規約の案内

- 版: 1.0.0
- 原案作成日: 2026-12-18
- 対象: dotfiles の開発・保守（Termux、proot Ubuntu、WSL2、ネイティブ Linux）

## 1. 目的と適用範囲

chezmoi 管理の設定を安全に変更し、複数環境での再現性と長期保守性を維持する。単独開発であっても、変更単位の分離、レビュー可能な履歴、検証、復旧可能性を重視する。この文書は既存の規約と操作手順への案内として使い、操作権限やマージ方式は既存の正本に従う。

適用される作業規約は[AGENTS.md](../../AGENTS.md)、文書の選択と正本は[文書案内](../README.md#情報の正本管理表)に従う。詳細の正本は次のとおり。

| 情報 | 正本 |
| --- | --- |
| PR作成・レビュー・マージ・後片付け | [変更手順](../testing/pull-requests.md) |
| Issueテンプレート・ラベル | [Issueテンプレートとラベル](../testing/pull-requests.md#issue-templates-and-labels) |
| Gitフック・文書限定のpush判定 | [Git hooks](../testing/git-hooks.md) |
| 共通検証・CIの対象とskip | [共通検証](../testing/checks.md) |
| PR本文の構成 | [PRテンプレート](../../.github/pull_request_template.md) |

具体的な main の取り込み・復旧操作は [main の変更取り込み手順](./main-merge-guide.md) を参照する。

## 2. ブランチ管理

| 種別 | 命名例 | 用途 |
| --- | --- | --- |
| 安定版 | `main` | PR と必須チェックを通過した変更 |
| 機能 | `feature/example` | 新機能 |
| 修正 | `fix/shell-aliases` | 不具合・軽微な修正 |
| セキュリティ | `security/example` | セキュリティ基盤の改善 |
| 文書 | `docs/git-workflow` | 文書の追加・更新 |
| 保守 | `chore/example` | 依存関係・開発基盤の保守 |
| 退避 | `backup/pre-main-merge-*` | ローカルのコミット参照保全 |
| 復旧 | `recovery/main-merge-*` | 一時 Worktree による復旧 |

命名は推奨例であり、既存の命名規約がある場合は整合させる。原則として一つのブランチは一つの目的を持つ。main への直接 push、強制 push、保護ルールの安易な解除は禁止する。公開済み作業ブランチの履歴は原則として merge により維持する。

## 3. 標準開発フロー

```mermaid
flowchart TD
    A["origin/main を取得"] --> B["作業ブランチ作成"]
    B --> C["実装・差分確認・検証"]
    C --> D["コミット・作業ブランチへ push"]
    D --> E["PR 作成"]
    E --> F{"CI とレビュー成功"}
    F -->|いいえ| C
    F -->|はい| G["main にマージ"]
    G --> H["必要な作業ブランチへ取り込み"]
    H --> I["必要時のみ実環境へ適用"]
```

作業開始前に `git status`、`git remote -v`、`git worktree list` を確認する。未コミット変更や進行中の Git 操作があれば保全してから進む。次の例は clean な状態で実行する。各コマンドが失敗したら中断する。

```bash
git fetch origin
git switch --no-track -c fix/shell-aliases origin/main
```

既存ブランチと名前が衝突する場合は別名を選ぶ。変更対象を明示してステージングし、コミット前に `git diff --cached` と `git diff --cached --check` を確認する。コミットメッセージは Conventional Commits を推奨する（例 `fix(shell): シェルの別名の展開を修正`）。既存の署名・フック設定を維持する。

## 4. 割り込みタスク

| タスクの性質 | 起点 | 取り込み先 |
| --- | --- | --- |
| 現在の作業と独立し、先行反映が必要 | origin/main | main への独立 PR |
| 現在の作業に直接必要 | 現在の作業ブランチ | 現在の作業ブランチ |
| 現在の作業に依存するが分離したい | 現在の作業ブランチ | 親の作業ブランチへの PR 等 |

独立タスクを長期作業ブランチから分岐させると、未完成の変更まで main 向け PR に混入するおそれがある。先行反映が必要な場合は origin/main を起点とする。並行作業では別 Worktree を利用できるが、同じブランチを複数の Worktree で強制的にチェックアウトしない。

独立 PR のマージ後は [main の変更取り込み手順](./main-merge-guide.md) に従って長期作業ブランチを更新する。ローカル main の更新は必須ではない。

## 5. 検証と品質保証

- [共通検証](../testing/checks.md)に従い、変更に必要な検証を選ぶ。`make check`を実行した場合は結果を記録し、未実施の場合は理由を記す。
- pre-commitはステージ済み差分、pre-pushは送信範囲を確認する。通常のMarkdownだけのpushは空白確認、それ以外は`make test`を実行する。CIの`check`は`make check`を実行し、フックとは別の検証として扱う。
- 文書のみの変更ではリンク、Markdown、Mermaid、必要な文書ビルド等を確認する。既存の必須チェックは維持する。
- Termux、proot Ubuntu、WSL2、ネイティブ Linux のうち影響する環境を明記する。未検証・skip は理由を記録する。
- 同一コミットへの重複検証は既存の検証を維持する範囲で整理する。失敗を回避するためにフックや CI を無効化しない。
- 秘密情報、認証情報、実環境の個人データをコミットやログに含めない。

## 6. Pull Request

main への取り込みは PR を必須とする。タイトルは変更の目的を簡潔に表す。本文はリポジトリの `.github/pull_request_template.md` に従い、以下の区分を維持する。

- 目的（関連 DF 項目・Issue があれば記載）
- 変更内容・影響範囲
- 検証結果（実行コマンド、結果、環境、未実施理由）
- マージ後の適用操作・注意点

作成・チェック・マージのコマンドは[既存の変更手順](../testing/pull-requests.md#コミットしてprを作る)を使う。マージ方式は、個々のコミットを維持する既存のマージコミット方式の例に従う。別の方式を選ぶ場合は、履歴とブランチ削除への影響を確認する。GitHub側で許可される方式や現在の保護ルールは、実行時に利用者が確認する。今回の文書調査ではGitHubの設定を取得・変更していない。

## 7. 異常時と復旧

マージ失敗時は HEAD、作業ツリー、進行中の操作、stash の状態を確認し、履歴の保全を優先する。今回報告された`failed: stash failed`の根本原因は未特定である。[Worktreeを用いた復旧手順案](./main-merge-guide.md)は状態を保全して別の作業ツリーを試す候補であり、成功や原因解消を保証するものではない。

`git reset --hard`、`git clean -fd`、`git stash clear`、強制 push、インデックスの強制削除を標準復旧操作としない。退避ブランチは未コミット変更やストレージ障害を保護しないため、必要に応じて別途バックアップを行う。

SSH 切断と GitHub のルール違反は別問題として扱う。`GH013` の場合は push 先と保護ルールを確認し、PR 経由の運用に戻す。

## 8. chezmoi適用と環境管理

Gitへの反映と実環境への適用は別工程とする。`chezmoi source-path` とソースのブランチを確認し、`chezmoi diff` で変更を確認した後、必要な場合のみ適用する。復旧用 Worktree から直接適用しない。認証、パッケージ更新、スクリプト実行を伴う場合は影響を確認する。管理ファイルを廃止・移行する場合は[展開ソースの規約](../../home/AGENTS.md#managed-file-migration)に従い、適用前に旧ファイルの削除予定を確認する。

## 9. Codexとの協業

Codexにはタスクの目的、対象ブランチ、変更範囲、検証条件を明示する。現在の作業と無関係な修正は別タスクとして扱う。並行実行時は Worktree を分離し、同一作業ツリーの同時編集を避ける。

PR 本文は実際の差分と検証結果に基づいて作成する。未実施のテストを成功と記載しない。明示的な指示がない限り、Codexはpush、PR の送信・マージ、chezmoiの実環境適用を行わない方針とする。AGENTS.mdには既にdocs/README.mdへの参照があるため、今回は文書案内に本書を登録する。AGENTS.mdへの参照追加や新たな規約の採用は行わない。

## 10. 完了条件

- [ ] 変更がタスクの目的に限定されている。
- [ ] 必要な検証と差分確認が完了している。
- [ ] PR本文に実施・未実施の結果が正しく記載されている。
- [ ] main への取り込みが保護ルールに従っている。
- [ ] 必要な並行作業ブランチに main の変更を取り込んだ。
- [ ] 実環境への適用の要否と結果を区別して記録した。
- [ ] 不要な一時 Worktree・ブランチを安全に整理した。

## 参考

- [main の変更取り込み手順](./main-merge-guide.md)
- [GitHub CLI: gh pr create](https://cli.github.com/manual/gh_pr_create)
- [GitHub CLI: gh pr checks](https://cli.github.com/manual/gh_pr_checks)
- [Git: git-worktree](https://git-scm.com/docs/git-worktree)

元の障害記録の扱いと未確認事項は、[取り込み手順案の記録](./main-merge-guide.md#8-原案の障害記録と今回の確認範囲)に記載する。手順書の参照は操作承認ではない。
