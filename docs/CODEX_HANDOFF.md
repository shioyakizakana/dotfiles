# Codex開発引き継ぎ

## 再開前の確認

2027-01-01時点。作業環境はProot Ubuntu 26.04.1 LTS（ARM64）。適用される[AGENTS.md](../AGENTS.md)と[引き継ぎの更新手順](README.md#handoff-workflow)を読み、`git --no-optional-locks status --short --branch --untracked-files=all` と `git log -1 --oneline` で現在の状態を確認する。適用、外部取得、認証、削除、コミット、pushの可否は現在の依頼と規約で判断する。ネイティブTermux固有の作業は[Termux引き継ぎ](CODEX_TERMUX_HANDOFF.md)から始める。

<a id="research-skills-resume"></a>

## 図解・外部ソース調査の再開位置

目的は、入門向けの図解、詳細な技術図解、外部実装の調査を使い分け、長期保存する根拠をMarkdownに残せるようにすること。配布元と版、保存先、試験結果は[Skill運用文書](setup/dependencies.md#外部スキルと文章チェック)を参照する。

- 作業ブランチは `chore/review-research-skills`。比較基点は `main` の `9ec9cae`（PR #51の取り込み）。開発ディレクトリ、図解Skillとプレビュー、PR #50の検証記録、引き継ぎを分けてコミットした。再開時にブランチの先端と作業ツリーを確認する。新規Issue・PRの作成は未実施。
- [PR #51](https://github.com/shioyakizakana/dotfiles/pull/51) のAstro LSP登録と整形待機時間は `main` に取り込み済み。利用者はGitHub Actionsと文書サイトのビルドの成功を確認した。[Astroの検証記録](setup/neovim-dependencies.md#astro-lspの確認)
- PR #50も取り込み済み。Proot Ubuntuでの取り込み後の確認は[editpromptの検証記録](testing/termux-checklist.md#termux-proot-editprompt)を参照する。個人サイト側のPR #1は統合済み。今回のローカル確認では、移動後のサイト作業コピーは `main` の `2d7ad03` でクリーンだった。

| 作業 | 収録内容と適用状況 |
| --- | --- |
| 開発ディレクトリと一時領域 | `docs/README.md`、`docs/development-directory/{common,linux,windows}.md`、`docs/.vitepress/config.test.mjs`、`home/dot_gitconfig.tmpl`、`home/dot_config/shell/env.sh.tmpl`、`home/dot_config/nvim/lua/config/keymaps.lua`、`tests/{test_environment_policy,test_shell_config,test_neovim_keymaps}.py`。Prootで `~/00-mydev` へ集約済み。旧 `~/repo` と `~/workspace` は互換リンク。ghqと `TMPDIR` は適用済み。Neovimの `<leader>dev` はソースのみ更新。承認済みの一時項目の削除は完了。残存物の削除と構成の見直しは、必要になるまで保留。 |
| 図解Skillと閲覧 | `eli5`、固定版 `visual-explainer` のリンク、`preview-html`、Zsh補完、構文チェックと回帰テスト、運用文書を追加した。固定版の外部Skillとプレビュー・補完はProotに適用済み。`eli5` はProot実環境への適用待ち。 |
| 検証と引き継ぎ | [PR #50の取り込み後の確認](testing/termux-checklist.md#termux-proot-editprompt)、[今回の全体検証](testing/checks.md#proot-check-2027-01-01)、全体版とTermux版の引き継ぎを更新した。 |

### 維持する設計

- `eli5` は依存なしの共通Skill、`visual-explainer` は確認したコミットの外部Skill。後者は本体を手動で配置し、chezmoiはリンクだけを管理する。通常の一括更新に組み込む案は、確認済みの版を維持するため見送った。共通AGENTS.mdの追記は保留し、手順は既存の運用文書に置く。
- 一時HTMLは `~/tmp/work-logs/<プロジェクト名>/`。CLI用の既定値は `~/tmp/tools` で、明示された `TMPDIR` を維持する。プレビューは指定ファイルと対応する幅別PNGをループバックで配信する。MCP、動画出力、自動ブラウザ起動は試験対象外。詳細は[一時領域の規約](development-directory/linux.md#tmp-directory)と[閲覧手順](setup/dependencies.md#androidブラウザでのプレビュー)を参照する。

### 検証済みの範囲と確認待ち

- `preview-html` を `make lint` とコミット前のPythonの構文チェックに追加した。2027-01-01にProot Ubuntuで未コミット差分を含む `make check` が通過した。[結果と一時領域の条件](testing/checks.md#proot-check-2027-01-01)を参照する。
- ghqと `TMPDIR` の実装段階で `TMPDIR=/tmp python3 -B -m unittest discover -s tests -p test_shell_config.py` が34件、同じ方法で `test_environment_policy.py` が36件成功。実設定から ghq の実体とBash・Zshの未設定・空・明示値も確認した。外部Skill追加後には `test_environment_policy.py` の `-k skills` と `-k visual_explainer` が各1件成功した。
- 開発ディレクトリのリンクとキーマップの修正時に `node --test docs/.vitepress/config.test.mjs` が24件、`python3 -B -m unittest discover -s tests -p test_neovim_keymaps.py` が11件成功。隔離したPages用ビルドとNeovimでも確認した。最終差分一式のCIは未確認。
- [プレビューの運用記録](setup/dependencies.md#androidブラウザでのプレビュー)に利用者のEdge確認がある。追加形式はCodexがループバックで配信を確認し、利用者は通常Zshからコマンドとパス補完が動作することを確認した。faviconの404とクライアント切断時の `BrokenPipeError` があってもHTML・PNGは閲覧できたため、再現する表示障害が出たときに調査する。
- Proot Ubuntuで `visual-explainer` の導入確認が完了した。引き継ぎ後の新規セッションで、利用者が `/skills` から選択して挿入できた。[固定版の配置と更新](setup/dependencies.md#固定版の配置と更新)
- Proot Ubuntuに `opensrc 0.7.3` をmiseで常設し、起動を確認した。一時領域では固定版ソースの取得と通信なしでのキャッシュ再利用も確認した。[opensrcの試験結果](setup/dependencies.md#opensrcで外部ソースを調べる)
- `eli5` は隔離HOMEで配布先を確認済み。Proot実環境への適用と呼び出しは未確認。ネイティブTermuxではHTML生成とAndroid版Edgeでの閲覧を確認した。[入門向けの図解](setup/dependencies.md#入門向けの図解)

### 次の作業

#### Proot UbuntuでPonytailの導入を検証する

[Termuxの検証記録](testing/termux-checklist.md#termux-ponytail-install)では、Gitの取得先を端末内に限定して初回導入と再実行を確認した。Prootでの実機検証とGitHubからの新規取得は未実施。

1. Proot側のdotfiles作業コピーで `chore/review-research-skills` のHEADと未コミット変更を確認する。リモートとの同期が必要な場合は、その環境で通信の承認を確認する。Proot側の `mise`、`codex`、`node`、`git`、`python3`、`make` の実体を確認し、Termuxのプラグインキャッシュや信頼設定はコピーしない。
2. [導入手順](setup/dependencies.md#codex用ponytailの導入)に沿って、Prootの作業コピーから `mise run codex:install-ponytail` を実行する。新規取得・導入には今回の検証環境で承認を得る。手動導入済みの固定版を検出した場合はその結果を記録し、初回導入を試す場合は別の隔離HOMEとCODEX_HOMEを使う。版や取得元が異なり停止した場合は既存設定を保持する。
3. `codex plugin list --marketplace ponytail --json` で `ponytail@ponytail` の版が `5.4.0`、状態が有効であることを確認する。取得した本体のHEADがカタログのコミットと一致することを確かめ、同じmiseタスクを再実行して再取得を省くことを確認する。
4. Proot側の新しいCodexスレッドで `/skills` に7件、`/hooks` に[対象の3件](setup/dependencies.md#codexで信頼するフック)が表示されることを確認する。新規導入時は信頼前の状態も記録し、信頼の選択は利用者に委ねる。対象HEAD、ツールの版、取得元、初回・再実行の結果を[依存手順](setup/dependencies.md#codex用ponytailの導入)に記録する。

ネイティブTermuxでの `opensrc` 導入試験は、Android arm64への対応を確認できるまで保留する。[Termuxの引き継ぎ](CODEX_TERMUX_HANDOFF.md#opensrcの導入試験を検討する)

<a id="保留と後続作業"></a>

## 保留中の確認

現在の依頼に関係する項目だけ開き、対象環境・検証済みの範囲・残件を確認する。

| 作業 | 再開時に読む記録 |
| --- | --- |
| Proton Passの認証・鍵キャッシュ | [実機の残件](setup/proton-pass.md#現在の状態)から、起動失敗・中断時の確認や原因未特定の事象を選ぶ。プロジェクト別SOPS・mise連携は共通化の必要性を確認してから設計する |
| Proton Drive | [転送中断・復旧の残件](proton-drive/backup-policy.md)、[容量集計](proton-drive/retention-policy.md#読み取り専用の容量集計)、[構成と実機確認](proton-drive/directory-policy.md) |
| TideFTP・Yazi | [TideFTPの環境別確認](setup/tideftp.md#確認済みの範囲)、[Yaziの確認順序](setup/yazi-dependencies.md#次の作業と確認順序) |
| Neovim | [NV表](setup/neovim-dependencies.md#修正候補と推奨順序)から、初回取得・復旧・sqls・未確認環境を確認する |
| Git運用・Git設定 | PR #49の変更はmainへ反映済み。[Issueテンプレートの切り替えとラベル登録](testing/pull-requests.md#issue-templates-and-labels)はGitHub側の確認待ち。グローバルGit設定の配置変更は保留。[Git設定の限定適用](setup/bootstrap.md#git-config-migration)、[pre-pushの一時領域](testing/git-hooks.md#pre-push-tmpdir)、[main取り込み時の障害記録](development/main-merge-guide.md#main-merge-results) |
| その他の監査項目 | [DF管理表](reviews/dotfiles-audit.md#b-改善項目の一覧)から対象の記録へ進む |

<a id="別環境で再開する手順"></a>

## 環境別の確認先

適用対象は[環境別制御](testing/environment-matrix.md#導入対象の期待値)で確認する。TermuxとProotの作業コピー・生成hook・実行ファイルは分ける。

| 環境・検証方法 | 参照先 |
| --- | --- |
| ネイティブTermux | [Termux引き継ぎ](CODEX_TERMUX_HANDOFF.md)、[実機チェックリスト](testing/termux-checklist.md) |
| Proot Ubuntu | [TermuxとProotの実機記録](testing/termux-checklist.md)、対象機能の手順と結果。Codexから実行するときは[Prootでの検証条件](testing/checks.md)を確認する |
| WSL2・QEMU・ネイティブUbuntu | [環境別制御](testing/environment-matrix.md)と機能別記録を確認する。検証結果は各環境の該当操作ごとに確認する |
| Codex隔離・モック・CI | [環境別テストの範囲](testing/environment-matrix.md)と[共通検証](testing/checks.md)。結果の根拠は機能別の検証記録・PR・CIで確認する |

<a id="security-resume"></a>

## 過去版と移行先

- 旧securityブランチの再開位置、修正後のTermux共通テストとUSB試験の違いは[移行先一覧](README.md#handoff-migration)からたどれる。
- [インデックス化前の全体版](https://github.com/shioyakizakana/dotfiles/blob/09101ae586bfc7aa5be8c46807ec94cf47458670/docs/CODEX_HANDOFF.md?plain=1)に、当時の作業状態・実装経緯・検証証跡を保存している。
