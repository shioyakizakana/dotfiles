# ネイティブTermuxからUSBストレージを使う

記録整理日：2026-12-22。Galaxy Tab S8+のネイティブTermuxで利用者が構築・検証した手動設定を扱う。実機の版・確認範囲・残件は[検証記録](../testing/termux-usb-storage.md)を正本とする。PRoot Ubuntu向けの設定や、自動導入処理は実装していない。

まずUSBの公開先とSSHホスト鍵を確認し、コピー後は内容を比較する。既存ファイルを保護するため、新しい試験フォルダを使う。初回は構成・接続・制約を読み、操作時はファイル往復の節を参照する。

## 構成と必要なもの

AndroidがマウントしたUSBを、SAF（Androidのストレージアクセス権限）でPrimitive FTPdへ公開する。TermuxのOpenSSH・rcloneから、同一端末の`127.0.0.1:2222`へSFTP接続する。`usb:`はこのrclone Remoteの名前で、USBデバイスの直接マウントではない。

- USBを認識できるAndroid端末と、利用するUSB媒体。
- Primitive FTPdのSAF公開先、ループバック待受、SFTP認証の設定。
- Termux側のOpenSSH・rclone。接続診断にはnetcatを利用した。
- 登録したクライアント鍵、照合済みのサーバーホスト鍵とknown_hosts。

必要なパッケージやアプリの導入は、既存環境を確認して別途行う。Termux:APIによる`termux-storage-get`はUSB上の単一ファイル取得に利用者が成功した補助経路で、今回のSFTP往復に必須ではない。`termux-usb`はファイルシステムのマウントには使用していない。

## Android側で公開先を選ぶ

1. AndroidのファイルアプリでUSBの認識を確認する。既存データを消すフォーマットは行わない。
2. Primitive FTPdでStorage TypeをSAFにし、対象のUSBフォルダへ読み書き権限を付与する。SFTPの`/`はその公開範囲を表す。
3. SFTP only、Secure Port 2222、Bind IP 127.0.0.1、匿名ログイン無効を基準にする。必要なときだけサーバーを起動する。
4. 初回のサーバーホスト鍵はアプリ側の表示と照合する。公開鍵認証へ移行した場合は、登録先と利用するクライアント鍵を確認する。

設定画面の名称はアプリの版によって異なり、原資料の全設定値を個別に確認した記録はない。アプリ版と有効設定を新環境で記録する。USBの実体をAndroid側でも確認し、誤った公開先へ書き込まない。アプリ切替で停止する場合は、分割画面で確認してAndroidのバックグラウンド制限を切り分ける。

## SSH接続とホスト鍵の確認

利用者の手動設定では、`~/.ssh/config`の最初のHost/Matchより前で`conf.d/20-usb-storage.conf`を読み込む。既存のGit接続設定は維持する。専用ファイルの主要設定は次のとおり。

```sshconfig
Host termux-usb
    HostName 127.0.0.1
    Port 2222
    User termux
    IdentityFile ~/.ssh/id_usb_ed25519
    IdentitiesOnly yes
    PreferredAuthentications publickey
    PasswordAuthentication no
    KbdInteractiveAuthentication no
    StrictHostKeyChecking yes
    ForwardAgent no
    ForwardX11 no
    ClearAllForwardings yes
    ConnectTimeout 5
    ServerAliveInterval 30
    ServerAliveCountMax 3
```

秘密鍵の生成・登録・解除は個別の認証操作として行う。上記のパスは検証環境の指定であり、他端末の実鍵を上書きする指示ではない。Agentの鍵が期限切れになった場合や再起動後は、必要に応じて再登録する。

```sh
ssh -G termux-usb
printf 'ls -la\n' | sftp -v -o BatchMode=yes -b - termux-usb
```

有効設定と、照合済みED25519ホスト鍵への一致を確認する。ホスト鍵変更時は接続を止め、正当な変更か確認する。公開鍵認証の成功は、別端末から鍵を取得・復旧できることの証明にはならない。

## rcloneの確認済み設定

`rclone config file`で実際の設定パスを確認する。以下は利用者環境の`usb` Remoteであり、設定ファイル全体へ上書きしない。

```ini
[usb]
type = sftp
ssh = ssh -o BatchMode=yes termux-usb
disable_hashcheck = true
shell_type = unix
known_hosts_file = none
```

接続・認証・ホスト鍵検証は外部OpenSSHへ委譲する。`known_hosts_file = none`はrclone内部の検証に関する設定で、OpenSSH側の`StrictHostKeyChecking yes`と照合済みknown_hostsを前提とする。内蔵SSHに切り替える際は、この設定をそのまま流用しない。

`disable_hashcheck`はリモートシェルによるハッシュ計算に依存しない設定。`shell_type = unix`は利用者環境の設定値で、任意のリモートシェル操作の成功を保証しない。

```sh
rclone config redacted usb
rclone lsd usb:
echo $?
```

## 新規フォルダでファイルを往復する

以下は新しいダミー専用領域での確認例。各コマンドの終了コードを確認し、失敗した場合は後続へ進まない。すでに存在するRemote名やフォルダへ置き換えない。

```sh
usb_test_dir="$(mktemp -d)"
usb_remote_dir="rclone-test-$(basename "$usb_test_dir")"
mkdir -p "$usb_test_dir/source" "$usb_test_dir/restore"
printf 'Termux rclone USB storage test\n' > "$usb_test_dir/source/test.txt"
printf '日本語ファイル名の検証\n' > "$usb_test_dir/source/日本語テスト.txt"
printf 'Filename with spaces\n' > "$usb_test_dir/source/space test.txt"
dd if=/dev/urandom of="$usb_test_dir/source/binary-test.bin" bs=1M count=10
rclone mkdir "usb:$usb_remote_dir"
rclone copy "$usb_test_dir/source" "usb:$usb_remote_dir" --dry-run -v
rclone copy "$usb_test_dir/source" "usb:$usb_remote_dir" --progress -v --transfers 1 --checkers 1
rclone copy "usb:$usb_remote_dir" "$usb_test_dir/restore" --progress -v --transfers 1 --checkers 1
diff -r "$usb_test_dir/source" "$usb_test_dir/restore"
rclone check "$usb_test_dir/source" "usb:$usb_remote_dir" --download --checkers 1 -v
```

`copy`でも同名ファイルが更新され得るため、新規の対象を使う。`--dry-run`の出力は実転送の成功に数えない。内容の比較が終わるまで元データを残す。削除は対象を個別に確認した別操作とし、`sync`や一括削除を初期運用へ追加しない。

## 制約と復旧への利用

今回のUSB経路では、rcloneとOpenSSHの`put -p`の両方で、更新日時がアップロード時刻になった。`--sftp-set-modtime=true`でも維持されなかった。標準比較では再転送対象になり、`--size-only`のdry-runではスキップされた。サイズだけでは同サイズの内容変更を判別できないため、重要データは再取得と内容の比較で確認する。mtimeはファイルの更新日時を指す。

小規模バックアップでは、既存のtarと`SHA256SUMS`を日時別の新規フォルダへ保存し、再接続後に空のローカル領域へ取得して[既存のrestore・check](proton-pass.md#globalのアーカイブ保存と復旧確認)を使う計画を優先する。このUSB経由のバックアップ復旧は未実施。一般ファイルの往復成功と区別する。

次の実機操作は[ネイティブTermuxでのダミー復元手順](../testing/termux-usb-recovery.md)から再開する。取り込み用キットと、別のローカル領域・USBフォルダを使う手順を準備済みである。

USBを安全に取り外す前に転送完了を確認し、SFTPセッションとPrimitive FTPdを終了する。同一USBの再接続後は一覧取得まで確認済みだが、書き込み、端末再起動後の権限維持、別媒体・別端末は未確認である。

## 未採用の案と困った場合の参照先

原資料の`set_modtime = false`、大容量・並列性能試験、PRoot接続、chezmoiの条件付き展開、mise tasksは提案または未実施の範囲。`features.usbStorageSftp`は現行リポジトリの設定として存在せず、追加していない。手動設定の確認を、導入・自動化の採用とは扱わない。

接続できない場合は、AndroidのUSB認識、SAF公開先、Primitive FTPdの起動・待受、ホスト鍵、認証、ファイル操作の順に切り分ける。詳細と結果の追記先は[Termux USB検証記録](../testing/termux-usb-storage.md)。本書は一時資料の手順を整理したもので、外部仕様の最新確認やCodexによる実機操作は行っていない。
