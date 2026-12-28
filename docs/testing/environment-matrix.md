# 環境別制御とTermux相当のテスト

DF-04の環境別制御は、実際のインストールをせずに再現できる。chezmoiの環境データ、PREFIX相当のディレクトリ、PATH、ユーザーID、外部コマンドをテスト用に用意する。

## 実行するコマンド

Python 3.11以上、Bash、chezmoiを利用できる検証環境で、リポジトリのルートから実行する。依存のインストールはこれらのテストに含まない。

最終確認には`make check`を使う。必須依存の不足や予期しないskipを失敗として扱う。以下は対象を絞って調査するためのコマンドであり、直接実行時はskipを自分で確認する。CIでの取得元・固定方法と静的検証の対象は[共通検証手順](checks.md)を参照する。

```shell
# 環境選択、初期設定データ、tmuxのシェル選択
python3 -B -m unittest discover -s tests -p test_environment_policy.py -v

# Proot Ubuntu専用tmuxの起動と外側ペインの設定解除
python3 -B -m unittest discover -s tests -p test_shell_config.py -k proot_tmux -v

# root・sudo・APT失敗とproot専用のキーリング依存
python3 -B -m unittest discover -s tests -p test_install_apt.py -v

# Homebrewの導入判定とroot時の新規導入禁止
python3 -B -m unittest discover -s tests -p test_install_brew.py -v

# miseの導入済み判定・再適用・失敗後の再試行
python3 -B -m unittest discover -s tests -p test_mise_helpers.py -v

# 初期bootstrapのTermux・Ubuntu判定、pkgの不足分導入と失敗、bash -c起動
python3 -B -m unittest discover -s tests -p test_bootstrap_platforms.py -v

# Termuxのフォント配置・バックアップ・失敗時の保護と再読込
python3 -B -m unittest discover -s tests -p test_termux_font.py -v

# Git hooksのstage差分、失敗伝播、Termux相当のシバン
python3 -B -m unittest discover -s tests -p test_git_hooks.py -v

# 明示的なAPT・mise・TideFTP更新の環境別処理と失敗集計
python3 -B -m unittest discover -s tests -p test_update_apps.py -v

# 上記と既存のPython回帰テスト
python3 -B -m unittest discover -s tests -p 'test_*.py' -v
```

Yazi設定は`python3 -B -m unittest discover -s tests -p test_yazi_config.py -v`で確認する。標準TOML解析と既存のキー定義を検証し、Yaziが利用可能なPOSIX環境では疑似端末でkeymapを読み込む。HOME・XDGディレクトリ・PATHを隔離し、init.luaは初期化到達を記録して終了するfixtureへ置き換える。実テーマ・実プラグイン・私的設定は使わない。Yaziがない場合や疑似端末を作成できない場合は、実起動の確認だけskipする。

chezmoiがない場合、環境選択のテストは明示的にskipされる。成功件数だけでなく、skipの有無も確認する。

## 導入対象の期待値

| 環境フラグ | APT | Homebrew | mise一括導入・管理設定 |
| --- | --- | --- | --- |
| nativeUbuntu・wslUbuntu・qemuUbuntu | 対象 | 対象 | 対象 |
| prootUbuntu | 対象 | 既存Bundleも含めて対象外 | 対象 |
| termux | 対象外 | 対象外 | 対象外 |
| 未指定・未知・未対応OS | 対象外 | 対象外 | 対象外 |

miseの追加CLIのうちbtop・duf・procs・trippy・Playwright CLIは、ネイティブ・WSL・QEMUのUbuntuだけを導入対象とする。Termux・prootフラグが混在する場合も除外する。`test_environment_policy.py`はこの選択と、tlrcへの置き換え・npmツールの3日間保留を隔離展開で確認する。[追加CLIの環境別一覧と移行手順](../setup/dependencies.md#追加cliの導入対象)を参照する。

フォントの適用後スクリプトは`termux`フラグがtrueの場合だけ対象となる。`test_environment_policy.py`でlinux・androidの両OS値とproot等の除外を確認する。`test_termux_font.py`は通信と`termux-reload-settings`をモック化し、一時領域だけで導入・再適用・既存フォントの保護を確認する。実機の描画は[別途確認する](termux-checklist.md#nerd-fontの自動適用)。

APTはrootなら直接実行し、非rootならsudoを必要とする。導入済みなら権限確認と対話も省く。パッケージ一覧の更新が失敗した場合はinstallへ進まない。Homebrewはrootでの新規導入をスキップする。対応Ubuntuに既存brewがある場合の処理は維持し、実際のbrewの権限制約までは模擬しない。

環境別の対象選択は、chezmoi経由の適用に対して働く。`.chezmoiscripts/`のスクリプトを直接起動すると除外設定を経由しないため、単体実行を環境判定の代わりに使わない。

## Termuxとprootを区別する条件

- `.chezmoi.os`がlinuxでも、termuxフラグがtrueならTermuxとしてUbuntu用の導入処理から除外する。
- Android版chezmoiを使うproot・QEMUも既存の初期設定が想定している。OS名だけでTermuxと判断せず、ゲスト環境のフラグを確認する。
- termuxフラグがtrueの場合は、Ubuntuフラグが混在していてもUbuntu用の導入対象にしない。
- prootへPREFIXが引き継がれていても、prootUbuntuフラグでAPT・miseを選ぶ。
- Proot版UbuntuではBash・Zshの起動時とmise更新時に、既存の `~/.local/bin/mise` を優先する。更新時に実行可能なファイルがなければ、Termux側のmiseを使わず失敗として集計する。
- TermuxではUbuntu用mise設定も対象外にする。既存のTermux側設定は取り込まず、上書きしない。独立したbootstrap-tools.shはTermux用pkgによる基礎導入に対応するが、chezmoi適用時の除外条件は維持する。

## 初期bootstrapのTermux対応

`tests/test_bootstrap_platforms.py`は、Ubuntu・TermuxのOS情報、空白を含むHOME、Termux相当のPREFIX、pkg・dpkg-query・APT・sudoをダミーで用意する。ダウンロードやHomebrewなどの予想外の呼び出しもダミーで停止させ、実コマンドへ渡さない。

Termuxの基礎パッケージ・mise・Proton Pass CLI・pkg対応開発ツールの導入、導入済みの省略、pkg一覧更新の重複防止、更新失敗・導入失敗・導入後確認失敗、root・未対応パッケージマネージャーの拒否を検証する。UbuntuゲストはPREFIXを引き継いでもTermuxと誤認しないこと、UbuntuのAPT引数とprootのHomebrew新規導入省略も確認する。

`--check`ではpkg・ダウンロード・pass-cliを実行せず、HOME内のファイルを作成しない。ファイル・bash -c・標準入力からの起動は`--help`で検証する。これらの自動テストはTermuxの実パッケージ候補、Android上のバイナリ実行、ミラー接続、Proton Pass認証を検証しない。利用者による導入・操作の結果は[実機チェックリスト](termux-checklist.md#結果の記録欄)と[Proton Pass手順書](../setup/proton-pass.md#現在の状態)を参照する。

Git hooksのテストでは、一時リポジトリとダミーmakeを使う。ステージ済み空白エラー、部分stageの保持、make失敗時の異常終了、lefthook不足時に別の導入処理を起動しないことを確認する。Termux相当のPREFIX内のshで生成hookを起動するが、Android/Bionicや実機でのビルド・実行保証とは区別する。対応版と導入手順は[Git hooksの説明](git-hooks.md)を参照する。

## テストで再現している内容

`test_environment_policy.py`は一時ディレクトリ内に次の構成を作る。実際のホームディレクトリを展開先にしない。

```text
一時ディレクトリ/
├── source/       # ignore設定、実行されないダミースクリプトなど
├── home/         # 検証用の展開先パス
├── config.json   # テストごとの環境フラグ
├── cache/        # 検証用chezmoiキャッシュ
├── state.db      # 検証用chezmoi状態
└── data/data/com.termux/files/usr/bin/
    └── zsh      # 探索だけに使う実行属性付きダミー
```

PATHはこのPREFIX相当のbinだけとし、ホストの`/bin/zsh`や`/usr/bin/zsh`を探索しない。ARM64のメタデータとlinux・androidのOS値を渡し、初期設定からのフラグ生成も確認する。zsh未導入の場合はtmuxのdefault-shellを指定せず、tmux既定の選択を維持する。

chezmoiは明示した検証用config・source・destination・cache・persistent-stateだけを使用する。ソースには秘密取得テンプレートや外部取得設定を持ち込まず、`managed`と`execute-template`のみ実行する。`apply`、`init`、実スクリプトの実行は行わない。

APTのテストはid・apt・sudoをダミーに置き換える。実際のUIDやsudo権限を変更せず、root・非root・sudo欠落を再現する。Homebrewのテストも探索と取得を置き換え、実際の通信・導入を行わない。

## Proton Passの確認済み範囲

prootでのUID差異に対応し、利用者からグローバルとpat-testの認証切り替え、許可した保管庫だけの一覧表示、補完、30分キャッシュの開始と分・秒表示の成功報告を受けた。Termux本体でも初期登録・認証切り替え・保管庫一覧・同時利用・短いTTL・PAT更新後の鍵の維持を確認した。環境・実行版・条件ごとの結果と未確認事項は[Proton Pass手順書](../setup/proton-pass.md#現在の状態)を参照する。他のUbuntu環境へは結果を一般化しない。

## 実機確認が必要な内容

Termux本体とproot Ubuntuの確認順序・合否基準・結果欄は[実機チェックリスト](termux-checklist.md)にまとめた。既存の導入手順と組み合わせ、確認できた環境と未実施の環境を分けて記録する。

このテストはAndroidのカーネル、Bionic、prootそのものをエミュレートしない。ARM64メタデータを渡すことも、ARM64バイナリの動作検証とは異なる。次の項目は実機で確認する。Termuxでのシバン対応・通常hook起動・tmux操作などの確認済み結果は、上記チェックリストに記録している。

- Termuxの実際のPREFIX、実行ファイル、シバン解決とtermux-execの有無。
- 共有ストレージ上の実行属性・リンクなど、Android固有のファイルシステム制約。
- 各ツールのAndroid／ARM64対応と、Ubuntu向けバイナリとの互換性。
- prootでのUID・権限の見え方のうち、上記のProton Pass確認に含まれない条件。実際のAPTやHomebrewの制約。
- 起動済みtmuxへの設定反映と、実際のzshによるペイン起動。
- TermuxのtmuxからProot Ubuntu側へAlt+qを渡す操作と、Androidのクリップボード連携。[実機と隔離環境の確認範囲](termux-checklist.md#termux-proot-editprompt)

## 通常適用と更新の分離

| 処理 | 通常適用で行うこと | 通常適用で行わないこと |
| --- | --- | --- |
| APT | dpkg-queryで不足を調べ、確認後に不足分をinstall --no-upgrade | OS全体のupgrade |
| Homebrew | Brewfileの構文と依存を確認し、不足があればbundle install --no-upgrade | 自動refresh、明示的なupgrade、cleanup |
| mise | ホームの設定が要求する不足分をinstallし、Rust・LuaRocks・nimlspを確認 | mise useによる設定の書き換え、upgrade |

APTのlibz-devは仮想名なので、導入済み判定には実パッケージ名zlib1g-devを使う。ローカルのdpkgメタデータで提供関係を確認した。

miseのツール一覧は管理対象TOMLへまとめた。Python 3.13・3.12を維持する。chafaは導入失敗のためmise一覧から除外済みで、Brewfileの指定は残る。依存の担当と手動準備は[依存一覧](../setup/dependencies.md)を参照する。処理は作業中のプロジェクトではなくHOMEで実行するため、HOME配下で読み込まれる利用者の追加設定もmiseの通常の優先順位に従う。設定の信頼確認で停止した場合も、自動でtrustは実行しない。

導入後の補助コマンドにはmiseのPATH情報だけを渡す。env全体を表示・評価しない。Rust固有の環境変数など、PATH以外の設定が必要な実環境での動作は別途確認する。

Homebrewのno-upgradeは明示的なupgradeを抑えるが、不足する依存の導入に必要な既存依存の更新まで禁止するものではない。APTにも依存解決がある。miseのlatest指定では、設定が要求する未導入バージョンが導入されることがある。完全なバージョン再現性はDF-06の残件とする。

日常更新には既存の明示的なコマンドを使う。次は利用者が更新を選択した場合の操作例であり、テストから実行しない。

```shell
update_apps apt
update_apps brew
update_apps mise
update_apps tideftp
```

update_apps aptはrootならsudoを使わず、非rootならsudoを必要とする。既存のautoremove・autocleanも含むため、実行前に処理内容を確認する。

update_apps miseは確認・更新の両方に`--cd "$HOME"`を指定する。確認が非0で終了した場合は更新へ進まず、失敗を最終結果へ反映する。テストではダミーmiseだけをPATHへ置き、実際の更新・通信は行わない。警告だけで終了コード0となる場合の制約は[更新方針](../setup/tool-version-policy.md)を参照する。

TideFTPはUbuntu系4環境のARM64・x64でmiseを使い、Termux本体では正式タグからビルドする。`update_apps tideftp`で個別に更新できる。環境別の配置・配布物選択・更新失敗時の保持はモックで確認し、proot Ubuntuの公式Linux ARM64版は一時HOMEでの導入と`--version`も確認した。Termux本体では利用者が正式版`v0.4.5`の通常適用と版表示を確認済み。その後、利用者はprootでの通常適用・起動・プロファイル設定後のサーバー接続に成功した。パスワード保存のSecret Serviceエラーを受け、prootだけにキーリング依存と`tideftp-proot`を追加した。利用者は修正版の適用後、エラー解消とパスワードを含むプロファイル保存に成功した。終了・再起動後の再接続と将来の版への実更新は、実機確認の対象として残る。[詳細と未確認の範囲](../setup/tideftp.md#確認済みの範囲)を参照する。

## 再適用と中止の扱い

APT・Homebrew・miseの3本ともrun_afterを維持し、毎回ツール自身の導入状態を確認する。独自の完了ファイルやrun_once・run_onchangeによる実行済み記録は作らない。確認結果に不足がなければ、入力も導入も省く。構成変更で不足が生じた場合は次回に再評価する。Termuxのフォント処理もrun_afterで毎回確認し、ハッシュが一致すれば取得を省いて再読み込みだけを行う。

| 状態 | 終了と再試行 |
| --- | --- |
| 対象外・不足なし | 正常終了。対話や導入を省く |
| 明示的な辞退 | 中止を表示して正常終了。未導入のままなので次回再試行できる |
| EOF | 理由を示して非0で終了。自動承認しない |
| 確認・導入の失敗 | 非0で終了し、後続へ進まない。次回に状態を再確認する |

miseは導入後にも不足を確認し、未導入が残る場合は成功扱いにしない。内部の辞退と導入コマンドの終了コードも区別し、同じ番号のエラーを正常終了へ変換しない。

再適用テストでは、ダミーのパッケージ管理状態を変化させて、初回導入・変更なし・構成変更・失敗・辞退・EOF・再試行を確認する。ダミーの状態ファイルはテスト用であり、実装の完了記録ではない。

コードとモックで確認できる範囲は実装済み。実際の配布元、Brewfileの各項目、LuaRocks・Nimbleのパッケージ提供状況は未検証。実環境への適用は別途承認を得て行う。
