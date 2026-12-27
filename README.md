# dotfiles

chezmoiを中心に、Linux環境の設定ファイル、開発ツール、初期構築、秘密情報管理をまとめる個人用dotfiles。

## 1. 目的と特徴

- 設定は`home/`のソースで管理し、chezmoiでホームへ展開する。
- 開発ツールは主にmise、システム依存はAPT、補助ツールはHomebrewで管理する。
- Proton Pass CLIとageで、必要な設定へ秘密情報を渡す。
- 環境別の導入制御と、隔離HOME・ダミー値による自動検証を備える。

## 2. 対応環境と確認範囲

| 対象 | 基本方針 |
| --- | --- |
| Termux本体 | 専用bootstrapとpkg。Proton Passはenv方式 |
| proot Ubuntu | Ubuntu用APT・mise。Homebrewを除外し、Proton Passはenv方式 |
| WSL2・QEMU・ネイティブUbuntu | APT・mise・Homebrew。Proton Passは利用条件に応じてenvまたはkeyring |

これはコード上の対象環境で、すべての実機操作を保証する一覧ではない。Termux・prootには利用者の成功記録があり、各環境の未確認範囲は[環境別の検証範囲](docs/testing/environment-matrix.md)と[Termux実機記録](docs/testing/termux-checklist.md)を参照する。

## 3. 主要構成

| 場所・ツール | 役割 |
| --- | --- |
| `home/` | ホームへ展開する設定・スクリプト・共通スキルのソース |
| `bootstrap/`・`Makefile` | 初期構築と保守操作 |
| `docs/` | 詳細手順、検証、監査、開発運用、引き継ぎ |
| `tests/`・`.github/`・lefthook | 自動検証と変更時の確認 |
| `AGENTS.md`・`.agents/skills/` | 作業規約とリポジトリ固有の手順 |

`.chezmoiroot`は`home`を指定する。展開先を直接編集せず、ソース側を変更する。[詳しい配置](docs/README.md#ソースの配置)と[開発ディレクトリの運用](docs/development-directory/common.md)を参照する。

## 4. 初期構築の流れ

[初期構築手順](docs/setup/bootstrap.md)を順に読む。実行するコマンドと前提条件は同手順にまとめている。

```mermaid
flowchart LR
    A[基礎ツール] --> B[init: --applyなし]
    B --> C[認証bootstrap]
    C --> D[wrapper限定展開]
    D --> E[差分確認]
    E --> F[全体適用]
```

- 最初の`chezmoi init`で`--apply`を付けない。認証とラッパーの準備後に全体を適用する。
- Termuxとproot Ubuntuを区別し、Ubuntu向け手順をTermux本体で実行しない。TermuxのMake操作には`CHEZMOI_BIN="$PREFIX/bin/chezmoi"`を指定する。
- 認証bootstrapは通常ユーザーで実行する。既存環境のidentity・暗号文・ローカル設定を作り直さない。

## 5. 日常の運用

通常適用では不足ツールを確認し、既存ツールの一括更新とは区別する。`upd`は`update_apps`を呼び、更新対象を明示する。`all`は実行環境と対象を確認してから使う。

| 目的 | 詳細 |
| --- | --- |
| 設定の反映・再適用 | [構築手順の適用](docs/setup/bootstrap.md#4-chezmoiによる設定の適用) |
| ツールの更新 | [日常の更新操作と版管理](docs/setup/tool-version-policy.md#日常の更新操作) |
| 認証・プロジェクト別PAT・キャッシュ | [Proton Pass](docs/setup/proton-pass.md) |
| 依存・共通シェル・外部スキル・文章チェック | [設定と依存](docs/setup/dependencies.md) |
| Neovimの保存・復旧 | [スナップショット](docs/setup/neovim-dependencies.md#lockfileスナップショットの保存と復旧) |

## 6. 利用前の注意

差分生成はProton Passへのアクセスや秘密情報の復号を伴う場合がある。出力は手元で確認し、共有ログへ貼り付けない。初期設定のdiffはscripts・externalsを除外しており、適用時の全処理を示すものではない。

全体適用では環境別のパッケージ導入・外部取得、Termuxのフォント取得・TideFTPビルドなどが発生する。[適用処理の一覧](docs/setup/dependencies.md#通常適用で導入するもの)を確認する。

- PAT、復号鍵、平文identityをGitにコミットしない。
- identityとパスフレーズは別々に安全に保管する。
- PATには必要最小限のアクセス権限と有効期限を設定する。
- 暗号化ファイルだけでなくidentityのバックアップも管理する。
- `env`プロバイダーでは、CLI実行時に秘密情報がプロセスの環境変数へ一時的に渡されることを理解しておく。
- パスフレーズ付きidentityによる暗号化は、実行中のプロセス侵害を防止する仕組みではない。

認証情報を変更した場合は、対応する暗号化ファイルの更新やPATの再発行を検討する。

既存identityがある場合、新しい鍵の生成や暗号文の削除で問題を回避しない。[保存・バックアップ・移行](docs/setup/proton-pass.md#認証情報の保存と移行)と[停止時の対処](docs/setup/proton-pass.md#5-停止した場合の対処)を確認する。

## 7. 開発・検証

`make check`は静的検証・unittest・Batsを実行する。実認証・実インストール・全環境でのアプリ操作の成功を保証するものではない。

[共通検証](docs/testing/checks.md)、[Git hooks](docs/testing/git-hooks.md)、[PRによる変更手順](docs/testing/pull-requests.md)に従う。エージェントは[作業規約](AGENTS.md)を確認する。

## 8. 詳細ドキュメント

[文書案内と情報の正本](docs/README.md)から、作業に必要な資料を選ぶ。現行仕様はsetup、検証範囲・結果はtestingと対象記録、監査・過去の判断はreviewsへ分けて読む。

セッションの再開は[全体引き継ぎ](docs/CODEX_HANDOFF.md)または[Termux引き継ぎ](docs/CODEX_TERMUX_HANDOFF.md)を使う。作業コピーの確認と終了時の更新は[引き継ぎの手順](docs/README.md#handoff-workflow)を参照する。

<a id="31-必要なコマンド"></a>

旧「必要なコマンド」は[初期構築の準備](docs/setup/bootstrap.md#11-必要なコマンド)へ移管した。

<a id="74-プロジェクト別patの登録と利用"></a>

旧「プロジェクト別PAT」は[登録と日常利用](docs/setup/proton-pass.md#プロジェクト用の必要ファイルを準備する)へ移管した。
