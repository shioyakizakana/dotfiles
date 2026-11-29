# TermuxでTideFTPのパスワードを保存する

Termux本体でTideFTPを使う場合は、手動起動コマンド`tideftp-termux`から起動する。

1. 初回は空でないキーリング用パスワードを決め、確認のため2回入力する。FTPSサーバーのパスワードとは別に管理する。
2. 次回からも同じコマンドで起動し、同じキーリング用パスワードを入力する。
3. キーリングのファイルとパスワードをGitへ追加しない。パスワードを忘れても、キーリングの削除や再作成で対処しない。

初回は「準備」と「起動」を読み、「保存と再起動の確認」を実施する。検証を終えて常用する場合は「本番運用への移行」を参照する。エラーの原因と自動検証の範囲は後半に記載する。

## 準備

- 対象はTermux本体。proot Ubuntuや他の環境には、この起動コマンドを配置しない。
- Python 3.11以上と、Termux版の`dbus`・`gnome-keyring`・`glib`を使う。今回の環境には導入済みで、bootstrapの導入対象は増やしていない。
- TideFTPはTermuxでビルドした実行ファイルを用意する。この起動コマンドによるダウンロードやビルドは行わない。
- `XDG_DATA_HOME`を指定する場合は絶対パスを使う。GNOME Keyringの保存場所は`${XDG_DATA_HOME:-$HOME/.local/share}/keyrings`となる。

必要な実行ファイルの有無を確認する。

```shell
command -v python3
ls "$PREFIX/bin/dbus-daemon" "$PREFIX/bin/gnome-keyring-daemon" "$PREFIX/bin/gdbus"
```

リポジトリを更新し、差分を確認してからTermux本体へ設定を適用する。適用によってコマンドが配置されるが、キーリングの作成・解除は実行されない。

```shell
make CHEZMOI_BIN="$PREFIX/bin/chezmoi" apply
```

## 起動

ビルド済みTideFTPの絶対パスを指定する。`/absolute/path/to/tideftp`は実際のパスへ置き換える。

```shell
tideftp-termux /absolute/path/to/tideftp
```

- `tideftp`という実行ファイルがPATHにある場合は`tideftp-termux`だけで起動できる。PATHの順に選び、シェルのエイリアスや関数は使わない。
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

### 動作確認済みバイナリの配置

Termuxでビルド・検証した実行ファイルを、開発用ディレクトリから常用の`~/.local/bin/tideftp`へコピーする。版やビルド条件を変えずに移行するため、ここでは再ビルドしない。

1. 起動中のTideFTPを終了する。
2. 次の`/absolute/path/to/tested/tideftp`を、動作確認済みバイナリのパスへ置き換えてTermux本体で実行する。配置先がすでに存在する場合は上書きせず停止する。

   ```sh
   (
     set -eu
     tideftp_source='/absolute/path/to/tested/tideftp'
     tideftp_destination="$HOME/.local/bin/tideftp"
     test -x "$tideftp_source"
     if test -e "$tideftp_destination" || test -L "$tideftp_destination"; then
       printf '%s\n' '配置先にtideftpがあります。既存ファイルを確認してください。' >&2
       exit 1
     fi
     mkdir -p -- "$HOME/.local/bin"
     install -m 755 -- "$tideftp_source" "$tideftp_destination"
     cmp -s -- "$tideftp_source" "$tideftp_destination"
   )
   ```

3. PATHの探索結果を確認する。

   ```sh
   hash -r
   command -v tideftp
   tideftp --version
   ```

- `command -v tideftp`が`$HOME/.local/bin/tideftp`を示すことを確認する。dotfilesの共通シェル設定は`~/.local/bin`をPATHへ追加する。
- 別の場所が選ばれる場合は、同名のインストールを確認してから使用する版を選ぶ。PATH全体の変更や既存バイナリの削除は、この移行手順では行わない。
- 検証時のビルドが`dev`表示なら、コピー後も`dev`のままとなる。
- バイナリは手動配置とし、chezmoiの管理対象から除外する。dotfilesには起動コマンドと手順書を置く。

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

- 更新時はTermuxで新しい版をビルド・検証してから、旧バイナリを別名で保持して配置する。アプリ内更新によるLinux用配布物への置き換えは避ける。
- 接続に問題がある場合は、残してある旧バイナリを絶対パスで`tideftp-termux`へ渡し、元と同じ設定で確認する。
- 接続先・ユーザー名を含む設定とキーリングはローカルで管理し、Gitへ追加しない。

## エラーが出た場合

| 症状 | 対処 |
| --- | --- |
| `TideFTPの実行ファイルを指定するか…` | 実行権限のあるTermux用バイナリの絶対パスを指定する |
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

自動テストは`tests/test_tideftp_termux.py`と`tests/test_environment_policy.py`で、キーリング用パスワードを引数・環境変数へ渡さないこと、既存ファイルの保持、同時起動の拒否、異常時の停止、環境別の配置を確認する。引数なしでPATH上の`tideftp`を選ぶことと、見つからなければパスワード入力前に停止することも確認する。共通の確認コマンドは`make check`。

利用者はTermux本体へ適用し、キーリング用パスワードの入力後、プロファイルの保存が成功したと報告した。起動中のパスワード再要求はなく、TideFTPを終了してから同じパスワードで再起動し、保存済みプロファイルからサーバーへ再接続できた。この報告により、キーリングの作成・解除から、TideFTPでの保存・再取得までの実機確認を完了とする。PATH上の常用バイナリによる引数なし起動と、この移行手順の実施は未確認である。

保存後に表示された`Password can be left blank to fall back to the environment variable.`は、エラーがない場合に接続フォームへ表示される補足説明である。環境変数へパスワードを保存する必要はない。[接続フォームの描画](https://github.com/allisonhere/TideFTP/blob/v0.4.5/internal/ui/view.go)

| 用語 | 意味 |
| --- | --- |
| D-Bus | アプリとSecret Serviceの通信に使う仕組み |
| Secret Service | パスワードの保存・取得を提供するAPI。今回はGNOME Keyringが担当する |
| `login`領域 | パスワードで保護された、次回の起動後も残る保存領域 |
| `session`領域 | デーモンの終了後には残らない保存領域 |

手順で解決しない場合は、再現手順・各ツールの版・秘密情報を除いたエラーを、このリポジトリの開発相談で共有する。パスワード、キーリングの内容、環境変数全体は共有しない。
