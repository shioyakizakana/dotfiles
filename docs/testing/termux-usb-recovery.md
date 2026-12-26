# ネイティブTermuxでダミーバックアップをUSBから復元する

2026-12-26にネイティブTermuxで、USBから再取得したダミーバックアップの復元と復号を確認した。[接続構成](../setup/termux-usb-storage.md)と[USBの検証範囲](termux-usb-storage.md)も参照する。

## 実機結果（2026-12-26）

試験時のブランチは`security/proton-pass-post-quantum`、HEADは`b5d10e1`。TermuxでPython 3.14.11とrclone v1.76.1-termuxを使用した。ageの版表示は`(devel)`で、正確な版は不明。2026-12-23にProot Ubuntuで準備したキットを使い、次の各段階でコマンドの終了コード0を確認した。

| 段階 | 結果 |
| --- | --- |
| 取り込み | キット6件とtarのSHA-256検証に成功。復元スクリプトは管理ソースと一致した |
| USB保存 | 新規フォルダにtarと`SHA256SUMS`の2件を保存した。`rclone check --download`で2件一致、差異0件 |
| 再取得 | 利用者がUSBを安全に取り外し、再接続してPrimitive FTPdを再起動した。新規領域へ取得したtarのSHA-256を検証し、両ファイルとも`cmp`で原本との一致を確認した |
| 復元 | USBを取り外した後、再取得分から`restore`で復元した（0.11秒）。ディレクトリ3件は0700、通常ファイル4件は0600 |
| 復号 | `check`で試験用パスフレーズを対話端末から非表示で3回入力した。identityと公開鍵が一致し、ダミーPATとCLI暗号化鍵の復号に成功した（2.39秒） |

rcloneのログにはポート22と表示された。外部SSHを使う手順の設定値は2222で、今回の実接続ポートは確認していない。

確認範囲は同一端末でのダミー復元まで。別端末からの独立復旧、本番データの復元、実ログインは試していない。

## 再開時の確認

Termux本体の作業コピーでAGENTS.mdと[Termux引き継ぎ](../CODEX_TERMUX_HANDOFF.md)を読み、Git状態・ブランチ・HEADを確認する。Ubuntu用バイナリやPATHを持ち込まない。別ブランチや未コミット変更がある場合は、変更を捨てずに状態を整理してから続ける。

```sh
git status --short --branch
git log -1 --oneline
python3 --version
age --version
command -v python3 age age-keygen rclone sha256sum cmp find
```

Python 3.11以上、PQ対応age（準備時はv1.4.0）、既存の`usb:` Remote・Primitive FTPd・SSH認証が必要。接続は利用者が確認したネイティブTermuxの構成を使う。不足がある場合は記録して止め、この試験のために設定適用・パッケージ導入・鍵生成・認証変更を自動で行わない。

## 試験キットをTermux内部へ取り込む

Proot側で準備した非機密のキットを、Androidの`Download/termux-usb-recovery-20261223/`へ配置する。USBへ送るのは`source/`の2ファイルだけ。キット全体と試験用パスフレーズはダミー専用で、本番へ使わない。

| キット内の項目 | 用途 |
| --- | --- |
| `source/proton-pass-global-pq.tar` | 20,480バイト。暗号化identity・recipient・ダミーPAT暗号文・ダミーCLI鍵暗号文 |
| `source/SHA256SUMS` | 92バイト。tarの破損確認 |
| `proton-pass-backup.py` | 試験時の管理ソースのコピー。比較にのみ使用する |
| `PACKAGE-SHA256SUMS` | キットの取り込み時にサイズ以外の一致を確認するためのSHA-256一覧 |
| `PREPARATION.json` | 元ソースのコミットとProotでのローカル確認結果 |
| `README.md`・`RESULTS.md` | 試験専用パスフレーズの案内と記入前の結果様式 |

共有Downloadを参照できる場合は、次のように内部領域へコピーする。参照できない場合はAndroidのファイルアプリからTermux内部へ渡す。[USB手順](../setup/termux-usb-storage.md)の公開先確認も行う。

```sh
umask 077
incoming="$HOME/storage/downloads/termux-usb-recovery-20261223"
usb_recovery_dir="$(mktemp -d "$HOME/usb-pass-recovery.XXXXXX")"
cp -R "$incoming/." "$usb_recovery_dir/"
(cd "$usb_recovery_dir" && sha256sum -c PACKAGE-SHA256SUMS)
(cd "$usb_recovery_dir/source" && sha256sum -c SHA256SUMS)
cp "$usb_recovery_dir/RESULTS.md" "$usb_recovery_dir/results-run.md"
printf '作業領域: %s\n' "$usb_recovery_dir"
```

各コマンドの成功を確認してから後続へ進む。コピーやハッシュ確認が失敗した場合は、その時点で停止する。結果は`results-run.md`へ記入し、キットの元ファイルは変更しない。スクリプトの先頭に残るchezmoiテンプレートの行はPythonではコメントとなり、展開・`chezmoi apply`は不要である。

## 復元スクリプトを管理ソースと比較する

同梱のチェックサムだけでは、スクリプトと一覧が一緒に書き換わった場合に検出できない。2026-12-26の試験を再現する場合は、信頼できる作業コピーのルートで、当時のコミットからスクリプトを取り出す。キットの外に保存し、以降も同じシェルを使う。

```sh
recovery_commit=b5d10e19a50082adb6e9f29273c81a08f0d8a4ec
recovery_script="$(mktemp "$HOME/usb-pass-script.XXXXXX")" &&
  git show "${recovery_commit}:home/dot_local/bin/executable_proton-pass-backup.py.tmpl" > "$recovery_script" &&
  cmp "$recovery_script" "$usb_recovery_dir/proton-pass-backup.py"
```

終了コードが0のときだけUSB保存へ進む。コミットが手元にない場合や比較に失敗した場合は停止し、キットの版と配布元を確認する。復元と復号確認にはGitから取り出したファイルを使う。更新版の試験では、対象コミットと対応するキットを改めて確認する。

## 新規USBフォルダへ保存する

Primitive FTPdの公開先が意図したUSBであることをAndroid側で確認する。同じシェルで新しいフォルダ名を決め、`rclone lsf usb:`で同名がないことを目視確認する。

```sh
usb_backup_name="proton-pass-dummy-$(date -u +%Y-%m-%dT%H%M%SZ)-$(basename "$usb_recovery_dir")"
rclone lsf usb:
printf '今回のUSB保存先: usb:%s\n' "$usb_backup_name"
rclone mkdir "usb:$usb_backup_name"
rclone lsf "usb:$usb_backup_name"
rclone copy "$usb_recovery_dir/source" "usb:$usb_backup_name" --dry-run -v
rclone copy "$usb_recovery_dir/source" "usb:$usb_backup_name" --progress -v --transfers 1 --checkers 1
rclone check "$usb_recovery_dir/source" "usb:$usb_backup_name" --download --checkers 1 -v
```

作成・空であることの確認、実転送、内容比較を順に確認する。対象はtarとチェックサムの2ファイル。各終了コードは直後の`echo $?`で記録する。`--dry-run`は転送成功に数えず、同名項目や想定外のファイルがあれば停止する。`sync`・置換・削除は使わない。

## 安全に取り外し、再接続して新規領域へ取得する

転送が終わったらSFTPセッションとPrimitive FTPdを終了し、Androidで安全に取り外す。再接続後にUSBとSAF公開先を確認してサーバーを起動する。必要な再許可やホスト鍵警告があれば記録し、警告を無視して続けない。

```sh
rclone lsf "usb:$usb_backup_name"
usb_download_dir="$(mktemp -d "$HOME/usb-pass-download.XXXXXX")"
rclone copy "usb:$usb_backup_name" "$usb_download_dir" --progress -v --transfers 1 --checkers 1
(cd "$usb_download_dir" && sha256sum -c SHA256SUMS)
cmp "$usb_recovery_dir/source/proton-pass-global-pq.tar" "$usb_download_dir/proton-pass-global-pq.tar"
cmp "$usb_recovery_dir/source/SHA256SUMS" "$usb_download_dir/SHA256SUMS"
```

一覧に対象2ファイルがあり、取得・チェックサム・両比較がすべて0であることを確認する。原本をコピーして欠落を補わない。USBで更新日時が維持されなくても、内容の一致を基準にする。

## 再取得した一式を復元・復号確認する

```sh
python3 -I -B "$recovery_script" restore "$usb_download_dir" "$usb_download_dir/restored" &&
  python3 -I -B "$recovery_script" check "$usb_download_dir/restored"
find "$usb_download_dir/restored" -type d -printf '%m %P\n'
find "$usb_download_dir/restored" -type f -printf '%m %P\n'
```

`restore`が0になってから`check`へ進む。復元先は未作成とし、失敗した場合も削除してやり直さず、新しい領域を用意する。実行するサブコマンドは`restore`と`check`で、現用認証情報を読み出す`create`はこの試験に使わない。

`check`ではキットのREADMEに記載した同じ試験用パスフレーズを3回入力する。パスフレーズを環境変数やコマンド引数へ設定しない。`check`の終了コード0と、ディレクトリ0700・4ファイル0600を確認する。秘密鍵や復号結果を表示するコマンド、本番への配置、実ログインは実施しない。

## 完了条件と記録

キット取り込み、USB保存・内容比較、安全な取り外し・再接続、空領域への再取得、SHA-256と元ファイル比較、`restore`・`check`がすべて成功すれば、ネイティブTermuxでのUSB媒体経由のダミー復元を確認済みとする。各操作の所要時間・終了コード、ツールと端末の版、予期しない挙動を`results-run.md`へ記録する。生ログや実認証情報をGitへ追加しない。

準備時はProot Ubuntuで、持ち運ぶスクリプトとダミーによる`restore`・実ageの`check`、3回の試験用入力、平文非表示、0700/0600まで確認した。これはTermux本体とUSBでの結果ではない。USBからの取得操作では、元のProot UbuntuやProtonサービスに接続する必要はない。

同じAndroid端末での成功を、元端末を失った別端末からの独立復旧とは区別する。試験データの削除・本番バックアップの移送・自動化は別の作業として扱う。
