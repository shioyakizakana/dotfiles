# ネイティブTermuxの引き継ぎ

## 再開前の確認

適用AGENTS.mdを読み、Termux本体の作業コピーでブランチ・HEAD・未コミット変更を確認する。Termux用の実行ファイルと導入手順は[依存手順](setup/dependencies.md)を参照する。環境をまたぐ作業は[全体引き継ぎ](CODEX_HANDOFF.md)、終了時の記録は[再開と更新の手順](README.md#handoff-workflow)を使う。

## 今回のセッションとの境界

開発ディレクトリと図解Skillの変更、適用、全体検証はProot Ubuntuで実施した。作業ブランチ、コミットした変更と図解Skillの確認状況は[全体版の再開位置](CODEX_HANDOFF.md#research-skills-resume)を参照する。Prootの設定や依存、外部Skillの配置をTermux本体へ持ち込む前に、今回の依頼範囲とTermux側の作業コピーを確認する。

図解の確認では、Proot側で動くプレビューのURLを、利用者がAndroid版Edgeへの直接入力とTermux本体の `termux-open-url` の両方で開けた。[確認結果と手順](setup/dependencies.md#androidブラウザでのプレビュー)を参照する。ネイティブTermuxでも `visual-explainer` の導入、HTML生成、対話画面での選択と挿入を確認した。[固定版の実機確認](setup/dependencies.md#固定版の配置と更新)を参照する。利用者はTermux本体の `preview-html` で開発ディレクトリの図解を配信し、表示されたURLをAndroid版Microsoft Edgeに入力して閲覧できた。同じ環境で `preview-html` のZsh補完も確認済み。

開発ディレクトリはTermux本体でも移行済み。旧パスの互換リンク、ghqでの検索、Neovimの移動先は[実機記録](testing/termux-checklist.md#termux-dev-directories)を参照する。

Ponytailの固定版導入は[Termuxで検証済み](testing/termux-checklist.md#termux-ponytail-install)。次は[Proot Ubuntuの検証手順](CODEX_HANDOFF.md#proot-ubuntuでponytailの導入を検証する)から再開する。

## 実機で確認を続ける項目

| 作業 | 再開前に確認すること |
| --- | --- |
| USBからの復旧 | [ダミー復元の実機結果](testing/termux-usb-recovery.md)で試験対象 `b5d10e1` と同一端末での確認範囲を調べる。独立復旧は[USBの残件](testing/termux-usb-storage.md)を、現用データの `create` は[バックアップの確認範囲](setup/proton-pass.md)を参照する |
| Proton Pass・鍵キャッシュ | [現行状態](setup/proton-pass.md#現在の状態)で修正後のTermux実機・異常系の確認範囲を調べる |
| TideFTP | [Termuxの保存・再起動手順](setup/tideftp-termux.md#保存と再起動の確認)と、[正式版・共通化後の確認範囲](setup/tideftp-termux.md#原因と確認範囲)を確認する |
| Neovimの初回用ツール導入 | [一括導入の記録](setup/dependencies.md#neovim用ツールの一括導入)を参照する。未導入の検証環境を用意できるまで保留 |

<a id="opensrcの導入試験を検討する"></a>

### opensrcの導入は保留

公式版0.7.3にはAndroid arm64向けの配布物がない。ネイティブTermuxでの導入試験は、対応を確認できた時点で再検討する。その際は取得・導入の承認を得て、Termux側の一時領域で起動を試す。Prootの実行ファイルとキャッシュは共用しない。[配布物の調査結果](setup/dependencies.md#opensrcで外部ソースを調べる)

## 確認済みの範囲を調べる

- [実機チェックリスト](testing/termux-checklist.md)に基礎構築、hook、共通テスト、zeno・fzf、Neovimの記録がある。[12月27日の共通テスト](testing/termux-checklist.md#termux-common-tests-2026-12-27)とUSBダミー復元は別の記録。
- [editpromptの実機記録](testing/termux-checklist.md#termux-proot-editprompt)にTermuxとProot UbuntuのAlt+q転送、クリップボード連携、デタッチ後の復帰時のプロンプト転送の確認結果がある。
- Yaziの4操作は[YaziのTermux実機記録](testing/yazi-public-plugins.md)、USBの構成・操作は[USBストレージ手順](setup/termux-usb-storage.md)を参照する。

<a id="現在の到達点2026-11-22"></a>
<a id="現在の到達点2026-11-23"></a>
<a id="現在の到達点2026-11-27"></a>
<a id="現在の到達点2026-11-28"></a>

## 過去版と移行先

旧日付のリンクから来た場合は、[インデックス化前のTermux版](https://github.com/shioyakizakana/dotfiles/blob/09101ae586bfc7aa5be8c46807ec94cf47458670/docs/CODEX_TERMUX_HANDOFF.md?plain=1)と[移行先一覧](README.md#handoff-migration)を参照する。
