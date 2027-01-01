# ローカルとCIで共通の検証

リポジトリのルートで`make check`を実行する。静的検証、Python unittest、Batsの順に実行し、途中で失敗した場合は停止する。検証ターゲットは認証用の`require`や設定適用ターゲットに依存しない。

## コマンドと必要なツール

| コマンド | 内容 | 必須ツール |
| --- | --- | --- |
| `make check` | 静的検証と全テスト | 以下の全ツール |
| `make check-commit` | ステージ済み差分の空白と対象ソースの静的検証 | Python 3.11以上、Git。変更対象に応じてBash・Zsh・ShellCheck・shfmt |
| `make check-push` | Gitのpre-push入力に応じた差分確認または全テスト | Python 3.11以上、Git。全テスト時は`make test`のツール |
| `make test` | unittestとBats | 下記2行のツール |
| `make test-unit` | 依存確認とskip判定を含むunittest | Python 3.11以上、Bash、Zsh、chezmoi、Lua、make、mkdir、cat、chmod、dirname、Git、lefthook |
| `make test-smoke` | ファイル配置のBatsテスト | Python 3.11以上、Bats、Bash、cat |
| `make lint` | 対象を限定した構文・静的検証 | Python 3.11以上、Bash、Zsh、ShellCheck、shfmt、Git、lefthook |

通常のPOSIX基本コマンドも必要になる。検証中に依存を自動導入する処理はなく、不足時は失敗する。Pythonを変える場合は`make TEST_PYTHON=/path/to/python3 check`と指定する。設定適用用の`CHEZMOI_BIN`とは独立して、テストはPATH上のchezmoiを使う。

個別テストの調査には従来の`python3 -B -m unittest discover -s tests -p test_対象.py -v`も使える。ただし、直接実行した場合は、Makeターゲットで行う必須依存確認とskip判定を省く。最終確認にはMakeの検証ターゲットを使う。

`make check-commit`と`make check-push`はGit hook用。ステージ済みソースの対象と、文書限定の判定条件は[Git hooksの説明](git-hooks.md)を参照する。pre-pushは静的検証を重ねず、動作テストを担当する。通常の全体確認とCIでは引き続き`make check`を使う。hookを省略したコミットや別環境で作ったコミットの静的検証は、手動の`make lint`またはCIで確認する。

保存先や親ディレクトリの条件で動作テストが失敗した場合は、[pre-pushの一時領域の案内](git-hooks.md#pre-push-tmpdir)を参照する。

## Proot UbuntuでのCodex検証

Proot UbuntuでCodexから検証コマンドを実行するときは、Codexのサンドボックスを使わず、承認された操作だけを実行する。この環境ではサンドボックスの起動時に `bwrap: open /proc/self failed` が出ることを確認した。

対象を絞ったテストや静的検証を優先する。テストが設定や状態を書き込む場合は、一時ディレクトリとダミーデータを使う。疑似端末を使う検証中にTermuxが操作不能になった場合は、同じ検証を繰り返さず、確認できなかった項目と理由を記録する。

<a id="proot-check-2027-01-01"></a>

2027-01-01にProot Ubuntu 26.04.1 LTS（ARM64）で、`chore/review-research-skills` の作業ツリーを検証した。HEADは `9ec9cae` で、`preview-html` の構文チェックを追加した未コミット差分を含む。

初回の `TMPDIR=/tmp make check` は静的検証が通過した。unittestは575件中22件が失敗し、16件がエラーで、Batsは未実行だった。保存先を他の利用者が書き込めるディレクトリの下に置けない検証に、`/tmp` の権限が抵触した。

ホーム直下のGit管理外に一時ディレクトリを作成し、`TMPDIR` に指定して `make check` を再実行した。静的検証、unittest 575件、Bats 18件が通過し、skipは0件だった。chezmoiの初期化と適用は、テストが用意したダミー設定と一時ディレクトリで確認した。

## 文書サイトの検証

VitePressの依存を準備した環境では、`mise run docs:check`で文書サイトのテストと公開確認済みMarkdownのPages用ビルドを順に確認する。個別には`mise run docs:test`・`mise run docs:build:pages`を使う。これらは既存の`make check`とは別の検証で、CIでは同じpnpm scriptsを[公開用ワークフロー](../../.github/workflows/docs-pages.yml)から実行する。PRでは公開せず、mainで成功したビルドだけをデプロイする。起動・公開設定と確認範囲は[文書サイトの手順](../README.md#github-pagesへの公開)を参照する。

公開文書一覧を導入する前の2026-12-26に、Proot UbuntuのNode 26.15.1・pnpm 12.30.1でテスト11件とPages用ビルドが成功した。全40文書の生成・HTTP 200と、内部リンク・アセット87種類のbase・参照先を確認した。READMEをトップページへ変換した後のリンクと、JSONソースへのリンク切れは、回帰テストで再現して共有の変換処理を修正した。

ワークフローは既存RubyによるYAML解析、イベント・権限・公開条件・成果物範囲・ActionsのSHA固定・runコマンドのシェル構文を静的に確認した。actionlintは未導入のため未実施。この時点の検証はローカルで実施した。

文書用miseタスクは、mise 2026.12.15で設定・状態・キャッシュ・ツール配置を一時領域へ分離し、ホーム配下の実設定を探索対象から除外して検証する。ダミーpnpmを使い、8タスクの引数、サブディレクトリからの実行時もルートを使うこと、テスト失敗時に後続ビルドを実行しないこと、別名の既存グローバルタスクと共存することを確認した。実pnpmを使った`mise run docs:check`でもテスト11件とPages用ビルドが成功した。開発サーバーとPages用プレビューはサブディレクトリから起動し、追加のポート指定とHTTP 200を確認した。依存導入タスクの実インストールと、実グローバル設定との組み合わせは、この隔離検証には含めない。

文書サイトの閲覧機能を追加した時点では、テスト17件と当時の全40文書を対象としたPages用ビルドが成功した。既存のFirefox 162.0を一時プロファイル・外部接続を制限した状態で起動し、次を確認した。ブラウザ検証のためのパッケージやブラウザは追加していない。

- ヘッダーから英語の本文語と日本語を検索でき、結果のURLが`/dotfiles/`配下になる。
- 全40文書がカテゴリへ重複なく登録され、カテゴリの初期折りたたみと開閉が動く。追加文書・入れ子・ドットフォルダ・シンボリックリンクは単体テストで確認した。
- 既存Mermaid 8図・6ページがSVGとして描画される。テーマ切り替え後も図の背景とサイズを維持する。
- 幅390pxのヘッダーから検索を開ける。ページ内JavaScript例外と、ページからの外部検索通信は検出されなかった。

日本語検索では、Nodeが「パス」「フレーズ」、Firefoxが「パスフレーズ」と分割する違いで一致しない問題を再現した。辞書依存の分割をやめ、NFKC正規化と日本語の文字・隣接2文字による索引へ修正した。半角表記・語中の検索・日本語と英字が隣接する場合も回帰テストへ追加した。ビルドでは、RollupがMermaid依存の説明コメントに含まれる注釈を除去したという警告が出る。Mermaidは図のあるページで遅延読み込みする。500 kB超の警告を出した生成物は[全文検索の索引](#docs-search-latency)だった。警告の閾値は既定値を使う。GitHub Pages上での表示、他のブラウザとTermuxネイティブでのビルドは未確認。

DOC-03の依存更新では、VitePress 1.6.4が使うViteを6.4.6に固定し、esbuildが0.25.12に更新された。更新前の`pnpm audit`は10件、更新後は既知の脆弱性0件だった。隔離コピーで`pnpm install --frozen-lockfile`、文書サイトのテスト18件、Pages用ビルドが成功した。Node.js 24でローカル開発サーバーとPagesプレビューを起動し、FirefoxでMermaid描画、日本語検索、公開31文書のサイドバーを確認した。公開環境での確認は未実施。

PR #43のコミット `8bb5b04` では、GitHub Actionsの `check` と [Pagesの `build`](https://github.com/shioyakizakana/dotfiles/actions/runs/51917235210/job/160515876868) が成功し、`deploy` はスキップされた。DOC-04では、このビルドのログで旧版の `pnpm/action-setup` をランナーがNode.js 20から24へ切り替えたという警告を確認した。PagesワークフローはNode.js 24対応のv6.1.1をコミットSHAで指定する。pnpmの版は引き続き`package.json`で管理し、依存導入は`pnpm install --frozen-lockfile`のステップが担当する。PR #43の最終コミット `02c55e4` では、[GitHub ActionsのPagesビルド](https://github.com/shioyakizakana/dotfiles/actions/runs/51927549194)が成功した。pnpm 12.30.1とテスト24件をログで確認し、Node.js 20の非推奨警告は出なかった。PRでのデプロイはスキップされた。

マージ後の自動公開は、[PR #43取り込み後](https://github.com/shioyakizakana/dotfiles/actions/runs/51927981727)と[PR #44取り込み後](https://github.com/shioyakizakana/dotfiles/actions/runs/51947201938)の両方で成功した。PR #43の公開後に、トップページのHTTP 200と公開対象外の引き継ぎ文書のHTTP 404を確認した。利用者も公開サイトの表示を確認した。

DOC-06では、ビルド時に、Markdownの相対リンクが作業ツリーのファイルやフォルダを指しているか確認する。参照先が存在しない場合や、ファイル名・親ディレクトリ名の大文字と小文字が一致しない場合はビルドが失敗する。テストでは、ディレクトリ、空白や日本語を含むファイル名、拡張子のないファイル、Pages公開対象外の文書についても、GitHubへの変換先を確認する。Node.js 24のローカル環境でテスト24件、通常ビルド40文書、Pages用ビルド31文書が成功した。外部URLの応答やGitHubのmainへの反映状況は、このテストの対象外とする。

<a id="docs-search-latency"></a>

### 初回検索の計測（2026-12-27）

Proot Ubuntu（ARM64）のFirefox 162.0.2をヘッドレスで起動し、作業ブランチの既存ビルドをループバックで非圧縮配信した。新しいプロファイルを使い、ブラウザーキャッシュを無効にして、通常用とPages用を交互に各5回測った。共通検証ページを読み込んだ後に検索を開き、入力欄が出た時点で「検証」を入力した。クリックから最初の結果要素が表示領域を持つまでの時間を計測した。

| ビルド | 中央値 | 最小〜最大 |
| --- | ---: | ---: |
| 通常用 | 851 ms | 845〜1,042 ms |
| Pages用 | 635 ms | 597〜637 ms |

全10回で検索を開いた後に索引を取得した。手入力の時間は含まず、索引の取得・読み込みと検索結果の表示を含む。公開サイトや別端末での所要時間は未計測。生成した索引のサイズは通常用2.36 MB、Pages用1.30 MBだった。

現時点では検索対象と設定を維持する。文書の増加などで最初の結果が出るまでの時間が伸びた場合は、同じ端末・ブラウザー・検索語・キャッシュ条件で測り直し、今回の記録と索引サイズを比較する。

### 将来の検討事項：Pagesビルドの必須化

現行運用では `check` をmainの必須チェックとし、Pagesの `build` は文書関連のPRで結果を確認する。文書サイトのビルド失敗でマージを止める必要が生じたときに、次の構成を検討する。

1. main向けの全PRでPagesの確認を起動する。変更パスはワークフロー内で判定し、文書・サイト依存・公開ワークフローに変更がある場合だけビルドする。
2. 必須チェック候補の結果判定ジョブは、対象外と判定できたPRでは成功を返す。対象のPRではビルド成功時に成功を返し、変更パスの判定に失敗した場合や、必要なビルドが失敗・キャンセルされた場合は失敗を返す。
3. 対象・対象外のPRで結果を確認した後、結果判定ジョブを必須チェックに追加する。既存の `check` とmain限定のデプロイ条件は維持する。

現行のように `pull_request.paths` でワークフロー全体を省く構成では、対象外PRで必須チェックが待機のまま残る場合がある。[GitHubの必須チェックの説明](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks#handling-skipped-but-required-checks)を参照する。

## skipと終了状態

`tests/check.py`は単体テストの必須ツールを、テスト探索前に確認する。ツール不足、テスト失敗、予期しないskip、テスト未発見、全件skipは異常終了とする。件数を固定した判定にはせず、実行結果とskipしたテストの識別子を確認する。

任意の検証として許可するskipは、`test_yazi_config.YaziConfigTests.test_yazi_loads_keymap_in_isolated_terminal`だけ。Yaziがない場合や疑似端末を作成できない場合が対象で、識別子と理由を`[任意検証skip]`として表示する。Yaziがある場合の起動失敗は通常のテスト失敗になる。TOMLの解析とキー定義のテストは、この任意検証とは別に実行する。

test_environment_policy.pyは、本文を直接評価する検証に加え、.chezmoirootと初期設定テンプレートだけを一時領域へ配置した実initで設定生成を確認する。組み込みGitを使い、実HOME・認証・外部取得・applyは使用しない。

検証用の環境に実PAT・age秘密鍵・Proton Passのセッションは不要。既存テストはダミーと隔離HOMEを使う。Batsは配置確認だけを行い、実際のchezmoi適用、実認証、パッケージ操作、update_appsは検証から呼ばない。

プロジェクト別PATの関連テストは`test_proton_pass_setup.py`、`test_proton_pass_key_cache.py`、`test_proton_pass_completion.py`、`test_proton_pass_recovery.py`。認証対象の分離、TTL・所有者判定、初期登録コマンド、Bash・Zsh補完をダミーで確認する。recoveryテストは偽age・偽CLIと実プロセス・Unixソケットで、更新・復旧・同時利用・期限後の停止を確認する。実機成功報告と未確認範囲は[Proton Pass手順書](../setup/proton-pass.md#現在の状態)を参照する。

テストの準備では、確認対象と無関係な外部コマンド起動を減らしている。スナップショットのデータ保護を検証するfixtureは版情報を固定し、版取得・コマンド連携は正常系と専用の異常系で実行する。Bats更新の個別テストはBatsの処理を直接呼び、一括導入は別のテストで確認する。シェル設定は環境フラグだけに依存する展開本文を再利用し、可変のHOME・PATH・ファイルはテストごとに作る。認証の結合テストとBatsの配置確認は維持する。

2026-11-29のLinux作業環境では、次の時間を計測した。変更前はcProfile付きの全件実行、変更後は対象テスト群の通常実行なので参考値とし、短縮率を厳密に比較するものではない。各群の検証項目と成功・skipの扱いは維持している。

| 対象 | 件数 | 変更前 | 変更後 |
| --- | --- | --- | --- |
| スナップショット | 32件 | 約29.4秒 | 約13.6秒 |
| シェル設定 | 26件 | 約20.4秒 | 約13.2秒 |
| 環境別bootstrap | 16件 | 約34.9秒 | 約28.8秒 |

文書限定の確認は、一時リポジトリの生成hookから実際のMake・判定処理まで通して約1.35秒で成功した。この計測では実pushは行っていない。Termux本体での時間と、新しい範囲選択を通常のpushから実行した結果は未確認。

Termux本体でも、修正後の`make check`がすべて成功したと利用者から報告を受けた。[復旧テストの修正](termux-checklist.md#フック見直し後のtermux検証2026-11-29)と[共通テストのTermux対応](termux-checklist.md#共通テストのtermux対応2026-12-26)に、それぞれの実機結果を記録した。

28ファイル・423件を対象にした命名・重複の調査結果は、[単体テストの見直し記録](../reviews/test-suite-audit.md)を参照する。認証やデータ保護の検証を維持し、冗長な名前とYaziの説明文に依存する期待値を整理した。Batsの配置確認は、統合候補として記録し、今回は維持した。

## 静的検証の対象と例外

`tests/check_instruction_budget.py --global-source`でAGENTS.md・自作SKILL.mdの字数と、フォルダごとの常時読込合計を確認する。CIは配布元を使い、個人の展開済み規約には依存しない。現在のGLOBALを含む確認は[字数管理](../agents/instruction-budget.md)を参照する。

対象一覧は`tests/check.py`で管理する。bootstrap、Bashの適用後スクリプト3本、共通シェル設定、更新・textlint用コマンドをBash構文とShellCheckで確認する。Bashの起動設定は構文確認、`home/dot_zsh/`の`.zsh`ファイルは`zsh -dfn`で確認する。Proton PassのBash補完はBash構文・ShellCheck・shfmt、拡張子のないZsh補完`_proton-pass`は`zsh -dfn`で確認する。Pythonはtests内と適用後スクリプトの構文、TOMLは管理対象のmise設定とYazi設定を解析する。

Go templateを含むファイルは直接ShellCheck・shfmtへ渡さない。既存unittestが、確認済みのテンプレートをダミーデータと隔離したchezmoi設定で評価する。実ソース全体や実HOMEを使ったテンプレート評価は行わない。

lefthook.ymlは`lefthook validate`で確認する。hookの回帰テストは一時リポジトリ内だけでインストール・実行し、pre-pushのmakeはダミーを使う。実作業コピーへのhook導入は[別の操作手順](git-hooks.md)で行う。

| 対象 | 例外と理由 |
| --- | --- |
| `bootstrap/setup-proton-pass.sh` | ShellCheckのSC2059だけ除外する。ログ関数が呼び出し側の固定書式を受け取り、printfへ渡す仕様のため。ほかの警告は有効 |
| `home/dot_local/bin/executable_update-agent-skills` | Bash構文とShellCheckは実行する。既存の整形差分は今回変更せず、shfmtの対象には含めない |
| 日本語Markdown | CIの必須対象には含めない。既存の技術用語への指摘を含むため、文書変更時にnatural-japanese・textlint-jaで別途確認する |

検証は全dotfiles・全実行環境を網羅するものではない。静的検証に失敗した場合も、自動整形やファイルの書き換えは行わない。

## GitHub Actions

`.github/workflows/check.yml`はmainへのpush、pull request、手動実行を対象とし、Ubuntu 24.04上で`make check`を実行する。`contents: read`だけを指定し、checkoutの認証情報を保存せず、リポジトリの秘密情報は参照しない。

CIジョブの準備段階には、検証用依存の取得・導入が含まれる。ローカルのMakeターゲットからは実行しない。

| 依存 | 取得元・固定方法 |
| --- | --- |
| GitHub checkout | [actions/checkout v6.0.2](https://github.com/actions/checkout/releases/tag/v6.0.2)のコミットSHAを指定 |
| chezmoi | [公式v2.73.0リリース](https://github.com/twpayne/chezmoi/releases/tag/v2.73.0)のlinux_amd64アーカイブ。公開されたSHA256と一致することを確認してから展開 |
| lefthook | [公式v2.2.2リリース](https://github.com/evilmartians/lefthook/releases/tag/v2.2.2)のLinux_x86_64.gz。公開SHA256を確認し、RUNNER_TEMP配下へ展開 |
| Bats、Zsh、Lua 5.1、ShellCheck、shfmt | Ubuntu 24.04のAPT。導入バージョンをログへ出力。パッケージの修正版まで固定する構成ではない |
| Python・make・Git・curlなど | Ubuntu 24.04のGitHubホストランナーに備わる基本ツール。Pythonのバージョンをログへ出力 |

chezmoiとLuaへのパスはRUNNER_TEMP配下に作成する。dotfiles用のbootstrapやmise installは実行しない。Yaziは追加導入せず、利用できなければ実起動1件だけを任意skipとして報告する。

checkout・chezmoi・lefthookを更新する場合は、リリースとコミットSHA・チェックサムの対応を確認し、固定値とこの文書を一緒に更新する。lefthookはmise設定とCIを2.2.2へそろえる。その他のツールのバージョン方針は変更しない。

## GitHub上で利用者が確認すること

ワークフロー追加後も、GitHubホストランナー上で成功したかは別途確認が必要になる。

1. 変更をコミット・pushした後、リポジトリのActionsで`dotfiles checks`の実行結果を確認する。リポジトリ設定でActionsが無効なら利用者が有効にする。
2. 準備ステップの取得・導入と、`make check`の終了状態を確認する。任意skip以外が発生していないことをログで確認する。
3. マージ前の必須チェックにする場合は、成功を確認したジョブをブランチ保護・ルールセットへ利用者が登録する。この設定変更はコード追加には含めない。

Android/Bionic、Termux実機、proot・WSL・ネイティブLinuxでの実インストールはこのCIでは確認しない。[環境別の検証範囲](environment-matrix.md)と[Termux実機確認](../setup/dependencies.md#termuxでの導入と実機確認)を参照する。
