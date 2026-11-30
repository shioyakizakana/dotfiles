# TideFTPの導入と更新

TideFTPは、Ubuntu系ではmise、Termux本体ではネイティブビルドで導入する。更新には`upd tideftp`を使う。`upd`は共通シェル設定の`update_apps`エイリアスなので、スクリプトからは`update_apps tideftp`を実行する。

| 環境 | 通常のchezmoi適用 | 明示的な更新 | 起動 |
| --- | --- | --- | --- |
| WSL・QEMU・ネイティブUbuntu（ARM64・x64） | miseで公式Linux配布物を導入 | `upd tideftp`、`upd mise`、`upd all` | `tideftp` |
| proot Ubuntu（ARM64・x64） | miseで本体、APTでキーリング用の依存を導入 | `upd tideftp`、`upd mise`、`upd all` | パスワード保存には`tideftp-proot` |
| Termux本体 | 正式タグ`v0.4.5`からAndroid向けにビルド | `upd tideftp`、`upd all` | `tideftp-termux` |

macOS・Windowsへの自動導入は対象外。既存の接続設定を維持し、キーリングの作成・解除は手動起動時に行う。

## Ubuntu系での導入

リポジトリの変更を確認してから、通常どおり適用する。

```shell
make apply
```

mise設定の`github:allisonhere/TideFTP`を`latest`で管理する。公式配布物の`tideftp-linux-aarch64.tar.gz`または`tideftp-linux-x86_64.tar.gz`を選び、CPU名付きの実行ファイルを`tideftp`へ改名する。ビルド用のGoは不要。配布物のダイジェスト・チェックサム確認は[miseのGitHubバックエンド](https://mise.jdx.dev/dev-tools/backends/github.html)に従う。[TideFTPの公式リリース](https://github.com/allisonhere/TideFTP/releases/tag/v0.4.5)

通常適用では、ほかのmiseツールと同じく不足分を導入する。導入後とmise更新後には、自動導入を無効にした`--version`の確認も行う。prootではUbuntu側の`~/.local/bin/mise`を使い、それがなければ停止する。

適用後は、新しいシェルで次を確認する。

```shell
command -v tideftp
tideftp --version
tideftp
```

別の場所のTideFTPが選ばれる場合は、同名の手動導入とPATHの順を確認する。既存ファイルを削除して解消しない。mise管理下の版だけを確認する場合は、`MISE_AUTO_INSTALL=0 mise --cd "$HOME" exec -- tideftp --version`を使う。

WSL・QEMU・ネイティブUbuntuでは、既存のSecret Serviceの状態によってパスワード保存の可否が異なる。prootでパスワードを保存する場合は、次の手順で手動起動する。

## proot Ubuntuでパスワードを保存する

1. 起動中のTideFTPを終了し、リポジトリの変更を確認して`make apply`を実行する。不足パッケージの導入を確認する画面では、内容を確認して承認する。
2. 新しいシェルで`tideftp-proot`を実行する。キーリングがなければ空でないキーリング用パスワードを決めて2回入力し、次回からは同じパスワードを1回入力する。FTPSサーバーのパスワードとは別に管理する。
3. 接続フォームでFTPSサーバーのパスワードを再入力し、`Remember password`を有効にして保存する。終了後に`tideftp-proot`で再起動し、同じプロファイルから再接続する。tmux内では`Ctrl+s`を2回押して保存する。

通常適用では、proot用のAPT処理に`dbus`・`gnome-keyring`・`libglib2.0-bin`を追加する。この3パッケージの不足分には`--no-install-recommends`を指定し、PAM連携やPKCS#11の推奨パッケージを自動追加しない。既存の基本パッケージは従来の導入オプションを維持する。`prootUbuntu`が無効な環境やTermux本体には、この依存と`tideftp-proot`を追加しない。

必要なUbuntu側のコマンドとTideFTPの探索結果は、次で確認できる。

```shell
ls /usr/bin/dbus-daemon /usr/bin/gnome-keyring-daemon /usr/bin/gdbus
command -v tideftp
tideftp-proot
```

`tideftp-proot`はUbuntu側の`/usr/bin`にある3コマンドを使い、独立したD-BusとGNOME Keyringを起動する。`login`領域の解除を確認してからPATH上のTideFTPを起動し、終了後には自分が起動したプロセスだけを停止する。既存のD-Bus・Proton Passの設定や接続プロファイルは変更しない。別の実行ファイルを使う場合は、`tideftp-proot /absolute/path/to/tideftp`と指定できる。

キーリングの保存場所は、Ubuntu側の`${XDG_DATA_HOME:-$HOME/.local/share}/keyrings`。`XDG_DATA_HOME`を指定する場合は絶対パスを使う。Termux側のキーリングをコピー・共有する手順は含めない。既存の`login.keyring`があればそのパスワードを使い、解除に失敗した場合はTideFTPを起動せず停止する。誤入力時にキーリングを削除・再作成しない。

キーリング用パスワードはGNOME Keyringの標準入力へ渡し、引数・環境変数へ保存しない。同じキーリングを使う起動コマンドの同時実行は拒否する。ほかの起動方法で同じキーリングを同時に更新することも避ける。独立したD-Busは、同じOSユーザーの別プロセスから秘密情報を隔離する保証ではない。

Termuxとprootの起動処理は`tideftp-keyring`を共有する。`tideftp-termux`と`tideftp-proot`は、このファイルへの相対リンクとなる。Termuxでは従来どおり`tideftp-termux`を使い、Termux側の`$PREFIX/bin`にあるサービスを起動する。

### 保存に失敗した場合

`password not saved: The name org.freedesktop.secrets was not provided by any .service files`は、接続したD-BusにSecret Serviceがなく、自動起動する定義も見つからない場合のエラー。調査時のUbuntu側にはGNOME Keyringとそのサービス定義がなく、PATHからはTermux版デーモンだけが見えていた。空の一時D-Busでも同じエラーを再現した。TideFTPの資格情報ライブラリは`org.freedesktop.secrets`へ接続する。[go-keyringの実装](https://github.com/zalando/go-keyring/blob/v0.2.8/secret_service/secret_service.go)

エラーが続く場合は、通常の`tideftp`を直接起動していないか、Ubuntu側の依存がそろっているかを確認する。パスワードやキーリングの内容を表示・共有せず、版・起動方法・秘密情報を除いたログを開発相談で共有する。

## ZshのTAB補完

補完設定を通常の適用操作で反映し、新しいZshを開く。proot Ubuntuは`make apply`、Termuxは`make CHEZMOI_BIN="$PREFIX/bin/chezmoi" apply`を使う。

`tideftp-proot`・`tideftp-termux`・共通の`tideftp-keyring`に同じ補完を登録する。既存の補完キャッシュがある場合も、新しい定義を登録する。

以下の`<TAB>`はTabキーを押す操作を表す。

```text
tideftp-proot --he<TAB>                         → --help
tideftp-proot tideftp --prot<TAB>               → --protocol=
tideftp-termux tideftp --protocol=sft<TAB>       → --protocol=sftp
tideftp-proot tideftp --ftps-ca=<TAB>            → ローカルのファイル名
```

最初の引数では、ラッパーのヘルプとPATH上の実行ファイル名、実行可能なファイルのパスを補完する。TideFTP本体のオプションは実行ファイルの後ろへ指定する。別のバイナリのパスに空白があっても補完できる。

起動オプションは[公式v0.4.5の定義](https://github.com/allisonhere/TideFTP/blob/v0.4.5/cmd/tideftp/main.go)に合わせ、`--protocol`の選択肢と`--identity`・`--known-hosts`・`--ftps-ca`のローカルファイル名も補完する。CLIサブコマンド固有の引数補完は対象外。

補完は静的な候補とローカルのファイル名を使い、TideFTPやラッパー本体は実行しない。接続設定・キーリングの内容・パスワードは読み取らず、サーバーにも接続しない。

## 更新

起動中のTideFTPを終了し、利用している環境のシェルで実行する。

```shell
upd tideftp
tideftp --version
```

- Ubuntu系では、HOMEのmise設定を対象に`outdated`と`upgrade`へTideFTPだけを指定し、最後に起動を確認する。`upd mise`や`upd all`でもmiseの更新に含まれる。
- Termuxでは、`~/.local/bin/install-termux-tideftp --update`を呼び出す。公開から24時間以上経過した正式リリースを選び、公開タグのコミットを確認してTermux版gitで取得する。Termux版Go・clangでビルドし、版を確認してから既存ファイルを退避・差し替えする。失敗時は現在の実行ファイルを保持する。
- Ubuntu系・Termuxとも、新しい版は公開から24時間保留する。Termuxでは更新候補がない場合や同じ版以上が導入済みの場合、ビルドを省く。Termuxの通常適用で更新済みの版を古い版へ戻すことはない。
- `upd all`はAPT・Homebrew・miseの既存の更新に加え、TermuxではTideFTPの更新も行う。Ubuntu系ではmiseが担当するため、TideFTPを重複更新しない。

Ubuntu系ではmiseを更新担当とするため、TideFTPのアプリ内更新は使わない。起動時の更新通知が不要なら、既存の`config.toml`の`[updates]`へ`check_on_startup = false`を統合する。同じ節を重複させず、ほかの設定を維持する。この設定は自動変更しない。[TideFTPの更新処理](https://github.com/allisonhere/TideFTP/blob/v0.4.5/internal/update/update.go)

Termuxの準備・キーリング連携・退避ファイルでの復旧は[Termux向け手順](tideftp-termux.md)を参照する。Termuxの`upd mise`だけでは、ビルドしたTideFTPは更新しない。将来の版でGoの要件が上がりビルドできない場合も、Goを自動取得せず停止する。

## 確認済みの範囲

- 利用者はTermux本体で、通常適用による既存バイナリの退避と正式版の導入、`tideftp v0.4.5`の表示を確認した。正式版へ差し替えた後のFTPS往復転送は、別途確認する。
- Codexは、一時HOMEと一時キャッシュを用いたproot Ubuntuのmise導入で、公式Linux ARM64版の取得と`tideftp v0.4.5`の表示を確認した。実環境の設定・キーリング・バイナリは変更していない。
- 利用者はproot Ubuntuへ`make apply`で適用し、導入・起動・プロファイル設定後のサーバー接続に成功した。パスワード保存では上記のSecret Serviceエラーが出た。その後、利用者は修正版を適用し、`tideftp-proot`でキーリング用パスワードを入力した後のエラー解消と、パスワードを含むプロファイル保存の成功を確認した。終了・再起動後の再接続は別途確認する。
- Codexは、SHA256を確認した公式Ubuntuパッケージを一時展開し、GNOME Keyring 50.0でダミーキーリングの作成・解除・再起動・誤パスワードによる起動拒否・既存ファイルの保持・終了後の後始末を確認した。システムへのパッケージ導入や実キーリングの操作は行わず、一時データは削除した。保存済みパスワードを終了・再起動後に使う確認は、利用者の実機で別途行う。
- Zsh補完はUbuntu版とTermux版Zshを使い、隔離HOMEの疑似端末で、各ラッパーの候補挿入と空白を含むパス、既存キャッシュからの登録、アプリ・認証コマンドを実行しないことを確認した。利用者のシェルへ反映した後のTAB操作は別途確認する。
- Termux版gitによる公式コミットの取得も一時HOMEで確認した。更新版の選択、24時間の保留、失敗時の保持、通常適用での更新済みバイナリの維持はモックで検証する。
- WSL・QEMU・ネイティブUbuntuとLinux x64の実行、FTPSの往復転送、将来の新リリースへの実更新は未確認。
