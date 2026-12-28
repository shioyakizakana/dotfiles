# ネイティブTermuxの引き継ぎ

## 再開前の確認

適用AGENTS.mdを読み、Termux本体の作業コピーでブランチ・HEAD・未コミット変更を確認する。Termux用の実行ファイルと導入手順は[依存手順](setup/dependencies.md)を参照する。環境をまたぐ作業は[全体引き継ぎ](CODEX_HANDOFF.md)、終了時の記録は[再開と更新の手順](README.md#handoff-workflow)を使う。

## 実機で確認を続ける項目

| 作業 | 再開前に確認すること |
| --- | --- |
| USBからの復旧 | [ダミー復元の実機結果](testing/termux-usb-recovery.md)で試験対象 `b5d10e1` と同一端末での確認範囲を調べる。独立復旧は[USBの残件](testing/termux-usb-storage.md)を、現用データの `create` は[バックアップの確認範囲](setup/proton-pass.md)を参照する |
| Proton Pass・鍵キャッシュ | [現行状態](setup/proton-pass.md#現在の状態)で修正後のTermux実機・異常系の確認範囲を調べる |
| TideFTP | [Termuxの保存・再起動手順](setup/tideftp-termux.md#保存と再起動の確認)と、[正式版・共通化後の確認範囲](setup/tideftp-termux.md#原因と確認範囲)を確認する |
| Neovimの初回用ツール導入 | [一括導入の記録](setup/dependencies.md#neovim用ツールの一括導入)を参照する。未導入の検証環境を用意できるまで保留 |
| TermuxのtmuxからProot Ubuntuでeditpromptを開く | [全体引き継ぎの作業ブランチ](CODEX_HANDOFF.md#作業中のブランチ)を確認し、Termux側の設定を読み直したうえで、[起動手順](setup/neovim-dependencies.md#editprompt-proot-tmux)を実機で確認する |

## 確認済みの範囲を調べる

- [実機チェックリスト](testing/termux-checklist.md)に基礎構築、hook、共通テスト、zeno・fzf、Neovimの記録がある。[12月27日の共通テスト](testing/termux-checklist.md#termux-common-tests-2026-12-27)とUSBダミー復元は別の記録。
- Yaziの4操作は[YaziのTermux実機記録](testing/yazi-public-plugins.md)、USBの構成・操作は[USBストレージ手順](setup/termux-usb-storage.md)を参照する。

<a id="現在の到達点2026-11-22"></a>
<a id="現在の到達点2026-11-23"></a>
<a id="現在の到達点2026-11-27"></a>
<a id="現在の到達点2026-11-28"></a>

## 過去版と移行先

旧日付のリンクから来た場合は、[インデックス化前のTermux版](https://github.com/shioyakizakana/dotfiles/blob/09101ae586bfc7aa5be8c46807ec94cf47458670/docs/CODEX_TERMUX_HANDOFF.md?plain=1)と[移行先一覧](README.md#handoff-migration)を参照する。
