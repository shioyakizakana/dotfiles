# Codex開発引き継ぎ

## 再開前の確認

この引き継ぎの基点はPR #49を取り込んだ `main` の `ae4a7c7`。再開時は適用AGENTS.mdを読み、作業コピーのブランチ・HEAD・未コミット変更と実行環境を確認する。操作は現在の依頼と規約に従う。[再開と更新の手順](README.md#handoff-workflow)

ネイティブTermux固有の作業は[Termux引き継ぎ](CODEX_TERMUX_HANDOFF.md)から始める。

## 作業中のブランチ

`fix/neovim-barbar-editprompt-snippets` では、Termuxのtmux内でProot Ubuntu側のeditpromptを開く設定を実装し、隔離環境でAlt+qの転送を確認済み。次は[起動手順](setup/neovim-dependencies.md#editprompt-proot-tmux)に沿って、Android実機での転送・デタッチとクリップボード連携を確認する。[調査と検証の記録](testing/termux-checklist.md#termux-proot-editprompt)

<a id="保留と後続作業"></a>

## 保留中の確認

現在の依頼に関係する項目だけ開き、対象環境・検証済みの範囲・残件を確認する。

| 作業 | 再開時に読む記録 |
| --- | --- |
| Proton Passの認証・鍵キャッシュ | [実機の残件](setup/proton-pass.md#現在の状態)から、起動失敗・中断時の確認や原因未特定の事象を選ぶ。SOPS・mise連携は対象プロジェクトが決まってから設計する |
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
