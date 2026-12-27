# 単体テストとGit hooksの見直し

2026-11-29時点の作業ブランチで、`tests/test_*.py`の28ファイル・423件を対象に、関数名・本文の一致・アサーション・準備処理を調査した。候補箇所は関連実装やfixtureも読んで確認した。長い名前だけを理由に削除するテストは確認できなかった。今回の変更では、冗長な名前と説明文の完全一致を整理し、静的検証と動作テストを実行するタイミングを分けた。

## 命名と重複の確認結果

テスト名は中央値52文字、最長77文字だった。70文字を超えるものは10件あるが、条件・安全性・互換性を区別するために必要な語も含まれる。字数上限は追加しない。

| 対象 | 判断と対応 |
| --- | --- |
| `test_environment_policy.py`のmiseの更新保留 | 具体的な期間の列挙を`test_mise_release_delays`へ短縮。24時間・3日の期待値は本文に維持 |
| `test_bootstrap_tools.py`の読み取り専用診断 | `test_check_reports_manual_dependencies_without_writes`へ短縮。依存の表示・HOMEへの書き込み禁止は維持 |
| `test_shell_config.py`の定義の再読み込み・npm prefix | 重複する説明を短縮。CLIを実行しないこと、シェル状態と設定値の保持、絶対パス・存在確認は維持 |
| `test_push_scope.py`の特殊なファイル名 | `test_docs_with_unusual_paths_are_lightweight`へ短縮。空白・改行・日本語を含むパスは維持 |
| APTとHomebrewの辞退テスト | 本文は一致するが、異なるスクリプトとfixtureを検証するため両方維持 |
| Neovimの短いPythonテスト | Luaの検証fixtureを呼ぶものがある。Python側の行数だけを根拠に削除しない |

## 整理できる検証と維持する検証

| 優先度 | 対象 | 根拠・対応 |
| --- | --- | --- |
| 中 | `test_yazi_config.py`のキー定義と説明文 | 設定表の説明文まで完全一致させており、言い換えだけで失敗していた。キー・操作・引数の対応と必要な説明の有無を検証する形へ変更 |
| 低 | `smoke.bats`の存在確認18件 | ディレクトリと子ファイル、`.chezmoiroot`の存在と内容など重複候補がある。他のテストで読むファイルも含む。一方、`.gitconfig`など配置確認が主な検証となるファイルもあるため、全削除せず今回は維持 |
| 維持 | Proton Passのsetup・key_cache・recovery・completion | 認証対象の分離、権限、同時利用、期限切れ、失敗時の復旧を確認する。遅い結合テストも不要とは判断しない |
| 維持 | スナップショット・Termuxフォント | 既存ファイルの保護、整合性、部分失敗、再試行を確認する。ファイル操作の失敗系を省かない |
| 維持 | bootstrap・APT・Brew・mise・update_apps | 環境分岐、導入済み判定、辞退、失敗の伝播を確認する。対象外のコマンド起動を減らし、必要な分岐は残す |
| 維持 | シェル・環境制御・Neovim LSP/DAP/キーマップ・任意依存 | PATH、コマンドの引数、設定の互換性や衝突、依存不足時の動作を確認する |
| 維持 | instruction_budget・quality_gate・git_hooks・push_scope | 規約の上限、skip・依存不足の失敗判定、ステージ済み内容と送信コミットの選択を確認する |
| 維持 | Nim設定・プラグインの固定revision・公開依存manifest | 対応版・配布物・登録先の不一致を検出する。固定値という理由だけで削除しない |

存在確認の統合は、必要なファイル一覧と役割を整理してから行う候補として残す。

## フックの分担

| タイミング | 担当 |
| --- | --- |
| pre-commit | ステージ済み差分の空白と、対象ソースの構文・静的検証。内容はindexから読み、作業ツリーを書き換えない |
| pre-push | 通常の文書だけなら差分の空白確認。それ以外・判定不能時はunittestとBatsを全件実行 |
| CI・手動の`make check` | テンプレート展開・規約チェックを含む静的検証と全テスト |

単体テストや結合テストはpre-commitへ移さない。post-commitは失敗してもコミットを取り消せず、pre-rebaseやpost-checkoutは実行の目的が異なるため、配置先には選ばなかった。hookを省略したコミットや、別環境で作成したコミットの静的検証はCIまたは手動の`make lint`で確認する。

実行コマンド・対象・例外は[共通検証手順](../testing/checks.md)と[Git hooks](../testing/git-hooks.md)を参照する。Termux本体での通常のcommit・pushからの新しいフックの起動と待ち時間は未確認。

## 検証結果

2026-12-04の文書再編では、unittest 482件とBats 18件が成功し、skipは0件だった。既定の `make check` はshfmt 3.15.0の整形差で停止し、3.14.1を優先した `make lint` は成功した。翌日、Secret Service確認の構文を修正し、両方のshfmtで整形差がなく、偽busctlの終了コード0・1・42・127で修正前後の終了状態とメッセージが一致することを確認した。既定の `make check` も成功した。[修正と再確認の記録](https://github.com/shioyakizakana/dotfiles/blob/09101ae586bfc7aa5be8c46807ec94cf47458670/docs/CODEX_HANDOFF.md?plain=1#L93-L101)

見直し後のLinux作業環境で`make check`が成功した。静的検証・unittest 427件・Bats 18件が通過し、skipは0件。全体の所要時間は約3分33秒だった。フックの分担変更に対応する回帰テストを追加しており、調査開始時の423件とは区別する。

ステージ済み内容と作業ツリーが異なる場合、別index、空白・改行・日本語を含むパス、送信範囲の選択と失敗の伝播を隔離環境で確認した。これらのテストは、一時リポジトリだけでhookを導入し、実リポジトリのcommit・pushを呼ばない。

その後、利用者からTermux本体で修正後の`make check`がすべて成功したとの報告を受けた。Linux側の検証とは別の実機結果として記録する。途中で発生した復旧テストの不具合と修正は、[Termuxの検証記録](../testing/termux-checklist.md#フック見直し後のtermux検証2026-11-29)を参照する。
