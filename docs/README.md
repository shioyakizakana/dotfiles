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
| hooks・PR | [Git hooks](testing/git-hooks.md)、[変更手順](testing/pull-requests.md) | [検証仕様](testing/checks.md) |
| セッション再開 | [全体引き継ぎ](CODEX_HANDOFF.md)または[Termux](CODEX_TERMUX_HANDOFF.md)の冒頭 | そこで指定する正本だけを追加で読む |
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
| 環境別の制御・検証範囲 | [環境別制御](testing/environment-matrix.md) | 実機結果は対象記録へ参照 |
| 実機・隔離検証の結果 | testingの対象記録、[Proton Pass履歴](reviews/proton-pass-history.md) | 環境・時点・範囲を伴う要約 |
| DFの状態・受け入れ条件 | [DF監査](reviews/dotfiles-audit.md) | IDと参照 |
| 設計・対応経緯 | reviewsの対象履歴、testingの検証記録 | 現行操作から必要時だけ参照 |
| 開発資産の配置 | [共通運用](development-directory/common.md)と各OS文書 | 他文書は参照 |
| 作業規約／作業別の手順 | 適用AGENTS.md／対応Skill | 詳細な技術仕様を規約へ複製しない |
| 再開位置と次作業 | 各HANDOFFの冒頭 | 仕様・結果の詳細は対象正本へ参照 |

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
| [termux-usb-recovery](testing/termux-usb-recovery.md) | ネイティブTermuxでのダミーバックアップUSB復元の再開手順 |
| [neovim-lsp-verification](testing/neovim-lsp-verification.md)／[neovim-extra-lsp-validation](testing/neovim-extra-lsp-validation.md) | 主力・追加LSP |
| [neovim-web-validation](testing/neovim-web-validation.md)／[neovim-tailwind-validation](testing/neovim-tailwind-validation.md) | Web・汎用LSPとTailwind |
| [neovim-nim-rust](testing/neovim-nim-rust.md) | Nim・Rustと実機結果 |
| [neovim-dap-verification](testing/neovim-dap-verification.md)／[neovim-uv-python-dap](testing/neovim-uv-python-dap.md) | DAP回帰確認とuv管理Python |
| [neovim-plugin-tests](testing/neovim-plugin-tests.md) | mini.testによるプラグイン開発 |
| [yazi-public-plugins](testing/yazi-public-plugins.md)／[記録用様式](testing/yazi-public-plugins-record.md) | 公開プラグインの手順・結果と記入用様式 |

### 規約・監査・引き継ぎ

| 文書 | 内容 |
| --- | --- |
| [共通](development-directory/common.md)／[Linux](development-directory/linux.md)／[Windows](development-directory/windows.md) | 開発ディレクトリの運用 |
| [rule-mapping](agents/rule-mapping.md)／[instruction-budget](agents/instruction-budget.md) | 規約移動の履歴と字数管理 |
| [dotfiles-audit](reviews/dotfiles-audit.md) | DFの状態・受け入れ条件・根拠 |
| [test-suite-audit](reviews/test-suite-audit.md) | テスト・hooks見直しの理由と記録 |
| [proton-pass-history](reviews/proton-pass-history.md)／[neovim-history](reviews/neovim-history.md) | 当時の設計・実装・確認記録 |
| [CODEX_HANDOFF](CODEX_HANDOFF.md)／[CODEX_TERMUX_HANDOFF](CODEX_TERMUX_HANDOFF.md) | 次セッションの再開情報と過去記録 |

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

3文書は`docs/`でGit管理する運用資料であり、記載した初期化やghq設定のコマンドは手動実行用の例とする。このdotfilesの管理ソースは`~/.local/share/chezmoi`を維持し、`~/repo`への移動対象から除く。ghqの管理ルートは`~/repo`とする。

共通シェル設定では、`TMPDIR`が未設定または空の場合だけ`~/tmp`を既定値として補う。詳細は[Linux規約の一時ディレクトリ](development-directory/linux.md#6-一時ディレクトリ)を参照する。


## 文書を更新するとき

- 先に対象の正本を更新し、README・引き継ぎ・監査には概要と参照を残す。現在の仕様と過去の提案を同じ節へ追記し続けない。
- 実装済み、適用済み、実機確認済みを区別する。検証結果には日時・環境・版・成功・失敗・未確認の範囲を残す。件数だけを最新値へ置換しない。
- DF・NV・YPのIDと受け入れ条件を維持する。履歴の引用や過去の承認を現在の規約・承認に読み替えない。
- 文書や節を移すときは相対リンク・見出し・明示アンカーと、コード・テスト内の案内も確認する。重要な旧アンカーには移管先への案内を残す。
- データ構造・データフローを図で示すと分かりやすい場合はMermaidを使い、図と本文の条件・対象範囲を合わせる。
- 文章は既存の[確認手順](setup/dependencies.md#外部スキルと文章チェック)で確認する。共通テストはMarkdownのリンクやMermaid描画を網羅しないため、別途リンクと表示を確認する。
