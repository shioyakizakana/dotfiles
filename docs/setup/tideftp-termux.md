# TermuxでTideFTPのパスワードを保存する

Termux本体でTideFTPを使う場合は、手動起動コマンド`tideftp-termux`から起動する。

1. 初回は空でないキーリング用パスワードを決め、確認のため2回入力する。FTPSサーバーのパスワードとは別に管理する。
2. 次回からも同じコマンドで起動し、同じキーリング用パスワードを入力する。
3. キーリングのファイルとパスワードをGitへ追加しない。パスワードを忘れても、キーリングの削除や再作成で対処しない。

初回は「準備」と「起動」を読み、「保存と再起動の確認」を実施する。エラーの原因と自動検証の範囲は後半を参照する。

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

- `tideftp`がPATHにある場合は`tideftp-termux`だけで起動できる。
- TideFTPへ引数を渡す場合は、実行ファイルの後ろに指定する。例：`tideftp-termux /absolute/path/to/tideftp --demo`。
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

## エラーが出た場合

| 症状 | 対処 |
| --- | --- |
| `TideFTPの実行ファイルを指定するか…` | 実行権限のあるTermux用バイナリの絶対パスを指定する |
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

自動テストは`tests/test_tideftp_termux.py`と`tests/test_environment_policy.py`で、キーリング用パスワードを引数・環境変数へ渡さないこと、既存ファイルの保持、同時起動の拒否、異常時の停止、環境別の配置を確認する。共通の確認コマンドは`make check`。実際のTermuxの対話端末で、この起動コマンドからTideFTPを起動して保存・再取得する確認は利用者が行う。

| 用語 | 意味 |
| --- | --- |
| D-Bus | アプリとSecret Serviceの通信に使う仕組み |
| Secret Service | パスワードの保存・取得を提供するAPI。今回はGNOME Keyringが担当する |
| `login`領域 | パスワードで保護された、次回の起動後も残る保存領域 |
| `session`領域 | デーモンの終了後には残らない保存領域 |

手順で解決しない場合は、再現手順・各ツールの版・秘密情報を除いたエラーを、このリポジトリの開発相談で共有する。パスワード、キーリングの内容、環境変数全体は共有しない。
