# 文書案内と情報の正本

作業に必要な文書を下の表から選ぶ。READMEは全体の概要、setupは現行仕様と操作、testingは検証方法と結果、reviewsは監査・過去の判断を説明する。引き継ぎは再開位置の案内であり、仕様・検証結果の正本を置き換えない。

## 作業別の読み順

エージェントは最初に適用AGENTS.mdを確認し、対象作業に応じて手順書とSkillを読む。以下の全項目を毎回読む必要はない。文書内のコマンドは実行許可ではなく、操作承認はAGENTS.mdと現在の依頼に従う。

| 作業 | 最初に読む文書 | 関連Skill・根拠 |
| --- | --- | --- |
| 新しい環境の構築 | [初期構築](setup/bootstrap.md)、[依存](setup/dependencies.md) | [環境別制御](testing/environment-matrix.md) |
| 認証・PAT・鍵キャッシュ | [Proton Pass](setup/proton-pass.md)、[脅威モデル](setup/proton-pass.md#脅威モデルと受容するリスク)、[耐量子鍵への移行](setup/proton-pass.md#従来のage鍵から耐量子鍵への移行) | [秘密管理の確認](../.agents/skills/secret-management-review/SKILL.md) |
| スクリプト・導入・更新の変更 | [依存](setup/dependencies.md)、[更新方針](setup/tool-version-policy.md) | [実装規約](../.agents/skills/dotfiles-script-maintenance/SKILL.md)、[環境別制御](testing/environment-matrix.md) |
| テンプレート・環境フラグの変更 | [環境別制御](testing/environment-matrix.md) | [隔離検証](../.agents/skills/chezmoi-template-validation/SKILL.md) |
| テストの実行・選択 | [共通検証](testing/checks.md) | [テストSkill](../.agents/skills/dotfiles-test-runner/SKILL.md)、[対応表](../.agents/skills/dotfiles-test-runner/references/commands.md) |
| Neovim・LSP・保存復旧 | [Neovimの現行構成](setup/neovim-dependencies.md)から対象の個別手順 | NV表と対象言語の検証記録 |
| Yazi／TideFTP | [Yazi](setup/yazi-dependencies.md)／[TideFTP](setup/tideftp.md) | 各文書の環境別手順・結果 |
| TermuxのUSBストレージ | [手動構成と操作](setup/termux-usb-storage.md)、[実機結果](testing/termux-usb-storage.md) | SAF・SFTP・rclone。自動展開と独立復旧は別に確認 |
| Git hooks・Issue・PR | [Git hooks](testing/git-hooks.md)、[変更手順](testing/pull-requests.md) | [一時領域](testing/git-hooks.md#pre-push-tmpdir)、[検証仕様](testing/checks.md) |
| Git運用・長期ブランチへのmain取り込み | [運用規約の案内](development/git-workflow.md)、[取り込み手順案](development/main-merge-guide.md) | PR・フック・共通検証の詳細は既存の正本を参照 |
| セッション再開 | [全体引き継ぎ](CODEX_HANDOFF.md)または[Termux引き継ぎ](CODEX_TERMUX_HANDOFF.md) | [再開と更新の手順](#handoff-workflow) |
| 過去の判断・未解決事項 | [DF監査](reviews/dotfiles-audit.md)、対象の履歴・NV表 | 原因未特定を推測で完了扱いにしない |

```mermaid
flowchart TD
    H[README: 全体概要] --> D[文書案内: 作業を選択]
    A[適用AGENTS: 作業制約] --> D
    D --> S[setup: 現行仕様と操作]
    D --> T[testing: 検証方法と結果]
    D --> K[対象Skill: 作業の進め方]
    S --> R[reviews: 必要な履歴・監査だけ参照]
    T --> R
```

## 情報の正本管理表

概要の再掲は許容するが、詳細を変更するときは下表の文書を更新し、他文書では必要な概要とリンクだけを保つ。設定値の実値は設定・manifest・導入ソースで管理し、文書は理由と変更手順を説明する。文書とコードが食い違った場合は根拠を示し、再編を理由に仕様を変更しない。

| 情報 | 正本 | 他文書で扱う範囲 |
| --- | --- | --- |
| 目的・特徴・主要構成 | [README](../README.md) | 短い紹介と参照 |
| 文書の責務・選び方 | 本書 | 案内リンク |
| 初期構築の順序・前提・適用時の注意 | [初期構築](setup/bootstrap.md) | READMEには概要と重要な注意 |
| 導入担当・共通シェル・外部スキル・文章検証の準備 | [設定と依存](setup/dependencies.md) | 個別機能には必要条件だけ |
| 認証・保存先・プロファイル・TTL・移行・復旧 | [Proton Pass](setup/proton-pass.md) | 操作概要と参照 |
| Proton Driveの分類・命名・保存判断・バックアップ方針・保持期間 | [Proton Drive運用規約](proton-drive/README.md) | CLIの現行操作はProton Passの手順へ参照 |
| Proton Driveで最低限必要なフォルダ構成 | [TOML設定](../home/dot_config/proton-drive/directories.toml) | 作成・監査に使う。分類の意味と手順は[ディレクトリ規約](proton-drive/directory-policy.md) |
| Proton Driveの日時検査対象・形式 | [naming.toml](../home/dot_config/proton-drive/naming.toml) | [命名規約と検査](proton-drive/naming-policy.md#4-読み取り専用の命名検査) |
| Proton Driveの容量集計と契約使用量の区別 | [容量集計](proton-drive/retention-policy.md#読み取り専用の容量集計) | My filesとフォルダ別の参考値。契約全体の使用量は未取得 |
| ネイティブTermuxのUSB接続・ファイル操作 | [USB手順](setup/termux-usb-storage.md) | 手動設定の構成と制約。実機結果は[USB検証記録](testing/termux-usb-storage.md) |
| Neovim構成・NV状態・スナップショット | [Neovim](setup/neovim-dependencies.md) | DAP・Python・Nimの個別詳細へ委譲 |
| Yazi／TideFTP | [Yazi](setup/yazi-dependencies.md)／[TideFTP](setup/tideftp.md) | 環境固有の詳細を各専用手順へ委譲 |
| 更新方針・日常更新 | [版管理](setup/tool-version-policy.md) | READMEには対象選択の概要 |
| 共通検証／hooks／PR | [checks](testing/checks.md)／[hooks](testing/git-hooks.md)／[PR](testing/pull-requests.md) | 同じ手順を再管理しない |
| Git運用の参照先・mainの取り込みと復旧候補 | [Git運用の案内](development/git-workflow.md)／[取り込み手順案](development/main-merge-guide.md) | AGENTSの操作権限を追加しない。原案の障害記録と今回の確認結果を区別する |
| 環境別の制御・検証範囲 | [環境別制御](testing/environment-matrix.md) | 実機結果は対象記録へ参照 |
| 実機・隔離検証の結果 | testingの対象記録、[Proton Pass履歴](reviews/proton-pass-history.md) | 環境・時点・範囲を伴う要約 |
| DFの状態・受け入れ条件 | [DF監査](reviews/dotfiles-audit.md) | IDと参照 |
| 設計・対応経緯 | reviewsの対象履歴、testingの検証記録 | 現行操作から必要時だけ参照 |
| 開発資産の配置 | [共通運用](development-directory/common.md)と各OS文書 | 他文書は参照 |
| 作業規約／作業別の手順 | 適用AGENTS.md／対応Skill | 詳細な技術仕様を規約へ複製しない |
| 再開位置と次作業 | 各HANDOFFの冒頭 | 仕様・結果の詳細は対象正本へ参照 |

<a id="handoff-workflow"></a>

## 引き継ぎの再開と更新

全体版は環境をまたぐ作業を案内し、Termux版はネイティブTermux固有の実機作業を案内する。両方ともGitで管理する。

1. 適用されるAGENTS.mdを読み、対象の作業コピーでブランチ・HEAD・未コミット変更と実行環境を確認する。操作の可否は現在の依頼と規約で判断する。
2. 選んだ引き継ぎの冒頭から、今回の作業に関係する正本とSkillを読む。前回の結果は、対象の変更・実行環境・検証範囲が一致する場合に再利用する。
3. セッション終了時は、変更した項目を更新する。仕様や検証結果は対象の正本へ記録し、引き継ぎには現在の状態、保留理由、次の一手と参照先を残す。完了した項目は進行中・保留の一覧から外す。

検証の正本には、確認日、対象コミットまたは検証したソースの状態、環境と検証方法、範囲・結果・未実施理由を記録する。対象コミットが不明なら未記録と明記する。検証時に手元の変更が含まれていた場合も記録する。実機操作、通常端末での自動テスト、隔離・モック検証、CIを区別し、必要に応じてPRや結果記録の該当箇所を参照する。

<a id="handoff-migration"></a>

### 旧引き継ぎからの参照先

| インデックス化前の記録 | 現在の参照先 |
| --- | --- |
| [全体版のsecurityブランチ・検証](https://github.com/shioyakizakana/dotfiles/blob/09101ae586bfc7aa5be8c46807ec94cf47458670/docs/CODEX_HANDOFF.md?plain=1#L11-L44) | [取り込み経緯](development/main-merge-guide.md#main-merge-results)、[Termux共通テスト](testing/termux-checklist.md#termux-common-tests-2026-12-27)、[Git設定移行](setup/bootstrap.md) |
| [全体版のProton Drive](https://github.com/shioyakizakana/dotfiles/blob/09101ae586bfc7aa5be8c46807ec94cf47458670/docs/CODEX_HANDOFF.md?plain=1#L46-L91) | [Proton Drive運用規約](proton-drive/README.md)、[USB復元試験](testing/termux-usb-recovery.md) |
| [全体版の文書再編・依存確認](https://github.com/shioyakizakana/dotfiles/blob/09101ae586bfc7aa5be8c46807ec94cf47458670/docs/CODEX_HANDOFF.md?plain=1#L93-L125) | [テストの記録](reviews/test-suite-audit.md#検証結果)、[文書サイトの検証](testing/checks.md#文書サイトの検証)、[依存手順](setup/dependencies.md)、[Yazi検証](testing/yazi-public-plugins.md) |
| [全体版の鍵キャッシュ・結合テスト・設計案](https://github.com/shioyakizakana/dotfiles/blob/09101ae586bfc7aa5be8c46807ec94cf47458670/docs/CODEX_HANDOFF.md?plain=1#L127-L248)、[初版のPAT案](https://github.com/shioyakizakana/dotfiles/blob/09101ae586bfc7aa5be8c46807ec94cf47458670/docs/CODEX_HANDOFF.md?plain=1#L396-L441) | [Proton Passの現行状態](setup/proton-pass.md#現在の状態)、[設計・検証履歴](reviews/proton-pass-history.md)、[DF監査](reviews/dotfiles-audit.md) |
| [Termux版の再開位置・実機結果](https://github.com/shioyakizakana/dotfiles/blob/09101ae586bfc7aa5be8c46807ec94cf47458670/docs/CODEX_TERMUX_HANDOFF.md?plain=1#L3-L91)、[初期構築時の障害と確認手順](https://github.com/shioyakizakana/dotfiles/blob/09101ae586bfc7aa5be8c46807ec94cf47458670/docs/CODEX_TERMUX_HANDOFF.md?plain=1#L93-L241) | [Termux実機チェックリスト](testing/termux-checklist.md)、[TideFTPのTermux手順](setup/tideftp-termux.md)、[USB復元試験](testing/termux-usb-recovery.md)、[初期構築](setup/bootstrap.md)、[Proton Pass履歴](reviews/proton-pass-history.md) |
| [全体版の初期構築と実装履歴](https://github.com/shioyakizakana/dotfiles/blob/09101ae586bfc7aa5be8c46807ec94cf47458670/docs/CODEX_HANDOFF.md?plain=1#L249-L395)、[Termux版の初版](https://github.com/shioyakizakana/dotfiles/blob/09101ae586bfc7aa5be8c46807ec94cf47458670/docs/CODEX_TERMUX_HANDOFF.md?plain=1#L137-L241) | [初期構築](setup/bootstrap.md)、[Neovim履歴](reviews/neovim-history.md)、[Termux実機チェックリスト](testing/termux-checklist.md)。当時のブランチ・操作依頼・変更一覧は左列の過去版と関連PRを参照 |

## 文書一覧

### 現行仕様と操作

| 文書 | 内容 |
| --- | --- |
| [bootstrap](setup/bootstrap.md) | 基礎ツールから初期化・認証・全体適用まで |
| [dependencies](setup/dependencies.md) | 依存・環境別導入・共通シェル・フォント・外部スキル |
| [proton-pass](setup/proton-pass.md) | 認証・プロジェクト・キャッシュ・移行・復旧 |
| [neovim-dependencies](setup/neovim-dependencies.md) | 導入担当・LSP・NV表・スナップショット |
| [neovim-dap](setup/neovim-dap.md) | Python・Luaデバッグの設定と手動確認 |
| [python-lsp](setup/python-lsp.md) | basedpyrightとRuffの分担 |
| [nimlsp-recovery](setup/nimlsp-recovery.md) | Nim更新後の再ビルドと復旧 |
| [yazi-dependencies](setup/yazi-dependencies.md) | 公開依存・固定manifest・私的設定の扱い |
| [tideftp](setup/tideftp.md)／[tideftp-termux](setup/tideftp-termux.md) | 共通運用とTermux固有の導入・起動 |
| [termux-usb-storage](setup/termux-usb-storage.md) | USB・SAF・SFTP・rcloneの手動構成と制約 |
| [tool-version-policy](setup/tool-version-policy.md) | 版管理・更新保留・日常更新 |

### Proton Driveの運用規約

[Proton Drive運用規約](proton-drive/README.md)は、分類・命名・保存判断・バックアップ・保持期間を定める正式採用済みの6文書。規約の採用と実際の配置変更・自動化の実装を区別する。CLIの現行操作は引き続き[既存手順](setup/proton-pass.md#proot-ubuntuのproton-drive専用ラッパー)を参照する。

### 検証方法と結果

| 文書 | 内容 |
| --- | --- |
| [checks](testing/checks.md) | 検証コマンド・必須依存・skip・CI |
| [environment-matrix](testing/environment-matrix.md) | 環境ごとの制御と確認範囲 |
| [git-hooks](testing/git-hooks.md)／[pull-requests](testing/pull-requests.md) | hooksとPRによる変更 |
| [termux-checklist](testing/termux-checklist.md) | Termuxの手順と環境全体の記録 |
| [termux-usb-storage](testing/termux-usb-storage.md) | USB経由の一般ファイル往復、更新日時の制約、独立復旧の残件 |
| [termux-usb-recovery](testing/termux-usb-recovery.md) | ネイティブTermuxでのダミーバックアップUSB復元の手順と実機結果 |
| [neovim-lsp-verification](testing/neovim-lsp-verification.md)／[neovim-extra-lsp-validation](testing/neovim-extra-lsp-validation.md) | 主力・追加LSP |
| [neovim-web-validation](testing/neovim-web-validation.md)／[neovim-tailwind-validation](testing/neovim-tailwind-validation.md) | Web・汎用LSPとTailwind |
| [neovim-nim-rust](testing/neovim-nim-rust.md) | Nim・Rustと実機結果 |
| [neovim-dap-verification](testing/neovim-dap-verification.md)／[neovim-uv-python-dap](testing/neovim-uv-python-dap.md) | DAP回帰確認とuv管理Python |
| [neovim-plugin-tests](testing/neovim-plugin-tests.md) | mini.testによるプラグイン開発 |
| [yazi-public-plugins](testing/yazi-public-plugins.md)／[記録用様式](testing/yazi-public-plugins-record.md) | 公開プラグインの手順・結果と記入用様式 |

### 規約・監査・引き継ぎ

| 文書 | 内容 |
| --- | --- |
| [Git運用の案内](development/git-workflow.md)／[main取り込み手順案](development/main-merge-guide.md) | 既存の運用規約への参照、履歴保全、未特定障害の復旧候補 |
| [共通](development-directory/common.md)／[Linux](development-directory/linux.md)／[Windows](development-directory/windows.md) | 開発ディレクトリの運用 |
| [rule-mapping](agents/rule-mapping.md)／[instruction-budget](agents/instruction-budget.md) | 規約移動の履歴と字数管理 |
| [dotfiles-audit](reviews/dotfiles-audit.md) | DFの状態・受け入れ条件・根拠 |
| [test-suite-audit](reviews/test-suite-audit.md) | テスト・hooks見直しの理由と記録 |
| [proton-pass-history](reviews/proton-pass-history.md)／[neovim-history](reviews/neovim-history.md) | 当時の設計・実装・確認記録 |
| [全体引き継ぎ](CODEX_HANDOFF.md)／[Termux引き継ぎ](CODEX_TERMUX_HANDOFF.md) | 環境をまたぐ作業とネイティブTermuxの再開先 |

## VitePressで文書を読む

VitePress 1.6.4をリポジトリの開発依存として固定し、`pnpm-lock.yaml`で依存関係を管理する。mise管理のNodeとpnpmを使用し、グローバルへのVitePress追加やchezmoiの適用は不要。必要な版はルートの`package.json`を参照する。

日常の操作は、リポジトリの[miseタスク](../mise.toml)にまとめる。初回は定義を確認して信頼し、必要な依存を明示的に導入する。

```sh
mise trust mise.toml
mise run docs:install
mise run docs:dev
# Ctrl+Cで終了してからビルドとプレビューを行う。
mise run docs:build
mise run docs:preview
```

| タスク | 内容 |
| --- | --- |
| `mise run docs:install` | lockfileに従って依存を導入 |
| `mise run docs:dev` | 127.0.0.1で開発サーバーを起動 |
| `mise run docs:test` | リンク・検索・サイドバー・描画設定のテスト |
| `mise run docs:build` | 通常のローカル用ビルド |
| `mise run docs:preview` | 通常のローカル用プレビュー |
| `mise run docs:build:pages` | `/dotfiles/`をbaseとしたPages用ビルド |
| `mise run docs:preview:pages` | Pages用プレビュー |
| `mise run docs:check` | テスト成功後にPages用ビルドを実行 |

タスクはリポジトリのルートから実行されるため、リポジトリ内のサブディレクトリからも呼び出せる。依存導入は`docs:install`だけが担当し、他のタスクから自動では実行しない。プレビューは再ビルドしない。通常用は `docs/.vitepress/dist/`、Pages用は `docs/.vitepress/dist-pages/` に出力する。開くプレビューと同じ種類のビルドを先に実行する。

文書用の `docs:*` タスクは既存のpnpm scriptsを呼び出す。Ponytailの導入には[専用のmiseタスク](setup/dependencies.md#codex用ponytailの導入)を使う。文書用のタスクはpnpmからも直接実行できる。CIは同じpnpm scriptsを直接実行する。[miseのタスク仕様](https://mise.jdx.dev/tasks/toml-tasks.html)を参照する。

[ナビゲーション設定](https://github.com/shioyakizakana/dotfiles/blob/main/docs/.vitepress/config.mjs)にGit運用の2文書と既存のPR・フック・検証手順を登録した。`docs/README.md`はトップページとして生成する。ビルド時は相対リンクの参照先が存在し、ファイル名とフォルダ名が一致することを確認する。サイト内の文書へのリンクはサイト内へ、ソースファイルやフォルダへのリンクはGitHubのmain上の原文へ変換する。Markdown内の相対リンクはそのまま残す。PR内の新規ファイルへGitHubから移動できるのはmainへ取り込んだ後となる。

Proot Ubuntuで依存の導入、サイトのテスト、通常ビルドとPages用ビルドを確認した。利用者はProot Ubuntuの通常のローカル開発環境で、ブラウザからの文書移動・サイドバー・目次・文書間リンク・GitHubへのリンクと、日本語・コードブロックの表示を確認済み。Termuxネイティブでのビルドは未確認。Mermaidの図・全文検索・カテゴリ一覧の仕様は次節を参照する。

### 図・検索・文書一覧

ヘッダーの「文書を検索」から、閲覧中のサイトに含まれる文書の見出しと本文を検索する。`Ctrl+K`（macOSは`Cmd+K`）でも開ける。VitePress標準のローカル検索を使い、検索語を外部の検索サービスへ送信しない。日本語は文字単位と隣り合う2文字へ分割し、英語は単語単位で検索する。全角・半角は正規化し、複数の検索語はすべて含む文書を対象にする。Nodeとブラウザの辞書差で一致しなくなることを避けるため、辞書に依存しない分割を使う。検索を開くと索引を読み込む。[初回検索の計測と見直し条件](testing/checks.md#docs-search-latency)を参照する。

左カラムには、文書のフォルダ構成に沿ったカテゴリと階層別リンクを表示する。カテゴリは初期状態で折りたたみ、閲覧中のカテゴリの表示は標準テーマの動作に従う。起動・ビルド時に、最初のH1見出しを表示名としてMarkdownを自動登録する。起動中に文書を追加・改名した場合は開発サーバーを再起動する。ドットで始まるフォルダとシンボリックリンクは一覧へ含めない。

`mermaid`コードフェンスは、固定したMermaid 13.0.0でブラウザ上のSVGへ描画する。表示用ライブラリは必要なページで遅延読み込みし、厳格モードを使う。明暗どちらのテーマでも図の背景は白とする。読み込み中・JavaScript無効時はソースを表示し、描画に失敗した場合はメッセージとソースを残す。Mermaid CLIやグローバルmiseの導入は、サイト上の描画には不要。

### GitHub Pagesへの公開

Pagesは [公開文書一覧](.vitepress/published-pages.json) に登録したMarkdownだけをビルドし、同じ文書を左カラムと検索の対象にする。初回は引き継ぎ2文書、`reviews/` の監査・履歴、Proton Pass運用手順、Termux・Yaziの実機記録を除いた31文書を対象とする。対象外の文書への相対リンクは、クエリや節へのリンクを保ったままGitHubの原文へつなぐ。通常のローカル閲覧では全Markdownを扱う。

文書を新規追加・改名した場合、公開文書一覧への登録前に公開可否を確認する。登録済みの文書を変更する場合も、追加した本文・ログ・引用・埋め込み・画像を確認する。端末固有のパスや識別子、認証・復旧手順、監査・実機記録が含まれる場合は、Pagesへの配信と全文検索の対象にしてよいか判断する。別ブランチの取り込み時は、追加文書に加えて、すでに公開対象の文書へ入る差分も確認する。公開を承認した文書だけを一覧へ登録する。

[公開用ワークフロー](../.github/workflows/docs-pages.yml)は、対象の文書・依存定義・ワークフローが変更されたPRでテストとビルドを行う。mainへの反映時、またはmainを選んだ手動実行時には、成功したビルドの`docs/.vitepress/dist-pages/`だけをPagesへ送る。PRとmain以外の手動実行からは公開しない。既存の`check`ワークフローとGitフックは変更しない。

CIはNode 24と`package.json`指定のpnpmを使い、lockfileに沿って依存を導入する。Actionsはcommit SHAへ固定する。ビルドジョブの権限は`contents: read`とし、公開ジョブだけに`pages: write`・`id-token: write`を与える。独自PATや認証情報の追加は不要。

初回は、利用者がリポジトリの **Settings → Pages → Build and deployment → Source** を **GitHub Actions** に設定する。`github-pages` environmentの公開元はmainを許可する。ワークフローの`configure-pages`は`enablement: false`とし、未設定のPagesを自動で有効化しない。設定を確認してからワークフローをmainへ反映する。手動で再公開する場合は、**Actions → documentation Pages → Run workflow** でmainを選ぶ。[GitHub Pagesの公式手順](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)を参照する。

標準の公開先は`https://shioyakizakana.github.io/dotfiles/`を想定し、Pages用ビルドだけ`/dotfiles/`をbaseへ指定する。通常のローカル開発のbaseは`/`を維持する。公開先でのパスを事前に確認する場合は、次を実行して表示されたURLの`/dotfiles/`を開く。

```sh
mise run docs:build:pages
mise run docs:preview:pages
```

リポジトリ名や公開先のパスを変更する場合は、[VitePress設定](.vitepress/config.mjs)のPages用baseを見直す。[VitePressのbase設定](https://vitepress.dev/guide/deploy#setting-a-public-base-path)を参照する。PR #43ではPages用のCIビルドが成功した。公開文書一覧の導入後に行ったローカル検証と、GitHub Actionsでの確認範囲は[文書サイトの検証](testing/checks.md#文書サイトの検証)を参照する。PR #43・#44のmainへの取り込み後、Pagesの自動デプロイが成功した。利用者が[公開サイト](https://shioyakizakana.github.io/dotfiles/)を確認済み。

## ソースの配置


主要なファイルを示す。作業規約は[AGENTS.md](../AGENTS.md)、規約と手順の配置は[移動対応表](agents/rule-mapping.md)を参照する。

```text
.
├── .agents/skills/
│   ├── chezmoi-template-validation/
│   ├── dotfiles-script-maintenance/
│   ├── dotfiles-test-runner/
│   └── secret-management-review/
├── .github/workflows/check.yml
├── .chezmoiroot
├── AGENTS.md
├── README.md
├── Makefile
├── lefthook.yml
├── bootstrap/
│   ├── AGENTS.md
│   ├── bootstrap-tools.sh
│   └── setup-proton-pass.sh
├── docs/
│   ├── development-directory/
│   │   ├── common.md
│   │   ├── linux.md
│   │   └── windows.md
│   ├── reviews/dotfiles-audit.md
│   ├── setup/proton-pass.md
│   └── testing/
│       ├── checks.md
│       ├── git-hooks.md
│       └── environment-matrix.md
├── home/
│   ├── AGENTS.md                  # 展開ソース用の局所規約（配布しない）
│   ├── .chezmoi.toml.tmpl
│   ├── .chezmoiignore
│   ├── .chezmoiexternal.toml.tmpl
│   ├── .chezmoiscripts/
│   ├── dot_agents/skills/
│   ├── dot_codex/symlink_AGENTS.md.tmpl
│   ├── dot_config/
│   │   └── shell/
│   │       ├── env.sh.tmpl
│   │       ├── aliases.sh
│   │       └── functions.sh
│   ├── dot_local/
│   │   ├── bin/
│   │   │   ├── executable_init-proton-pass.tmpl
│   │   │   ├── executable_setup-proton-pass-project.tmpl
│   │   │   ├── executable_proton-pass-backup.py.tmpl
│   │   │   ├── executable_proton-pass.tmpl
│   │   │   ├── private_executable_proton-pass-key-cache.py.tmpl
│   │   │   ├── executable_update_apps.tmpl
│   │   │   ├── executable_update-agent-skills
│   │   │   └── executable_textlint-ja
│   │   └── share/textlint-ja/
│   ├── dot_zsh/
│   ├── scripts/desk/
│   ├── dot_Brewfile
│   └── dot_gitconfig.tmpl
└── tests/
```

`.chezmoiroot`は`home`をsource stateのルートに指定する。初期設定テンプレートは`home/.chezmoi.toml.tmpl`に置く。`.chezmoiroot`はリポジトリ直下に残し、他の特殊ファイルは[公式の配置規則](https://www.chezmoi.io/reference/special-files/)に従う。
管理対象はソース側を編集し、`dot_`、`executable_`、`private_`、`symlink_`、`.tmpl`などの属性に従ってホームへ展開する。
たとえば`home/dot_local/bin/executable_proton-pass.tmpl`は`~/.local/bin/proton-pass`になる。初期構築や文書用の`bootstrap/`、`docs/`、`tests/`はホームへ展開しない。

プロジェクト専用スキルはルートの`.agents/skills/`で直接管理する。このディレクトリもホームへの展開対象には含まれず、共通スキルは従来どおり`home/dot_agents/skills/`で管理する。
Codex CLIではこのリポジトリ内から`/skills`や`$スキル名`で選択できる。新しいスキルが表示されない場合はCodexを再起動して確認する。用途と手順は[各スキルのSKILL.md](../.agents/skills)を参照する。


### 開発ディレクトリの運用

開発資産の分類・命名・Git管理・整理は[OS共通規約](development-directory/common.md)を参照する。具体的な配置と操作例は[Linux規約](development-directory/linux.md)・[Windows規約](development-directory/windows.md)にまとめている。WSLはLinux規約、Termuxは適用できる範囲でLinux規約を準用する。

3文書は`docs/`でGit管理する運用資料であり、記載した初期化やghq設定のコマンドは手動実行用の例とする。開発資産は`~/00-mydev`に集約する。このdotfilesの管理ソースは`~/.local/share/chezmoi`に置く。ghqの配置と移行中の参照先は各OSの規約を参照する。

共通シェル設定では、`TMPDIR`が未設定または空の場合だけ`~/tmp/tools`を既定値として補う。詳細は[Linux規約の一時ディレクトリ](development-directory/linux.md#tmp-directory)を参照する。


## 文書を更新するとき

- 先に対象の正本を更新し、README・引き継ぎ・監査には概要と参照を残す。現在の仕様と過去の提案を同じ節へ追記し続けない。
- 実装済み、適用済み、実機確認済みを区別する。検証結果には日時・環境・版・成功・失敗・未確認の範囲を残す。件数だけを最新値へ置換しない。
- DF・NV・YPのIDと受け入れ条件を維持する。履歴の引用や過去の承認を現在の規約・承認に読み替えない。
- 文書や節を移すときは相対リンク・見出し・明示アンカーと、コード・テスト内の案内も確認する。重要な旧アンカーには移管先への案内を残す。
- データ構造・データフローを図で示すと分かりやすい場合はMermaidを使い、図と本文の条件・対象範囲を合わせる。
- 文章は既存の[確認手順](setup/dependencies.md#外部スキルと文章チェック)で確認する。共通テストはMarkdownのリンクやMermaid描画を網羅しないため、別途リンクと表示を確認する。

### 今後の課題：文書が増えたときの分け方

文書を探すのに見出しを何度もたどるようになったら、Diátaxisを参考に、初めて学ぶ人の案内、目的別の操作手順、設定値や環境差の参照、設計理由の解説を分ける。既存の文書体系を使い、読者が別々に参照し、更新の時期も異なる節から見直す。行数は見直しの目安にする。

最初の候補は[Proton Passの構築・確認手順](setup/proton-pass.md)。初期構築、日常操作、移行・復旧、脅威モデルへの案内を冒頭に置く案から検討する。節を移す場合は既存のパスと主要なアンカーから移管先へたどれるようにし、安全上の前提への参照を手順に残す。
