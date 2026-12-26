# Codex開発引き継ぎ

## 再開時に読む情報（2026-12-27）

本書は次の作業を選ぶための案内。現行仕様と詳細な結果は[文書案内の正本表](README.md#情報の正本管理表)から対象文書だけを読む。下の折りたたみは再編前の作業履歴で、古い「未着手」「未確認」やブランチ名を現在の状態として使わない。

1. 適用AGENTS.mdと対象Skillを確認し、対象作業コピーのGit状態・ブランチ・HEADを調べる。過去の操作承認は引き継がない。
2. [初期構築](setup/bootstrap.md)・[環境別制御](testing/environment-matrix.md)で環境を区別する。prootとTermuxの生成hook・実行ファイルを共用しない。
3. 対象の現行手順と未確認事項を読み、必要な隔離検証を選ぶ。実認証・復号・適用・導入・通信は現在の依頼とAGENTS.mdに従う。

<a id="security-resume"></a>

### securityブランチの再開位置

2026-12-27にバックアップ処理で`..`の前にあるシンボリックリンクを拒否するよう修正した。Proton Driveの構成作成・構造監査でも、命名監査と同じ基準で末尾の空白を拒否する。ネイティブTermuxの`make check`で静的検証、unittest 570件、Bats 18件が成功した（skip 0件）。再開時は[PRの差分と必須チェック](testing/pull-requests.md#差分チェックを確認する)を確認する。

2026-12-26の更新前に、ローカルの `security/proton-pass-post-quantum` が `92fb1ae`、リモートが `b33fbdf` であることを確認した。PR #42・#43を含むmainは `685e79d`、PR #44を含むmainは `92fb1ae` で取り込み済み。両マージは別のWorktreeで結果を確認した後、元の作業ツリーへfast-forwardした。PR #43を含むmainの取り込み時は、元の作業ツリーで `stash failed` が再発した。原因は未特定。[取り込み手順](development/main-merge-guide.md)を参照する。別の作業コピーで再開するときは、リモートから取得したブランチに `92fb1ae` と本書の更新が含まれることを確認する。

- 2026-12-26にネイティブTermuxで[USB経由のダミーバックアップ復元](testing/termux-usb-recovery.md)に成功した。同一端末で再接続後の再取得と`restore`・`check`を確認した。別端末からの独立復旧は未確認。
- PR #42のzeno・fzfは、Proot UbuntuとネイティブTermuxでスニペット展開とファジー補完を利用者が確認済み。[実機記録](testing/termux-checklist.md)を参照する。
- PR #43の文書サイトはGitHub Pagesで公開済み。securityブランチを将来mainへ取り込む際は、[公開文書一覧](.vitepress/published-pages.json)に新規登録する文書と、登録済みのREADME・初期構築・依存手順に入る差分を確認する。Proton Driveの規約とUSB関連の新規文書は現行の一覧に含まれていない。
- PR #44のGit設定移行はmainにも反映済み。利用者は `chezmoi apply` 後に異常なく動作したと報告した。別端末へ適用する場合は、先に[既存環境の移行手順](setup/bootstrap.md#24-既存環境のgit設定を移行する)でローカル設定の3項目を確認する。GPG署名を実際に行ったかは未確認。

`685e79d` の作成前に、復旧用Worktreeで `make check`（unittest 568件、skip 0件、Bats 18件）と文書サイトのテスト24件、通常・Pages用ビルドが成功した。`92fb1ae` で変わったのは初期構築文書だけで、`textlint-ja` と `git diff --check` が成功した。

### 直近の到達点と次の候補

| 対象 | 到達点・残件の参照先 |
| --- | --- |
| 文書体系 | READMEを概要へ整理し、文書案内・初期構築を追加。Proton Pass・Neovimの履歴を分離。実行コード・展開仕様は変更しない |
| Git設定 | `gitUserName`・`gitUserEmail`・`gitSigningKey`を初期入力してローカルデータから生成。Git生成時のVault依存を外し、グローバルPATは維持。[既存環境の移行](setup/bootstrap.md#24-既存環境のgit設定を移行する)が必要 |
| Mermaid | CLIで全7図を生成・目視確認済み。Termuxアプリ上のTermux・prootではKittyによるインライン表示へ対応せず、Android側で画像を確認する。[実機結果と表示方針](setup/dependencies.md#実端末での確認と表示方針2026-12-05)。miseの不足確認は診断出力があれば停止するよう修正。当時の実通信が遅れた原因は未特定。[調査結果](setup/dependencies.md#cli導入後の確認2026-12-04) |
| 鍵キャッシュ | PR #37で起動失敗・中断時の後始末を実装済み。次はTermuxでの今回修正と実機異常系の確認。[現行状態](setup/proton-pass.md#現在の状態) |
| age耐量子移行 | 新規identityは`age-keygen -pq`で生成する。利用者がglobalの再配置・実ログイン、キャッシュlock→unlock、info、許可vaultの参照、ssh-agent起動を確認。プロジェクト別PATは未使用。他環境とバックアップは[実機結果と残る確認範囲](setup/proton-pass.md#利用者のglobal移行結果2026-12-05)を参照 |
| globalのバックアップ | `proton-pass-backup.py`のcreate・restore・checkを追加。利用者がproot Ubuntuのglobalで実ファイルの保存・別領域への復元・公開鍵対応・復号を確認。本番の自動上書きは行わない。他環境・別媒体からの復旧は[手順と確認範囲](setup/proton-pass.md#globalのアーカイブ保存と復旧確認)を参照 |
| Proton Drive | 運用規約6文書、構成作成・構造監査・命名検査を実装。構成と日時設定は平坦な記法・階層テーブルの両方に対応。通常端末の全体チェックは終了コード`0`で成功。[今回の引き継ぎ](#proton-drive作業の引き継ぎ2026-12-06)と各正本文書で、実機確認済みと残件を区別する |
| Yazi | proot・Termuxで対象4操作を利用者確認済み。他環境と全公開依存のrevision一致は未確認。[検証結果](testing/yazi-public-plugins.md) |
| TideFTP | 導入・更新・キーリング・補完は実装済み。共通化後のTermux操作、proot再接続、実シェル補完等が残る。[確認範囲](setup/tideftp.md#確認済みの範囲) |
| Neovim | 依存移行・DAP・スナップショット・NV-06は確認済み範囲で対応済み。初回取得・失敗復旧、sqls実DB、他環境等は[NV表](setup/neovim-dependencies.md#修正候補と推奨順序) |
| 監査 | [DF管理表](reviews/dotfiles-audit.md#b-改善項目の一覧)を参照。適用と機能確認を区別する |

既存の作業候補には鍵キャッシュ修正のTermux確認やTideFTPの実機残件がある。今回のProton Driveの残件は下記を参照し、次の作業は利用者の依頼に従って選ぶ。原因未特定のタイムアウト等は復帰成功と分けて調査する。SOPS・mise連携は対象プロジェクトが決まってから設計する。

Git設定の切り離し時点の`make check`は、再実行でunittest 491件・Bats 18件が成功し、skip 0件。初回は既存の`test_empty_cache_expires_without_extending_on_status`が、キャッシュ起動時の「リポジトリ内保存」判定で失敗した。単独再実行と全体再実行は成功したが、原因は未特定。キャッシュ本体や判定条件は変更していない。この時点ではGit設定を実環境へ適用していなかった。後続の利用者報告は上の再開位置を参照する。

### Proton Drive作業の引き継ぎ（2026-12-06）

2026-12-07の追記：`PASSWORD_STORE_DIR`の既定値を専用ラッパーへ追加し、共通`env.sh`で端末取得時だけ`GPG_TTY`を更新する。利用者が適用後の新規シェルでルート11フォルダの一覧取得を確認した。[現行仕様と確認結果](setup/proton-pass.md#proot-ubuntuのproton-drive専用ラッパー)を参照する。

続いて利用者が階層記法との作成予定比較、一括作成後の既存65件、構造監査の一致65件・不足と未確認0件、命名検査の違反と未確認0件を確認した。両監査の終了コードは0。構造監査は5分47秒を要したため、共通走査へ5秒ごとの進捗表示を追加した。[調査と実機結果](proton-drive/directory-policy.md#階層記法の実機確認と進捗表示2026-12-07)を参照する。命名検査の進捗表示は利用者が実機で確認済み。

容量集計コマンドと`YYYY`形式を追加した。容量は公式CLIのMy files合計・直下フォルダ別の参考値を表示し、契約全体の使用量・使用率・残容量は未取得・算出不可として区別する。[仕様と操作](proton-drive/retention-policy.md#読み取り専用の容量集計)を参照する。

2026-12-08に、利用者が容量集計を1分・終了コード0で確認した。My files合計0バイト・子孫69件・未取得0件。命名検査も5分43秒・終了コード0で、67件の違反・未確認は0件、写真の年と年月が各1件、バックアップ日時が0件だった。秒・分表記の進捗も確認済み。この時点では非ゼロ容量とバックアップ日時、転送・再取得・復旧の実機確認が残っていた。

2026-12-09記録：ダミー一式の隔離検証16項目・既存関連67テストが成功した。続いて利用者が実Drive往復・`restore`・`check`と両監査・非ゼロ容量集計の終了コード0を報告し、Codexが元・再取得物・準備時ハッシュの一致を確認した。[結合検証結果](proton-drive/backup-policy.md#ダミー一式による結合検証2026-12-09記録)を参照する。

2026-12-13記録：利用者が同一内容の自動スキップ、異なる内容のファイル衝突での対話、アップロード・ダウンロードの明示的なファイル・フォルダ`skip`を確認した。再取得・ローカル照合も終了コード0・PASS。[同名衝突の範囲と結果](proton-drive/backup-policy.md#同名衝突時の保護の確認2026-12-13記録)を参照する。

2026-12-22記録：実Driveのアップロード途中での中断、ダウンロード中断後の未完了判定、別領域での再試行・内容一致、欠落エラーを利用者確認済み。[中断・失敗の範囲](proton-drive/backup-policy.md#中断失敗とusbの到達点2026-12-22記録)を参照する。ネイティブTermuxのUSBは一般ファイル往復まで確認済みとなり、機器準備待ちの扱いを更新した。[手順](setup/termux-usb-storage.md)と[結果](testing/termux-usb-storage.md)を追加したが、rclone・USB設定のchezmoi管理は未実装。別端末からの独立復旧、ダウンロード受信途中の中断、実PAT失効、容量差162バイトの原因は残件。契約全体の使用量は引き続き取得対象外。

2026-12-23に準備したキットで、12月26日に[USBからのダミー復元](testing/termux-usb-recovery.md)を確認した。Termuxでの後続作業は[Termux引き継ぎ](CODEX_TERMUX_HANDOFF.md)を参照する。

以下の作業ブランチ・コミット・操作依頼は2026-12-06時点の記録である。

作業ブランチは`security/proton-pass-post-quantum`。今回の保存依頼はローカルコミットと本書の更新までで、push・PR作成は依頼されていない。次セッションではGit状態と履歴を再確認し、過去の操作承認を引き継がない。

実装は`41a063a`（構成作成・構造監査）と`2080661`（命名・日時検査）に分けて保存した。運用規約と本書は続く文書コミットに含める。コミット対象だけを隔離コピーした検証でも、構成・構造監査・展開27件、命名・日時検査・展開17件が成功した。各コミットでは既存のpre-commitによるステージ済み差分の静的検証を実施する。

#### 実装と参照先

| 対象 | 到達点と正本 |
| --- | --- |
| 運用規約 | [案内](proton-drive/README.md)以下6文書を正式採用。分類、命名、保存判断、バックアップ、保持期間を分担。原案の`~/proton-drive-policy/`は変更していない。R2は個人サイトのWordPress→Astro移行で公開メディア用に採用済み |
| 最低限必要な構造 | [directories.toml](../home/dot_config/proton-drive/directories.toml)。初期構成は11ルートフォルダ。キーと配列・階層テーブルを併用できる。設定外のフォルダを削除・違反扱いしない。[構成と操作](proton-drive/directory-policy.md#5-tomlからの一括作成) |
| 作成・構造監査 | `setup-proton-drive-directories.py`は予定表示し、`--apply`時だけ不足フォルダを作成。`audit-proton-drive-directories.py`は読み取り専用。共通モジュールは`~/.local/lib/proton_drive_directories.py` |
| 命名検査 | `audit-proton-drive-names.py`で禁止名・末尾空白等、同じ親の大小文字・NFC正規化の衝突、指定対象の日時形式を検査。[命名規約と操作](proton-drive/naming-policy.md#4-読み取り専用の命名検査) |
| 日時対象 | [naming.toml](../home/dot_config/proton-drive/naming.toml)。階層テーブルと従来記法に対応。利用者が登録したメディア・バックアップの2ルールを保持。変更可能な値は設定ファイルを確認する |
| 限定展開 | `make proton-drive-directories-install`で既存ラッパー・3コマンド・共通モジュール・2設定をProot Ubuntu向けに展開。親ディレクトリを準備する修正済み。実行する場合はその時点の操作承認を確認する |

平坦な定義と同じキーを階層テーブルで二重定義するとTOMLエラーになる。移行方法は各正本文書を参照する。通常のファイル名の意味や日本語の良し悪し、命名規約の全項目を自動判定する機能は追加していない。

#### 検証結果と実機確認の残件

- 関連40件、静的検査、Bats 18件が成功。監視付き再実行でもunittest 543件・skip 0件とBats 18件の成功出力を確認。利用者が通常端末で`make check`の終了コード`0`を確認し、全体検証の未完了は解消した。
- Codex経由の中断は、監視中のプロセスへCodex CLI 0.172.0本体が約332.5秒後にSIGTERMを送信したことを確認。内部の発生条件と、過去の全中断が同じ原因かは未特定。テストの制限緩和・スキップやクライアント設定変更は行っていない。[詳細記録](proton-drive/directory-policy.md#sigtermの調査と通常端末での全体確認)
- 利用者は構成の一括作成、アプリからの全対象存在確認、再実行時の既存スキップ、構造監査の必要フォルダ一致11件を確認。これらは構成の階層記法追加前の実機結果であり、新記法の作成・監査は未確認。
- 命名検査は利用者が日時ルールなし、日時違反、不正設定、`test?`の禁止文字検出、`Ctrl+C`中断と終了コード`0`・`1`・`2`・`130`を確認。衝突・取得失敗の隔離テスト3件も利用者環境で成功。階層記法での実Drive検査、実Driveでの衝突・取得失敗の発生試験は未確認。後者を無理に発生させる必要はない。
- 限定展開の親がない状態での再確認、共通化後の作成再実行、ラッパー経由の転送・再取得・復旧、Proot Ubuntu以外での確認は残件。実機適用・認証・復号・通信はCodexから実施していない。

次は必要に応じて利用者による階層記法の実機確認を行う。将来のプロジェクト別・年別フォルダ生成、保存期限の抽出、容量集計は未実装であり、追加する機能と仕様を利用者と決める。CLIの完全な代替や、自動削除・移動・改名・共有変更へ範囲を広げない。鍵キャッシュ・TideFTP・他環境の既存残件は上の各参照先を維持する。

### 文書再編時の検証（2026-12-04）

READMEと文書案内から全docs文書へ到達し、相対リンク533件・主要旧アンカー・引き継ぎ履歴全文・DF/NV管理表の保全を確認した。実行コード・設定・展開仕様・Skillsは変更していない。Mermaidは再編当初6図の構造確認までだった。その後の脅威モデル追加を含む全7図は、導入済みCLIとFirefoxでSVG・PNGを生成し、日本語ラベルとレイアウトを目視確認した。隔離Neovimのmd-renderでもPNG生成・キャッシュ再利用が成功。[条件と結果](setup/dependencies.md#cli導入後の確認2026-12-04)と、後続の[実端末での確認と表示方針](setup/dependencies.md#実端末での確認と表示方針2026-12-05)を参照する。

make testはunittest 482件・Bats 18件が成功し、skip 0件。既定のmake checkはshfmt 3.15.0が未変更のbootstrap/setup-proton-pass.shの整形差分を報告して停止した。導入済み3.14.1を検証プロセスのPATHだけで優先したmake lintは全成功。既定の検証を成功したとは扱わず、3.15.0との整形差は別件とする。

2026-12-05に、上記の整形差へ対応した。`bootstrap/setup-proton-pass.sh`のSecret Service確認を`if ! busctl …; then`へ書き換え、shfmt 3.14.1・3.15.0の両方で整形差がないことを確認した。偽busctlの終了コード0・1・42・127で、変更前後の終了状態とエラーメッセージが一致した。既定の3.15.0による`make check`も成功し、unittest 482件・Bats 18件、skip 0件だった。ツールの版指定や検証対象は変更していない。

文書はnatural-japanese・textlintで確認した。正本という依頼の用語、既存の引用・監査記録、技術用語の反復などの指摘は意味を保つため維持する。新規依存の導入、実機適用・認証、外部通信、commit・pushは行っていない。

<details>
<summary>再編前の作業履歴（2026-12-04まで。現在の仕様・作業順序には使わない）</summary>

作成日：2026-11-17。最終更新：2026-12-04。対象は各環境のdotfiles作業コピー。

この文書は会話とリポジトリを確認してまとめた作業記録。作業規約と操作承認はAGENTS.mdに従い、再開時にはGit状態を再確認する。秘密情報の実値は記載していない。

<a id="現在の到達点2026-11-22"></a>
<a id="現在の到達点2026-11-23"></a>
<a id="現在の到達点2026-11-27"></a>
<a id="現在の到達点2026-11-28"></a>

## 2026-12-01のYazi公開プラグイン検証

PR #37取り込み後の`main`（`3caa6f8`）から、公開プラグインの動作確認を実施した。Linux ARM64、Yazi・ya 26.9.1でHOME・XDG・Git設定・通信ソケットを隔離し、Git状態取得・描画、toggle-pane、chmod、sessionのコピー対象共有・貼り付けを確認した。製品コードと既存の展開先は変更していない。

既存gitプラグインはmanifestの固定revisionと異なっていた。固定版と既存コピーを分けて検証し、どちらも4操作が成功した。変更元や導入時期は未確認で、既存コピーの差し替えは行っていない。[検証結果と実機手順](testing/yazi-public-plugins.md)・[記録用フォーマット](testing/yazi-public-plugins-record.md)を追加した。

2026-12-03に、利用者がproot UbuntuでGit状態表示・toggle-pane・chmod・sessionをすべてOKと記録した。Yazi・ya 26.9.1、tmux 3.8、通常設定からの追加変更なし。A・Bのランタイムパス一致と権限700、検証後の終了・記録保存・ダミーデータ削除も記録済み。既存gitコピーでの利用者確認として扱う。タイムゾーン・端末アプリ名と、chmod・sessionの具体的な出力は未記入。[実機結果](testing/yazi-public-plugins.md#proot-ubuntuの実機確認2026-12-03)を参照する。

2026-12-04に、利用者がTermux本体でも4項目をすべてOKと記録した。dotfilesは`731ebf3`、Yazi・ya 26.9.1、tmux 3.8で、対象3件のmain.lua SHA256は固定版に一致する。ランタイムパス一致と権限700、検証後の終了・記録保存・ダミーデータ削除も確認済み。これで今回の4操作はproot UbuntuとTermux本体で利用者確認済みとする。[Termux実機結果](testing/yazi-public-plugins.md#termux本体の実機確認2026-12-04)を参照する。WSL・QEMU・ネイティブUbuntuと、公開依存すべてのrevision一致は未確認。

以下の鍵キャッシュ修正と2026-11-30の到達点は各時点の記録。鍵キャッシュ修正はPR #37でマージ済みで、利用者がGitHub Actionsの成功、mainの更新、作業ブランチの削除を報告した。

## 2026-12-01の鍵キャッシュ修正

`main`の`0396ef3`（PR #36マージ）とクリーンな作業ツリーから、鍵キャッシュの起動失敗・中断時の後始末を修正した。鍵未投入時の10秒期限、起動したPIDだけへの条件付き回収要求、ソケット初期設定失敗・SIGTERM時のソケット削除を追加した。既存TTLとプロファイル分離は維持する。変更は`fix/proton-pass-cache-cleanup`ブランチへまとめる。[現行手順](setup/proton-pass.md#鍵キャッシュの期限を選ぶ)を参照する。

修正前の再現テストで、鍵未投入時の残留、鍵送信失敗・割り込み時の回収不足、ソケット初期設定失敗・SIGTERM時のソケット残留を確認した。修正後の`make check`は、静的検証・unittest 482件・Bats 18件が成功し、skip 0件。隔離HOME・偽age・偽CLI・ダミー鍵を使い、既存キャッシュと他プロファイルの維持、SIGKILL後の再起動も確認した。文書のtextlintは変更行に指摘なし。監査文書の既存22件とnatural-japaneseの用語反復等の参考指摘は、技術用語と過去記録を維持するため残した。

利用者は`make wrapper`で適用後、`global`・`recovery-a`・`recovery-b`で`lock`→`unlock`がエラーなく完了したと報告した。利用環境での適用と通常のキャッシュ再起動は確認済み。実機の起動失敗・割り込み・待機期限と、Termux本体での今回の修正の確認は未実施として残す。

以下の2026-11-30の到達点はPR #36までの記録。鍵キャッシュの「未着手」は今回の修正前の状態であり、過去のタイムアウトとの因果関係の特定とTermux本体の実機確認は引き続き残る。

## 現在の到達点（2026-11-30）

文書更新の開始時に、PR #35を取り込んだ`main`の`30f85d4`とクリーンな作業ツリーを確認した。利用者はPRの内容とGitHub Actionsの成功を確認してマージし、ローカルのmain更新と作業ブランチ`fix/tideftp-proot-keyring`の削除を報告した。これは更新開始時の基点であり、再開時には対象の作業コピーでブランチ・HEAD・未コミット変更を確認する。

PR #29〜#35で、文書の整合、追加CLIとtlrc移行、Termuxフォント、テストとGit hooks、開発ディレクトリ規約、TideFTPの導入・更新・キーリング・Zsh補完を整備した。今回の依頼は引き継ぎ文書の更新で、後続の鍵キャッシュ改善などの製品コードには未着手。完了事項と実機確認の残件は以下に分けて記す。

2026-11-28に、利用者から当時の修正は現環境へ`chezmoi apply`で適用済みとの報告を受けた。[監査一覧](reviews/dotfiles-audit.md#b-改善項目の一覧)にも反映済み。PR #30以降の導入・適用報告は下記と各手順書を参照し、この報告だけで全端末・全機能の確認が済んだとは扱わない。

現行仕様と残件は本節を参照する。「作業履歴」と1〜7節は当時の記録であり、ブランチ名、テスト件数、未実装・未決定の記述を現在の状態として扱わない。過去の操作承認も、再開後の作業への承認を意味しない。

| 環境 | 確認済みの範囲と参照先 |
| --- | --- |
| Termux本体 | 基礎導入、共通テスト、tmux、Yaziのプレビュー、Proton Pass、NeovimのNV-06を確認済み。追加CLIの新規導入と除外、フォントの自動取得・適用、PR #32の修正版`make check`も利用者が確認した。TideFTPの試験ビルドでFTPS往復転送・キーリング解除後の再接続、その後の正式版`v0.4.5`導入を確認済み。共通化後の起動・保存と補完の実端末確認は残る。[Termux版の引き継ぎ](CODEX_TERMUX_HANDOFF.md)・[実機チェックリスト](testing/termux-checklist.md)・[TideFTP](setup/tideftp-termux.md) |
| proot Ubuntu | Proton Passの認証分離・補完・鍵キャッシュ、Linux版miseの優先とnpm CLI導入、更新保留を含む`upd mise`の成功を確認済み。追加CLIと用途別mise設定の適用・導入、TideFTPの導入・サーバー接続も確認済み。PR #35の適用後は`tideftp-proot`のエラー解消とパスワード保存を利用者が確認した。終了・再起動後の再接続と補完の実端末確認は残る。[更新方針](setup/tool-version-policy.md)・[TideFTP](setup/tideftp.md)・[Neovimの記録](setup/neovim-dependencies.md) |
| WSL2・ネイティブ・QEMUのUbuntu | 対応フラグと導入方法は[環境別の検証範囲](testing/environment-matrix.md)を参照。GitHub ActionsのUbuntuで共通テストは成功している。各環境の実導入・アプリ操作・実認証を確認した結果ではない。 |

### 現行仕様の参照先

| 対象 | 確定済みの仕様と参照先 |
| --- | --- |
| 構築と環境制御 | 展開ソースは`home/`。Termuxは専用bootstrapとpkg、Ubuntu系はAPT・miseを使い、prootではHomebrewを除外する。[README](../README.md)・[環境別制御](testing/environment-matrix.md) |
| miseと日常更新 | prootでは既存の`~/.local/bin/mise`を優先し、npm CLIを条件付きで使う。Ubuntu系では導入・更新後にCodex・Oxlint・TypeScript・TideFTPの起動を確認する。Nodeとnpm系ツールは公開後3日、その他は24時間保留する。[版管理方針](setup/tool-version-policy.md) |
| 追加CLI・tldr | mise一覧は用途別に整理済み。btop・duf・procs・trippy・Playwright CLIはTermux・prootから除外する。Ubuntu系はtlrcへ移行し、コマンド名`tldr`と既存エイリアスを維持。Termuxはpkgのtealdeerを維持する。[導入対象と移行手順](setup/dependencies.md#追加cliの導入対象) |
| Termuxフォント | HackGen35 Console NF Regular v2.10.0を通常適用で取得・検証し、既存フォントを退避して反映する。ハードリンク非対応のPythonでも使えるよう修正済み。[導入・復旧手順](setup/dependencies.md#termuxのフォント自動適用) |
| TideFTP | Ubuntu系4環境はmise、Termuxは正式タグのネイティブビルドで導入する。個別更新は`upd tideftp`。パスワード保存は`tideftp-proot`・`tideftp-termux`で手動解除し、共通の`tideftp-keyring`を使う。Zsh補完は実行ファイル名とTUI起動引数が対象。[導入・更新・補完](setup/tideftp.md) |
| Proton Pass | `--profile NAME`で明示選択し、指定なしはグローバル利用。PAT暗号文・CLIセッション・CLI暗号化鍵・鍵キャッシュをプロジェクトごとに分離する。プロジェクト側はenv限定で、既存のPAT用identityを共有する。[仕様・実装記録](setup/proton-pass.md) |
| 鍵キャッシュ | CLI暗号化鍵だけを保持し、PATとidentityはキャッシュしない。既定15分、15・30・45・60分を選択できる。鍵投入前の常駐期限は後続候補として残る。[操作手順](setup/proton-pass.md#7-プロジェクト別patとキャッシュ期限の実装2026-11-18) |
| Neovim | Mason依存除去、DAP修正、NV-06の旧設定整理、scrollbar v2移行、キーマップの衝突修正と日本語化は対応済み。本体はlatestを維持する。[依存・検証記録](setup/neovim-dependencies.md)・[版管理方針](setup/tool-version-policy.md) |
| スナップショット | `lazy-lock.json`はGit・chezmoi管理から除外し、必要時に手動保存する。`save`・`list`・`show`・`prepare`を備え、復元は別の明示操作で行う。[設計と確認記録](setup/neovim-dependencies.md#nv-05のスナップショット設計2026-11-17) |
| Git hooks | pre-commitはステージ済みソースの静的検証。pre-pushは通常のMarkdownだけなら空白確認、それ以外・判定不能時は全動作テストを実行する。CIと手動の`make check`は静的検証と全テストを担当する。[見直し記録](reviews/test-suite-audit.md)・[共通検証](testing/checks.md) |
| 開発ディレクトリ | 共通・Linux・Windowsの運用文書を`docs/development-directory/`で管理する。dotfilesはchezmoiのソース状態として`~/.local/share/chezmoi`を維持する。[共通規約](development-directory/common.md)・[Linux](development-directory/linux.md)・[Windows](development-directory/windows.md) |

### PR #29〜#35の完了内容

| PR | 完了内容と利用者の確認 |
| --- | --- |
| #29 | 引き継ぎ・README・docsの整合を修正し、natural-japaneseの依存をuv経由で利用する手順を追加した |
| #30 | CLIの環境別導入とtlrc移行、mise一覧の用途別整理を実装。prootの適用・導入と、Termuxの新規導入・除外を利用者が確認した |
| #31 | Termuxのフォント自動導入を実装。Python 3.14のハードリンク非対応をコピーで解消し、利用者が再実行で取得・適用の成功を確認した |
| #32 | 文書だけのpre-pushを軽量化し、テストの命名・重複とフックの役割を整理。Termuxで復旧テストのパス長・実行権限を修正し、利用者が`make check`の全成功を確認した |
| #33 | 開発ディレクトリ運用を共通・Linux・Windowsの3文書へ整理。dotfilesの配置は`~/.local/share/chezmoi`を維持した |
| #34 | tmuxのprefixを維持した`Ctrl+s`送信、Termuxのキーリング起動、TideFTPの正式版導入、Ubuntu系の自動導入と環境別更新を実装。Termuxで保存・再接続と正式版の導入を利用者が確認した |
| #35 | proot向けのキーリング依存と起動処理を追加し、Termuxと共通化。Zsh補完も追加した。利用者はprootへの適用後のエラー解消とパスワード保存を確認した |

PR #35のLinux側の`make check`は静的検証・unittest 474件・Bats 18件が成功し、skip 0件。各コミットのpre-commitとpush時のpre-pushも成功した。GitHub Actionsの成功とマージは利用者も確認済み。補完はUbuntu版・Termux版Zshの双方をproot内の隔離HOMEで検証した結果であり、利用者の実シェルの操作とは分ける。

Termux本体の直近の共通テストはPR #32の修正版で、利用者が`make lint`と`make check`の全成功を確認した。unittest 427件・Bats 18件の構成で、PR #35の474件をTermux本体で実行した結果ではない。新しいフックを通常のcommit・pushで起動した結果と待ち時間は未確認。[Termux実機記録](testing/termux-checklist.md#フック見直し後のtermux検証2026-11-29)

### PR #24〜#28の完了内容

| PR | 完了内容と利用者の確認 |
| --- | --- |
| #24 | READMEとdocsの現行仕様・過去記録を整理し、長いセクションを話題ごとに分割した |
| #25 | prootのmise選択・npm導入・起動確認と更新保留を実装。Codex・Oxlint・TypeScriptの起動、更新保留のログと `upd mise` の正常終了を確認済み |
| #26 | nvim-scrollbarをv2の設定書式へ移行。利用者が設定適用・プラグイン更新・再起動後に通知の解消と正常表示を確認 |
| #27 | `grr` や `<Space>cv` などへ競合するキーを再配置し、Quicker等の設定不備を修正。descriptionを `[処理の種類]処理の内容` の日本語へ統一し、内部生成分はwhich-keyとSnacksの表示時に変換する。利用者がLSP・Quickfix・再配置キーと日本語表示を確認。詳細は[キーマップの記録](setup/neovim-dependencies.md#キーマップの衝突整理2026-11-23)を参照 |
| [#28](https://github.com/shioyakizakana/dotfiles/pull/28) | Proton Passの隔離結合テスト6件、更新・復旧の手順、環境別の実機結果を追加。`dab096b` がテスト追加、`61e5821` が手順と結果の記録。利用者がActionsの成功とPR内容を確認し、マージ済み |

PR #28の最終の全体検証とpre-pushは、静的検証・unittest 391件・Bats 18件が成功し、skip 0件。Proton Pass関連71件を含む。GitHub Actionsの成功は利用者も確認済み。これはPR #28のLinux環境の結果で、Termux本体の共通テストを再実行した結果ではない。

PR #27ではunittest 385件・Bats 18件、skip 0件とLua 21ファイルの静的検証が成功した。PR #27時点のTermux本体の記録はunittest 362件・Bats 18件、skip 0件だった。最新の実機結果は上記のPR #32の記録を参照する。[Termuxの検証記録](CODEX_TERMUX_HANDOFF.md#現在の到達点2026-11-23)

### 別環境で再開する手順

1. 対象環境の中で`git status --short --branch`、`git log -3 --oneline`、`uname -sm`を実行する。proot Ubuntuはゲスト側の作業コピーを使い、Termux本体の生成hookや実行ファイルを共用しない。
2. リポジトリと対象ディレクトリの規約を読み、[初期構築手順](../README.md)と[環境別の検証範囲](testing/environment-matrix.md)を確認する。Termuxは専用bootstrapとpkg、Ubuntu系はAPT・miseを使う。prootではHomebrewを除外し、TermuxとprootのProton Pass providerはenvを維持する。
3. 対象タスクの手順書と下記の残件を読む。TideFTPは[共通手順](setup/tideftp.md)と[Termux手順](setup/tideftp-termux.md)、追加CLI・フォントは[依存一覧](setup/dependencies.md)を参照する。完了した導入・検証を未着手として扱わない。
4. 必要に応じて`bash bootstrap/bootstrap-tools.sh --check`で基礎ツールを確認し、変更に対応する検証を選ぶ。文書だけの更新は文章の確認、コードの全体確認は`make check`を使う。導入・設定適用・認証はAGENTS.mdに従う。[共通検証手順](testing/checks.md)

### 保留と後続作業

- 次の実装候補は、Proton Pass鍵キャッシュの起動失敗・中断時の後始末。現コードでは鍵投入前の常駐プロセスに終了期限がなく、起動途中の中断でプロセスやソケットが残る可能性がある。ダミー鍵と隔離HOMEで再現し、既存のTTL・認証分離を維持して検証する方針を提案済み。今回の依頼は文書更新のみで、改善の実装と残留の再現検証は未着手。[DF-01の残件](reviews/dotfiles-audit.md#df-01常駐プロセスへのpat継承)・[現コード](../home/dot_local/bin/private_executable_proton-pass-key-cache.py.tmpl)
- TideFTPは、利用者の実シェルでのTAB操作、共通化後のTermuxでの起動・保存、prootでの終了・再起動後の再接続が未確認。Termuxの正式版差し替え後のFTPS往復転送、他のUbuntu環境・x64、将来の新リリースへの実更新も別途確認する。[確認範囲](setup/tideftp.md#確認済みの範囲)
- YaziはGit状態表示・toggle-pane・chmod・sessionと他環境の同じ操作が未確認。DF-09・DF-10の後続として、一時ファイルを使って確認する。追加のツール固定は互換性問題が確認されたものから検討し、Neovimのlatest維持は変更しない。[Yaziの確認順序](setup/yazi-dependencies.md#次の作業と確認順序)・[版管理方針](setup/tool-version-policy.md)
- Proton Passの初回の検証用キャッシュ起動待ちタイムアウト、コミット前のbootstrapテストのタイムアウト、Termuxの長時間経過後のinfo失敗は原因未特定。上記の鍵投入前の常駐期限と同じ原因かは未確認。実機での復帰成功と、失敗原因の特定は分けて扱う。
- ツール未導入のTermuxを用意できないため、`make bootstrap-neovim-tools`の初回一括導入は保留。既存環境での再実行と、隔離HOMEでのNimLSP初回ビルドは確認済み。[一括導入の手順](setup/dependencies.md#neovim用ツールの一括導入)
- PATそのものの期限経過による失効、logout失敗時の実機復旧、未許可項目への直接アクセス拒否、sqlsの実DB接続は未確認。SOPSとmiseの連携は、対象プロジェクトが決まってから鍵の保管・復旧とタスクへの値の渡し方を設計する。[Proton Passの残件](setup/proton-pass.md#現在の状態)

<a id="proton-pass検証の進め方"></a>

### Proton Pass検証の結果と参照先

目的は、更新や認証失敗の後にも指定したプロファイルだけを復旧できること。global・A・BのPAT、CLIセッション、CLI暗号化鍵、キャッシュの分離を確認した。以下はPR #28で完了した範囲を示す。

| 確認対象 | 完了した自動検証 |
| --- | --- |
| 認証失敗 | セッション切れから明示的なloginで復帰し、login失敗でも既存セッションを維持して排他ロックを解放する |
| 更新・復旧 | 新PATへの更新と再試行、logout失敗後の明示的なセッション退避・再登録で、共有identity・CLI暗号化鍵・他プロファイルを維持する |
| 同時利用 | A・Bの並列実行、同じプロファイルの競合拒否、Aのlogout・lock後のBとglobalの独立性を確認する |
| キャッシュ期限 | 実プロセスとUnixソケットを使い、2秒TTLでの終了・ソケット消去と、新しいプロセスでの再unlockを確認する |

追加した6件は[結合テスト](../tests/test_proton_pass_recovery.py)を参照。3回繰り返した計18件も成功した。既存の[登録・認証](../tests/test_proton_pass_setup.py)・[鍵キャッシュ](../tests/test_proton_pass_key_cache.py)・[専用コマンドと補完](../tests/test_proton_pass_completion.py)と合わせ、Proton Pass関連は71件。実装を確認する際は[bootstrap](../bootstrap/setup-proton-pass.sh)・[通常ラッパー](../home/dot_local/bin/executable_proton-pass.tmpl)・[鍵キャッシュ](../home/dot_local/bin/private_executable_proton-pass-key-cache.py.tmpl)を参照する。

隔離検証はHOME・XDG・PATH・chezmoiの設定と状態を一時領域に限定し、偽age・偽CLIとダミー値を使う。検証用の子プロセスだけを追跡して終了する。実PAT・実鍵・実セッションは使用せず、実サービスの認証・アクセス制御や暗号化の互換性は確認していない。

利用者の実機確認は次の範囲で完了した。詳しい条件と記録上の制約は[実機結果](setup/proton-pass.md#利用者の実機確認結果)を参照する。

- prootのpass-cli 2.6.0：登録・順次利用・認証分離・同じPATの再登録と認証失効後の復帰を確認した。
- Termux 0.118.3とpass-cli 2.7.1：同時・順次利用、5秒TTLと再unlockを確認した。別の新PATへの更新時も、共有鍵と他プロファイルの認証を維持した。長時間経過後の失敗から再loginで戻ることも確認したが、自然失効が原因かは未確認として残す。

#### タイムアウトに関する補足

初回全体テストでは検証用キャッシュの5秒の応答待ちが失敗した。診断の追加と準備待ち上限の10秒への変更後は再現していない。2026-11-27には、変更していないbootstrapテスト2件も10秒でタイムアウトしたが、単独16件、全体再実行、pre-pushは変更なしで成功した。両者の原因は未特定。[詳細な検証記録](setup/proton-pass.md#隔離結合テストの範囲)

利用者は、コミット依頼から実際の操作承認まで少なくとも5時間空いたと報告し、待機時間の影響を推測している。承認待ちとテスト内の10秒タイムアウトを対応付ける時刻の記録はなく、因果関係は未確認。初回の5秒の応答待ちとは分けて扱う。

#### 作業環境と一時記録

- PR #28のpushではSSHの公開鍵認証に失敗し、明示したHTTPS URLと既存の `gh auth git-credential` を使う一時的なGit設定で成功した。永続的なremote・認証設定は変更していない。認証トークンを表示せずに実施した。今後のpushもその時点の操作承認に従う。
- この環境の全体検証では、Bats 1.14.0の実体がある `~/.local/share/mise/installs/bats/1.14.0/bats-core-1.14.0/bin` をPATHの先頭へ追加した。別環境では導入済みの実体を確認し、不足を自動導入で補わない。
- 利用者の調査用記録は `~/tmp/PROTON_PROJECTS_PAT_RESULT.md` と `~/tmp/PROTON_PROJECTS_PAT_RESULT_TERMUX.md`。リポジトリ直下の `PROTON_PROJECTS_PAT_RESULT_TERMUX.md` は記録用テンプレートで、この作業コピーの `.git/info/exclude` で除外した。いずれもコミットしておらず、別cloneへの共有や長期保存は前提にしない。再開時は手順書に残した実機結果を参照し、一時ファイルは勝手に削除しない。

## 作業履歴

### 初期化テンプレートの配置修正（2026-11-19）

Termuxでclone後に設定入力が出ないとの報告を受け、初期設定テンプレートをhome/.chezmoi.toml.tmplへ移動した。.chezmoirootがhomeを指定するため、従来のリポジトリ直下ではinitの探索対象にならなかった。本文評価だけだったテストに、隔離した実initで設定生成を確認する回帰テストを追加した。実機への適用・再初期化は別途行う。

### Termux検証への引き継ぎ（2026-11-19）

PR #10はmainへマージ済みで、ローカルの基点はc3fce78。利用者はmain更新後に旧作業ブランチを削除した。次はTermux本体でのdotfiles構築・検証を進める。[Termux側Codexへの引き継ぎ](CODEX_TERMUX_HANDOFF.md)に現在の状態、確認手順、承認条件と完了条件を記載した。以下の2026-11-18の作業ブランチ・PR作成前の記述は当時の記録として読む。

### プロジェクト別PATの実装記録（2026-11-18）

プロジェクト別PATは、その後の合意を経て実装され、利用者による実環境への適用・動作確認まで進んでいる。最新の仕様、検証範囲、残件は[Proton Pass手順書の「現在の状態」](setup/proton-pass.md#現在の状態)を参照する。1〜7節は2026-11-17の引き継ぎ作成時点の記録であり、「未承認」「未実装」やmainブランチに関する記述は当時の状態を示す。

作業ブランチはdocs/proton-pass-project-pat-designで、基点は7b60306。実装・テスト・文書をまとまりごとにコミットし、push・PR作成を行うよう利用者から依頼済み。再開時にはGit履歴・PR・作業ツリーの状態を確認し、残っている変更を保護する。

承認済み・実装済みの範囲は、--profileによる明示選択、プロジェクト別保存配置、プロジェクト側env限定、既存PAT用identityの共有、初期登録コマンド、3コマンドの補完、鍵キャッシュの15・30・45・60分選択、prootのUID対応、残り時間の分・秒表示。グローバルの既存利用は維持する。

利用者は、既存グローバルの認証、pat-testの認証、3コマンドのTab候補、30分キャッシュの開始、分・秒表示を確認済み。最新報告ではグローバル→pat-test→グローバルで認証先が想定どおり切り替わり、テスト用PATで許可した1つの保管庫だけが一覧に表示された。詳細は手順書10〜11節に記録している。

2026-11-18に差分の最終レビューとコミット前のmake checkを実施し、unittest 347件・Bats 18件（skip 0件）が成功した。表示変更と認証切り替えの関連テスト・隔離検証も成功済み。本ブランチの実装・文書整理・最終検証は完了している。実機で未確認の範囲は手順書冒頭に記載した。

SOPS用鍵のローカル保護方法とmise・SOPS連携は後続の設計・実装対象。下記のNeovim関連の次作業案は、今回のPAT対応とは別の作業として扱う。

## 初版の引き継ぎ記録（2026-11-17）

以下の1〜7節は初版を基にした履歴。プロジェクト別PATの実装前の検討、NV-06の未完了、当時のGit状態と検証結果を残している。現在の作業を選ぶときは、冒頭の「現行仕様の参照先」と「保留と後続作業」を使う。

## 1. プロジェクトの目的と現在の範囲

chezmoiを中心に、複数Linux環境のdotfiles、開発ツール、初期構築、秘密情報管理を一元化する。主な対象はTermux、proot Ubuntu、WSL2 Ubuntu、ネイティブUbuntu。QEMU Ubuntuの環境識別も実装されている。実機で確認した範囲は後述する。

開発ツールは主にmise、OS依存はAPT、補助ツールはHomebrew、秘密情報はProton Pass CLIとageで扱う。`.chezmoiroot`は`home`を指定し、`home/`がホームへ展開するソース。展開先の設定を直接編集せず、ソースを変更する。

これまでの主要な手動確認環境はTermux + proot Ubuntu、Neovim v0.12.6。これは検証時の版であり、latestの現在の導入版を保証しない。

直近はNeovim依存整理を進め、Mason依存の除去、DAP修正、lockfileのスナップショット運用まで完了した。次の作業として、Proton Pass CLIラッパーでdotfiles用に加えて開発プロジェクト別のPATを使えるようにしたい、という利用者の希望がある。新機能の実装はまだ始めていない。

## 2. 確定済みの設計・決定事項

### 作業規約と配置

- 日本語で応答・記述し、現在の共通規約、ルートと対象フォルダのAGENTS.mdを読む。
- プロジェクト専用スキルは`.agents/skills/`を維持する。共通スキルの配布元は`home/dot_agents/skills/`、展開先は`~/.agents/skills/`。専用スキルを共通配置へ移さない。
- 本環境の`~/.codex/AGENTS.md`の参照先は`~/.config/ai-agents/AGENTS.md`。その配布元は`home/dot_config/ai-agents/AGENTS.md`。
- 秘密情報・鍵・復号結果・秘密変数は読み取らない。秘密情報の取得・表示・記録、新しい認証方式・保存場所、実適用、パッケージ操作、外部通信、commit・push等はAGENTS.mdの承認条件に従う。
- 以前の操作承認を次タスクへの一括承認とみなさない。今回の引き継ぎ作成は文書作成のみ。

### 環境とツール

- Ubuntu向けAPT・mise設定をTermux単体へ適用しない。prootとTermuxはOS名やPREFIXだけで区別せず、既存の環境フラグを使う。
- Termux・prootのProton Pass providerはenv。対応するUbuntu系はenvまたはkeyringで、後者はSecret Service等の条件を必要とする。
- 通常の設定適用とツールの更新を区別する。`update_apps mise`は`mise --cd "$HOME" outdated`と`upgrade`を使う。
- Neovim本体は**固定しない**。`neovim = "latest"`を維持し、miseの一括更新時に他ツールと同時に更新する。固定候補を選ぶという過去の案は最新の合意ではない。

### Neovimとスナップショット

- LSP・formatter等の実行ファイルはmise・補助導入・プロジェクト依存で用意し、Mason依存の宣言とsetupは除去済み。既存Masonデータの削除はしていない。
- Pythonはbasedpyrightが型解析・補完・定義ジャンプ、Ruffがlint・import整理・整形を担当する。
- DAPのアダプターはmiseのdebugpy、対象Pythonはプロジェクトのvenvを使い分ける。古いmise Pythonは既存ツール用に残し、新しいPythonはuvでプロジェクト単位に用意する運用を尊重する。
- プラグインを頻繁に試すため、`lazy-lock.json`を通常のGit管理・chezmoi展開から除外する。公開プラグインを共有lockfileで常時固定する案は採用しなかった。
- LSP・補完・Treesitter等の大きな変更前に、必要に応じて`nvim_snapshot save`で手動保存する。自動保存・自動削除・クラウド同期は実装していない。
- 保存先は`${XDG_STATE_HOME:-$HOME/.local/state}/dotfiles/neovim-snapshots/<app>/`。`app`はNVIM_APPNAME、既定nvim。原本とmetadata.jsonを日時・ランダムID単位で保存する。
- 記録内容は設定コミット、未コミット変更有無、Neovim・lazy.nvimの版、SHA256等。専用領域は0700/0600、共用親は本人所有・他者書き込み不可。既存の権限を自動変更しない。
- `save`・`list`・`show`・`prepare`を実装。Bash・Zsh共通関数はPythonへ引数・終了コードを渡すだけで、読み込み時にPythonを起動しない。
- 自動巻き戻しは採用しなかった。復旧前に退避し、設定履歴と保存原本を確認してから明示操作で戻す。Neovim本体・プラグイン本体・パーサー・外部ツールのバイナリバックアップではない。

### Proton Passの現在の実装

以下は2026-11-17のソース確認時点の仕様。第6節の未決事項は、その後のプロジェクト別PAT対応で決定・実装された。現行仕様は冒頭の参照先を確認する。

| 対象 | 現状 |
| --- | --- |
| 通常ラッパー | `home/dot_local/bin/executable_proton-pass.tmpl` |
| PAT | `${XDG_DATA_HOME:-$HOME/.local/share}/proton-pass/token.age`を単一の入力として使う |
| identity | AGE_IDENTITY_FILEで上書き可能。既定はage配下のid_proton_pat.age |
| PATの利用 | login時のみ復号し、pass-cliのPROTON_PASS_PERSONAL_ACCESS_TOKENへ渡す。他の操作では同変数をunsetする |
| provider | テンプレートのprotonPassProviderと上書き値の一致を要求し、env/keyringを扱う |
| env方式 | `proton-pass-key-cache.py`へ委譲し、pass-cliに必要なデータベース暗号化鍵を渡す |
| キャッシュ | encryption-key.ageとランタイムディレクトリを使う。既定TTL 900秒、上限3600秒。常駐プロセスへPAT・暗号化鍵を継承させない処理がある |
| 初期認証 | `bootstrap/setup-proton-pass.sh`。token.ageとencryption-key.ageを扱い、既存鍵・暗号文の保護やprovider確認を行う |
| chezmoi | `home/.chezmoi.toml.tmpl`のprotonPass.commandはホーム配下の通常ラッパーを指す |

キャッシュはPATそのものを保持する仕組みではない。次の設計で、PAT、CLIのログイン状態、データベース暗号化鍵を混同しないこと。

## 3. 実装状況

| 分野 | 状況 |
| --- | --- |
| bootstrap・環境制御・日常更新 | 基礎導入と環境別制御、通常導入と更新の分離、回帰テストを整備済み。全環境の実機完了とは扱わない |
| CI・PR・hooks | `.github/workflows/check.yml`とlefthookを実装。pre-commitはstage差分確認、pre-pushはmake check |
| Neovim NV-03 | 確認済み環境・用途でMason除去と主要LSP・整形の移行を完了 |
| NV-04 | Python・LuaのDAP修正、debugpy導入定義、回帰22件、通常UI確認を完了 |
| NV-05 | 保存CLI・共通関数・Git除外・手順を実装。実機保存、復元準備、Lazy restore後の主要機能を確認し完了 |
| プロジェクト別PAT | 未実装。利用者の希望と実施順序だけ確認済み。設計・操作仕様・保存形式は未決定 |
| NV-06 | 旧LSP・整形・SKK設定の用途確認と整理が残る。PAT対応との依存は現時点の静的確認では見当たらない |

本書作成時点で実装中のコードはない。現在の作業は引き継ぎ文書の作成だけ。

## 4. 直前の作業状態

### Gitとマージ

- リポジトリ：`/home/shioyaki/.local/share/chezmoi`。
- 現在ブランチ：`main`、HEAD：`7b60306`（PR #9のマージ）。ローカルGitで確認した。
- PR #9：[lockfileスナップショットによる保存・復旧を整備](https://github.com/shioyakizakana/dotfiles/pull/9)。利用者がGitHub Actions成功を確認後にマージし、mainをpullして作業ブランチを削除したと報告。リモートへの再照会は今回していない。
- 作成前の作業ツリーはクリーン。作成後の未コミット変更は本書`docs/CODEX_HANDOFF.md`のみとなる。commit・pushは依頼されていないため行わない。
- 直前の作業ブランチはchore/neovim-reproducibility。次タスクのブランチはまだ作成していない。

PR #9のコミットは、2563be9（Python CLI・テスト）、311ee38（共通関数・Git除外）、26a3ef3（設計・確認記録）、77042da（実復旧結果・latest方針）。

### 直前の変更ファイル

| ファイル | 内容 |
| --- | --- |
| `home/dot_local/bin/executable_nvim-snapshot.py` | 保存・表示・整合性確認・復元準備 |
| `home/dot_config/shell/functions.sh` | nvim_snapshot共通関数 |
| `home/dot_config/shell/env.sh.tmpl` | 共通関数の読み込み |
| `.gitignore` | ソース側のlazy-lock.jsonを明示除外 |
| `tests/test_neovim_snapshot.py` | スナップショットの回帰32件 |
| `tests/test_shell_config.py` | 共通関数とGit除外の5件を追加 |
| `tests/check.py` | 共通関数を静的確認へ追加 |
| `.agents/skills/dotfiles-test-runner/references/commands.md` | 対応テストの案内 |
| `docs/setup/neovim-dependencies.md` | 設計・実装・利用者確認・復旧手順 |
| `docs/setup/tool-version-policy.md` | Neovimはlatestを維持する方針 |

### 検証と利用者確認

- 直近のpre-pushを含むmake checkは、unittest **306件**・Bats **18件**が成功し、skipなし。今回の文書作成で全体テストは再実行しない。
- Pythonの回帰はダミーlockfile・偽Git/Neovim・隔離HOMEを使用。権限、形式、SHA256、異常時の後始末、ID衝突、同時保存、公開直後の割り込みを確認した。
- ShellCheck・shfmt・構文確認と追加文書のtextlintを実施済み。natural-japaneseの統計指摘は用語・手順を優先して残した箇所がある。
- Codexは実機のlockfileを非公開領域へ保存し、一覧・show・prepareと一時領域への原本復元を確認した。稼働中のlockfileは上書きしなかった。
- 利用者はchezmoi apply後、共通関数とlist・show・prepareが警告なく標準出力されることを確認した。
- 利用者はNeovim終了後に復旧直前の保存を行い、過去の原本を実機へ戻して`:Lazy restore`を実行した。/tmp以下の確認用環境で起動、LSP接続・補完・診断、保存時整形、Treesitter表示、DAPに異常がないと報告した。Codexによる再実行結果とは区別する。

記録済みの保存IDは`20261117T031547Z-41a4638b`。保存時には未コミット変更があり、設定コミットだけで当時の内容を完全再現できるとは扱わない。実機データの所在は`docs/setup/neovim-dependencies.md`を参照する。今回それらのファイルは読み直していない。

## 5. 未解決事項・注意点

- **既知の観測**：NV-04の隔離自動検証でdebugpyアダプター終了コード1が一度記録されている。後続の通常UI確認では警告なし。原因・恒久的解消は未確認で、現在必ず失敗する不具合とは扱わない。
- **prootの制約**：uvのonly-managed指定で、実体はuv管理でもパス表現の違いから既存venvの不整合・再作成を確認した。検証用プロジェクトではmanagedと版指定を使い、グローバル設定は変更していない。詳細はuv DAP検証文書。
- **対象外の確認**：sqlsの実DB機能、Termux単体・WSL等での各実機操作、lazy.nvimの実通信を伴う初回取得・失敗復旧、取得元消失時の復旧は、すべて確認済みとは扱わない。
- **文書の履歴**：監査文書やNeovim文書には、当時の「未適用」「未実装」「commit未実施」が残る。最新の完了記録・コード・今回の利用者報告を優先し、古い状態を現在の不具合として再報告しない。
- **一時ファイル**：過去の/tmp確認用プロジェクトやログは消失し得る。永続資料はdocsを使い、必要ならダミーで作り直す。
- **Git運用**：mainはPRとcheck必須にしたと利用者から報告済み。auto-mergeとブランチ自動削除も有効化報告あり。直pushや自動マージを勝手に行わない。
- **認証の過去事例**：このセッションのSSH pushはpublickeyエラーになり、ghの既存認証を使うHTTPS pushで成功した。originのSSH URLや認証設定は変更していない。今の認証状態を保証する記述ではない。トークンの取り出し・表示で解決しない。

## 6. プロジェクト別PATの設計案（実装前の記録）

### 最優先：プロジェクト別PAT対応の設計

**確定した希望**：dotfiles用のグローバルなPATを維持し、開発プロジェクトごとに作成したPATもラッパーから使えるようにしたい。NV-06より先に進めることへの既知の依存上の支障は見当たらない。

**未決定・要確認**：

| 確認事項 | 現時点の状態 |
| --- | --- |
| PATの用途 | 現行コードのPATはProton Passログイン用。新しいPATも同用途か、GitHub等の別サービスのPAT取得・注入を指すかは、利用者へ明確に確認する |
| 選択方法 | 明示オプション、コマンド単位の指定、プロジェクト設定による選択等は未選定。カレントディレクトリから自動切替する仕様は合意していない |
| 保存・初期設定 | 暗号化PATの配置、登録方法、既存token.ageからの互換性、identityの共有範囲は未決定 |
| 状態分離 | pass-cliのログイン状態、暗号化鍵・キャッシュ・ソケット・keyringを何単位で分けるか未決定。CLI側の対応能力も未調査 |
| 対象環境 | 現行のenv/keyringをどこまで同時に対応させるか、まず利用する環境を確認する |

単一ファイルの名前差し替えだけで解決すると決めつけず、CLIの認証状態と鍵キャッシュへの影響を確認する。一方で、不要な汎用アカウント管理機構まで拡張しない。

### 推奨順序

1. 本書とAGENTS.mdを読み、Git状態を確認する。未コミットの本書を保護し、次タスク用のブランチをmainから作る。ブランチ名の例は`feat/proton-pass-project-pat`だが、作成済みではない。
2. 通常ラッパー・bootstrap・initラッパー・鍵キャッシュ・chezmoiの呼び出し元を静的に読む。secret-management-reviewと既存の対応表を使い、実認証や秘密ファイルで現状を調べない。
3. 上記の用途と最小の選択仕様を利用者と決める。新しい保存場所・認証方式・依存が必要なら、具体案と互換性を示して承認を得る。公式資料の外部参照も必要な承認を確認してから行う。
4. 最小の仕様を設計文書へ記録し、既存のグローバル利用とプロジェクト指定のテストをダミーで追加する。その後、共通箇所から修正し、必要なbootstrap・文書・呼び出し元を合わせる。
5. 対象テストと隔離テンプレート検証、最後にmake checkを実行する。実機の認証・登録・移行は別に承認を得るか、利用者へ手順を渡す。
6. 変更目的・結果・未確認・残件を報告する。commit・push・PRはその時点の明示依頼に従う。NV-06と他環境の確認は別作業として残す。

### 提案段階の完了条件と検証

以下は新しいPAT機能の確定仕様ではなく、設計時に合意すべき確認条件。

- 従来の指定なし利用で、dotfiles用認証とchezmoiからの参照が従来どおり動作する。
- プロジェクト用を明示指定した場合に意図したPAT・認証状態だけを使い、不正・未登録の指定は復号やログインより前に停止する。
- 異なるプロジェクトの実行が混線せず、対象外の子プロセスや常駐キャッシュへPATを継承しない。
- PAT・鍵・復号結果を引数、ログ、標準出力、Git、恒久環境変数へ漏らさない。取得した値を出す機能が必要なら、別途用途・出力範囲を明示して合意する。
- 対応するprovider、秘密ファイル欠落、権限、シンボリックリンク、認証失敗、再実行、同時実行を、隔離HOME・ダミーデータ・モックで検証する。

既存テストを読むときは、PATのキャッシュではなくデータベース鍵のキャッシュを検証している点に注意する。

```sh
python3 -B -m unittest discover -s tests -p test_proton_pass_setup.py -v
python3 -B -m unittest discover -s tests -p test_proton_pass_key_cache.py -v
make check
```

上記は次タスクの候補コマンド。新しいコード・fixtureの副作用を確認してから実行する。実HOMEのchezmoiテンプレートを直接評価しない。

## 7. 参照すべきファイル

| 分類 | ファイル |
| --- | --- |
| 最優先の規約 | [AGENTS.md](../AGENTS.md)、[home/AGENTS.md](../home/AGENTS.md)、[tests/AGENTS.md](../tests/AGENTS.md)、[共通規約の配布元](../home/dot_config/ai-agents/AGENTS.md) |
| 規約・スキル配置 | [移動対応表](agents/rule-mapping.md)、`.agents/skills/`、共通のcoding-workflow・implementation-planning・systematic-debugging・natural-japanese |
| 秘密管理の確認手順 | [secret-management-review](../.agents/skills/secret-management-review/SKILL.md)、[確認観点](../.agents/skills/secret-management-review/references/checklist.md) |
| テンプレート・テスト | [chezmoi-template-validation](../.agents/skills/chezmoi-template-validation/SKILL.md)、[テスト対応表](../.agents/skills/dotfiles-test-runner/references/commands.md)、[共通チェック](testing/checks.md) |
| Proton Passのソース | [通常ラッパー](../home/dot_local/bin/executable_proton-pass.tmpl)、[鍵キャッシュ](../home/dot_local/bin/private_executable_proton-pass-key-cache.py.tmpl)、[initラッパー](../home/dot_local/bin/executable_init-proton-pass.tmpl)、[bootstrap](../bootstrap/setup-proton-pass.sh) |
| Proton Passの呼び出し元 | [初期設定テンプレート](../home/.chezmoi.toml.tmpl)、[Git設定テンプレート](../home/dot_gitconfig.tmpl)、[Makefile](../Makefile) |
| Proton Passの検証 | [setupテスト](../tests/test_proton_pass_setup.py)、[鍵キャッシュテスト](../tests/test_proton_pass_key_cache.py)、[利用者向け手順](setup/proton-pass.md) |
| Neovimの設計と履歴 | [依存・NVタスク一覧](setup/neovim-dependencies.md)、[版管理方針](setup/tool-version-policy.md)、[DAP手順](setup/neovim-dap.md)、[uv DAP検証](testing/neovim-uv-python-dap.md) |
| 直近の実装 | [スナップショットCLI](../home/dot_local/bin/executable_nvim-snapshot.py)、[共通関数](../home/dot_config/shell/functions.sh)、[mise設定](../home/dot_config/mise/config.toml.tmpl)、[スナップショットテスト](../tests/test_neovim_snapshot.py) |
| 全体の背景 | [README](../README.md)、[監査・改善履歴](reviews/dotfiles-audit.md)、[環境別制御](testing/environment-matrix.md)、[PR運用](testing/pull-requests.md) |

本書はtextlint・natural-japanese、ローカルリンク、テスト件数、差分書式を確認した。既存の全体テスト結果を再利用し、実認証・復号・設定適用・パッケージ操作・外部通信は行っていない。

</details>
