# Proton Passの構築・確認手順

DF-07のコード修正後に、利用者が実環境で行う確認手順。実際の認証・設定適用は自動テストの対象にしていない。
まず1〜4節を確認し、停止した場合は5節を参照する。

1. 既存の認証方式を維持する。初期化済みの環境でproviderを変更する場合は、移行方法を別途決める。
2. PATは対話入力し、コマンドの引数やシェル履歴に記録しない。
3. 初回の全体適用より前に`make wrapper`を実行する。

最終更新：2026-12-04。初期構築全体は[構築手順](bootstrap.md)、設計・確認結果は[履歴](../reviews/proton-pass-history.md)を参照する。

## 現在の状態

プロジェクト別PATはPR #10、鍵キャッシュの起動失敗・中断時の後始末はPR #37で取り込み済み。Termux・prootで確認した認証分離・更新・TTLと、その条件は[利用者の実機確認結果](../reviews/proton-pass-history.md#利用者の実機確認結果)を参照する。補完のBash・Zsh双方の実端末確認まで済んだとは扱わない。

鍵キャッシュ修正後は、利用者がglobal・recovery-a・recovery-bのlock→unlock成功を報告した。実機の異常系と今回の修正のTermux確認は未実施。PAT期限経過による失効、logout失敗後の実機復旧、未許可項目への直接アクセス拒否、他環境の動作も未確認。過去のタイムアウト・長時間後のinfo失敗の原因は未特定で、再loginによる復帰と原因特定を区別する。

SOPS鍵の保管・復旧とmise連携は対象プロジェクトが決まってから設計する。プロジェクト側keyringとCLI下位オプションの補完は実装範囲外。

Gitのユーザー名・メールアドレス・署名鍵IDは、chezmoi初期設定のローカルデータから生成する。Git設定のためのVault参照は行わないが、今後のサービスAPIキー等の利用に向けたグローバルPATの運用は維持する。[入力・既存環境の移行](bootstrap.md#24-既存環境のgit設定を移行する)を参照する。PATやAPIキー自体をGit設定用の入力項目へ保存しない。

## 脅威モデルと受容するリスク

本節は現行の配置・ラッパー・鍵キャッシュから整理した設計上の評価。暗号の解読耐性、実サービスのアクセス制御、端末の安全性を新たに試験した結果ではない。保存時の暗号化と、対象を明示する操作・認証状態の分離で誤操作を減らし、日常利用ではCLI鍵を期限付きで再利用する設計として扱う。

### 保護する資産と信頼境界

| 資産・境界 | 保護の目的と前提 |
| --- | --- |
| age identityとパスフレーズ | 対応するPAT・CLI鍵の暗号文を復号する能力を守る。暗号化identityと、その中の復号後の秘密鍵を区別する |
| PAT | Proton Passへ認証する権限を守る。参照できる保管庫・項目はPATの権限とサービス側の有効性に依存する |
| CLI暗号化鍵・セッション・取得結果 | CLIのローカル状態と取得した秘密情報を守る。CLI鍵はPATとは別の資産で、単独でサービスへログインできるとは扱わない |
| ディスク・バックアップから実行時への境界 | 保存ファイルを暗号化し、復号結果は必要な処理に渡す。バックアップや同期先にも暗号化identity・暗号文のコピーが残り得る |
| OSユーザー間の境界 | 所有者・権限・ソケット接続元UIDを確認する。別UIDへの検証は、同じUIDで動く不正なプログラムを排除する仕組みではない |
| プロファイル間の境界 | PAT・セッション・CLI鍵・キャッシュの混線を防ぐための分離。同じOSユーザーの悪意ある処理に対する隔離ではない。prootの仮想UIDも独立したホストユーザーとは扱わない |

OS、シェル、Python、age、pass-cli、ラッパーとその導入元・更新経路を信頼する。これらを差し替えられる攻撃者、同じOSユーザーとしてコードを実行できる攻撃者、ホスト管理権限を持つ攻撃者から、実行中の秘密情報を守ることは本ラッパーの保証範囲外。任意のプロジェクトコードや依存ツールを実行する行為も、この前提に関わる。

### 侵害された情報ごとの影響

| 攻撃者が入手・実行できるもの | 想定する影響と残る条件 |
| --- | --- |
| 暗号化identityファイルだけ | 直ちに平文の秘密鍵を得たことにはならない。ただしコピーを用いたパスフレーズ推測のリスクがあり、パスフレーズの強さに依存する |
| 暗号化identityとパスフレーズ、または復号後の秘密鍵 | 同じrecipientへ暗号化したファイルを入手されれば復号され得る。共有identityを使うglobalと全プロジェクトのPAT、env方式のCLI鍵の暗号文が対象。一つのプロファイル内には限定できない |
| あるプロファイルの平文PAT | 有効性・権限の範囲で不正認証・情報参照に悪用され得る。他プロファイルのPATやidentityを直接復号する鍵ではないが、複数PATの参照先が重なれば被害も重なる |
| CLI鍵、または解除中キャッシュへの同一UIDでの接続 | キャッシュは認めたUIDへCLI鍵を返すため、identityのパスフレーズを知らない同一UIDの処理でも取得し得る。コピーしたセッション・ローカルデータとの組み合わせも評価対象。具体的な復号・再利用条件は利用版のCLIに依存し、実攻撃での確認はしていない |
| 同じOSユーザーでのコード実行・ホスト管理権限 | ファイルやセッションの取得、解除中キャッシュの参照、プログラムの差し替え、実行時の入力・メモリ・環境変数の観測を想定する。プロファイル分離や保存時の暗号化だけで防げるとは扱わない |
| identity・パスフレーズの喪失、暗号文の削除・破損 | 可用性の問題となる。対応する鍵を失った暗号文は新しい鍵の生成では復旧できず、独立したバックアップ・再登録手段が必要 |

共有identityの侵害は、対応する暗号文を入手できる範囲へ波及する。暗号文にアクセスできることと、サービス上の全保管庫にアクセスできることは別の条件。復号されたPATの権限内にある認証情報・復旧鍵が参照されると、それを使う外部サービスにも被害が及び得る。identityだけでProtonアカウントの全権限を得るとは記載しない。

```mermaid
flowchart LR
    E[暗号化identity] -->|パスフレーズも入手| I[利用可能なage秘密鍵]
    P[復号後の秘密鍵を入手] --> I
    I -->|対応するtoken.ageも入手| T[global・各プロジェクトのPAT]
    I -->|対応するencryption-key.ageも入手| K[env方式のCLI暗号化鍵]
    T -->|サービス側で有効な権限の範囲| V[許可された保管庫・項目]
```

同じ秘密鍵に対応する暗号文のコピーは、過去のバックアップも含めて影響を受ける。パスフレーズだけの変更は中の秘密鍵を交換しないため、既に秘密鍵を入手した攻撃者への対処にはならない。既存の公開鍵へその後も暗号化し続ければ、新たな暗号文も入手された時点で対象となる。keyring内の資格情報が、このidentityだけで直接復号できるとは扱わない。

### 利便性のために受容しているリスク

- identity共有は、鍵の管理・バックアップと初期登録を簡単にする。一方で鍵侵害時の影響をプロジェクト単位には閉じ込められない。PATを必要な保管庫・項目だけに制限し、個別に更新・失効できる運用と組み合わせる。
- CLI鍵の期限付きキャッシュは、通常操作での繰り返し復号を省く。有効中は同一UIDの処理へ鍵を渡せるため、短いTTLやlockは露出時間を減らす対策であり、同一ユーザーの侵害を解決する対策ではない。
- lock・期限切れはキャッシュを終了させるが、既にコピーされた鍵、起動済みCLI、取得済みの平文、サービス側のセッションを失効・消去しない。メモリの完全消去、swap・core dumpへの残留防止も実装の保証には含めない。
- env方式ではCLI実行時に鍵、login時にPATをプロセス環境へ渡す。子プロセスへの継承や観測可能性はOS・CLI・実行内容にも依存する。取得した値の表示・ログ・Gitへの保存は呼び出し側でも防ぐ必要がある。
- globalのkeyring方式も、解除済みSecret Serviceや同一ユーザーの侵害から独立した防御になるとは扱わない。利用条件と実装はenv方式と異なり、プロジェクト側keyringは未対応。
- 従来のX25519鍵で暗号化したPAT・CLI鍵・バックアップには、将来の量子計算による解読リスクがある。identityをパスフレーズで保護していても、取得済みの暗号文に対するこのリスクは残る。[耐量子鍵への移行](#従来のage鍵から耐量子鍵への移行)の実施状況は、下記の利用者の移行結果を参照する。旧バックアップの更新・廃止は別途確認する。

### 侵害が疑われた場合の対応方針

信頼できる別環境から影響するPATとサービス側セッションの失効方法を確認し、必要な失効・再発行を行う。キャッシュのlockやローカルファイルの削除だけで封じ込めたとは判断しない。サービス上の失効は、取得済みの平文やバックアップのコピーを消去しない。

利用可能なidentityが侵害された場合は、共有する全プロファイルと、そのrecipientで暗号化したバックアップ・別用途の暗号文を調査対象にする。必要な認証情報の再発行と秘密鍵そのものの交換を計画し、他に復号手段のないデータを失わないようにする。既存のbootstrapには、これらを一括で安全に移行する機能はない。通常のPAT更新と鍵侵害への対応を同じ手順とは扱わない。

ホスト・同一ユーザーの侵害が疑われる場合は、その端末へ新しい鍵やパスフレーズを入力する前に信頼を回復する。identityとパスフレーズの復旧手段は、そのidentityでログインするProton Passセッションだけに依存させない。これらは対応方針であり、この記述を認証変更・鍵交換・削除の実行許可とはしない。

### 根拠と検証の限界

保存・生成は[bootstrap](../../bootstrap/setup-proton-pass.sh)、PATの復号と受け渡しは[ラッパー](../../home/dot_local/bin/executable_proton-pass.tmpl)、プロファイル別配置・UID確認・get応答・期限は[鍵キャッシュ](../../home/dot_local/bin/private_executable_proton-pass-key-cache.py.tmpl)を静的に確認した。[鍵キャッシュテスト](../../tests/test_proton_pass_key_cache.py)はプロファイル分離、秘密変数の常駐側への継承防止、所有者・権限・UID、期限非延長などをダミーで検証する。同一ユーザーの侵害耐性や秘密の完全消去は、これらのテストでは検証していない。

実サービスの失効後の挙動、CLIセッションの再利用条件、keyringの利用環境、バックアップ・swap・core dumpの実設定は今回確認していない。SOPS・mise連携は未実装で、将来の鍵分離や復旧設計は別途評価する。

## コマンドの役割

Proton Pass CLIに関わる各スクリプトの役割は次の通り。

| スクリプト| 役割 | 実行タイミング |
| --- | --- | --- |
| `setup-proton-pass.sh` | グローバルのidentity・PAT・暗号化鍵の初期準備。プロジェクト指定時は共有identityを使ってPAT・CLI鍵を準備 | 新規環境・プロジェクトの構築時 |
| `setup-proton-pass-project` | 既存bootstrapへ委譲し、プロジェクトの初期登録・ログインを実行 | プロジェクトの初期構築時 |
| `init-proton-pass` | グローバルPATによる再ログイン | 再ログインが必要な場合 |
| `proton-pass` | 暗号化鍵を一時注入してProton Pass CLIを実行 | 通常操作時 |
| `proton-pass-key-cache.py` | CLI暗号化鍵のみを一時的にキャッシュして`pass-cli`へ注入 | `env`環境における通常操作時 |

## 1. 実行環境とproviderを確認する

基礎コマンドは[初期構築の準備](bootstrap.md#11-必要なコマンド)で導入済みとする。この手順ではパッケージの追加を行わない。
標準配置なら次のディレクトリへ移動する。別の場所にcloneした場合は、その場所を指定する。

```shell
cd "$HOME/.local/share/chezmoi"
export PATH="$HOME/.local/bin:$PATH"
make require
```

初めて初期化する場合は[初期構築のchezmoi init](bootstrap.md#2-chezmoiの初期化)を使う。Ubuntu系では`env`または`keyring`を選択する。Termux・prootはenvに固定する。

| 実行環境 | providerと準備 |
| --- | --- |
| Termux | env。keyringは使わない。pass-cli・age・Python 3の実行可否を端末で確認する |
| proot Ubuntu | env。bootstrapはrootを拒否するため、通常ユーザーで作業する。引き継いだ`PREFIX`よりchezmoi設定を優先する |
| WSL2・ネイティブ・QEMUのUbuntu | env、またはD-BusセッションとSecret Serviceが利用できるkeyring |

既存環境では、秘密情報を含まない項目だけを表示する。

```shell
chezmoi --source "$PWD" execute-template '{{ .protonPassProvider }}'
chezmoi --source "$PWD" execute-template 'termux={{ .termux }} proot={{ .prootUbuntu }} wsl={{ .wslUbuntu }} qemu={{ .qemuUbuntu }} native={{ .nativeUbuntu }}'
```

実行環境のフラグが現在の環境と一致し、通常は1つだけtrueであることを確認する。別端末から設定をコピーした場合は特に注意する。
`keyring`を継続利用する場合は、同じログインセッションで次を確認する。Secret Serviceの起動方法はデスクトップ環境によって異なるため、このリポジトリでは自動起動しない。

```shell
busctl --user --timeout=5 introspect \
  org.freedesktop.secrets /org/freedesktop/secrets \
  org.freedesktop.Secret.Service >/dev/null
```

## 2. 既存環境ではラッパー参照先も更新する

以前の初期設定は、ラッパー未展開時に`pass-cli`を直接参照することがある。現在の参照先だけを確認する。

```shell
chezmoi --source "$PWD" execute-template '{{ .chezmoi.config.protonPass.command }}'
```

`pass-cli`や別のPATH上のラッパーを参照している場合は、適用前にchezmoiのローカル設定をバックアップする。
標準の設定ファイルは`~/.config/chezmoi/chezmoi.toml`。独自の設定パスを使う場合は、そのファイルを対象とする。

```shell
cp -p "$HOME/.config/chezmoi/chezmoi.toml" \
  "$HOME/.config/chezmoi/chezmoi.toml.before-df07"
chezmoi init --source "$PWD"
```

バックアップ名が既に存在する場合は、未使用の名前に変更してからコピーする。再初期化はローカル設定を再生成するため、独自に追加した設定はバックアップと比較する。
再初期化では既存の環境フラグとproviderを引き継ぐ。上記の確認を繰り返し、参照先が実際のホームディレクトリ配下の`.local/bin/proton-pass`になったことを確認する。
新規構築ではこの再初期化は不要。

## 3. 認証を構築し、ラッパーを限定展開する

新規環境または初期構築を再開する場合は、通常ユーザーの対話端末で実行する。

```shell
make bootstrap
```

引数なしでchezmoiの環境・providerを使う。明示指定が必要なら、例えば次のように実行できる。両方とも設定と一致しなければ停止する。

```shell
LINUX_ENV=proot-ubuntu bash bootstrap/setup-proton-pass.sh env
```

bootstrapはage identity・暗号化PATなどを作成または検証し、ログインする。既存の暗号文を削除せず、必要なパスフレーズとPATは表示された対話入力で渡す。
認証済みの既存環境では、DF-07のためだけにbootstrapを再実行する必要はない。

```shell
make wrapper
```

このターゲットは`proton-pass`、`proton-pass-key-cache.py`、`setup-proton-pass-project`、`proton-pass-backup.py`を限定展開する。chezmoiのスクリプト実行とexternalsの更新を除外する。
`init-proton-pass`は通常の全体適用で更新する。

## 4. ラッパーを通した認証と適用を確認する

```shell
"$HOME/.local/bin/proton-pass" info
```

実際の認証状態を確認する操作。envでは必要に応じてageのパスフレーズ入力と鍵キャッシュの起動が発生する。
出力にはアカウント情報が含まれる可能性があるため、共有ログへ貼り付けない。
TermuxではPython 3とキャッシュソケット、prootでは同じ通常ユーザーのHOME・実行権限も確認する。

認証確認後、差分を手元の端末で確認してから全体を適用する。差分には復号済みデータが含まれる可能性があるため公開しない。

```shell
make diff
make apply
```

`make apply`は確認入力後に設定を反映し、環境別の導入スクリプトや外部取得を伴う。今回のコード検証では実行していない。

## 5. 停止した場合の対処

| 状況 | 確認・対処 |
| --- | --- |
| provider不一致 | 継承した`PROTON_PASS_KEY_PROVIDER`と引数を確認する。不要な上書きなら`unset PROTON_PASS_KEY_PROVIDER`として再実行する。既存の認証方式をその場で変更しない |
| 実行環境の不一致 | 不要な`LINUX_ENV`は`unset LINUX_ENV`で解除する。保存したフラグ自体が誤っている場合はローカル設定をバックアップし、実環境に合うフラグだけをtrueにする |
| keyringの条件を満たさない | 同じユーザーのD-BusセッションとSecret Serviceを確認する。envへの移行は認証方式の変更として別途計画する |
| 暗号文があるのにidentityがない | 停止したまま、正しい暗号化identityとrecipientのバックアップを確認する。鍵の再生成や暗号文の削除で回避しない |
| ラッパーや鍵キャッシュがない | `make wrapper`の成功と`.local/bin`の実行権限を確認する。ソースの`.tmpl`を直接実行しない |
| Termux・prootでCLIが実行できない | CPU・実行形式・通常ユーザー・PATHを確認する。今回のモックテストはAndroidのBionicや実サービスとの互換性までは保証しない |

解決しない場合は、環境名・provider・終了コード・秘密情報を除いたエラーだけを記録し、次の修正依頼で共有する。
PAT、秘密鍵、復号結果、環境変数の値の一覧は添付しない。

用語：providerはCLIの暗号化鍵の供給方法、envはプロセス環境変数、keyringはSecret Serviceを利用する方式。identityはageの復号鍵、recipientは暗号化先を示す公開鍵。

1〜5節の初版更新日：2026-11-08。

## 認証情報の保存と移行

### age identityのパスフレーズ設定

新規構築時には、age identityを生成し、パスフレーズによって暗号化する。
パスフレーズは安全な場所に保管しておく。

新規identityは`age-keygen -pq`でML-KEM-768とX25519のハイブリッド鍵を明示して生成する。age・age-keygenはPQ鍵に対応するv1.3.0以上が必要で、非対応なら生成を中止する。既存のidentityや暗号文は自動交換しない。パスフレーズによるidentityの保護と、PATなどを暗号化する公開鍵の方式は別である。

復号には暗号化identityとパスフレーズの両方が必要になる。どちらかを失うと、保存されたPATなどを復号できなくなる可能性がある。
暗号化identityは別の安全な場所にバックアップし、パスフレーズも保管する。同じ暗号化identityのコピーだけでは、忘れたパスフレーズを復旧できない。

### 認証情報の保存先

グローバルの標準設定では、以下のファイルを作成する。プロジェクト用の配置は[保存構造](#プロファイル別の保存構造)を参照する。

```text
~/.local/share/
├── age/
│   ├── id_proton_pat.age
│   └── proton-pass-recipient.txt
└── proton-pass/
    ├── token.age
    ├── encryption-key.age
    └── .setup-proton-pass.lock
```

| ファイル| 用途 |
| --- | --- |
| `id_proton_pat.age`| パスフレーズ付きage identity |
| `proton-pass-recipient.txt`| age公開鍵 |
| `token.age`| 暗号化されたProton Pass PAT |
| `encryption-key.age`| 暗号化されたCLI用暗号化鍵 |
| `.setup-proton-pass.lock`| Bootstrapの同時実行防止 |

`encryption-key.age`は`env`プロバイダーの場合に生成する。
認証関連ファイルはdotfilesリポジトリの外に保存する。recipientは公開鍵、`.setup-proton-pass.lock`は排他用ファイルであり、秘密情報そのものとは区別する。

### 保存先の変更

`XDG_DATA_HOME`を指定した場合、ageとproton-passの保存先はその配下になる。identityの保存先は次の変数で個別指定できる。

```shell
export AGE_IDENTITY_DIR="$HOME/.local/state/secure-keys"
# ファイルを直接指定する場合
export AGE_IDENTITY_FILE="$HOME/.local/state/secure-keys/id_proton_pat.age"
```

変更した場合は、Bootstrapと通常操作の両方で同じ保存先を参照する必要がある。プロジェクト利用では共有の`AGE_IDENTITY_DIR`を使い、`AGE_IDENTITY_FILE`も指定する場合は、その配下の`id_proton_pat.age`と一致させる。


## 既存環境からの移行

以前の構成で平文のage identityを使用していた場合、新規identityを生成する前に既存identityを暗号化する必要がある。

```
# 旧identityの例：
~/.local/share/age/proton-pass-identity.txt

# 新しい保存先
~/.local/share/age/id_proton_pat.age
```

既存の`token.age`および`encryption-key.age`は、対応する秘密鍵がなければ復号できない。
そのため、既存identityが存在する環境では、既存の鍵を維持したまま暗号化形式へ移行する必要がある。
移行作業前には、既存identityと暗号化認証情報を安全な場所にバックアップしておく。

新形式への移行完了後、旧平文identityを安全に廃止する。

### 従来のage鍵から耐量子鍵への移行

パスフレーズ付きidentityを既に使っている利用者向けの手動手順。保存先とPAT・CLI用暗号化鍵の値を維持し、暗号化先をPQ recipientへ切り替える。共有identityを使う全プロファイルとバックアップが対象で、既存bootstrapの再実行だけでは移行しない。

age v1.4.0は非耐量子鍵の利用に警告を出す。identityの`age -p`による保護とは別の問題で、パスフレーズだけの変更では解消しない。[age公式解説](https://age-encryption.org/pq-warning)と[v1.4.0の変更](https://github.com/FiloSottile/age/releases/tag/v1.4.0)を参照する。取得済みの旧暗号文への将来の攻撃は、手元の再暗号化だけでは防げない。流出が疑われる場合は、[侵害時の対応方針](#侵害が疑われた場合の対応方針)に従い、資格情報の失効・再発行も別に計画する。

```mermaid
flowchart TD
    O[旧identityと旧暗号文] --> D[パイプ内で復号]
    N[パスフレーズ付きPQ identity] --> R[PQ recipient]
    D --> E[別領域へ再暗号化]
    R --> E
    E --> V[新identityで復号し同一性を確認]
    V --> C[全対象の検証後に切り替え]
    O --> B[旧一式は復旧用に別保管]
```

#### 実施前の確認と停止

1. 全利用環境のage・age-keygenがPQ鍵に対応することを確認する。PQ鍵はv1.3.0から利用できるが、以下の移行と`AGE_PQC_REQUIRED=YES`による検証はage v1.4.0で行う。古い版や`(devel)`という表示だけで対応済みとは判断しない。
2. globalの`token.age`、env方式の`encryption-key.age`、`projects/NAME/`内の両ファイル、同じ旧鍵の別の暗号文とバックアップを棚卸しする。別identityの保存先は混ぜない。
3. 同じ鍵・暗号文を使う全端末の自動処理、chezmoi操作、CLI操作を停止する。env方式では`proton-pass-key-cache.py lock`と、全プロジェクトの`proton-pass-key-cache.py --profile NAME lock`を実行し、statusで停止を確認する。
4. `set -x`、端末録画、平文を記録するデバッグを無効にする。保存先が通常の実体ディレクトリであることを確認する。リンクや独自の保存先がある場合は、パスを確認するまで実行しない。

#### 別領域で準備・再暗号化する

専用のBashで実行する。`set -euo pipefail`により途中の失敗で停止するため、失敗後は切り替えへ進まない。`files`は例なので、棚卸しした全対象へ編集する。globalがkeyring方式なら存在しない`encryption-key.age`を含めず、プロジェクト未使用ならその2行を外す。ファイル名だけの一覧は`find "$data" \( -name token.age -o -name encryption-key.age \) -print`でも確認できるが、別の保存先やバックアップは別途確認する。

```bash
set -euo pipefail
umask 077
data="${XDG_DATA_HOME:-$HOME/.local/share}/proton-pass"
identity_dir="${AGE_IDENTITY_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/age}"
old_identity="${AGE_IDENTITY_FILE:-$identity_dir/id_proton_pat.age}"
old_recipient="${AGE_RECIPIENT_FILE:-$identity_dir/proton-pass-recipient.txt}"
files=(token.age encryption-key.age
       projects/demo/token.age projects/demo/encryption-key.age)
stage="$(mktemp -d "$identity_dir/pq-migration.XXXXXXXX")"
printf '移行作業領域: %s\n' "$stage"
install -d -m 700 "$stage/old/age" "$stage/old/proton-pass" \
  "$stage/new/age" "$stage/new/proton-pass"
for path in "$old_identity" "$old_recipient"; do
  [[ -f "$path" && ! -L "$path" && -s "$path" ]]
done
install -m 600 "$old_identity" "$stage/old/age/id_proton_pat.age"
install -m 600 "$old_recipient" "$stage/old/age/proton-pass-recipient.txt"
for rel in "${files[@]}"; do
  [[ -f "$data/$rel" && ! -L "$data/$rel" && -s "$data/$rel" ]]
  install -d -m 700 "$stage/old/proton-pass/$(dirname -- "$rel")" \
    "$stage/new/proton-pass/$(dirname -- "$rel")"
  install -m 600 "$data/$rel" "$stage/old/proton-pass/$rel"
done

# 新しいパスフレーズを設定し、確認入力する。平文identityは保存しない。
printf '新identityの生成: 新しいパスフレーズを設定してください\n' >&2
age-keygen -pq | age -p -o "$stage/new/age/id_proton_pat.age"
printf '新recipientの導出: 今設定した新パスフレーズを入力してください\n' >&2
age -d "$stage/new/age/id_proton_pat.age" | age-keygen -y \
  > "$stage/new/age/proton-pass-recipient.txt"
recipient="$(<"$stage/new/age/proton-pass-recipient.txt")"
[[ "$recipient" == age1pq1* && "$recipient" != *$'\n'* ]]
for rel in "${files[@]}"; do
  printf '再暗号化（旧パスフレーズ）: %s\n' "$rel" >&2
  age -d -i "$stage/old/age/id_proton_pat.age" "$stage/old/proton-pass/$rel" \
    | AGE_PQC_REQUIRED=YES age -r "$recipient" -o "$stage/new/proton-pass/$rel"
  # ハッシュ値も表示・保存せず、内容の一致と両処理の成功を確認する。
  printf '旧内容の確認（もう一度、旧パスフレーズ）: %s\n' "$rel" >&2
  before="$(age -d -i "$stage/old/age/id_proton_pat.age" \
    "$stage/old/proton-pass/$rel" | sha256sum)"
  printf '新内容の確認（新パスフレーズ）: %s\n' "$rel" >&2
  after="$(AGE_PQC_REQUIRED=YES age -d -i "$stage/new/age/id_proton_pat.age" \
    "$stage/new/proton-pass/$rel" | sha256sum)"
  [[ "$before" == "$after" ]]
  unset before after
done
```

作業領域は共有ストレージやGit配下を避け、ローカルの保護された場所に置く。表示された作業領域のパスと`files`の一覧を控える。旧鍵の復号時には従来の警告が出てもよい。新しい全暗号文に`age-inspect`を実行し、`mlkem768x25519`と耐量子暗号化の表示を確認する。他の利用環境でも新identityによる復号が成功することを平文を表示せず確認する。この時点では本番ファイルは変更していない。途中で失敗した作業領域は未検証として扱い、出力が存在するだけで再利用しない。

各ファイルのループ内では、旧パスフレーズを再暗号化時と旧内容の確認時の2回、新パスフレーズを新内容の確認時の1回入力する。順序は「旧→旧→新」であり、ファイルごとに繰り返す。`Public key:`はage-keygenの標準エラー出力で、パスフレーズの入力ではない。入力案内と同じ行に表示される場合がある。

#### 全対象を検証してから切り替える

ここからは既存ファイルを上書きする。全端末での停止、全対象の列挙と一致確認、旧一式の保管先、新パスフレーズの復旧手段を再確認してから、同じBashの変数を使って実行する。再暗号化中に元ファイルが変わっていないことも確認する。

```bash
cmp -s "$old_identity" "$stage/old/age/id_proton_pat.age"
cmp -s "$old_recipient" "$stage/old/age/proton-pass-recipient.txt"
for rel in "${files[@]}"; do
  cmp -s "$data/$rel" "$stage/old/proton-pass/$rel"
done
for rel in "${files[@]}"; do
  install -m 600 "$stage/new/proton-pass/$rel" "$data/$rel"
done
install -m 600 "$stage/new/age/proton-pass-recipient.txt" "$old_recipient"
install -m 600 "$stage/new/age/id_proton_pat.age" "$old_identity"
```

複数ファイルの切り替えは一括ではない。途中で失敗した場合は操作を再開せず、下の復旧を行う。CLIの`.session`、keyringの内容、PATとCLI鍵の値は変更しない。globalは`init-proton-pass`、各プロジェクトは`proton-pass --profile NAME login`で確認し、env方式のキャッシュを新identityで解除して通常操作を確認する。自動処理は全対象の確認後に再開する。

復旧時は全利用を止めたままキャッシュをlockし、`$stage/old/proton-pass/$rel`を`$data/$rel`へ、`$stage/old/age/`のrecipientとidentityを元のパスへ、上と同じ`install -m 600`で全対象まとめて戻す。新旧を混在させない。元のパスフレーズで確認してから再開する。旧鍵が侵害されている疑いがある場合は、旧方式へ戻して通常運用を続けず、資格情報の失効・再発行を優先する。

Bashが失敗で終了した場合は、復旧用のBashで`data`・`old_identity`・`old_recipient`・`files`を元と同じ値に設定し、`stage`には控えた既存領域のパスを指定する。復旧のために`mktemp`や新鍵生成からやり直さない。

旧一式は移行直後に削除しない。確認後に新identityと新暗号文のバックアップへ更新し、旧バックアップの保持期間・アクセス制限・廃止方法を別途決める。保持中の旧暗号文は従来方式のリスクを持ち続ける。通常ファイルの削除だけで完全消去できるとは扱わない。

#### Codexによる確認範囲（2026-12-05）

実鍵・実PATにはアクセスせず、使い捨て鍵とダミーデータで旧方式からPQ方式への再暗号化、パスフレーズ付きPQ identity、復号内容の一致を確認した。prootのage v1.4.0とTermuxの`(devel)`版の両方で同じPQ暗号文・暗号化identityを復号できた。Termux版は`-pq`に対応する一方、鍵生成の既定は従来方式だった。他の端末や古いageへは結果を一般化しない。

文書のコマンドをダミーのglobal・demo計4ファイルへ適用し、切り替え・全対象の復旧・内容の保持を確認した。隔離HOMEでは、keyring方式の`init-proton-pass`から実ageでPQ暗号文を復号し、偽CLIへダミーPATを渡せた。既存キャッシュの`decrypt_key`関数も、パスフレーズ付きPQ identityでダミーCLI鍵を復号できた。実サービスへの通信や、実環境のキャッシュ起動による検証ではない。

Codexによる実環境での棚卸し・バックアップ・復号・再暗号化・切り替え・実認証は未実施。以下の利用者報告とは区別する。

#### 利用者のglobal移行結果（2026-12-05）

利用者がglobalの再暗号化・新一式の再配置と、新パスフレーズによる`init-proton-pass`のログイン成功を報告した。プロジェクト別PATは未使用で、今回の移行対象には含まれない。`age-inspect`では、identityが`scrypt`、PATとCLI用暗号化鍵が`mlkem768x25519`で、いずれも耐量子暗号化と表示された。

再暗号化時はパスフレーズ入力で失敗が発生したが、確認用テストと再実行は成功した。入力順の取り違えは可能性として残り、入力ミスの有無は未確認。その後、利用者がスクリプト化した上書き処理は正常終了したと報告したが、ログイン時の復号は失敗した。暗号文の比較では、現用identityが旧版と一致し、新版と不一致だった。新一式の再配置後にログインでき、設定した新パスフレーズに誤りがないことも利用者が確認した。上書きスクリプト内の具体的な問題箇所は未特定。

続いて、利用者がキャッシュのlock→unlock、`info`、許可したvaultの参照、ssh-agentの起動など、主要なCLI操作が正常に動くことを確認した。globalは暗号方式・配置・実ログイン・報告された主要操作まで確認済みとする。未許可vaultへのアクセス拒否や全CLI機能を検証した結果とは区別する。

利用者は4種の控えを、運用PATに許可していない専用Vaultへ保管したと報告した。専用Vaultはアプリ・Webから開くことができ、Protonアカウントのメールアドレスとパスワードは別のパスワードマネージャーでも管理している。その後、proot Ubuntuのglobalでアーカイブの作成・別領域への復元・公開鍵対応と復号の確認に成功した。別媒体へのアーカイブ保管、他環境での実データ移行、旧バックアップの扱いは別途確認する。


### globalのアーカイブ保存と復旧確認

`proton-pass-backup.py`は、暗号化identity・recipient・PAT暗号文・CLI鍵暗号文の4ファイルを扱う。今回のglobalのenv方式が対象で、プロジェクト別PATやkeyringの内容、CLIセッション、キャッシュは含めない。Vaultへ控えた秘密鍵や平文PATではなく、現在使用中の暗号文ファイルをそのまま保存する。

`create`は既存の`AGE_IDENTITY_FILE`・`AGE_IDENTITY_DIR`・`AGE_RECIPIENT_FILE`・`XDG_DATA_HOME`を参照する。保存先は権限を設定できるプライベートなローカル領域とし、外部媒体への移送は作成後に行う。アーカイブ内の名前は標準の4パスへ揃えるため、独自パスへの本番復旧は利用者が配置先を確認する。

Python 3.11以上の標準ライブラリを使う。`create`と`restore`は復号せず、`check`だけがage・age-keygenを使う。保存先の親は事前に用意し、保存先・復旧先には存在しない新しいディレクトリを指定する。リポジトリ内やリンクを含むパス、既存ディレクトリへの書き込みは拒否する。

```shell
# make wrapperでコマンドを展開した後に実行する。
proton-pass-backup.py create "$HOME/proton-pass-backup-20261205"
proton-pass-backup.py restore "$HOME/proton-pass-backup-20261205" "$HOME/proton-pass-restore-check"
proton-pass-backup.py check "$HOME/proton-pass-restore-check"
```

適用前にリポジトリから利用する場合は、`python3 home/dot_local/bin/executable_proton-pass-backup.py.tmpl`に同じ引数を渡せる。これはスクリプト自体の実行であり、chezmoiの適用は行わない。Codexは実データに対して実行していない。

```mermaid
flowchart LR
    L[現用の暗号文4件] -->|create| B[tarとチェックサム]
    B -->|restore| R[新しい復旧ディレクトリ]
    R -->|check| V[公開鍵の一致と復号を確認]
    V -->|利用者が明示して配置| P[本番の参照先]
```

| 操作 | 処理と成功の意味 |
| --- | --- |
| `create DIR` | 現用の4ファイルを`proton-pass-global-pq.tar`と`SHA256SUMS`へ保存。作成中に元ファイルが変われば失敗する。復号可否の確認はまだ行わない |
| `restore BACKUP_DIR NEW_DIR` | チェックサム・4ファイルの構成・サイズ・通常ファイルであることを検証して、新しい領域へ復元。余分な項目・欠落・重複・リンクなどを拒否。本番は上書きしない |
| `check DIR` | identityから公開鍵を導出してrecipientと比較し、PATとCLI鍵の復号成功を確認。秘密鍵・復号結果は画面やファイルへ出さず、ログインやキャッシュ起動も行わない |

`check`の入力は、バックアップしたidentityのパスフレーズをすべての案内で使う。途中で入力を誤った場合は同じ`check DIR`を再実行でき、再展開や鍵生成は不要。処理が失敗した保存先・復旧先は残るため、出力の存在だけで成功扱いしない。ファイルは1件1MiB、アーカイブは8MiBまでで、ASCII armor形式には対応しない。チェックサムは破損検出用で、アーカイブの真正性を証明する署名ではない。

保存先はディレクトリ0700、ファイル0600で作成する。保存先にアーカイブとチェックサムの2ファイルが揃い、別媒体からの`restore`・`check`が成功してから保管済みとする。同じAndroid端末のTermuxとprootだけに複製せず、別端末や外部媒体にも保管する。パスフレーズの取り出しは、このCLI・PAT・identityだけに依存させない。age-inspectによる暗号方式確認、実ログイン、PATのサービス側の有効性は`check`の対象外。

実際に本番へ復旧する際は、関連処理とキャッシュを止め、現在の一式を別保管する。復元先の`age/id_proton_pat.age`・`age/proton-pass-recipient.txt`を、現在のidentity・recipientの参照先へ、`proton-pass/token.age`・`proton-pass/encryption-key.age`を現在のglobal保存先へ、`install -T -m 600`で一式として戻す。`AGE_IDENTITY_FILE`・`AGE_IDENTITY_DIR`・`AGE_RECIPIENT_FILE`・`XDG_DATA_HOME`の指定も確認し、旧新を混在させない。戻したファイルと復元先のバイト一致を確認後、`init-proton-pass`と主要CLI操作を検証する。自動上書き・自動ログインは用意しない。

ダミー値による専用テスト11件と、既定の`make check`（unittest 502件・Bats 18件、skip 0件）が成功した。使い捨てのPQ鍵と実ageでもcreate→restore→checkが成功し、3回の対話入力と平文の非表示を確認した。この時点では、Termux形式のシバンの展開と起動をLinux上の隔離した疑似PREFIXで確認した。

2026-12-26にネイティブTermuxで[USB経由のダミーバックアップ復元](../testing/termux-usb-recovery.md)を実施した。同じ端末でUSBを再接続し、再取得した一式を使って`restore`と`check`に成功した。Termux本体の現用データを使う`create`は未確認。

利用者がproot Ubuntuのglobal PATを対象に`create`・`restore`・`check`を実行し、実ファイルの保存・別領域への復元・公開鍵の対応・復号が正常に機能したと報告した。今回の報告は本番への再配置や別媒体・別端末からの復旧を確認した結果とは区別する。

#### Drive経由のダミー復旧結果（2026-12-09記録）

隔離HOME・使い捨てPQ鍵・実age v1.4.0での追加16項目と、既存の関連67テストが成功した。実サービスには接続せず、切断・欠落・破損・誤パスフレーズ・新旧鍵混在からの停止と再検証も確認した。古くても整合する世代は`check`に成功するため、世代の選択は取得日時と照合記録で別に確認する。

利用者は、その後用意したダミー一式を実Driveへ転送し、別領域への再取得、`restore`、`check`の終了コード0を報告した。Codexは元と再取得物のtar・`SHA256SUMS`のバイト一致と、準備時ハッシュとの一致を確認した。[所要時間と監査を含む結合検証結果](../proton-drive/backup-policy.md#ダミー一式による結合検証2026-12-09記録)を参照する。本番の認証情報・配置・セッションは変更していない。実ログイン、実PAT失効、別媒体・別端末からの独立復旧を確認した結果ではない。

### Proot UbuntuのProton Drive専用ラッパー

`proton-drive-ubuntu`は、手動導入した`~/.local/bin/proton-drive`を呼び出す。CLI本体の導入・更新・ログインは行わない。chezmoiではproot Ubuntuだけに展開し、Termux本体や他のUbuntuには展開しない。

利用者の診断では、Ubuntuの`pass`がPATH上のTermux版`gpg2`を優先し、Ubuntu版gpg-agentとの組み合わせで復号に失敗した。Ubuntu側だけのPATHではDriveへ接続できた。ラッパーは子プロセスのPATHを`/usr/bin:/bin`に限定し、`PROTON_DRIVE_CREDENTIALS_STORE=pass`を指定する。シェル全体のPATH、GPG鍵、既存の認証情報は変更しない。

Proot Ubuntu内でCLI本体、Ubuntu版のpassとGnuPG、暗号化・復号可能なGPG鍵、初期化済みpassword-storeを用意する。ラッパーは`PASSWORD_STORE_DIR`が未指定または空なら`~/.local/share/proton-drive/password-store`を補い、明示した保存先は維持する。共通環境には設定しないため、通常の`pass`の保存先は変更しない。`GNUPGHOME`と`GPG_TTY`は継承する。Bash・Zshの共通`env.sh`は、現在の端末を取得できた場合だけ`GPG_TTY`を更新する。

```shell
# 利用者が内容を確認した後、ラッパー1本だけを展開する。
make proton-drive-wrapper

# 共通env.shの適用後、新しい対話シェルから接続を確認する。
# 保存先を変更する場合だけ、そのシェルでPASSWORD_STORE_DIRを指定する。
proton-drive-ubuntu filesystem list /my-files

# 未認証の場合だけ実行し、表示されたURLをブラウザで開く。
proton-drive-ubuntu auth login
```

通常操作も`proton-drive-ubuntu`経由で実行する。共通エイリアスを適用したBash・Zshでは、ラッパーが見つかる場合だけ`pdrive`が定義され、`pdrive filesystem list /my-files`のように短縮できる。zenoの起動は不要で、スクリプトでは元のコマンド名を使う。直接`proton-drive`を起動するとPATHの分離は行われない。PATHを限定するため、Termux側のブラウザを自動起動できない場合は表示URLを手動で開く。Termux本体ではこのラッパーを使わず、Termux版CLIとGnuPGを使う。将来miseへ管理を移す際は、CLIの呼び出し先と子プロセスのPATH分離を再検証する。

2026-12-06に、偽CLIと隔離HOMEで引数・終了コード・環境変数の継承、Termux相当のgpg2の除外、CLI不在時の停止、Makeターゲットの限定適用を確認した。専用テスト3件と環境別の展開テスト35件が成功した。利用者がラッパーを展開し、GPG鍵のパスフレーズ入力後に案内した接続確認が正常に機能したと報告した。短縮エイリアスも展開・適用後に想定どおりCLIを利用できたと報告した。この時点ではラッパー経由の転送・再取得・復旧は未確認だった。

2026-12-07に、利用者が環境変数対応を`chezmoi apply`で反映し、新しいシェルで`proton-drive-ubuntu filesystem list /my-files`を実行して、ルート11フォルダが列挙されたと報告した。環境変数対応時の`make check`はunittest 546件・Bats 18件が成功し、skipは0件だった。隔離HOMEのBash・Zshで、実際の疑似端末からの`GPG_TTY`更新と、端末がない場合の既存値維持も確認した。この時点では階層記法の実Drive検査と転送・復旧は未確認だった。最新の到達点は[ダミー復旧結果](#drive経由のダミー復旧結果2026-12-09記録)と[構造監査の記録](../proton-drive/directory-policy.md#階層記法の実機確認と進捗表示2026-12-07)を参照する。メールアドレスを含む一覧の生出力は記録しない。

2026-12-13記録：同名衝突について、利用者がファイルの自動スキップ・既定の対話、アップロードとダウンロードの明示的なファイル・フォルダ`skip`を確認した。再取得物と既存ローカル内容の照合は終了コード0・PASSだった。[詳細](../proton-drive/backup-policy.md#同名衝突時の保護の確認2026-12-13記録)を参照する。

2026-12-22記録：利用者が実Driveのアップロード途中の中断、ダウンロード中断後の未完了判定、別領域での再試行とSHA-256一致、対象欠落エラーを確認した。[限界を含む結果](../proton-drive/backup-policy.md#中断失敗とusbの到達点2026-12-22記録)を参照する。ネイティブTermuxのUSB接続と一般ファイル往復は[別の検証記録](../testing/termux-usb-storage.md)に整理した。

2026-12-26に同一端末で[USB経由のダミーバックアップ復元](../testing/termux-usb-recovery.md)に成功した。別端末からの独立復旧は未確認。

## プロファイル別の保存構造

グローバルの既存配置は移動しない。プロジェクトのPAT・CLI暗号化鍵は${XDG_DATA_HOME:-$HOME/.local/share}/proton-pass/projects/NAME/配下、セッションは各cli/.session以下に分ける。プロジェクトのキャッシュは$HOME/.cache/proton-pass-key-cache/projects/NAME/であり、XDG_CACHE_HOMEによる自動切替は行わない。専用ディレクトリは0700、暗号文は0600を要求する。

```mermaid
flowchart TD
    I[共有のage identityとrecipient] --> G[globalの暗号文]
    I --> A[projects / A の暗号文]
    I --> B[projects / B の暗号文]
    A --> AS[projects / A / cli / .session]
    B --> BS[projects / B / cli / .session]
    A --> AC[キャッシュ projects / A / agent.sock]
    B --> BC[キャッシュ projects / B / agent.sock]
```

図の矢印は対応関係であり、暗号文をキャッシュへ保存する処理を示すものではない。globalは従来のprovider・セッション配置を維持し、プロジェクトはenv限定で使う。

### env方式でCLIへ渡す値

```mermaid
flowchart LR
    P[PAT暗号文] -->|login時だけageで復号| L[pass-cli login]
    K[CLI暗号化鍵の暗号文] -->|ageで復号| C[期限付きメモリキャッシュ]
    C -->|CLI実行時に一時注入| CLI[pass-cli]
    C -->|login時にも一時注入| L
    C -->|lock または期限切れ| X[プロセス終了・ソケット削除]
```

PATとidentityはキャッシュしない。常駐プロセスへPAT・CLI暗号化鍵の環境変数を継承させず、CLIに必要な値だけを渡す。keyring方式はこの図の対象外。

<a id="7-プロジェクト別patとキャッシュ期限の実装2026-11-18"></a>

## プロジェクト別PATとキャッシュ

通常ラッパー、鍵キャッシュ、bootstrap、Makefileにプロジェクト対応を追加した。指定なしと--profile globalは従来のグローバル利用を継続する。プロジェクト内で実行しても暗黙に切り替わらず、chezmoiとinit-proton-passの参照先も維持する。以下の実認証・適用コマンドは今回の自動検証では実行していない。

### 登録と日常利用

既存のグローバル用identityとrecipientを共用する。先にグローバルの初期設定を済ませる。プロジェクト用の登録は、その既存identityがなければ停止し、新しい鍵は生成しない。

```sh
# 利用者が内容を確認して実行する操作例。
make bootstrap PROTON_PASS_PROFILE=demo
make wrapper
proton-pass --profile demo login
proton-pass --profile demo info
```

bootstrapは登録した対象へログインするため、直後のloginは必須ではない。上のloginはセッション切れ後の再ログインにも使える。infoの出力にはアカウント情報が含まれ得るため、共有ログへ貼り付けない。

保存先は[保存構造](#プロファイル別の保存構造)に従い、プロジェクト別のtoken.age、encryption-key.age、cli/.session、キャッシュを分離する。identityの指定には共有のAGE_IDENTITY_DIRを使える。AGE_IDENTITY_FILEを指定する場合は、その配下のid_proton_pat.ageと一致する必要がある。グローバル単独利用の上書き方法は変更していない。

プロジェクト名は英小文字・数字から始まる64文字以内とし、残りは英小文字・数字・ハイフン・アンダースコアを受け付ける。globalは予約名。ソケットの絶対パスが107バイトを超える場合は、短い名前を使う必要がある。

不正な名前、未登録、秘密ファイルの欠落、リンク、不適切な所有者・権限、リポジトリ内の保存先、env以外の指定、対象と矛盾する継承設定は停止する。同一プロジェクトのCLI実行・bootstrapが競合した場合も、待機や別対象への切り替えをせず非0で終了する。

プロジェクトのloginは追加引数を受け付けず、PATを引数へ直接指定できない。logout --forceと短縮形も拒否する。通常logoutは対象を明示して実行する。セッション切れや認証失敗からの再ログインは自動化していない。

### 日常の参照例

グローバルは無指定、プロジェクトは先頭のオプションで対象を明示する。作業ディレクトリでは切り替わらない。

```shell
proton-pass info
proton-pass --profile demo vault list
```

### 鍵キャッシュの期限を選ぶ


env方式では、通常のCLI操作にも暗号化鍵を渡す必要がある。`proton-pass-key-cache.py`はCLI暗号化鍵だけを常駐プロセスのメモリに保持し、有効期限内は復号結果を再利用する。
PATとage identityはキャッシュしない。

キャッシュスクリプトの簡易的な仕様を示す。

| 項目   | 内容    |
|--------------- | --------------- |
| 使用言語   | Python 3。PATH上の`python3`を使用   |
| 保存対象  | Proton Pass CLIの暗号鍵のみ   |
| 標準有効期限   | 15分  |
| コマンドで選べる有効期限 | `--ttl-minutes`で15・30・45・60分 |
| 設定可能な最大有効期限   | 60分  |
| 残り時間の表示 | `status`で分・秒を表示 |
| 有効期限後   | プロセスを終了してキャッシュを破棄   |
| 手動ロック   | 対応   |
| 再起動後の状態   | ロック状態   |
| `pass-cli`の起動   | キャッシュスクリプト経由で実行   |

有効期限内はCLI暗号化鍵の復号を省略できる。再ログイン時のPAT復号では、別途ageのパスフレーズ入力が必要になる。
グローバルのキャッシュの通信先は標準で`~/.cache/proton-pass-key-cache/agent.sock`。グローバルでは`PROTON_PASS_CACHE_DIR`でディレクトリを変更できる。平文の鍵をこのディレクトリに保存しない。

グローバルのキャッシュを30分で開始し、状態を確認してから手動で破棄する例を示す。

```shell
proton-pass-key-cache.py --ttl-minutes 30 unlock
proton-pass-key-cache.py status
proton-pass-key-cache.py lock
```



キャッシュするのはPATではなく、CLIのデータベース暗号化鍵である。--ttl-minutesで15・30・45・60分を選択でき、未指定は15分。プロファイル指定と期限指定は、unlock等のサブコマンドより前に置く。

```sh
# プロジェクトのキャッシュを30分で開始する。
proton-pass-key-cache.py --profile demo --ttl-minutes 30 unlock
proton-pass-key-cache.py --profile demo status
proton-pass-key-cache.py --profile demo lock

# グローバルのキャッシュを60分で開始する。
proton-pass-key-cache.py --ttl-minutes 60 unlock
```

既存のPROTON_PASS_CACHE_TTLによる秒指定も維持し、1〜3600秒を受け付ける。--ttl-minutesを同時に指定した場合は、コマンド側を優先する。たとえばmiseのタスク環境でPROTON_PASS_CACHE_TTLを1800にすれば、そのタスクから新しく開始するキャッシュを30分にできる。秘密値ではないため、プロジェクト設定へ記載できる。

期限は鍵をキャッシュした時点から計測する。参照・status・再度のunlockでは延長せず、稼働中のキャッシュへ別の期限を指定しても変更しない。期限を変更する場合は、同じ対象のlockを実行してからunlockする。lock直後は常駐プロセスの終了まで短時間競合し得るため、失敗した場合は終了後に再実行する。最大60分の制限は常駐プロセスの起動引数にも適用する。

鍵投入前の常駐プロセスは、待機開始から10秒で終了し、ソケットを削除する。statusの参照では待機期限を延長しない。鍵送信に失敗した場合やCtrl+C・SIGTERMで中断した場合は、自分で起動したPIDと一致する鍵未投入のプロセスだけに終了を要求する。他のプロセスや投入済みキャッシュは停止しない。要求が届かない場合も、鍵未投入のプロセスは待機期限で終了する。

ソケット作成後の初期設定失敗と、常駐プロセスのCtrl+C・SIGTERMではソケットを削除する。SIGKILLやOSの強制終了では後始末を実行できないため、残ったソケットは次の起動時に所有者と形式を確認した上で削除する。既に起動中の旧版には新しい待機期限が適用されないため、利用者が修正版を適用し、同じ対象をlockして終了後に再unlockする。

### 再実行・PAT更新と残件

bootstrapの再実行では既存PATとCLI暗号化鍵を再利用する。PATを更新する場合は、対象の処理を終了し、通常logoutが成功するなら実行した後にキャッシュをlockする。logoutにもキャッシュ鍵を使うため、この順に停止する。その後、既存token.ageをリポジトリ外の非公開領域へ別名で退避して、同じ対象のbootstrapで新しいPATを登録する。encryption-key.ageと共有identityは維持する。

通常logoutが認証失敗で停止する場合は、選択対象のcli/.sessionだけを、他の処理が停止した状態で未使用の退避名へ移す方法を検討する。これは保存済みセッションを変更する操作なので、自動では実行しない。logout失敗を伴う退避・再登録は隔離検証で確認し、実機での同条件は未確認とする。globalのセッションやkeyringを初期化して回避しない。

PATを退避した後もcli/.sessionが残っている場合、既存セッションを保護するためbootstrapは停止する。logoutが成功していても、セッション領域が残る場合は同じ対象の退避が必要になる。具体的な確認順序は[更新・復旧の確認手順](#実機確認は専用プロファイルで行う)を参照する。

ダミー・隔離HOME・偽CLIによる回帰検証を追加した。実PAT・実鍵による確認範囲は[実機結果](../reviews/proton-pass-history.md#利用者の実機確認結果)、SOPS連携と未確認環境は本書の[現在の状態](#現在の状態)を参照する。利用者は差分確認後にmake wrapperで実行コマンドを展開する。補完の追加適用については[補完](#bashzshの補完)を参照する。


<a id="8-プロジェクト初期登録コマンドと補完"></a>

## プロジェクト初期登録コマンドと補完

専用コマンドと補完を含む変更は、利用者が実環境へ適用済み。初期登録の完了と3コマンドのTab候補表示も報告された（[履歴](../reviews/proton-pass-history.md#10-実機確認と残り時間の表示)）。Codexによる適用・実認証は行っていない。

### プロジェクト用の必要ファイルを準備する

```sh
setup-proton-pass-project demo
setup-proton-pass-project --help
```

専用コマンドはdotfilesのbootstrap/setup-proton-pass.sh --profile demo envへ委譲する。PATを対話入力して暗号化し、CLI用の暗号化鍵を生成して暗号化保存した後、対象へログインする。再実行では既存ファイルを利用する。暗号化処理はbootstrapへ集約しており、元のmake bootstrap PROTON_PASS_PROFILE=demoも引き続き使える。

age identityとrecipientは既存の共有ファイルを維持する。プロジェクト別のage identityを新しく作る操作ではない。Proton Pass上でのPAT作成は利用者が行い、秘密値はコマンド引数へ書かない。専用コマンドにはプロジェクト名だけを渡し、global・不正名・余分な引数は拒否する。

展開時に記録したdotfilesのソースからbootstrapを呼ぶため、チェックアウトが必要になる。ソースを移動した場合はテンプレートを再展開する。--helpは初期登録処理を起動しない。

### Bash・Zshの補完

次のコマンドに補完を追加した。

| コマンド | 補完する候補 |
| --- | --- |
| proton-pass | --profile、globalと保存済みプロジェクト名、login・logout・info等の最初のサブコマンド |
| proton-pass-key-cache.py | --profile、--ttl-minutes、15・30・45・60、unlock・status・lock・run |
| setup-proton-pass-project | --helpと既存プロジェクト名。新しい名前も直接入力できる |

補完時は暗号文やidentityを開かず、プロジェクト保存ディレクトリの名前だけを読む。復号・ログイン・鍵キャッシュの起動やディレクトリ作成は行わない。CLI固有の下位サブコマンドや、その詳細オプションは今回の補完に含めない。シェル側でもサブコマンド以降の補完を停止し、入力済みの秘密値を補完用Pythonのプロセス引数へ渡さない。

Bashは~/.config/bash/completions/proton-pass.bashを.bashrcから読む。Zshは~/.zsh/completions/_proton-passを利用し、既存のzcompdumpがあってもcompletion.zshから登録する。どちらもシェル起動時には補完用Pythonを実行しない。

補完の適用対象は、専用コマンド、鍵キャッシュスクリプト、Bashの補完ファイルと.bashrc、Zshの補完ファイルとcompletion.zsh。差分を確認して適用後、新しいシェルを開く。make wrapperだけでは補完ファイルとシェル設定を適用しない。


### 所有者と接続元UIDの判定

鍵キャッシュスクリプトは、os.getuidの値と、同一プロセスの/proc/self/statusから取得した実UIDを所有者判定に用いる。任意のUIDを設定値で許可する方法は追加しない。通常Linuxでは両者が一致し、従来どおりの判定になる。procの値を取得・検証できなければ、os.getuidだけを使う。

ファイル、ディレクトリ、実行ロック、キャッシュソケットと接続元UIDに同じ判定を適用する。別ユーザーのUID、公開された権限、リンク、空の暗号文は引き続き拒否する。proot内の仮想ユーザー間に、ホストの別ユーザーと同じアクセス隔離があるとは扱わない。

## ラッパーの配置と再ログイン

想定する配置先は以下の通り。

```text
~/.local/bin/
├── init-proton-pass
├── proton-pass
├── proton-pass-key-cache.py
└── setup-proton-pass-project
```

`~/.local/bin`にPATHが通っていない場合は、`.bashrc`などのシェル設定を確認する。(`zsh`におけるPATHは`~/.zsh/path.zsh`にて管理)

### 認証状態の確認

以下のコマンドでProton Pass CLIの認証状態を確認。

```shell
proton-pass info
```

再ログインが必要な場合は、以下を実行。

```shell
init-proton-pass
```

`init-proton-pass`はグローバルのPATを復号して再ログインする。プロジェクトの再ログインは[プロジェクトの操作](#プロジェクト用の必要ファイルを準備する)のように対象を明示する。
通常のProton Pass CLI操作には、`proton-pass`ラッパーを使用する。

## エラー別の確認

主なエラーログ別の対応方法を以下に記載する。

### `chezmoi: map has no entry for key`

chezmoiの設定に必要なテンプレート変数がない可能性がある。ローカル設定の`[data]`と`home/.chezmoi.toml.tmpl`を比較する。
全データの出力を共有せず、必要な環境フラグとproviderだけを確認する。具体的なコマンドは[Proton Passの確認手順](proton-pass.md)を参照する。

### `identityとrecipientが一致しません`

暗号化identityと公開鍵が異なる鍵ペアに由来している可能性がある。

既存の認証情報を保持したまま、バックアップと設定ファイルを確認する。安易に新しい秘密鍵を生成しない。

### `PATの復号に失敗しました`

パスフレーズ、identityの保存先、暗号化ファイルの組み合わせを確認する。

### `Keyringの利用条件を満たしていません`

D-BusセッションおよびSecret Serviceが利用可能か確認する。
初回構築ならenv方式も選べる。認証済みの環境では、providerを一時的に上書きして回避せず、認証方式の移行を別途計画する。

### ラッパー・鍵キャッシュが見つからない

`make wrapper`が成功し、`~/.local/bin/proton-pass`と`proton-pass-key-cache.py`が実行可能であることを確認する。
ソースの`.tmpl`を直接実行しない。provider不一致や実行環境の不一致で停止した場合も、[手動手順の対処表](proton-pass.md#5-停止した場合の対処)を参照する。

## 更新・復旧・同時利用の実機確認

### 実機確認は専用プロファイルで行う

以下は利用者が手元で行う手順。Termux本体とproot Ubuntuは別々に記録する。実PAT・実鍵・実セッションを扱うため、Codexは実行していない。検証用PATは利用者が必要な保管庫だけを許可して用意し、稼働中のプロファイルは使わない。

まず専用の2プロファイルを登録する。PATは各コマンドの対話画面で入力し、引数や環境変数へ書かない。

```shell
setup-proton-pass-project recovery-a
setup-proton-pass-project recovery-b
```

#### セッション切れと同時利用

1. 2つの端末で、それぞれ `proton-pass --profile recovery-a info` と `proton-pass --profile recovery-b info` を実行する。各認証先を手元で確認する。
2. Aの `proton-pass --profile recovery-a logout` と `proton-pass-key-cache.py --profile recovery-a lock` を実行し、Bとglobalの `info` が引き続き成功することを確認する。Aは同じプロファイルの `login` で戻す。
3. 実際にセッション切れを観測した場合は、そのプロファイルの `info` の失敗と、明示的な `login` 後の復帰を確認する。通常状態でのlogout・loginだけを期限切れの検証成功とは記録しない。

#### 鍵キャッシュの期限

検証用Aのキャッシュをロックし、前のプロセスが終了してから5秒のTTLで開始する。稼働中のキャッシュには別のTTLを指定しても反映されない。

```shell
proton-pass-key-cache.py --profile recovery-a lock
PROTON_PASS_CACHE_TTL=5 proton-pass-key-cache.py --profile recovery-a unlock
proton-pass-key-cache.py --profile recovery-a status
```

5秒を超えてから再度 `status` を実行し、「ロック中」になることを確認する。続けて同じ対象の `unlock` が成功することを確認し、検証後は `lock` する。待機中の確認には `status` を使う。`info` など通常のCLIを実行すると、期限切れ後に再unlockが発生する。

#### PATの更新と復旧

専用PATを実際に更新・失効させる際だけ行う。対象は `recovery-a` に限定する。既定の保存先は `${XDG_DATA_HOME:-$HOME/.local/share}/proton-pass/projects/recovery-a/`。

1. Aを使う処理をすべて終了する。通常logoutを試し、成功・失敗を記録した後、Aのキャッシュをlockしてプロセスの終了を待つ。
2. `token.age` を、リポジトリ外の本人専用ディレクトリへ未使用の名前で退避する。退避先は0700、暗号文は0600を維持し、既存ファイルへ上書きしない。`cli/.session` が残っている場合は同じ対象のセッションも別名で退避する。`encryption-key.age` と共有identity・recipientは維持する。
3. `setup-proton-pass-project recovery-a` を実行し、新PATを対話入力する。Aの `info` と、B・globalの認証先が維持されることを確認する。
4. 新しい `token.age` の配置後にloginだけが失敗した場合、再実行では既存の新PATを再利用する。PATそのものを修正する必要がある場合は、その暗号文も別名へ退避してから再登録する。鍵再生成やglobalの初期化では回避しない。
5. 復旧結果を確認するまで退避物を残す。復旧できない場合はその状態で停止し、旧PATがまだ有効か、どの処理で停止したかを確認する。退避物を自動的に戻したり削除したりしない。

結果の共有は環境名、ツールの版、終了コード、対象が維持されたか、秘密情報を除いたエラーに限定する。`info` の全出力、PAT、鍵、復号結果、セッションの内容は貼らない。未許可項目への直接アクセス拒否は、この復旧検証とは別に実サービス側で確認する。

## 過去の節への案内

旧リンクとの互換性のため、移管した節への案内を残す。現行の操作は本書、当時の提案・結果は履歴を参照する。

<a id="6-プロジェクト別patの設計時点の記録2026-11-18"></a>

- [6. プロジェクト別PATの設計時点の記録（2026-11-18）](../reviews/proton-pass-history.md#6-プロジェクト別patの設計時点の記録2026-11-18)

<a id="9-prootのuid変換と所有者検証"></a>

- [9. prootのUID変換と所有者検証](../reviews/proton-pass-history.md#9-prootのuid変換と所有者検証)

<a id="10-実機確認と残り時間の表示"></a>

- [10. 実機確認と残り時間の表示](../reviews/proton-pass-history.md#10-実機確認と残り時間の表示)

<a id="11-認証先の切り替え検証"></a>

- [11. 認証先の切り替え検証](../reviews/proton-pass-history.md#11-認証先の切り替え検証)

<a id="12-termux初期構築のファイル確定2026-11-20"></a>

- [12. Termux初期構築のファイル確定（2026-11-20）](../reviews/proton-pass-history.md#12-termux初期構築のファイル確定2026-11-20)

<a id="13-termuxでchezmoiからラッパーを起動できない場合2026-11-20"></a>

- [13. Termuxでchezmoiからラッパーを起動できない場合（2026-11-20）](../reviews/proton-pass-history.md#13-termuxでchezmoiからラッパーを起動できない場合2026-11-20)

<a id="14-更新復旧同時利用の検証2026-11-23"></a>

- [14. 更新・復旧・同時利用の検証（2026-11-23）](../reviews/proton-pass-history.md#14-更新復旧同時利用の検証2026-11-23)

<a id="隔離結合テストの範囲"></a>

[隔離結合テストの範囲](../reviews/proton-pass-history.md#隔離結合テストの範囲)を参照する。

<a id="利用者の実機確認結果"></a>

[利用者の実機確認結果](../reviews/proton-pass-history.md#利用者の実機確認結果)を参照する。
