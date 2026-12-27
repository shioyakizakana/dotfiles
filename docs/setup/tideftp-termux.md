# TermuxでTideFTPを導入・起動する

Termux本体では、chezmoiの通常適用で正式タグのTideFTPを導入し、`tideftp-termux`から起動する。Ubuntu系を含む導入対象と共通の更新操作は[TideFTPの導入と更新](tideftp.md)を参照する。

1. キーリングがない場合は空でないキーリング用パスワードを決め、確認のため2回入力する。FTPSサーバーのパスワードとは別に管理する。
2. 次回からも同じコマンドで起動し、同じキーリング用パスワードを入力する。
3. キーリングのファイルとパスワードをGitへ追加しない。パスワードを忘れても、キーリングの削除や再作成で対処しない。

初回は「準備」と「起動」を読み、「保存と再起動の確認」を実施する。検証を終えて常用する場合は「本番運用への移行」を参照する。エラーの原因と自動検証の範囲は後半に記載する。

## 準備

- 対象はTermux本体。proot Ubuntuでは[専用の`tideftp-proot`手順](tideftp.md#proot-ubuntuでパスワードを保存する)を使う。
- Python 3.11以上と、Termux版の`dbus`・`gnome-keyring`・`glib`を使う。今回の環境には導入済みで、bootstrapの導入対象は増やしていない。
- ビルドにはTermux版Go 1.26.6以上とclang、明示的な更新にはTermux版gitが必要。`golang`は既存の`make bootstrap-tools`の導入対象で、そのpkg依存にclangを含む。Goが不足・古すぎる場合は自動で別のGoをダウンロードせず停止する。
- `XDG_DATA_HOME`を指定する場合は絶対パスを使う。GNOME Keyringの保存場所は`${XDG_DATA_HOME:-$HOME/.local/share}/keyrings`となる。

必要な実行ファイルの有無を確認する。

```shell
command -v python3
ls "$PREFIX/bin/dbus-daemon" "$PREFIX/bin/gnome-keyring-daemon" "$PREFIX/bin/gdbus" "$PREFIX/bin/go" "$PREFIX/bin/clang" "$PREFIX/bin/git"
```

起動中のTideFTPを終了し、リポジトリの更新・差分確認後にTermux本体へ設定を適用する。適用時に起動コマンドの配置とTideFTP本体の導入を行う。キーリングの作成・解除は実行されない。

```shell
make CHEZMOI_BIN="$PREFIX/bin/chezmoi" apply
```

## 起動

通常適用後は、PATH上の`tideftp`を引数なしで起動できる。`tideftp-termux`は共通の起動処理`tideftp-keyring`への相対リンクとなり、コマンド名とパスワードの入力方法は維持する。

```shell
tideftp-termux
```

- ZshのTAB補完は[共通手順](tideftp.md#zshのtab補完)を参照する。本体のオプションを指定する場合は、`tideftp-termux tideftp --protocol=ftps`のように実行ファイル名を明示する。
- `tideftp`という実行ファイルがPATHにある場合は`tideftp-termux`だけで起動できる。PATHの順に選び、シェルのエイリアスや関数は使わない。
- 別のバイナリを確認する場合は`tideftp-termux /absolute/path/to/tideftp`のように絶対パスで指定できる。
- TideFTPへ引数を渡す場合は、実行ファイルの後ろに指定する。PATHに配置した後の例：`tideftp-termux tideftp --demo`。
- `XDG_CONFIG_HOME`など、TideFTPの既存の設定場所を選ぶ環境変数は引き継ぐ。検証時に設定場所を変えていた場合は、同じ変数を指定する。
- 初回は保存場所の表示を確認して、キーリング用パスワードと確認入力を行う。入力文字は表示しない。
- 既存の`login.keyring`がある場合は、そのキーリングのパスワードを1回入力する。解除できなければTideFTPを起動せず終了する。

このコマンドは、独立したD-BusとGNOME Keyringを起動し、`login`領域が解除されたことを確認してからTideFTPを起動する。キーリング用パスワードはデーモンの標準入力だけへ渡し、引数・環境変数・ファイルへ保存しない。

TideFTPの終了時には、このコマンドが起動したデーモンとD-Busを停止して一時領域を片付ける。暗号化されたキーリングは次回の利用のために残す。既存のD-Bus・GNOME Keyring・tmux・Proton Passの設定は変更しない。

## 保存と再起動の確認

1. `tideftp-termux`からTideFTPを起動し、検証用プロファイルの接続フォームを開く。
2. FTPSの資格情報を画面で入力し、`Remember password`を有効にする。
3. tmux内では`Ctrl+s`を2回押して保存する。tmuxを使わない場合は`Ctrl+s`を1回押す。
4. 保存済みパスワードの読み込み・保存に関するエラーが出ないことを確認する。
5. TideFTPを終了し、同じコマンドとキーリング用パスワードで再起動する。
6. 同じプロファイルでパスワードを再利用できることを確認する。確認のためにパスワードの実値を表示・共有しない。

この起動コマンドの複数同時実行は拒否する。ほかの起動方法で同じキーリングを同時に更新することも避ける。独立したD-Busは、同じOSユーザーで動く他のプロセスに対する秘密情報のアクセス隔離を保証しない。

## 本番運用への移行

### 正式タグ版の自動導入

`run_after_install-termux-tideftp.py.tmpl`が配置済みの`install-termux-tideftp`を呼び出す。このコマンドは、公式タグ`v0.4.5`のコミットを指定してソースZIPを取得し、SHA256を確認してからTermux版Goでビルドする。公式リリースと同じ`-X main.version=v0.4.5`を付け、Android向けの実行ファイルを`~/.local/bin/tideftp`へ配置する。

1. 起動中のTideFTPを終了する。
2. 「準備」の`make CHEZMOI_BIN="$PREFIX/bin/chezmoi" apply`を実行する。初回はソースとGoモジュールの取得・ビルドが発生する。
3. PATHの探索結果と表示された版を確認する。

   ```sh
   hash -r
   command -v tideftp
   tideftp --version
   ```

- `command -v tideftp`が`$HOME/.local/bin/tideftp`を示すことを確認する。dotfilesの共通シェル設定は`~/.local/bin`をPATHへ追加する。
- 別の場所が選ばれる場合は、同名のインストールを確認してから使用する版を選ぶ。PATH全体の変更や既存バイナリの削除は、この移行手順では行わない。
- 初回導入後の表示は`tideftp v0.4.5`。明示的に更新した場合は、その版を表示する。ビルド直後にも版を確認し、一致した実行ファイルだけを配置する。
- 既存の`dev`版や古い正式版は`tideftp.bak.<旧ファイルのSHA256>`へ退避する。取得・ビルド・退避に失敗した場合は、既存の実行ファイルを置き換えない。
- 同じ版か新しい正式版があれば、取得・ビルド・差し替えを省く。自動的に古い版へ戻すことはない。
- シンボリックリンクや、版を判定できない既存ファイルは変更せず停止する。退避済みファイルがある場合も、その内容を検証してから再利用する。
- バイナリそのものはGitとchezmoiの管理対象から除外し、ソースの取得元・固定版・ビルド条件を導入スクリプトで管理する。

### `dev`表示と更新方法

`tideftp dev`は、通常の`go build`でバージョンを指定しなかった場合の表示である。FTPSなどの機能を試験用に制限する印ではない。TideFTPはこの表示のビルドでは、起動時の更新チェックを省く。[バージョンの初期値](https://github.com/allisonhere/TideFTP/blob/v0.4.5/cmd/tideftp/main.go)・[起動時の更新確認](https://github.com/allisonhere/TideFTP/blob/v0.4.5/internal/ui/update.go)

正式なバージョンを付けても、現在のアプリ内更新はAndroidを対象としない。公式リリースの配布物はLinux・macOS向けで、Termuxでは正式タグのソースをネイティブビルドする。[公式ビルド定義](https://github.com/allisonhere/TideFTP/blob/v0.4.5/.github/workflows/release.yml)・[更新対象OS](https://github.com/allisonhere/TideFTP/blob/v0.4.5/internal/update/update.go)

- 更新は、起動中のTideFTPを終了してから`upd tideftp`で実行する。公開から24時間以上経過した最新の正式リリースを選び、公開タグのコミットを取得・確認してTermux向けにビルドする。旧版の退避と版の確認は初回導入と共通。取得・ビルド・配置に失敗した場合は旧版を保持する。
- 通常適用では固定版`v0.4.5`の導入条件を確認し、それ以上の版があれば取得・ビルドしない。最新版の選択は`upd tideftp`または`upd all`を実行した場合だけ行う。`upd mise`だけではTermux版TideFTPを更新しない。
- アプリ内の更新確認を止めたい場合は、既存の`config.toml`の`[updates]`で`check_on_startup = false`にする。既存の設定を維持して統合し、同じTOML節を重複させない。導入スクリプトはこの設定を自動変更しない。

### プロファイルとキーリングの引き継ぎ

- 通常の設定ファイルは`${XDG_CONFIG_HOME:-$HOME/.config}/tideftp/config.toml`。すでにこの場所で保存・再接続できている場合はコピー不要。
- 起動時だけ`XDG_CONFIG_HOME`を検証用ディレクトリへ変えていた場合は、検証時の`tideftp/config.toml`を常用環境の同じ相対パスへコピーする。
- プロファイルは設定ファイルに、パスワードはキーリングに保存する。バイナリや設定ファイルの配置場所を変えても、プロトコル・ホスト・ポート・ユーザーが同じなら、同じパスワードを検索する。[設定パス](https://github.com/allisonhere/TideFTP/blob/v0.4.5/internal/config/paths.go)・[資格情報の対応付け](https://github.com/allisonhere/TideFTP/blob/v0.4.5/internal/credstore/credstore.go)
- `XDG_DATA_HOME`は検証時と同じ値を維持し、既存のキーリング用パスワードで解除する。キーリングの移動・削除・作り直しは行わない。

検証用の設定をコピーする場合だけ、常用時のシェル環境で次を実行する。`/absolute/path/to/trial/config/tideftp/config.toml`を実際の設定ファイルへ置き換える。コピー先の設定がすでにある場合は、既存プロファイルを上書きしないよう停止する。

```sh
(
  set -eu
  umask 077
  tideftp_config_source='/absolute/path/to/trial/config/tideftp/config.toml'
  tideftp_config_directory="${XDG_CONFIG_HOME:-$HOME/.config}/tideftp"
  tideftp_config_destination="$tideftp_config_directory/config.toml"
  test -f "$tideftp_config_source"
  if test -e "$tideftp_config_destination" || test -L "$tideftp_config_destination"; then
    printf '%s\n' 'コピー先に設定があります。既存プロファイルを確認してください。' >&2
    exit 1
  fi
  mkdir -p -- "$tideftp_config_directory"
  install -m 600 -- "$tideftp_config_source" "$tideftp_config_destination"
  cmp -s -- "$tideftp_config_source" "$tideftp_config_destination"
)
```

### 引数なしでの起動と更新

```sh
tideftp-termux
```

1. 同じキーリング用パスワードで起動し、保存済みプロファイルから再接続する。
2. 終了・再起動後も再接続できることを確認する。
3. 確認が終わるまで検証用ディレクトリを残す。独自CAやCLI引数で指定したファイルがある場合は、常用環境でも参照できる場所へ配置する。検証時の`XDG_DATA_HOME`にキーリングを置いていた場合も、その保存領域を残す。

- 接続に問題がある場合は、表示された`tideftp.bak.<SHA256>`を絶対パスで`tideftp-termux`へ渡し、元と同じ設定で旧版を起動できる。退避ファイルの自動削除や自動復元は行わない。
- 接続先・ユーザー名を含む設定とキーリングはローカルで管理し、Gitへ追加しない。

## エラーが出た場合

| 症状 | 対処 |
| --- | --- |
| `TideFTPの実行ファイルを指定するか…` | 実行権限のあるTermux用バイナリの絶対パスを指定する |
| 自動導入でGo・clang不足やビルド失敗が出る | Termuxの`golang`とclang、Goの版、通信状態を確認する。Linux版Goへの切り替えや既存バイナリの削除で回避しない |
| ソースZIP・バックアップのSHA256が一致しない | 適用を止め、取得元と既存ファイルを確認する。検証を省いて差し替えない |
| 引数なしでは起動できない | `command -v tideftp`で探索結果を確認し、常用バイナリをPATH上へ配置する。エイリアスだけでは探索されない |
| `導入手順を確認してください` | 表示されたTermux用実行ファイルの有無を確認する。不足パッケージは自動導入しない |
| `端末で入力してください` | Termuxの対話端末から起動する。パスワードをパイプや環境変数へ設定しない |
| `パスワードが一致しません` | 初回の入力をやり直す。この時点ではキーリングを作成していない |
| `loginキーリングを解除できませんでした` | 既存キーリングのパスワードを確認する。誤入力でも既存ファイルの置き換えやリセットは行わない |
| `別のtideftp-termuxが実行中です` | 起動中のTideFTPを終了してから再実行する。ロック用ファイルを削除して回避しない |
| `一時領域のパスが長すぎます` | 短い一時ディレクトリを指定する。例：`TMPDIR="$PREFIX/tmp" tideftp-termux /absolute/path/to/tideftp` |
| `failed to unlock correct collection`が引き続き出る | 通常のTideFTPを直接起動していないか確認する。再現する場合は版・起動方法・秘密情報を除いたエラーを共有する |

## 原因と確認範囲

調査時のTermuxにはdbus 1.16.4とGNOME Keyring 51.1があり、稼働中のSecret Serviceは4つとも`session`領域だけを公開していた。`login`領域はなく、`default`エイリアスも未設定だった。標準のキーリング保存ディレクトリは空で、`login.keyring`も存在しなかった。秘密ファイルの内容は読んでいない。

TideFTP v0.4.5の`go-keyring` v0.2.8は`login`、なければ`default`エイリアスを選択し、その領域を解除してから保存・取得する。領域がない場合に自動作成する処理はない。GNOME Keyringを起動するだけでは、この条件を満たさない。[go-keyringの実装](https://github.com/zalando/go-keyring/blob/v0.2.8/secret_service/secret_service.go)・[Termuxのビルド定義](https://github.com/termux/termux-packages/blob/master/x11-packages/gnome-keyring/build.sh)

空の一時HOMEと独立したTermux版D-Bus・GNOME Keyringで、報告されたエラーを再現した。パスワード付き`login`領域の作成・解除後は、同じ版のライブラリでダミー資格情報の保存・取得・削除が成功した。再起動後のロック、誤ったパスワードでの解除拒否とファイル保持、正しいパスワードによる保存内容の再取得も確認した。Goの検証クライアントはLinux用で、実サービス・実資格情報への操作は行っていない。

作成した起動コマンドも、proot内で一時HOMEと疑似端末を用意し、Termux版Python 3.14・D-Bus・GNOME Keyringで実行した。ダミー資格情報の保存・再取得・削除、誤入力時の起動拒否、パスワードが端末に表示されないこと、終了後の一時領域の削除が成功した。TideFTPの代わりに、上記のGoクライアントを起動した結果である。

自動テストは`tests/test_tideftp_keyring.py`と`tests/test_environment_policy.py`で、キーリング用パスワードを引数・環境変数へ渡さないこと、既存ファイルの保持、同時起動の拒否、異常時の停止、環境別の配置を確認する。引数なしでPATH上の`tideftp`を選ぶことと、見つからなければパスワード入力前に停止することも確認する。共通の確認コマンドは`make check`。

利用者はTermux本体へ適用し、キーリング用パスワードの入力後、プロファイルの保存が成功したと報告した。起動中のパスワード再要求はなく、TideFTPを終了してから同じパスワードで再起動し、保存済みプロファイルからサーバーへ再接続できた。

その後、動作確認済みバイナリを`~/.local/bin/tideftp`へコピーし、引数なしの`tideftp-termux`でも起動・サーバー接続に成功したと利用者から報告を受けた。これにより、キーリング連携とPATH上の常用バイナリによる起動の実機確認を完了とする。この試験ビルドではFTPSの往復転送も確認した。表示は`tideftp dev`だった。[当時の実機結果](https://github.com/shioyakizakana/dotfiles/blob/09101ae586bfc7aa5be8c46807ec94cf47458670/docs/CODEX_TERMUX_HANDOFF.md?plain=1#L43-L53)

その後、利用者は通常適用で既存版が退避され、正式版が導入されたことと`tideftp v0.4.5`の表示を確認した。正式版への差し替え後のサーバー接続とFTPS往復、起動処理を共通化した後の起動・保存、実シェルでのTAB補完は確認待ち。

正式タグ版の導入処理は`tests/test_install_termux_tideftp.py`で、通信・Go・版取得をモックに置き換えて検証する。初回ソースのSHA256、Android向けのビルド条件、版の埋め込み、退避と再実行、失敗時の旧版保持を確認する。明示更新のリリース選択・24時間の保留・タグとコミットの確認、更新後の通常適用で旧版へ戻さないこともモックで検証する。

Codexは、proot内の一時HOMEでTermux版Python・Go 1.27.4・clangを使い、新しい導入処理による公式タグ`v0.4.5`のビルドと起動確認にも成功した。ソースは検証済みZIP、依存モジュールは既存の公開キャッシュから一時領域へ取得し、ビルド結果の`--version`が`tideftp v0.4.5`、Goのメタデータが`GOOS=android`・`GOARCH=arm64`であることを確認した。実環境のバイナリ・プロファイル・キーリングは変更せず、一時領域は削除した。この確認はTermux本体からの通常適用とFTPS接続の代わりにはならない。

保存後に表示された`Password can be left blank to fall back to the environment variable.`は、エラーがない場合に接続フォームへ表示される補足説明である。環境変数へパスワードを保存する必要はない。[接続フォームの描画](https://github.com/allisonhere/TideFTP/blob/v0.4.5/internal/ui/view.go)

| 用語 | 意味 |
| --- | --- |
| D-Bus | アプリとSecret Serviceの通信に使う仕組み |
| Secret Service | パスワードの保存・取得を提供するAPI。今回はGNOME Keyringが担当する |
| `login`領域 | パスワードで保護された、次回の起動後も残る保存領域 |
| `session`領域 | デーモンの終了後には残らない保存領域 |

手順で解決しない場合は、再現手順・各ツールの版・秘密情報を除いたエラーを、このリポジトリの開発相談で共有する。パスワード、キーリングの内容、環境変数全体は共有しない。
