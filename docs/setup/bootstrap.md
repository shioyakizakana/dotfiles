# dotfilesの初期構築

新しい環境では、本書の順に基礎ツール、chezmoiの初期化、認証、設定適用を進める。既存環境は必要な段階から再開し、認証情報やローカル設定を作り直さない。

以下は利用者が内容を確認して実行する手順。導入・認証・設定適用・外部通信を伴う。Termux本体とproot Ubuntuを区別し、認証bootstrapは通常ユーザーで実行する。

```mermaid
flowchart TD
    A[実行環境と基礎ツールを確認] --> B[不足する基礎ツールを導入]
    B --> C[chezmoi init: --applyなし]
    C --> D[環境フラグとproviderを確認]
    D --> E[make bootstrap: 認証を準備]
    E --> F[make wrapper: ファイルだけ限定展開]
    F --> G[差分を手元で確認]
    G --> H[make apply: 確認後に全体適用]
    H --> I[新しいシェルで起動と認証を確認]
```

## 1. セットアップ前の準備

### 1.1 必要なコマンド

初期構築には以下のコマンドが必要となる。

- `curl`
- `wget`
- `git`
- `chezmoi`
- `age` / `age-keygen`
- `pass-cli`（Proton Pass CLI）
- `openssl`
- `make`、Bash、`flock`などの基本コマンド
- Python 3.11以上（env方式の鍵キャッシュに使用）

鍵キャッシュはPATH上のPythonを使う。Linux・prootのシバンは`#!/usr/bin/env python3`、Termuxは`$PREFIX/bin/env python3`へ展開する。Proton Pass関連のBashスクリプトも同じ方法でTermuxのenvを指定し、シバン補正に依存しない。Termux設定の展開時には絶対パスの`PREFIX`が必要。
`make require`の確認対象は主要コマンドと`~/.local/bin/chezmoi`。Pythonやflockなどは、このターゲットでは確認しない。基礎導入後も必要なコマンドとPythonのバージョンを確認する。

#### 1.1.1 基礎ツールのインストール

UbuntuとTermux（APT/dpkg方式）の基礎導入には`bootstrap/bootstrap-tools.sh`を使う。リポジトリを取得済みの場合は、リポジトリのルートで次を実行する。

```shell
bash bootstrap/bootstrap-tools.sh --check
# 導入内容を確認してから実行する。
bash bootstrap/bootstrap-tools.sh --install
```

`make bootstrap-tools`でも同じ導入処理を実行できる。既存の`make bootstrap`は認証の初期構築用として維持する。

##### 確認・導入の対象範囲

`--check`はディレクトリを作成せずにコマンドの存在を表示する。Termuxではpkg管理対象の導入状況も表示する。Python・Zsh・fzf・LuaRocksなども確認するが、バージョンや動作の互換性は別途確認する。

| 実行環境 | `--install`の導入範囲 |
| --- | --- |
| Ubuntu系 | APTの基礎パッケージと、未導入のchezmoi・pass-cli・mise・Homebrew。Python・wget・opensslなどは別途準備 |
| proot Ubuntu | Ubuntuと同じ。ただしHomebrewの新規導入は省略 |
| Termux本体 | pkgによる基礎パッケージ・chezmoi・Python・make・OpenSSLコマンド・wget・util-linux・miseなど。Proton Pass CLI・Codexとpkg対応の開発ツールも含む。Homebrewは対象外 |

Termuxでは通常ユーザーで実行する。導入済みパッケージは省き、不足がある場合だけ一覧更新と導入を行う。APT・pkgとも、依存解決によって既存パッケージが更新される場合がある。一括upgradeは実行しない。詳細と実機での確認手順は[依存一覧](dependencies.md#termuxでの導入と実機確認)を参照する。
prootで自動判定が難しい場合は`BOOTSTRAP_PROOT=1`を付ける。prootのHomebrew新規導入は省く。

##### チェックアウト前の起動

リポジトリを取得する前でも、GitHubからスクリプトを取得して起動できる。取得にBash・curlと有効なCA証明書が必要になる。次のコマンドは取得に成功した場合だけ確認処理を実行する。

```shell
bootstrap_script="$(curl -fsLS https://raw.githubusercontent.com/shioyakizakana/dotfiles/refs/heads/main/bootstrap/bootstrap-tools.sh)" &&
  bash -c "$bootstrap_script" bootstrap-tools.sh --check
```

取得と確認が成功し、内容と導入対象を確認したら、同じシェルで次を実行する。

```shell
bash -c "$bootstrap_script" bootstrap-tools.sh --install
```

実行する内容を固定したい場合は、取得URLの`refs/heads/main`を対象コミットのSHAへ置き換える。

##### 認証との区別とTermuxのMake操作

導入にはProton Passの認証、dotfilesの初期化・適用、miseによるツール導入は含まれない。Termuxではpkg対応分を導入し、Ubuntu用mise設定と適用後スクリプトを除外して重複導入を防ぐ。既存のローカルmise設定や導入済みツールは削除しない。導入成功後も各ツールの版と実行可否を確認する。

Termuxではchezmoiが`$PREFIX/bin/chezmoi`へ配置されるため、後続のMake操作に`CHEZMOI_BIN`を指定する。以下の確認はpass-cliが未準備なら失敗する。以降の手順でMakeを使う場合にも、同じ引数を付ける。

```shell
make CHEZMOI_BIN="$PREFIX/bin/chezmoi" require
```

#### 1.1.2 Ubuntuで個別に導入する場合

bootstrap-tools.shで導入済みのツールは、この手順を繰り返す必要はない。以下はUbuntu向けの手動準備例であり、Termux本体では実行しない。Termuxのpass-cliは[実機確認手順](dependencies.md#termuxでの導入と実機確認)を参照する。

sudoを利用できるUbuntuの通常ユーザーは、必要な基礎パッケージを次のように準備する。

```shell
sudo apt-get update
sudo apt-get install -y age build-essential ca-certificates curl git make openssl python3 wget
```

rootで基礎パッケージを準備する場合はsudoを外す。ただし、Proton Passの認証bootstrapはrootを拒否するため、認証は通常ユーザーで実行する。

chezmoiとProton Pass CLIを個別に導入する場合は、公式のインストールスクリプトを使う。

```shell
mkdir -p ~/.local/bin
# chezmoi
sh -c "$(curl -fsLS get.chezmoi.io)" -- -b ~/.local/bin
# Proton Pass CLI
curl -fsSL https://proton.me/download/pass-cli/install.sh | bash
```

### 1.2 Proton Pass PATの準備

Proton Pass CLIで使用するPersonal Access Token（PAT）を事前に発行しておく。

PATには必要なVaultまたはItemへのアクセス権限のみを付与し、有効期限を設定する。

> [!Note]
> PATはセットアップ時に対話入力する。READMEやシェルスクリプト、Gitリポジトリには記載しない。

## 2. chezmoiの初期化

### 2.1 dotfilesの取得

以下のコマンドでdotfilesをクローンする。
chezmoiを`~/.local/bin`へ導入した場合は、シェル設定の適用前にPATHを追加する。

```shell
export PATH="$HOME/.local/bin:$PATH"
chezmoi init shioyakizakana
```

この段階では`--apply`を指定しない。

修正前の配置でcloneだけが完了し、設定入力が出なかった場合は、修正版を取得してから既存のローカル設定を保護し、`chezmoi init`を`--apply`なしで再実行する。リポジトリや認証情報の削除は不要。保存済みデータを使う項目では、再入力が省略される場合がある。

### 2.2 初期設定の入力

`home/.chezmoi.toml.tmpl`に定義されたプロンプトに従い、実行環境などを指定する。

| 設定| 内容 |
| --- | --- |
| `machineType` | `personal` / `work` |
| 実行環境の入力 | `native-ubuntu` / `wsl-ubuntu` / `qemu-ubuntu` / `proot-ubuntu` / `termux` |
| `protonPassProvider` | Ubuntu系で`keyring` / `env`を選択。Termux・prootは`env` |
| `gitUserName` | Gitの`user.name`。各端末のローカル設定へ保存 |
| `gitUserEmail` | Gitの`user.email` |
| `gitSigningKey` | Gitの`user.signingkey`。GPGの署名鍵ID・指紋などを入力し、秘密鍵本体は入力しない |

Gitの3項目は`promptStringOnce`で入力し、chezmoiのローカル設定の`[data]`へ保存する。保存済みの文字列は再初期化でも再利用し、通常のテンプレート生成では入力を求めない。空欄・空白のみ・制御文字を含む値は受け付けない。メールアドレスや署名鍵IDをVaultから取得する処理はなく、Git設定の生成にProton Passへのログインは不要である。GPG秘密鍵の導入・署名できる状態の準備は別途行う。

Git設定の移行後も、グローバルPAT・provider・認証ラッパーとchezmoiの `[protonPass]` 設定は引き続き利用できる。

入力した環境名は`nativeUbuntu`、`wslUbuntu`、`qemuUbuntu`、`prootUbuntu`、`termux`のフラグへ変換する。保存される`linuxEnv`は環境名ではなく、Linux系環境かどうかを表す真偽値。再初期化では既存の環境フラグとproviderを引き継ぐ。

### 2.3 設定の確認

初期化後、秘密情報を含まないproviderだけを表示し、使用するKey Providerと一致していることを確認する。

```shell
chezmoi execute-template '{{ .protonPassProvider }}'
```

設定内容を修正する場合は、chezmoiのローカル設定ファイルを編集する。(デフォルトは`~/.config/chezmoi/chezmoi.toml`)

<a id="git-config-migration"></a>

### 2.4 既存環境のGit設定を移行する

既存環境では、新しいテンプレートを適用する前にchezmoiのローカル設定へGit用の3項目を追加する。いずれかの項目が未設定の場合、テンプレートの生成時に不足している項目が表示される。まずローカル設定をリポジトリ外へバックアップし、現在のGit設定値を確認する。

```shell
git config --global --get user.name
git config --global --get user.email
git config --global --get user.signingkey
```

標準では`~/.config/chezmoi/chezmoi.toml`の既存`[data]`へ、次の3項目を実際の値に置き換えて追加する。`[data]`を二重に作らず、環境フラグ・provider・その他の設定を維持する。設定ファイルはGitへ追加しない。

```toml
[data]
gitUserName = "Example User"
gitUserEmail = "user@example.invalid"
gitSigningKey = "YOUR_GPG_KEY_ID_OR_FINGERPRINT"
```

Git設定だけを移行する場合も、`~/.gitconfig` と、そこから参照する `~/.config/git/commit-message.txt` の両方の差分を確認する。既存のGit用データがそろっていれば再入力は不要。現在の設定との差分には個人情報が含まれ得るため、手元で確認する。

```shell
chezmoi --refresh-externals=never diff --exclude=scripts \
  "$HOME/.config/git/commit-message.txt" "$HOME/.gitconfig"
```

差分を確認し、限定適用の承認を得てから、テンプレートを先に配置する。テンプレートの配置に成功した場合だけ `~/.gitconfig` を適用する。

```shell
chezmoi --refresh-externals=never apply --exclude=scripts \
  "$HOME/.config/git/commit-message.txt" &&
chezmoi --refresh-externals=never apply --exclude=scripts \
  "$HOME/.gitconfig"
```

この操作の対象は上記2ファイル。旧 `~/.config/git/commit-template.txt` の削除は[廃止・移行の規約](../../home/AGENTS.md#managed-file-migration)に従って別途確認する。適用後は `git config --global --path --get commit.template` が新しいテンプレートを指し、そのファイルが存在することを確認する。

生成値の一致と、必要なら実際のGPG署名を確認する。PR #44の反映後に利用者が通常適用の成功を報告した。実際のGPG署名は未確認。[当時の適用報告](https://github.com/shioyakizakana/dotfiles/blob/09101ae586bfc7aa5be8c46807ec94cf47458670/docs/CODEX_HANDOFF.md?plain=1#L22)

グローバルPATやageファイルを削除する操作は不要。Git設定の値を戻す場合は、移行前に確認した3値を`[data]`へ設定し直して同じ対象へ適用する。

## 3. Proton Pass CLIの初期構築

### 3.1 Bootstrapの実行

初期化したリポジトリへ移動し、chezmoiに保存した実行環境とproviderでセットアップする。
以下は標準配置での例。別の場所にcloneした場合は、そのディレクトリを使う。

```shell
cd "$HOME/.local/share/chezmoi"
make bootstrap
# 初回の全体適用より前に、ラッパー・鍵キャッシュ・初期登録・バックアップコマンドを展開する。
make wrapper
```

`LINUX_ENV`や`PROTON_PASS_KEY_PROVIDER`を指定した場合は、chezmoi側の設定との一致を要求する。
Termux・prootはenvを使用し、Ubuntu系は初期化時にenvまたはkeyringを選択する。
既存環境の確認、エラー時の対処、手動での適用手順は[Proton Passの構築・確認手順](proton-pass.md)を参照する。

セットアップスクリプトは以下の処理を実施する。

1. chezmoi設定と実行環境・Key Providerの整合性検証
2. age identityの生成または既存identityの検証
3. identityのパスフレーズによる暗号化
4. 公開鍵（recipient）の生成・整合性確認
5. Proton Pass PATの暗号化保存
6. `env`プロバイダーの場合、CLI用暗号化鍵の生成
7. PATによるProton Pass CLIへのログイン

> [!Note]
> Bootstrapは`chezmoi apply`を自動実行しない。



identityの保管・バックアップ、保存先の変更、既存の平文identityからの移行は[認証情報の保存と移行](proton-pass.md#認証情報の保存と移行)を参照する。

## 4. chezmoiによる設定の適用

Proton Pass CLIの初期構築が完了したら、chezmoiの管理対象ファイルを適用する。

### 4.1 差分確認

標準配置のリポジトリから、差分を確認して適用する。

```shell
make -C "$HOME/.local/share/chezmoi" diff
make -C "$HOME/.local/share/chezmoi" apply
```

`make apply`は`chezmoi diff`を表示し、`y`を入力した場合に全体を適用する。初期設定ではdiffからscriptsとexternalsを除外しているため、表示された差分が適用時の全処理を表すわけではない。
差分の生成にはProton Passへのアクセスや秘密情報の復号が伴う場合がある。出力は手元で確認し、共有ログへ貼り付けない。


### 適用時の導入処理

全体適用では、環境に応じたAPT・Homebrew・miseの不足導入、Termuxのフォント取得・TideFTPビルド、externalsの取得が発生する。[処理一覧と依存](dependencies.md#通常適用で導入するもの)を先に確認する。通常適用は既存ツールの一括更新と区別する。

### 適用後の確認

新しいBashまたはZshを開き、[ラッパーと再ログイン](proton-pass.md#ラッパーの配置と再ログイン)を確認する。`proton-pass info`は実認証・復号・キャッシュ起動を伴い得るため、出力を共有ログへ貼り付けない。

環境別の導入・操作の確認範囲は[環境別制御](../testing/environment-matrix.md)、Termuxの確認は[実機チェックリスト](../testing/termux-checklist.md)に従う。停止した場合は[認証の対処表](proton-pass.md#5-停止した場合の対処)を参照する。
