# ディレクトリ運用規約

状態：正式採用。[全体の位置付け](README.md)を参照する。

## 1. 基本構造

対象はMy files（CLI上の`/my-files`）とする。写真バックアップや端末同期の専用領域は別管理とし、同じデータの意図しない二重保存を避ける。次はDrive内の推奨構成であり、ローカルの開発ディレクトリやchezmoiソースの移動先ではない。

```text
/my-files/
├── 00_inbox/
├── 10_personal/
├── 20_documents/
├── 30_knowledge/
├── 40_development/
├── 50_creative/
├── 60_media/
├── 70_backup/
├── 80_shared/
├── 90_archive/
└── 99_system/
```

最低限必要なフォルダ構成の正本は[directories.toml](../../home/dot_config/proton-drive/directories.toml)とし、作成と監査に使う。上の構成はルート11フォルダの概要で、現在の管理設定はサブフォルダを含めて65フォルダを定義している。設定外の追加フォルダは許容し、存在するだけでは規約違反としない。

## 2. 分類と推奨サブフォルダ

| ルート | 用途 | サブフォルダ例 |
| --- | --- | --- |
| `00_inbox` | 未分類・一時受け入れ | downloads, scans, imports, transfers |
| `10_personal` | 生活・個人の証明資料 | identity, finance, healthcare, housing, employment, contracts, purchases |
| `20_documents` | 一般文書 | correspondence, manuals, reference, templates |
| `30_knowledge` | 学習・技術知識 | programming, infrastructure, ebooks, notes, courses |
| `40_development` | 開発保存資産 | projects, specifications, design, assets, releases |
| `50_creative` | 創作資産 | illustration, materials, portfolio |
| `60_media` | 手動管理の写真・動画等 | photos, videos, audio, screenshots |
| `70_backup` | 復元用コピー | devices, applications, repositories, configurations, datasets |
| `80_shared` | 外部との受け渡し | outgoing, incoming, collaboration |
| `90_archive` | 利用終了データ | personal, documents, knowledge, development, creative, legacy |
| `99_system` | 運用管理 | policies, manifests, reports, logs |

## 3. 詳細配置例

```text
10_personal/finance/tax/2026/
30_knowledge/programming/python/
40_development/projects/project-name/documents/
40_development/projects/project-name/releases/
50_creative/illustration/projects/project-name/source/
50_creative/illustration/projects/project-name/reference/
50_creative/illustration/projects/project-name/exports/
60_media/photos/2026-11/
70_backup/applications/wordpress/
70_backup/configurations/proton-pass/2026-12-06T053500Z/
90_archive/development/2026/project-name/
99_system/policies/
```

これらは配置例であり、TOMLへ記載しない限り一括作成されない。`project-name`や年度・日時の例をそのまま作成対象にしない。既存のアーカイブ名と内部パスは[命名規約](naming-policy.md#2-必須事項)に従って維持する。

## 4. 分類ルール

- 保存先不明のファイルは`00_inbox`に置き、30日以内に分類する。
- 個人の契約・証明は`10_personal`を優先する。技術学習資料は`30_knowledge`、プロジェクト固有の資料は`40_development`または`50_creative`とする。
- 複数分類に該当する場合は主用途で決め、必要なら参照情報を残す。コピーを正本として並行編集しない。
- 復元目的のコピーは`70_backup`、外部配布用コピーは`80_shared`を優先する。
- 終了案件は保存価値を確認して`90_archive`へ移す。継続的に参照する資料は元の分類で維持してよい。
- 用途別に3〜5階層程度を目安とし、深さのためだけに分類を増やさない。
- ルート追加・改名時は規約、CLIの呼び出し、同期設定への影響を確認する。共有や履歴が維持されるかは実操作前に検証する。

```mermaid
flowchart TD
    I[保存するデータ] --> Q{保存目的}
    Q -->|未分類| U[00_inbox: 30日以内に分類]
    Q -->|復元| B[70_backup: 復元用コピー]
    Q -->|外部配布| S[80_shared: 共有用コピー]
    Q -->|通常利用| C[10_personalから60_media: 主用途で分類]
    C -->|利用終了と保存価値を確認| A[90_archive]
    P[規約のGit正本] -->|版を明示した参照用コピー| Y[99_system/policies]
```

## 5. TOMLからの一括作成

Proot Ubuntu用の`setup-proton-drive-directories.py`は、Python 3.11以上と既存の`proton-drive-ubuntu`を使う。既定では作成予定を表示し、`--apply`を指定した場合だけ不足フォルダを作る。予定表示でもDriveの一覧を取得するため通信と認証が必要で、GPGのパスフレーズ入力を求められる場合がある。

設定は既定で`~/.config/proton-drive/directories.toml`を読む。`XDG_CONFIG_HOME`が指定されていれば、その配下の`proton-drive/directories.toml`を使う。`--config PATH`でも指定できる。設定はこのリポジトリの管理ソースを編集し、chezmoiで展開する。

```toml
[drive]
root = "/my-files"

[directories]
"00_inbox" = [
  "downloads",
  "scans",
  "imports",
  "transfers",
]
"99_system" = []

[directories.10_personal]
identity = []
finance = ["banking", "insurance", "tax"]
```

上は追加方法の例であり、管理設定の全項目ではない。`[drive]`の`root`は操作範囲を明示する値で、現在は`/my-files`だけを受け付ける。`[directories]`直下のキーはルートフォルダ名とする。階層テーブルも使え、`[directories.10_personal]`内の`finance = ["banking"]`は`10_personal/finance`と`10_personal/finance/banking`を対象にする。各テーブルのキーは直下の1フォルダ名、配列はそのフォルダからの相対パスとする。

従来の`[directories]`内の`"10_personal" = ["identity", "finance/banking", "finance/insurance", "finance/tax"]`も、上の階層記法と同じ構成を表す。配列の相対パスに途中の階層があれば親も補完する。空配列・空の子テーブルはそのフォルダ本体だけを対象にする。テーブル階層のフォルダも対象に含む。

さらに階層を分ける場合は、上の`finance = [...]`を削除し、次のテーブルへ置き換える。

```toml
[directories.10_personal.finance]
banking = []
insurance = []
tax = []
```

両記法は異なるフォルダに併用できる。ただしTOMLでは同じキーを配列とテーブルの両方には定義できない。配列で定義した`"10_personal" = []`を階層記法へ変更する場合も、その行を外す。平坦なキーは`[directories]`直下へまとめ、階層テーブルを後に書く。名前自体に`.`があれば`[directories."example.com"]`のように引用する。

現在の管理設定は階層テーブルでルートとサブフォルダを定義し、配列で深い相対パスを指定する。作成対象を増減するときは管理ソースを編集して再展開する。旧形式の`directories = [...]`は受け付けないため、以前の設定を展開済みの場合はコマンドと設定を一緒に再展開する。

定義外のキー、空の`[directories]`、テーブルのキーに含まれる`/`、空文字のパス、絶対パス、`.`・`..`、空の階層、制御文字、Windowsの禁止文字・予約名、末尾の空白・ピリオド、重複パスは受け付けない。大文字小文字・Unicode正規化で衝突する名前も停止する。日本語・空白を含む名前は引数として安全に渡すが、固定フォルダの命名は[命名規約](naming-policy.md)に従う。

次は利用者が手元で確認して実行する操作である。Makeターゲットは`~/.local/bin`、`~/.local/lib`、`~/.config/proton-drive`を必要に応じて作成し、構造・命名の2設定、作成コマンド、構造・命名・容量の3監査コマンド、共通モジュール、既存ラッパーの8ファイルだけを展開する。Driveには接続せず、既存ディレクトリの権限も変更しない。共通化前のコマンドを展開済みの場合も、8ファイルを一緒に再展開する。認証とGPG解除は[既存の運用手順](../setup/proton-pass.md#proot-ubuntuのproton-drive専用ラッパー)を使う。

```shell
cd "$HOME/.local/share/chezmoi"
make proton-drive-directories-install

# 現在のpassword-store等の指定を維持した同じシェルで確認する。
setup-proton-drive-directories.py

# 作成予定を確認した後に、不足分だけ作成する。
setup-proton-drive-directories.py --apply

# 再度実行し、作成予定が0件であることを確認する。
setup-proton-drive-directories.py
```

`XDG_CONFIG_HOME`が`~/.config`以外の場合、限定展開先と既定の読み取り先が異なる。必要に応じて`--config "$HOME/.config/proton-drive/directories.toml"`を指定する。

処理は全設定と既存一覧を確認してから、親フォルダ、子フォルダの順に作成する。既存フォルダはスキップし、同名ファイル、名前の衝突、読めない名前、不明なJSON形式、一覧取得失敗では作成を中止する。CLIの生の出力は認証情報の露出を避けるため表示せず、失敗した操作と終了コードを示す。JSON形式は公式CLI 0.9.0の[一覧出力](https://github.com/ProtonDriveApps/sdk/blob/cli/v0.9.0/cli/src/cli/formatters.ts)に基づく。

設定にないフォルダの削除・改名・移動・共有設定は行わない。一括処理はトランザクションではなく、作成失敗や中断でも作成済みフォルダは残る。自動で削除せず、状態を確認して同じ設定で再実行する。実行中は他の操作で同じフォルダ構成を変更しない。

```mermaid
flowchart TD
    C[TOML: 作成対象の正本] --> V[全パスの検証と親パスの補完]
    V --> L[ラッパー経由で既存一覧を確認]
    L --> P[作成予定と既存を表示]
    P --> A{apply指定}
    A -->|なし| E[作成せず終了]
    A -->|あり| M[不足フォルダを親から作成]
    M --> R[再実行で既存をスキップ]
```

## 6. 確認範囲

2026-12-06に、偽CLIと隔離HOMEで、初期11フォルダの予定表示、階層順の作成、既存のスキップ、部分失敗後の再実行、設定・一覧の異常時の停止を確認した。初回の平坦なパス一覧形式では専用9件・ラッパー3件・環境別展開35件と、`make lint test-smoke`の静的検査・Bats 18件が成功した。当時の`make check`と単体テストの分割実行はSIGTERM（終了コード143）で途中終了し、全体検証は完了しなかった。

同日の親子形式への変更後は、専用テスト10件が成功した。ルートの制限、空配列によるフォルダ本体の指定、`finance/banking`の親フォルダ補完、不正設定の通信前の停止を確認した。`make check`もunittest 516件・Bats 18件、skip 0件で成功した。以前のSIGTERMによる停止原因は未特定で、今回の成功と原因の解明は区別する。

利用者が設定ファイルを展開し、`setup-proton-drive-directories.py --apply`でエラーなくディレクトリを作成できたと報告した。Proton Driveアプリからも、スクリプトの全作成対象が存在することを確認した。これを実Driveへの一括作成成功として記録する。

利用者が全作成対象の存在する状態で再実行し、対象が既存としてカウントされ、`--apply`でも作成処理がスキップされたことを確認した。既存フォルダの検出と再実行時のスキップも実機確認済みとする。

実機での部分失敗後の再開、ファイルの転送・再取得・復旧は未確認。これらは作成と再実行の成功とは分けて確認する。

## 7. 構造差分の監査

`audit-proton-drive-directories.py`は、同じTOMLを最低限必要な構成として扱い、`/my-files`配下のフォルダを再帰的に確認する。ファイル内容のダウンロードやDriveの変更は行わない。通常のファイル名は報告せず、必要なフォルダと衝突する場合だけ表示する。

| 分類 | 意味 |
| --- | --- |
| 一致 | 必要なフォルダが同じ名前で存在する |
| 不足 | 必要なフォルダが存在しない。親も不足していれば子も不足とする |
| 衝突 | 必要なフォルダと同名のファイル、名前の大文字小文字・Unicode正規化の違い、同名項目の重複がある |
| 設定外 | TOMLにない追加フォルダ。許容する構成として報告し、違反とは扱わない |
| 未確認 | 一覧取得・解析失敗、読めない名前、衝突等により配下を確認できない |

親が衝突している場合や一覧を取得できない場合、その配下を単純な不足としない。取得できる別の範囲は確認し、未確認が残れば監査未完了として終了する。存在を確認できたフォルダでも配下の一覧取得に失敗することがあるため、同じパスが一致と未確認の両方に関係する場合がある。集計は報告したパスの件数であり、未確認の配下にある全フォルダ数ではない。

```shell
cd "$HOME/.local/share/chezmoi"
make proton-drive-directories-install

# 現在のpassword-store等の指定を維持したシェルで実行する。
audit-proton-drive-directories.py
```

既定の設定ファイル、`XDG_CONFIG_HOME`、`--config PATH`の扱いは作成コマンドと同じ。`--apply`や自動修正のオプションはない。認証・GPG解除は既存ラッパーに任せ、CLIの生の出力は表示しない。

開始時の案内と、5秒ごとの進捗を標準エラーへ表示する。一覧取得の待機中も、一覧処理の終了件数と経過時間を`65秒（1分05秒）`のように秒数と分・秒で表示する。進捗にはファイル名・フォルダ名や認証情報を含めず、監査結果と集計は従来どおり標準出力へ出す。終了件数にはMy files自身の一覧取得と取得失敗も含むため、成功したフォルダ数ではない。総数は走査が終わるまで確定しないので、完了率は表示しない。

| 終了コード | 意味 |
| --- | --- |
| `0` | 走査が完了し、必要な構成を満たす。設定外の追加はあってよい |
| `1` | 走査が完了したが、不足または衝突がある |
| `2` | 設定不正、CLI不在、取得・解析失敗などで監査が完了していない |
| `130` | 利用者による中断 |

設定外の配下も確認するため、データが増えると一覧取得の回数も増える。走査中の移動・改名などで結果が変わり得るので、構造を変更する操作と同時実行しない。出力には個人のフォルダ名が含まれるため、公開Gitや共有ログへ保存しない。命名規約全体の検査、保存期限、容量の判定は今回の対象外とする。

```mermaid
flowchart TD
    C[TOML: 最低限必要な構成] --> D[構造の比較]
    L[ラッパー経由の一覧取得] --> D
    D --> M[一致・不足・衝突]
    D --> E[設定外: 追加を許容]
    D --> U[未確認: 配下を不足と断定しない]
    M --> R[結果と終了コードを表示]
    E --> R
    U --> R
```

2026-12-06に、偽CLI・隔離HOMEで監査9件と既存作成処理10件のテストが成功した。設定外だけなら正常終了すること、取得失敗を不足と誤認しないこと、一覧取得以外のCLI操作を行わないこと、両コマンドが展開先の共通モジュールで動くことを確認した。`make check`もunittest 525件・Bats 18件、skip 0件で成功した。

利用者が`~/.local/lib`や`~/.config/proton-drive`のない状態で限定展開が失敗し、親ディレクトリを手動作成すると展開できたと報告した。隔離環境でも親ディレクトリ不在時の失敗を再現し、Makeターゲットで親を準備してから展開するよう修正した。親がない初回と展開済みの再実行で、指定した5ファイルだけが展開されることを実chezmoi・ダミーソースで確認した。修正後の関連4件と`make lint test-smoke`の静的検査・Bats 18件が成功した。

初回展開の修正後の`make check`は、再びSIGTERM（終了コード143）で途中終了した。停止原因は未特定で、今回の全体検証は未完了として扱う。上記の525件の成功は、この修正前の構造監査追加時の結果である。

展開後の監査は、利用者が実Driveを変更せずに「必要フォルダの一致: 11」の出力を確認した。今回の展開修正後の初回展開、共通化後の作成コマンドの再実行、監査の実機異常系は未確認。既存の作成・スキップの実機結果は、共通化前の確認結果として維持する。

関連：[命名規約](naming-policy.md)、[保存規約](storage-policy.md)、[保存期間規約](retention-policy.md)。ローカルの開発資産は[既存の配置規約](../development-directory/common.md)に従う。

命名検査でも同じ走査処理を使う。[命名検査の範囲と日時設定](naming-policy.md#4-読み取り専用の命名検査)を参照する。安全に指定できない名前や衝突がファイルだけの場合は、走査すべき配下がないため、それだけでは構造監査を未完了としない。名前の違反は命名検査で報告する。


### 構成TOMLの階層記法を追加した後の確認

階層テーブルと従来記法で作成予定が一致すること、親からの作成、再実行時のスキップ、深いテーブルと配列の相対パスの併用、読み取り専用の構造監査を隔離環境で確認した。不正な階層・値の型・重複・名前の衝突はCLI実行前に停止した。

初回の関連テスト40件では、命名検査のXDG読み込みテスト1件が、管理元の日時設定を0件と固定していたため失敗した。実際の管理元には利用者が登録した2件があり、スクリプトの表示は設定と一致していた。登録済みのルールは変更せず、XDG読み込みテストを専用の日時ルールを使う方式へ分離した。修正後の関連40件はすべて成功した。静的検査・Bats 18件、更新文書の相対リンク・アンカー227件も成功した。

この変更時にCodex経由で実行した`make check`はSIGTERM（終了コード143）で中断した。成功済みの検証を再利用し、未完了分217件を2組に分けて補完したところ、109件はskip 0件で成功し、もう1組は再びSIGTERMで途中終了した。この時点では全体543件の検証を未完了として扱った。後続の確認結果は以下を参照する。

構成の階層記法での実Driveの作成・監査は未実施。実際の適用・認証・通信・コミットは行っていない。


### SIGTERMの調査と通常端末での全体確認

監視付き再実行で、開始から約332.5秒後にCodex CLI 0.172.0本体から監視プロセスへSIGTERMが送られたことを、シグナルの送信元PIDとプロセス情報で確認した。今回の再現はテストコードが検証全体を中断したものではない。Codex内部で終了処理が走る条件と、過去の中断すべてが同じ原因だったかは未特定である。

この監視プロセスの中断後も子の検証は継続し、unittest 543件・skip 0件、Bats 18件と静的検査の成功出力を確認した。ただし、この実行では呼び出し全体の終了コード0は確認できなかった。

その後、利用者がCodexを介さない通常端末で`make check`を実行し、終了コード0を確認した。これを利用者環境での全体チェック成功として記録する。実Driveでの階層記法の作成・監査の確認とは区別する。調査に伴う実行コード・設定の変更は行っていない。

### 階層記法の実機確認と進捗表示（2026-12-07）

利用者が平坦形式と階層形式で作成予定53件・既存12件の一致を確認し、構成を一括作成した。作成コマンドの再実行は作成予定0件・既存65件だった。構造監査も一致65件・不足0件・衝突0件・設定外1件・未確認0件、終了コード0だった。所要時間は5分47秒。設定外は写真の年月フォルダで、許容する追加フォルダとして扱う。

現在の走査は、フォルダごとにCLIを起動して一覧を取得する。実構成と同じ66フォルダを模した偽Driveでは67回の一覧取得があり、通信とCLI起動を除いたPython側の走査は約0.003秒だった。導入済みCLIの`filesystem list --help`には再帰的な一括取得の指定はなかった。実通信・CLI起動・認証処理それぞれの所要時間は未測定である。

今回は進捗表示を追加した。CLIの同時実行によるセッションやGPGへの影響を確認していないため、並列化や結果のキャッシュは導入しない。監査範囲・結果・終了コードを維持し、実環境の所要時間を短縮したとは扱わない。

6秒待つ偽CLIを使い、構造監査・命名監査の両方で応答待ちの途中に5秒の進捗が届くことを確認した。取得失敗・中断後の表示停止も専用テストで確認した。`make check`はunittest 548件・Bats 18件、skip 0件で成功した。共通モジュール1ファイルだけを限定適用し、ソースとの一致を確認した。その後、利用者が実Driveで命名検査の進捗表示を確認し、処理時間は追加前と大きな変化がないと報告した。2026-12-08には命名検査と容量集計で秒・分表記も確認済み。構造監査の実機進捗は引き続き未確認である。
