# 文書案内と情報の正本

作業に必要な文書を下の表から選ぶ。READMEは全体の概要、setupは現行仕様と操作、testingは検証方法と結果、reviewsは監査・過去の判断を説明する。引き継ぎは再開位置の案内であり、仕様・検証結果の正本を置き換えない。

## 作業別の読み順

エージェントは最初に適用AGENTS.mdを確認し、対象作業に応じて手順書とSkillを読む。以下の全項目を毎回読む必要はない。文書内のコマンドは実行許可ではなく、操作承認はAGENTS.mdと現在の依頼に従う。

| 作業 | 最初に読む文書 | 関連Skill・根拠 |
| --- | --- | --- |
| 新しい環境の構築 | [初期構築](setup/bootstrap.md)、[依存](setup/dependencies.md) | [環境別制御](testing/environment-matrix.md) |
| 認証・PAT・鍵キャッシュ | [Proton Pass](setup/proton-pass.md)、[脅威モデル](setup/proton-pass.md#脅威モデルと受容するリスク) | [秘密管理の確認](../.agents/skills/secret-management-review/SKILL.md) |
| スクリプト・導入・更新の変更 | [依存](setup/dependencies.md)、[更新方針](setup/tool-version-policy.md) | [実装規約](../.agents/skills/dotfiles-script-maintenance/SKILL.md)、[環境別制御](testing/environment-matrix.md) |
| テンプレート・環境フラグの変更 | [環境別制御](testing/environment-matrix.md) | [隔離検証](../.agents/skills/chezmoi-template-validation/SKILL.md) |
| テストの実行・選択 | [共通検証](testing/checks.md) | [テストSkill](../.agents/skills/dotfiles-test-runner/SKILL.md)、[対応表](../.agents/skills/dotfiles-test-runner/references/commands.md) |
| Neovim・LSP・保存復旧 | [Neovimの現行構成](setup/neovim-dependencies.md)から対象の個別手順 | NV表と対象言語の検証記録 |
| Yazi／TideFTP | [Yazi](setup/yazi-dependencies.md)／[TideFTP](setup/tideftp.md) | 各文書の環境別手順・結果 |
| hooks・PR | [Git hooks](testing/git-hooks.md)、[変更手順](testing/pull-requests.md) | [検証仕様](testing/checks.md) |
| Git運用・長期ブランチへのmain取り込み | [運用規約の案内](development/git-workflow.md)、[取り込み手順案](development/main-merge-guide.md) | PR・フック・共通検証の詳細は既存の正本を参照 |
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
| [tool-version-policy](setup/tool-version-policy.md) | 版管理・更新保留・日常更新 |

### 検証方法と結果

| 文書 | 内容 |
| --- | --- |
| [checks](testing/checks.md) | 検証コマンド・必須依存・skip・CI |
| [environment-matrix](testing/environment-matrix.md) | 環境ごとの制御と確認範囲 |
| [git-hooks](testing/git-hooks.md)／[pull-requests](testing/pull-requests.md) | hooksとPRによる変更 |
| [termux-checklist](testing/termux-checklist.md) | Termuxの手順と環境全体の記録 |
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
| [CODEX_HANDOFF](CODEX_HANDOFF.md)／[CODEX_TERMUX_HANDOFF](CODEX_TERMUX_HANDOFF.md) | 次セッションの再開情報と過去記録 |

## VitePressで文書を読む

VitePress 1.6.4をリポジトリの開発依存として固定し、`pnpm-lock.yaml`で依存関係を管理する。mise管理のNodeとpnpmを使用し、グローバルへのVitePress追加やchezmoiの適用は不要。必要な版はルートの`package.json`を参照する。

リポジトリのルートから実行する。

```sh
pnpm install --frozen-lockfile
pnpm docs:test
pnpm docs:dev --host 127.0.0.1
# サーバーを終了してからビルドとプレビューを行う。
pnpm docs:build
pnpm docs:preview --host 127.0.0.1
```

[ナビゲーション設定](https://github.com/shioyakizakana/dotfiles/blob/main/docs/.vitepress/config.mjs)にGit運用の2文書と既存のPR・フック・検証手順を登録した。`docs/README.md`をトップページへ変換し、`docs/`外の相対リンクはサイト生成時だけGitHubのmainブランチへのリンクに変換する。Markdown内の相対リンクは維持する。PRの変更がmainへ入るまでは、そのリンク先に変更内容が表示されない場合がある。

Proot Ubuntuで依存の導入・リンク変換テスト・サイトのビルドを確認した。出力先は`docs/.vitepress/dist/`で、キャッシュとともにGit管理から除外する。ブラウザでの表示とTermuxネイティブでのビルドは未確認。Mermaid描画用プラグインと公開用CIは追加していないため、サイトではMermaidのコードを表示する。公開時には配置先に応じた`base`の設定が必要。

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
