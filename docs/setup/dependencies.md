# 設定が使うコマンドと追加プラグイン

この文書は、管理対象の設定と依存の準備方法を対応させる。以下の導入コマンドは利用者向けの手順であり、自動検証からは実行しない。実環境への導入・適用は内容を確認してから行う。

## 導入担当と環境の違い

| 対象 | 現在の準備方法 | 不足時の扱い |
| --- | --- | --- |
| 初期認証のPython 3.11以上、make、openssl、wget、flockなど | [初期構築の準備](bootstrap.md#11-必要なコマンド)。認証前にOS側で準備する | miseの適用後処理では初期認証に間に合わない。`make require`だけですべての前提を確認したことにはならない |
| プロジェクト別PAT | グローバルの初期認証後に`setup-proton-pass-project NAME`を実行 | age・Python・pass-cliとdotfilesのチェックアウトが必要。既存identityを共有し、プロジェクト用PAT・CLI鍵を準備する。[利用手順](proton-pass.md#プロジェクト用の必要ファイルを準備する)を参照 |
| 基礎ツール | Ubuntu・Termux向け`bootstrap/bootstrap-tools.sh`。環境別のパッケージ一覧を同スクリプトで管理 | Ubuntuの基礎導入一覧にはPythonが含まれない。Zsh・LuaRocks・fzfは両環境で手動準備 |
| 開発CLI・ランタイム | Ubuntu系は`home/dot_config/mise/config.toml.tmpl`とmiseの適用後処理。Termuxはbootstrapのpkg対象一覧 | 一覧の不足を導入する。個別の導入失敗は解決が必要 |
| lefthook | miseとCIは2.2.2へ固定。各作業コピーでGit hooksをインストール | bootstrap-tools.shの自動導入対象には含めない。Termux向けの準備は[Git hooksの手順](../testing/git-hooks.md)を参照 |
| Zsh本体・fzf実行ファイル | 利用環境のパッケージなどで手動準備 | Zsh設定のGit外部取得はfzf実行ファイルを導入しない |
| luacheck | mise処理の後半でLuaRocksを使う | LuaRocksがなければ処理は失敗する。Lua 5.1向けのLuaRocksとビルド環境を先に用意する |
| mini.test | 既存のlazy.nvim定義を使用。Luaファイルで読み込み、検証済みrevisionへ固定 | LuaRocksからは導入しない。開発プロジェクトでは[最小構成のテスト手順](../testing/neovim-plugin-tests.md)に従い、開発用依存を別に管理する |
| Rust補助ツール・nimlsp | 同じmise処理の後半でrustup・nimbleを使う | 各処理の失敗を終了状態で伝える。nimlspはNimとのビルド時版も確認し、不一致なら[復旧手順](nimlsp-recovery.md)を案内して停止する |
| chafa・resvg・フォントなど | Homebrew対象環境では`home/dot_Brewfile` | chafaは導入失敗のためmise一覧から除外済み。復活や他方式への自動移行は行わない |
| TideFTPのパスワード保存 | prootは通常適用のAPTで`dbus`・`gnome-keyring`・`libglib2.0-bin`を準備 | `tideftp-proot`で手動解除する。推奨パッケージによるPAM連携の追加は行わない。[専用手順](tideftp.md#proot-ubuntuでパスワードを保存する)を参照 |
| 文書サイトのVitePress・Mermaid | リポジトリの`package.json`と`pnpm-lock.yaml`。既存のmise管理Node・pnpmを使用し、ルートの`mise.toml`の`docs:*`タスクから操作 | グローバルへは導入しない。[文書サイトの手順](../README.md#vitepressで文書を読む)を参照。Termuxネイティブのビルドは未確認 |
| Mermaid CLI（mmdc） | Ubuntu系のmiseで`npm:@mermaid-js/mermaid-cli`を導入 | npm系の3日間保留を適用。Termuxにはこのmise設定を展開しない。描画用ブラウザは別途確認 |
| textlintのnpm依存 | 展開後に利用者が`npm ci`で準備 | ラッパーが不足と準備先を表示する。実行時の自動導入は行わない |

Ubuntu向けのAPT手順はnative Ubuntu・WSL Ubuntu・proot Ubuntuが対象。その他のLinuxではOSのパッケージ提供状況を確認する。bootstrap-tools.shはTermux本体も判定し、pkgを使う。chezmoi適用時の環境別制御では、引き続きTermux本体へのUbuntu用mise設定と3本の導入スクリプトの展開を除外する。

proot UbuntuではHomebrewを省くため、Brewfileの内容は準備されない。Termuxでも同様に、必要な機能だけをその環境で準備する。TermuxのSVGプレビューはImageMagickの`magick`を使い、resvgは単体変換の任意ツールとして扱う。その他の画像・PDFプレビューの依存も環境ごとに確認する。systemdやkeyringの導入を、これらの任意機能の前提にしない。

## Bash・Zsh

`home/dot_config/shell/`を`~/.config/shell/`へ展開し、BashとZshの両方から読み込む。

| ファイル | 共通化する内容 |
| --- | --- |
| `env.sh` | TMPDIR、Go・pnpm・fzfのパス、EDITOR、LANG・LANGUAGE、既存ディレクトリのPATH追加、端末取得時のGPG_TTY更新 |
| `aliases.sh` | gomiによるrmの置換、pdrive、chezmoiへの移動、LazyGit起動、upd |
| `functions.sh` | Neovimのlockfileスナップショットを操作する`nvim_snapshot`関数 |

BashもZshと同じ共通設定を使う。PATHは存在するディレクトリだけを末尾へ追加し、再読み込みで同じ項目を増やさない。

`GPG_TTY`は`tty`で現在の端末を取得できた場合だけ更新する。取得失敗や`tty`不在時は既存値を維持し、未設定なら未設定のままとする。`PASSWORD_STORE_DIR`は共通環境へ追加せず、Proton Drive専用ラッパー内で既定値を補う。

### PATHとランタイムの扱い

共通の`env.sh`ではnpmを実行せず、mise管理のランタイムやCLIのPATHは各シェルの`mise activate`に任せる。Termuxのpkg由来のPATHも維持する。

proot Ubuntu専用の処理では、実行可能な`~/.local/bin/mise`があればそのディレクトリを先頭へ置く。さらに`/data/data/com.termux/files/usr`とその配下のPATH項目を末尾へ移し、Ubuntu側を優先する。Ubuntu側・Termux側それぞれの並び順を保ち、重複する項目を除く。Termux本体とその他の環境には、この並べ替えを適用しない。

mise外のnpmグローバル導入を使う場合は、共通設定の読み込み前に`NPM_GLOBAL_PREFIX`を明示する。絶対パスで、その配下の`bin`が存在するときだけPATHへ追加する。未設定・空・相対パスの場合は追加せず、指定済みの値も変更しない。Nodeの版ごとに切り替えるツールはmiseで管理し、共通設定にはインストール先を固定しない。
旧設定が自動取得した値がシェルに残る場合は、手動指定していないことを確認して`unset NPM_GLOBAL_PREFIX`を実行し、新しいシェルで確認する。

### 共通の操作と任意拡張

`upd`は管理対象の`~/.local/bin/update_apps`を呼ぶ。例えば`upd apt`のように更新対象を指定する。導入担当と手動準備は[設定の依存一覧](dependencies.md)を参照する。
reload、プロンプト、補完、キー操作、mise・zoxide・atuinなどのシェル別初期化は各シェルの設定に残す。SSH_AUTH_SOCKも既存どおりZsh側だけで設定する。

旧構成の`~/scripts/shell/funciton.sh`は、読み取り可能な場合だけ任意拡張として読み込む。既存端末の手動配置を引き続き利用できるが、その内容はリポジトリで管理・検証していない。
共通モジュールは管理対象なので、適用時は`env.sh`・`aliases.sh`・`functions.sh`と読み込み側のBash・Zsh設定をまとめて反映する。`.bashrc`や`.zshrc`だけを先に反映すると共通ファイルを読み込めない。

`cat`・`grep`・`man`・`find`・`ls`は標準コマンドのまま使う。共通のコマンド置換は、`gomi`がPATHにある場合の`rm='gomi'`。`gomi`未導入時の`rm`は通常の削除コマンドなので、ゴミ箱への移動を期待しない。

Bashでは、`eza`がPATHにある場合に`.bash_aliases`で`el`・`ll`・`la`・`l`・`lt`・`lta`を定義する。Zshでは同じ短縮名をzenoのスニペットとして使う。`~/.config/zeno/cli-snippets.yml`には、ほかに`bcat`・`rgn`・`fdf`・`tl`などを定義している。Zshの対話入力でSpaceやEnterを押して展開する設定であり、Bashやスクリプトから呼べるエイリアスではない。展開先のツールが未導入でもスニペットは定義されるため、使うツールを別途用意する。

Gitの一部の短縮操作は`~/.config/zeno/git.yml`へ移した。例えば`git co`は`gco`から`git checkout`への展開、`git graph`は`ggraph`からログ表示への展開を使う。Git設定には`current`・`aliases`・`size`を残している。従来のスニペット`g`・`gs`・`gc`・`gd`は定義していない。現在のキーワードと展開内容は各YAMLファイルを参照する。

Zshの外部プラグインは、対応するファイルが読み取り可能な場合だけ読み込む。fzfのCtrl-Tには実行ファイルとGit取得された2本のシェル設定が必要。zenoにはそれらに加えてdenoとzenoのbootstrapが必要になる。欠落時はその連携を有効にしない。fzf本体とシェル設定のバージョン互換性は実端末で確認する。

`.zshrc`末尾の`~/.fzf.zsh`は、`_FZF_LAZY_LOADED`が未設定または空で、ファイルを読み取り可能な場合だけ読み込む。管理対象のfzf初期化が完了してフラグが空でなければ、旧設定を読み込まず、先に設定したzeno・fzfのキーバインドを維持する。この条件はZshだけに適用し、Bashの`~/.fzf.bash`の読み込みは変えない。

### zeno・fzfの診断

通常の起動では診断ログを表示しない。`DOTFILES_DEBUG_ZENO=1 zsh`で対話シェルを開くと、zeno・fzfの初期化段階と失敗箇所を標準エラーへ表示する。`.zshrc`末尾では`[zshrc][DEBUG] Final key bindings:`に続けてTab・Ctrl-R・Ctrl-Tの最終的な割り当ても表示する。旧設定を読み込む場合は、その後の割り当てを確認できる。確認後は`exit`で元のシェルへ戻る。

新しいZshでは`zeno-doctor`で実行ファイルの選択と版、プラグインのrevision、ファイルの存在、対象の環境変数、ウィジェット、キーバインドを確認できる。診断結果にはローカルパスと環境変数の値が含まれるため、共有前に内容を確認する。この関数は`[NG]`があっても終了コード0を返すため、表示内容で判断する。スニペットの展開や外部コマンドの正常動作までは保証しない。

Proot UbuntuとTermux本体でのスニペット展開・ファジー補完は利用者から成功報告を受けた。[実機確認の記録](../testing/termux-checklist.md#zenofzfのスニペット展開と補完)を参照する。

### 導入状況の確認

導入状況は、使う環境で次のように確認する。以下の確認コマンドは環境変数や認証情報を表示しない。

Ubuntu系とTermuxでは`bash bootstrap/bootstrap-tools.sh --check`も利用できる。手動準備する依存を含めて存在を表示し、ディレクトリの作成や導入処理は行わない。未導入でも確認コマンドは正常終了するため、表示された`[--]`を確認する。Termuxではpkg管理対象の導入状況も表示し、Homebrewは`[SKIP]`と表示する。pass-cliの起動や実認証は行わない。

```shell
command -v python3 zsh fzf luarocks deno
python3 --version
luarocks --lua-version=5.1 list --porcelain
```

LuaRocksの準備では、OS側のLuaとmiseのLua 5.1を混同しない。`--lua-version=5.1`で一覧を取得でき、同じLua向けにビルドできることを確認する。必要なヘッダー・ライブラリ・導入先は環境によるため、一律のインストール手順にはしていない。

依存を用意した後は、新しいシェルで確認する。ツールを削除した後の既存シェルには古いエイリアスが残り得るため、新しいシェルを使う。読み込み可能なプラグインの実装自体が正常であることまでは、存在確認で保証しない。

## 追加CLIの導入対象

miseの追加CLIは既存の`latest`指定と更新保留方針に従う。TermuxにはUbuntu用mise設定を展開せず、公式pkgのあるツールだけをbootstrapへ追加した。

| 対象 | ネイティブ・WSL・QEMUのUbuntu | proot Ubuntu | Termux本体 |
| --- | --- | --- | --- |
| sd・dust・xh・doggo・hyperfine・navi・moor・glow | mise | mise | bootstrapのpkg導入 |
| jnv・worktrunk・agent-deck・git-spice・ov | mise | mise | 自動導入しない |
| opensrc | miseのnpmバックエンド | miseのnpmバックエンド（npm CLI） | 導入保留（公式0.7.3はAndroid arm64非対応） |
| btop・duf・procs・trippy・Playwright CLI | mise | 導入対象外 | 導入対象外 |
| TideFTP | 公式Linux配布物をmiseで導入 | 公式Linux配布物をmiseで導入 | 正式タグからネイティブビルド。[専用手順](tideftp-termux.md)を参照 |
| tldrクライアント | tlrcをmiseで導入 | tlrcをmiseで導入 | 既存のtealdeerをpkgで維持 |

制約のある5ツールは`termux`・`prootUbuntu`が有効な場合に除外し、ネイティブ・WSL・QEMUのUbuntuフラグがある場合だけmiseの一覧へ含める。未指定・混在フラグでも、この除外を優先する。Windows専用のpsmuxは今回追加していない。

dust・navi・worktrunkはCargo経由のため、ソースビルドになる場合はRustとビルド環境が必要。naviの選択操作にはfzfなどが必要で、Termuxのpkgはfzf・gitを依存として導入する。agent-deckにはtmuxと利用するエージェントCLI、git-spiceには対応するGitが必要になる。Worktrunkやnaviのシェル連携、既定のpager・エイリアスの変更は行わない。

設定の対象選択は隔離テストで確認済み。利用者から、現在のproot Ubuntu環境へ`chezmoi apply`で反映した後、ツールのインストールが成功したとの報告を受けた。mise一覧を用途別に整理した設定の適用も確認済み。

Termux本体では、利用者が`make bootstrap-tools`による追加対象の新規導入と、対象外ツールがインストールされていないことを確認した。これによりproot・Termuxの導入確認は完了とする。[Termux実機記録](../testing/termux-checklist.md#追加cliの導入確認)を参照する。個々のCLIの機能、他環境での導入・起動、trippyの権限付与、Playwrightのブラウザ導入と起動は別途確認する。今回の設定変更で、既に導入済みの対象外ツールを削除することはない。

## tealdeerからtlrcへの移行

Ubuntu系のmise設定は`tealdeer`を外し、`github:tldr-pages/tlrc`へ置き換えた。tlrcが提供するコマンドも`tldr`なので、`tldr`の呼び出しは維持する。Zshでは`tl`スニペットからも展開できる。`man`は標準コマンドとして使い、`tlrc`というコマンドへの書き換えは不要。[tlrcの導入・利用手順](https://github.com/tldr-pages/tlrc#installation)

以下は利用者が選択して行う適用・導入手順。Termux本体では実行しない。

1. 管理ソースと差分を確認し、mise設定を反映する。

   ```shell
   chezmoi apply --exclude=scripts --refresh-externals=never \
     "$HOME/.config/mise/config.toml"
   ```

2. HOMEのmise設定に従いtlrcを導入し、選択される実行ファイルと起動を確認する。

   ```shell
   mise --cd "$HOME" install github:tldr-pages/tlrc
   mise --cd "$HOME" which tldr
   MISE_AUTO_INSTALL=0 mise --cd "$HOME" exec -- tldr --version
   ```

3. 新しいシェルを開き、`type -a tldr`と`tldr --version`を確認する。`tldr`がtlrcの配置を指していなければ、古い手動配置やshim、PATHの順序を確認してから進む。既存tealdeerを先に削除して回避しない。
4. 必要なら`tldr --update`でtlrcのページキャッシュを取得する。この操作は通信を伴い、自動テストやシェル起動からは行わない。

既存tealdeerの設定・キャッシュ・実行ファイルは自動削除せず、tlrcへコピーもしない。個人設定が必要な場合はtlrc側の仕様を確認して移す。Termuxはtlrcを無理にビルドせず、従来のtealdeerを`tldr`として利用する。

## Neovim

Pythonのデバッグにはmise管理のdebugpyを使い、アダプターと対象プロジェクトのPythonを分離する。[DAPの設定・導入と確認](neovim-dap.md)を参照する。

Pythonはbasedpyrightで型解析・補完・定義ジャンプ、Ruffでlint・import整理・整形を行う。[Pythonの移行と確認手順](python-lsp.md)を参照する。

LSP・整形・プラグインの導入担当、Masonからmiseへの移行条件、環境別の確認範囲は[Neovim依存一覧](neovim-dependencies.md)を参照する。管理ソースからMason依存を除去済みで、移行用の切替指定は不要。設定適用後の通常起動も利用者が確認済みで、既存のMasonデータは保持している。

## Yazi

提供元・使用箇所・固定候補・実機確認の記録は[Yazi依存一覧](yazi-dependencies.md)を参照する。管理ソースに取得定義がないことと、実端末で未導入であることは区別する。

`init.lua`の追加依存は`git`・`full-border`・`bunny-private`。読み込みに失敗した場合はプラグイン名だけをログへ通知して続行する。欠落と読み込み中の不具合は同じ通知になるため、導入済みなのに通知される場合は互換性を確認する。読み込み後の`setup`失敗は省略しない。

`keymap.toml`も`smart-enter`・`toggle-pane`・`bunny`・`chmod`を参照する。これらは自動導入しておらず、未導入のキー操作は利用できない。fzf・zoxideのキー操作にも対応する実行ファイルが必要になる。キー設定はDF-10でTOML 1.0互換の記法へ修正したが、追加プラグインの導入やキー操作の動作保証とは別である。

公開プラグイン6件とflavor 2件は`home/dot_config/yazi/package.toml`でrevisionを固定する。`ya`と`yazi`は26.9.1へそろえる。既存環境では、manifestの適用前に利用者が既存のpackage.tomlを退避し、個人用の依存との統合を確認する。既存manifestを無条件に上書きしたり、私的な取得元を共有ソースへ取り込んだりしない。[Yazi公式CLIドキュメント](https://yazi-rs.github.io/docs/cli/)

```shell
ya --version
yazi --version
# 共有manifestを確認・配置した後、公開依存を復元する。
ya pkg install
```

installは利用者が選択して実行する操作で、通信とプラグイン・flavorの配置を伴う。chezmoiの適用後スクリプトやテストから自動実行しない。manifestだけをchezmoiで管理し、本体ディレクトリは除外する。新しい依存やrevisionの変更は共有ソースのPRで行う。

`bunny-private`は利用者の任意設定。必要な場合だけbunny本体を準備し、`~/.config/yazi/plugins/bunny-private.yazi/main.lua`をローカルで用意する。既存の私的設定を調査・公開せず、Gitにも追加しない。不要なら未配置のままでよい。

## tmuxの補助コマンド

`tmux-session-manager`・`tmux-move-window`・`tmux-ghq`は、このリポジトリでは実装も導入元の指定もない。提供元を推測して導入しない。利用者が既存の提供元を確認し、必要なものだけPATHへ準備する。

各コマンドがテンプレート展開時のPATHにある場合だけ、順にprefix+m・prefix+M・prefix+wを定義する。コマンドは展開時には実行しない。後から導入した場合は再展開が必要で、実際の適用は別途行う。コマンドがない場合は、そのキーをこの設定で上書きしない。

既存サーバーで設定を再読込しても、以前のキーバインドは自動で消えない。任意コマンドを削除した場合の確認は、新しいサーバーで行うか、既存バインドを利用者が個別に見直す。

## textlint

Node.js・npmと設定ファイルの展開後に、利用者が次を実行する。依存は管理対象のlockfileに従う。

```shell
cd "$HOME/.local/share/textlint-ja"
npm ci
textlint-ja /path/to/document.md
```

## 残る実機確認

Termuxの基礎導入、tmux操作、YaziのPNG・PDF・SVGプレビューと一部のプラグイン・flavorは利用者が確認済み。[実機チェックリスト](../testing/termux-checklist.md#結果の記録欄)と[Yaziの結果](yazi-dependencies.md#次の作業と確認順序)を参照する。LuaRocksのLua 5.1向けビルド、tmux補助コマンド、未確認のプラグイン操作・環境は別途確認する。隔離テストの成功を、パッケージの導入成功や実アプリの互換性保証として扱わない。

## Termuxでの導入と実機確認

APT/dpkg方式のTermuxを対象とする。Pacman方式、rootでのpkg操作、他のLinuxディストリビューションは導入対象にしない。Ubuntuゲストの判定を先に行うため、prootへTermuxのPREFIXが引き継がれていてもUbuntuの導入処理を使う。Termux側のPREFIXやパッケージ管理ツールが確認できない場合は停止する。

### 導入対象と不足分の判定

基礎パッケージに加え、Proton Pass CLIとpkg対応の開発ツールを導入する。対象一覧は`bootstrap/bootstrap-tools.sh`の`TERMUX_PACKAGES`で管理する。`make bootstrap-tools`も同じ処理を実行する。配置先はTermuxのパッケージに従う。

公式の[chezmoi](https://github.com/termux/termux-packages/blob/master/packages/chezmoi/build.sh)・[age](https://github.com/termux/termux-packages/blob/master/packages/age/build.sh)・[mise](https://github.com/termux/termux-packages/blob/master/packages/mise/build.sh)のビルド定義と、[OpenSSLコマンドのサブパッケージ](https://github.com/termux/termux-packages/blob/master/packages/openssl/openssl-tool.subpackage.sh)を確認している。ただし、端末で選択しているミラーにすべての候補があるかは実機で確認する。

導入済みかどうかはローカルのdpkg情報で判断する。不足がある場合だけpkgで一覧を更新し、不足分を導入する。一覧更新はスクリプト内では1回にまとめ、pkg upgradeは実行しない。導入失敗や導入後のパッケージ確認失敗は異常終了とし、Linux向けバイナリの取得へは切り替えない。依存解決による既存パッケージの更新まで禁止するものではない。

Termux本体では、pkgの導入後に `editprompt` がPATHにあるかを確認する。見つからない場合は、Termuxで動作確認済みの2.1.0をnpmで `~/.local` に導入する。確認だけなら `bash bootstrap/bootstrap-tools.sh --check` を使う。tmuxのAlt+qでNeovimが開き、既存の編集ペインがあればそこへ戻る。`--always-copy` でAndroidのクリップボードも使うには、Termux:APIと `termux-clipboard-set` が必要になる。Proot Ubuntuでは従来どおりmiseで導入する。Termuxのtmuxから使う場合は、[Proot Ubuntu側の編集ペインを開く手順](neovim-dependencies.md#editprompt-proot-tmux)を参照する。

### 実機での確認手順

利用者はTermux端末上で、次の順に確認する。以下は実機での操作手順であり、自動テストでは実行しない。

1. リポジトリ内で`bash bootstrap/bootstrap-tools.sh --check`を実行し、表示された環境と不足を確認する。Ubuntuゲストで実行する場合はTermux本体と混同しない。
2. 導入対象を確認し、通常ユーザーで`bash bootstrap/bootstrap-tools.sh --install`を実行する。ミラーやパッケージが原因で失敗した場合は、その問題を解決してから再実行する。Linux用インストーラーで置き換えない。
3. 次のコマンドで配置とバージョンを確認する。Pythonは3.11以上が必要。再度`--install`を実行し、導入済みパッケージが省かれることも確認する。

```shell
command -v chezmoi age age-keygen python3 make openssl wget flock mise pass-cli codex
pass-cli --version
codex --version
chezmoi --version
age --version
python3 --version
mise --version
```

### pkgへ移すツールとmiseの扱い

Termuxのpkg導入対象は`TERMUX_PACKAGES`で管理し、Ubuntu系と共通の開発CLIもここに含める。追加CLIの環境差は[導入対象の表](#追加cliの導入対象)を参照する。名前が異なるものは次のとおり。その他は原則として同名のパッケージを使う。

| miseの指定 | Termuxのパッケージ |
| --- | --- |
| `biome` / `delta` | `biome2` / `git-delta` |
| `go` / `node` / `lua` | `golang` / `nodejs-lts` / `lua51` |
| `go:golang.org/x/tools/cmd/goimports` / `go:golang.org/x/tools/gopls` | `goimports` / `gopls` |
| `npm:@openai/codex` / `npm:oxlint` / `pipx:ty` | `codex` / `oxlint` / `ty` |
| `cargo:du-dust` / `cargo:navi` / `aqua:walles/moor` | `dust` / `navi` / `moor` |
| `github:tldr-pages/tlrc` | 代わりに既存の`tealdeer`を維持（コマンドはどちらも`tldr`） |
| Proton Pass CLI（mise管理外） | `proton-pass-cli`（コマンドは`pass-cli`） |

導入対象は[Termux公式のパッケージ定義](https://github.com/termux/termux-packages/tree/master/packages)で確認した。選択中のミラーやCPUでの候補は実機で確認する。候補がない場合は異常終了し、Linux向けインストーラーへは切り替えない。

#### 既存のmise設定とPATH

TermuxにはUbuntu用mise設定と導入スクリプトを展開しないため、この処理が同じツールをmiseでも導入することはない。mise本体は今後の環境変数・タスク管理などに利用できる。利用者が別途作成したmise設定や既存のmiseインストールは変更・削除しない。移行済みの環境では`type -a node python3 codex pass-cli`などでPATHを確認し、pkg管理の実行ファイルを使っているか確かめる。導入済みパッケージは自動更新せず、更新はpkg側で行う。

#### 版の違いと対象外ツール

pkg版のバージョンはリポジトリに従い、Ubuntuのmise固定版と同じとは限らない。Lua 5.1のコマンドはlua5.1、Pythonはpkgの提供版を使う。Python 3.13・3.12の併存、LuaRocks、debugpy、lefthookなど、一覧にないツールは基礎導入の対象外。Zsh・fzfも別途準備する。Neovimの追加ツールは下記の専用ターゲットで導入できる。

Homebrewと認証の自動実行は対象外。利用者から、pkg install proton-pass-cli後のbootstrap、PATログイン、保管庫一覧表示、ssh-agent起動の成功報告を受けている。シバン修正後のchezmoi applyも正常終了したとの報告がある。その後、Termux本体で基礎パッケージ・pkg対応開発ツールの導入と共通テストの成功を確認した。[実機チェックリスト](../testing/termux-checklist.md#結果の記録欄)を参照する。

#### Make操作で使うchezmoi

Makefileの既定のchezmoiは`~/.local/bin/chezmoi`であり、Termuxパッケージの配置先とは異なる。後続のMake操作では`CHEZMOI_BIN="$PREFIX/bin/chezmoi"`をコマンド引数に指定する。例えば`make CHEZMOI_BIN="$PREFIX/bin/chezmoi" require`で確認できるが、pass-cli未準備なら失敗する。適用・認証のターゲットは別途確認してから実行する。

### Termuxのフォント自動適用

Termux本体で通常の`chezmoi apply`を実行すると、HackGen35 Console NF Regularを`~/.termux/font.ttf`へ配置して反映する。chezmoiの`termux`フラグがtrueの場合だけ対象とし、proot Ubuntuや他の環境では実行しない。

使用するのは[HackGen公式リリースv2.10.0](https://github.com/yuru7/HackGen/releases/tag/v2.10.0)の`HackGen_NF_v2.10.0.zip`に含まれる`HackGen35ConsoleNF-Regular.ttf`。ZIPとフォント本体のSHA256は、公式配布物を取得して計算し、[導入スクリプト](../../home/.chezmoiscripts/run_after_install-termux-font.py.tmpl)に固定した。配布元が提示したチェックサムではない。最新版への自動追従は行わず、版を更新するときに配布物を再確認してURL・収録名・SHA256を一緒に変更する。

既存bootstrapのPython 3.11以上と、Termux標準の`termux-reload-settings`を使い、追加パッケージは導入しない。Pythonの起動には`$PREFIX/bin/env`を使い、PREFIXが未設定・相対パスなら展開時に停止する。ZIPの取得・展開・検証はPython標準ライブラリで行う。初回やフォント変更時は約24MiBのZIPを取得し、作業用ファイルを`~/.termux/`内へ一時保存する。

#### 適用と確認

Termux本体でリポジトリルートから実行する。通常の適用処理も含むため、表示された差分と対象を確認する。

```shell
command -v python3 termux-reload-settings
make CHEZMOI_BIN="$PREFIX/bin/chezmoi" apply
sha256sum "$HOME/.termux/font.ttf"
```

フォント本体の期待値は`83c32fe20da5e5a8fd3c5624db872811282b6380774436b2011bfc42bba149c1`。続けて、日本語・英数字・プロンプトのNerd Fontアイコンを目視確認する。Termuxの再読み込み方法は[公式スクリプト](https://github.com/termux/termux-tools/blob/master/scripts/termux-reload-settings.in)を参照する。

フォント本体が期待値と一致する場合は、ZIPの取得と差し替えを省き、再読み込みだけを実行する。`run_after_`なので、フォントの削除や変更後も次の適用で再確認する。差分表示だけではフォントの取得・配置・再読み込みを実行しない。

#### 既存フォントの保護と復旧

差し替え前のフォントは`~/.termux/font.ttf.bak.<元ファイルのSHA256>`へ退避する。TermuxのPythonで利用できないハードリンクは使わず、退避先を排他的に新規作成してコピーし、SHA256を確認する。同じ内容のバックアップは再利用し、上書きしない。コピーが失敗した場合は、今回作成した不完全な退避ファイルだけを削除し、元のフォントを維持する。現在のフォントが指定版と一致する場合は、差し替えも退避も不要となる。`.termux`・`font.ttf`・退避先がシンボリックリンクの場合は停止し、リンク先を変更しない。

取得・展開・検証に失敗した場合は現在のフォントを維持し、一時領域を片付けて異常終了する。検証済みのフォントは同じファイルシステム内で一度に差し替える。再読み込みだけが失敗した場合は新しいフォントを残し、次の適用で再読み込みを再試行する。

元へ戻す場合は、出力された退避先を選び、次の`<元ファイルのSHA256>`を実際の値へ置き換えて実行する。

```shell
cp -- "$HOME/.termux/font.ttf.bak.<元ファイルのSHA256>" "$HOME/.termux/font.ttf"
termux-reload-settings
```

復旧後も次の通常適用では指定版へ戻る。フォントのバイナリとバックアップはGitへ追加しない。利用者が修正取り込み後のTermuxで自動ダウンロードと適用の成功を確認した。個々の文字の描画など、報告済みの範囲と残る確認項目は[Termuxチェックリスト](../testing/termux-checklist.md#nerd-fontの自動適用)を参照する。

### Neovim用ツールの一括導入

Termux本体で `make bootstrap-neovim-tools` を実行すると、LSP・フォーマッター・リンターの不足分を導入できる。Termux公式のpkgでLua、Rust、Goなどのツールを用意し、npmでbasedpyright、Bash・Web系LSP、Prettierとprettierdを、Goでgolangci-lint-langserverとsqlsを補う。npm・Go・NimLSPの実行ファイルは `~/.local/bin` から使う。

TypeScriptが未導入の場合や、`~/.local/bin/tsc` が起動できない場合はTypeScript 6を導入する。Termuxで確認したTypeScript 7はAndroid向け実行ファイルを起動できなかった。既に起動できる版や、別の場所にある実行ファイルは置き換えない。

NimLSPは動作確認済みのNim 2.4.2のコミットに合わせてビルドする。取得した一時ソースで、Androidの場合に既存の同期I/Oを使うよう変更する。ほかのNimの版で新規ビルドする場合や既存のNimLSPとNimの版が異なる場合は停止する。Nimを更新した後は対応するソースでの再検証が必要。

導入後はNeovimを開き直し、対象言語で `:LspInfo` と `:ConformInfo`、サンプルファイルの診断と保存時整形を確認する。

導入済み環境での再実行と、隔離HOMEでのNimLSP初回ビルド・配置は確認済み。ツール未導入のTermuxを用意できていないため、このターゲット全体の初回一括導入は保留している。基礎ツールのpkg導入成功とは分けて扱う。

### Batsの導入と更新

Termux本体では `make bootstrap-tools` が不足しているBatsを導入する。導入済みのBatsはそのまま使う。`bash bootstrap/bootstrap-tools.sh --check` でコマンドの有無を確認できる。

更新する場合は、リポジトリルートで `make update-bats` を実行する。取得する版とコミットは `bootstrap/bootstrap-tools.sh` の `BATS_VERSION` と `BATS_COMMIT` で指定する。新しい版に対応するときは、公式リリースで両方の値を確認し、更新後に `TMPDIR="$PREFIX/tmp" make test-smoke` を実行する。

導入時は公式リポジトリから取得する。取得したコミットが指定値と一致した場合にだけ、`~/.local/share/bats-core/` に用意した版別の領域へインストールする。本体と補助スクリプトのシバンを補正し、起動と版を確認した後で `~/.local/bin/bats` を切り替える。明示的な更新では、この場所に手動導入した実行ファイルも置き換える。失敗時は切り替え前のBatsを使い続けられる。以前のbootstrap導入分は残す。別の場所から実行しているBatsは、その導入元で更新する。

### TermuxでのSVGプレビューと変換

Termux本体のYaziは、SVGのプレビューと先読みに組み込みの `magick` を使う。TermuxのImageMagickにはlibrsvgが含まれる。設定を適用した後、新しく起動したYaziで確認用のSVGを選ぶ。

SVGを単体で変換するためにresvgを使う場合は、リポジトリルートで `make update-resvg` を実行する。初回導入にも使える。TermuxのCargoとRustでcrates.ioから指定版をビルドし、`~/.local/bin/resvg` に配置する。

新しい版に対応するときは、[公式リリース](https://github.com/linebender/resvg/releases)とRustの要件を確認し、`bootstrap/bootstrap-tools.sh` の `RESVG_VERSION` を更新する。指定版が入っていればビルドを省く。版とSVGからPNGへの変換を確認してから実行ファイルを切り替えるため、ビルドや変換に失敗しても既存の実行ファイルは残る。別の場所に入れたresvgは、その導入元で更新する。

導入後に `resvg --version` を確認する。

### zenoのSQLite読み込みエラー

利用者はpkg導入後のZsh再起動で、zenoのソケットサーバーが起動せず、SQLite共有ライブラリの読み込みがlibm.so.6不足で失敗したと報告した。Deno用SQLiteライブラリが取得したLinux向け配布物をTermuxで読み込もうとしている。[該当する@db/sqlite 0.12.0の実装](https://github.com/denodrivers/sqlite3/blob/0.12.0/src/ffi.ts)は、DENO_SQLITE_PATHで共有ライブラリを指定できる。

TermuxのZsh設定では、DENO_SQLITE_PATHが空で、PREFIXが絶対パスかつlib/libsqlite3.soが読み取り可能なら、そのファイルを使う。明示済みの指定は変更しない。Ubuntu・prootにはこの設定を追加しない。この環境変数はZshの子プロセスへ引き継がれるため、zeno以外の同ライブラリを使うDeno処理にも適用される。

libsqliteは既存の[Termux版Pythonの依存](https://github.com/termux/termux-packages/blob/master/packages/python/build.sh)に含まれる。追加パッケージの導入や、Denoキャッシュ・zenoの履歴データの削除は行わない。ライブラリが存在しなければ自動指定せず、導入済みパッケージを確認する。

Termuxで一時的に試す場合は、次を実行する。新しいZshでzenoの起動を確認し、exitで元のシェルへ戻る。以下は利用者向けの実機手順であり、自動テストでは実行しない。

```shell
test -r "$PREFIX/lib/libsqlite3.so" && printf 'SQLite library: OK\n'
DENO_SQLITE_PATH="$PREFIX/lib/libsqlite3.so" zsh
```

恒久的な設定は、修正版を取得して.zshrcの差分を確認した後、次のように限定適用する。

```shell
chezmoi apply --include=files --refresh-externals=never "$HOME/.zshrc"
```

新しいZshを起動して確認する。隔離テストでは、子プロセスへのパス引き継ぎ、明示指定の保持、Ubuntu・prootへの影響、ライブラリ不在時の動作を確認した。設定適用後の利用者報告は[zenoの実機記録](../testing/termux-checklist.md#zenoのsqlite読み込み)を参照する。

## 通常適用で導入するもの

管理ファイルを展開した後、対象環境の`home/.chezmoiscripts/`を実行する。いずれも`run_after_`であり、適用ごとに導入状況を確認する。

| スクリプト| 処理内容 |
| --- | --- |
| `run_after_install-apt.sh.tmpl` | 不足パッケージがある場合に確認し、一覧更新後に`--no-upgrade`で不足分を導入 |
| `run_after_install-brew.sh` | Homebrewの導入を確認し、`~/.Brewfile`の不足依存を`--no-upgrade`で導入 |
| `run_after_install-mise.sh` | `~/.config/mise/config.toml`に従い不足ツールを`mise install`で導入。Codex・Oxlint・TypeScript・TideFTPの起動と、Rust・LuaRocks・nimlspの補助依存も確認 |
| `run_after_install-termux-font.py.tmpl` | Termux限定。HackGen35 Console NF Regularの固定版を検証し、既存フォントを退避して配置・再読み込み |
| `run_after_install-termux-tideftp.py.tmpl` | Termux限定。配置済みの`install-termux-tideftp`で公式タグを検証・ビルドし、旧版を退避して配置 |

環境ごとのAPT・Homebrew・miseの対象は[環境別制御の期待値](../testing/environment-matrix.md#導入対象の期待値)を参照する。

Termux本体では、通常の適用時にフォントのダウンロードから反映までを自動実行する。導入済みならダウンロードを省く。既存フォントの退避と復旧方法は[フォントの自動適用](dependencies.md#termuxのフォント自動適用)を参照する。

Ubuntu系4環境のTideFTP導入・パスワード保存・更新は[共通手順](tideftp.md)、Termuxは[専用手順](tideftp-termux.md)を参照する。

不足導入を辞退した場合は次回の適用で再確認する。確認入力の取得失敗や導入失敗はエラーとして終了し、再適用で再試行できる。

miseの不足確認は、導入前と導入後の両方で終了コードと標準エラーを確認する。`mise ls --missing --no-header`は、未解決ツールを一覧から除き、警告だけで正常終了する場合がある。終了コードが非0、または標準エラーに出力がある場合は、診断内容を表示して停止する。警告文の文字列には依存せず、通常の通知であっても標準エラーに出力された場合は停止する。不足確認の失敗時には、以降の導入・起動確認・補助ツール処理へ進まない。タイムアウト自体を解消する処理や自動リトライは追加していない。

通常適用では既存ツールの一括更新を行わない。更新は[更新方針](tool-version-policy.md#日常の更新操作)に従い、対象を指定する。

`home/.chezmoiexternal.toml.tmpl`は、次のGitリポジトリの取得・更新も定義する。Zshプラグインとtpmの更新間隔は168時間。

| ツール名 | ルートパス | 概要 |
| --------------- | --------------- | --------------- |
| `powerlevel10k` | `~/.zsh/plugin/plugins/` | `zsh`の外観をカスタマイズする。 |
| `fast-syntax-highlighting` | `~/.zsh/plugin/plugins/` | `zsh`上でシンタックスハイライトを適用するプラグイン |
| `zsh-autosuggestions` | `~/.zsh/plugin/plugins/` | `zsh`上で履歴から候補を表示するプラグイン |
| `zsh-completions` | `~/.zsh/plugin/plugins/` | `zsh`上で入力補完を行うプラグイン |
| `fzf` | `~/.zsh/plugin/plugins/fzf/` | Gitソースの取得。実行ファイルの導入処理はこのexternals定義に含まれない |
| `zeno.zsh` | `~/.zsh/plugin/plugins/` | キーワードに対して定義したスニペットを展開するプラグイン(`fzf`と`deno`に依存) |
| `tpm` | `~/.config/tmux/plugins/` | `tmux`のプラグインマネージャー |
| `natural-japanese` | `~/.local/share/agent-skills/natural-japanese/` | 外部スキル。`~/.agents/skills/natural-japanese`から参照 |

外部スキルの確認・更新は[外部スキルと文章チェック](#外部スキルと文章チェック)を参照する。

## Mermaidの描画

VitePressサイトでは、リポジトリの開発依存に固定したMermaid 13.0.0をブラウザへ配信する。サイトの描画はmmdcやブラウザの別途導入を必要としない。ヘッダー検索・階層一覧と合わせた仕様は[文書サイトの案内](../README.md#図・検索・文書一覧)を参照する。以下は、サイトとは別にCLIから画像を作成する手順である。

Ubuntu系のmise一覧にMermaid CLIを含める。パッケージ名は`@mermaid-js/mermaid-cli`、実行コマンドは`mmdc`。導入は通常のmise処理に従い、設定の追加だけで実インストール済みとは扱わない。CLIの導入時には依存するブラウザの取得が発生する場合がある。

### CLI導入後の確認（2026-12-04）

利用者は通常適用でバージョン一覧の取得が3秒でタイムアウトした後、手動の`mise install npm:@mermaid-js/mermaid-cli`で導入した。タイムアウトの原因は未特定で、自動導入の安定性を確認済みとは扱わない。

2026-12-05の隔離調査では、mise 2026.11.12と通信しないダミーnpmを使い、応答を3.3秒遅らせると`mise ls --missing --no-header`が約3秒で同じ警告を出し、終了コード0・空の一覧を返した。JSON出力も空のオブジェクトになった。`fetch_remote_versions_timeout`を15秒へ設定しても一覧確認の3秒制限は変わらず、同じ遅延の`mise latest npm:@mermaid-js/mermaid-cli`は約14秒で解決した。当時の実通信が遅れた原因と、導入前後のどちらの確認で発生したかは未特定。後続の修正では、[不足確認の診断を検出して停止](#通常適用で導入するもの)するようにし、未解決を「不足なし」と扱わない。

Linux ARM64の作業環境でMermaid CLI 12.2.0、同梱依存のMermaid 12.4.0、既存のFirefox 161.0を使って次を確認した。追加のパッケージ・ブラウザ取得、既存プロファイルの利用、通常設定の変更は行っていない。

| 対象 | 結果と範囲 |
| --- | --- |
| 既定のmmdc | 必要なchrome-headless-shell 158.0.8127.88がなく停止。CLIの導入成功とブラウザの準備は別 |
| Firefoxを指定したmmdc | README、文書案内、初期構築、Proton Passの3図、Neovim保存復旧の計7図を、SVG・PNGそれぞれ7件生成 |
| 生成物 | SVGのXML解析が成功。全7図のPNGで日本語ラベル、枠、矢印、端の欠けがないことを目視確認 |
| 既存md-render.nvim | 通常設定を読み込まない隔離Neovim 0.12.7で、脅威モデルのPNG生成とキャッシュ再利用が成功。一時PATH内のmmdcでFirefox設定を渡した結果 |
| Chafa | 生成PNGから文字描画は成功。ただし今回のモノクロ文字表示ではラベルを読み取りにくく、PNG・SVGの表示と同じ可読性とは扱わない |
| 実端末のインライン画像 | 未確認。検証用のheadless NeovimではKitty画像プロトコルを検出していない |

Firefoxの指定にはmmdcの`-p`を使う。検証で指定した主要項目は次のとおり。`executablePath`はこの環境のTermux版Firefoxで、他環境では実際の配置先を指定する。

```json
{
  "browser": "firefox",
  "headless": true,
  "executablePath": "/data/data/com.termux/files/usr/bin/firefox"
}
```

検証ではさらに専用の一時userDataDirと、外部HTTPアクセスをローカルプロキシへ向けて抑止する設定を使った。生成物・ログ・プロファイルは一時領域だけに置き、実際の認証情報・閲覧履歴は使っていない。

```shell
# 自分のpuppeteer設定ファイルと、抜き出したMermaidソースを指定する。
mmdc -p /path/to/puppeteer-firefox.json -i diagram.mmd -o diagram.png
chafa diagram.png
```

Neovimの既存md-render.nvimはMermaid描画にmmdcを使う。プラグインの実装ではmmdcがない場合にnpx経由の自動取得を試みるため、事前に導入状況を確認する。今回の一時PATHによるバックエンド検証を、通常の`<Space>mp`・`<Space>mt`による表示成功とは扱わない。後続の実機結果と対応方針は次節に記録する。

### 実端末での確認と表示方針（2026-12-05）

利用者はTermuxアプリ上で、tmux内外の画像表示を確認した。生成したPNGをAndroid側へコピーすると、画像と文字を正常に確認できた。Yaziのプレビューでは図形の辺がコロン・キャレット・大文字のT、矢印やラベルが英数字と記号で表示された。tmux内外で結果に変化はなく、tmuxの`allow-passthrough`は`on`だった。

Neovimは次の環境変数を指定して起動した。利用者はNeovim内でmmdcの実行パスと両変数の値を確認したが、`require("md-render.image").supports_kitty()`は`false`で、`<Space>mp`・`<Space>mt`でもMermaidはソースのまま表示された。導入済みmd-render.nvimの実装は、この判定が`false`の場合に画像表示処理を行わない。環境変数の確認成功を、通常のプレビューでの画像生成・表示成功とは扱わない。

```shell
PUPPETEER_BROWSER=firefox \
PUPPETEER_EXECUTABLE_PATH=/data/data/com.termux/files/usr/bin/firefox \
nvim docs/setup/proton-pass.md
```

Yaziの表示については、一時HOME・一時設定・疑似端末と既存の生成PNGだけで追加調査した。通常の設定・プラグインは使わず、追加の導入や通信は行っていない。

| 対象 | 観測結果と判断の範囲 |
| --- | --- |
| 公開Yazi設定 | PNGの描画方式を強制する指定はない。Termux限定のImageMagick指定はSVG用で、今回のPNGには適用されない |
| Ubuntu版Yazi 26.9.1 | tmux関連変数を継承した場合と除いた場合の両方で、Chafaを`-f symbols --probe off --passthrough none`などの引数で呼び出した。疑似端末は実端末からの応答を再現しない |
| プレビューの縮小 | 120列×40行の疑似端末では`--view-size 44x38`が渡り、1350×180ピクセルのPNGが44列×3行の文字描画になった |
| Ubuntu版・Termux版Chafa 1.18.3 | 同じPNGと引数で、ほぼ同じ英数字・記号の描画を生成した。色指定のANSI制御列を除くと、未処理のESC文字は残らなかった |
| 原因の判断 | 利用者が報告した文字の特徴はChafaの文字描画と整合する。PNGの破損ではなく、文字描画への変換と縮小による可読性の限界と判断した。実端末の出力データそのものは未採取 |

利用者の方針として、Termuxアプリ上のTermux本体とproot Ubuntuでは、Kitty画像プロトコルによるインライン表示への対応を目指さない。Mermaid図の内容は生成した画像をAndroid側の画像ビューアで確認し、Yaziの文字描画は概形の確認にとどめる。端末識別用の環境変数を偽装したり、画像プロトコルを強制したりする設定は追加しない。他の端末・環境での表示可否は今回の結果から一般化しない。

## 外部スキルと文章チェック

natural-japaneseの更新には専用コマンドを使う。`check`もGit fetchによる通信を行い、`update`は未コミット変更がある場合に停止する。

```shell
update-agent-skills list
update-agent-skills check natural-japanese
update-agent-skills update natural-japanese
```

natural-japaneseの文章確認には、スクリプト内の依存宣言を扱う`uv run`を使う。`python3`で直接実行すると、宣言された依存が利用できない場合がある。既存キャッシュだけで実行する場合は、リポジトリのルートで次を実行する。依存がキャッシュにない場合は停止するため、必要な取得は通信・パッケージ操作の承認後に行う。

```shell
uv run --offline --no-python-downloads --no-project "$HOME/.agents/skills/natural-japanese/scripts/lint.py" --json README.md
uv run --offline --no-python-downloads --no-project "$HOME/.agents/skills/natural-japanese/scripts/calques.py" --json README.md
```

`textlint-ja`は`~/.local/share/textlint-ja/node_modules/.bin/textlint`を使用する。設定とnpm依存定義は管理しているが、node_modulesの自動導入処理はない。Node.js・npmを用意し、初回は展開先の`~/.local/share/textlint-ja`で`npm ci`を実行する。

```shell
textlint-ja README.md
```

### Codex用Ponytailの導入

ネイティブTermuxでは、このdotfilesのルートで `make install-ponytail` を実行する。Ubuntu系（Prootを含む）では `mise run codex:install-ponytail` から同じ処理を呼び出せる。Python 3.11以上、Git、Node.js、プラグインに対応したCodex CLIが必要。Ubuntu系のCodexとNode.jsは既存のmise設定で管理する。

初回は[ローカルのカタログ](../../bootstrap/ponytail/.agents/plugins/marketplace.json)を登録し、Codex CLIがGitHubからPonytail 5.4.0の固定コミットを取得する。カタログの登録後も、このdotfilesの作業コピーは同じ場所に置く。導入後はCodexの `/hooks` でコマンドを確認し、信頼するフックを選ぶ。新しいスレッドの `/skills` でPonytailのスキルを確認できる。

公式マーケットプレイスから手動導入した場合も、取得元とコミットが一致し、作業ツリーがクリーンでプラグインが有効なら再取得を省く。既存の版や登録元が異なる場合、または利用者が無効にしている場合は停止する。通常のchezmoi適用や一括更新からは呼び出さない。版を変更するときはカタログのコミットとフックの変更内容を確認する。

#### Codexで信頼するフック

新規導入したPonytail 5.4.0では、Codexの `/hooks` で `ponytail@ponytail` の3件を個別に確認する。信頼すると、各イベントの発生時に、表のスクリプトがNode.jsで自動実行される。表示されたファイル名が[固定コミットのフック定義](https://github.com/DietrichGebert/ponytail/blob/c01848810e995f356b91dfcf5d1d24fa8c5dda67/hooks/claude-codex-hooks.json)と一致することを確かめ、利用する機能だけを信頼する。

| イベント | 実行ファイル | 信頼すると行うこと |
| --- | --- | --- |
| `SessionStart` | `hooks/ponytail-activate.js` | 開始・再開・クリア・文脈圧縮時にモードを決め、その規則をCodexに渡す。有効なモードをプラグインのデータ領域に記録する。設定に応じて作業リポジトリを調べ、コードの案内も添える。 |
| `UserPromptSubmit` | `hooks/ponytail-mode-tracker.js` | 送信したプロンプトを読み、レベル変更や停止の指示に応じてモードを更新する。既定レベルを指定した場合は、その設定も保存する。 |
| `SubagentStart` | `hooks/ponytail-subagent.js` | サブエージェントの起動時に現在のモードを読み、有効なら同じ規則を渡す。 |

導入コマンドはフックを自動で信頼しない。TermuxとProotで信頼状態は個別に管理し、版を更新したときはコマンドと呼び出し先を再確認する。

### 入門向けの図解

[eli5](../../home/dot_agents/skills/eli5/SKILL.md)は、予備知識のない読者に概念や実装の全体像を伝えるための共通Skill。適用後は `~/.agents/skills/eli5/SKILL.md` から利用できる。パッケージの追加は不要。

一時HTMLの保存先はSkillの出力手順を参照する。整理するときは[一時領域の棚卸し](../development-directory/linux.md#tmp-inventory)を参照する。生成物はGit管理外に置き、長期保存する調査結果は、対象バージョン、出典、確認できた範囲を添えてMarkdownにまとめる。

2027-01-01、ネイティブTermux（HEAD `aea02ff`）で `eli5` を呼び出し、Termux入門の図解HTMLを生成した。外部リソースへの参照がないことを確認した。利用者は `preview-html ~/tmp/work-logs/dotfiles/termux-basics-0u5qqy2u.html` が表示したURLをAndroid版Microsoft Edgeに入力し、図解を閲覧できた。

### 複雑な処理の図解

[visual-explainer v0.16.0](https://github.com/nicobailon/visual-explainer/releases/tag/v0.16.0)（コミット `147ecdc8c5a096f1ddd6319db8be9ee7f6ee9821`）をProot Ubuntuで試験した。公式リポジトリの `plugins/visual-explainer` を試験用Git作業ディレクトリの `.agents/skills/visual-explainer/` に置いた。隔離したCodexのローカルSkill一覧で `visual-explainer:visual-explainer` を確認した。

開発ディレクトリ規約を題材に、既存のNode.jsで `kit/render.mjs` を使って図2点のHTMLを生成した。描画後に外部フォントの参照を除き、通信を遮断したFirefoxで390pxと1280pxの表示を確認した。HTMLと中間ファイルは `~/tmp/work-logs/dotfiles/` 配下に置いた。

試験では描画ツール内蔵のブラウザ確認を省き、既存のFirefoxで表示を確認した。利用者はAndroid版Microsoft Edgeでも閲覧を確認した。

#### 固定版の配置と更新

試験済みの版を `~/.local/share/agent-skills/visual-explainer/` に置き、[chezmoiのリンク](../../home/dot_agents/skills/symlink_visual-explainer.tmpl)から `~/.agents/skills/visual-explainer` として参照する。本体がない環境ではリンクの展開を省く。Proot Ubuntuでは、試験用ディレクトリの外からCodexが共有Skillを検出することを確認した。

2027-01-01、Proot Ubuntu 26.04.1 LTS（ARM64、HEAD `0ce02f4`）で、引き継ぎ後の新規Codexセッションに `visual-explainer` が表示された。共有リンクは上記の配置先を指し、参照先の `SKILL.md` に記載されたバージョンは `0.16.0` だった。同じセッションの対話画面で、利用者は `/skills` から `$visual-explainer:visual-explainer` を選択し、入力欄に挿入できることを手動で確認した。

2027-01-01、ネイティブTermux（HEAD `aea02ff`）に同じ固定版を配置した。TermuxのNode.jsで図を含むHTMLを生成し、利用者はCodexの対話画面で `/skills` から `visual-explainer` を選び、プロンプトに挿入できることを確認した。利用者はTermuxで `preview-html ~/tmp/work-logs/dotfiles/dev-paths-i6ozskn0.html` を実行した。表示されたURLをAndroid版Microsoft Edgeに入力し、開発ディレクトリの図解を閲覧できた。利用者はネイティブTermuxで `preview-html` のZsh補完が動作することも確認した。

初回の取得は、承認後にCodexの `skill-installer` で上記コミットの `plugins/visual-explainer` を取得する。更新時は別の場所に候補版を取得し、Skillの指示やレンダラーの差分と出力を確認する。既存の版を差し替えるのは確認と承認の後に行う。`update-agent-skills` の自動更新対象には登録しない。

予備知識のない人向けの概要は `eli5`、処理の流れや設計判断を詳しく説明する図は `visual-explainer` を使う。依頼時に `~/tmp/work-logs/<プロジェクト名>/` の保存先を明示する。外部通信なしで閲覧する場合は、生成後のHTMLから外部フォントなどの参照を除き、下記のコマンドで開く。

### Androidブラウザでのプレビュー

chezmoiで適用した後、Proot Ubuntuのシェルで[preview-html](../../home/dot_local/bin/executable_preview-html) に閲覧するHTML・画像・PDFを指定する。Python 3の標準ライブラリで動作する。

```bash
preview-html ~/tmp/work-logs/dotfiles/visual-explainer-v0.16.0/development-paths.html
```

Zshで `preview-html ` に続けてTabを押すと、ディレクトリをたどりながらHTML（`.html`・`.htm`）、PNG、JPEG、GIF、WebP、SVG、PDFを選べる。画像やPDFは単体でもプレビューできる。

コマンドが表示したURLをAndroidのブラウザに入力するか、Termux本体の別セッションで `termux-open-url` に渡す。HTMLと同じ場所に同名の `-390.png` や `-1280.png` があれば、それぞれのURLも表示する。IPアドレスは `127.0.0.1` に限定し、空いているポートを使用する。確認を終えたらProot側で `Ctrl+C` を押す。

試験のHTMLとPNGは、利用者がAndroid版Microsoft Edgeで確認した。URLの直接入力とTermux本体の `termux-open-url` の両方で閲覧できた。

2026-12-30、Proot Ubuntuの作業ツリー（HEAD `9ec9cae`、未コミット変更あり）で再開した検証では、利用者がCodexの `/skills` から `visual-explainer` を選択できることを確認した。同じ対話でこのSkillを呼び出し、開発ディレクトリの図解を `~/tmp/work-logs/dotfiles/dev-directory-map.WwZkIJ/dev-directory-map.html` に生成した。CodexはHTMLに外部リソースへの参照がないことを確認した。利用者はProot側の `preview-html` が表示したURLをAndroid版Microsoft Edgeで開き、正常に表示されることを目視で確認した。

### opensrcで外部ソースを調べる

Ubuntu系では `npm:opensrc` をmiseで管理する。既存のnpmツールと同様、公開から3日間保留して最新版を選ぶ。Proot Ubuntuでも、既存のnpm CLI設定で導入する。通常導入・再適用と更新後には `opensrc --version` を確認する。[miseの更新方針](tool-version-policy.md#proot版ubuntuのnpm導入と起動確認)

`opensrc path <パッケージ名>@<バージョン>` は、取得済みならキャッシュ内のパスを返す。キャッシュにない場合は外部から取得する。保存先は `OPENSRC_HOME` で指定し、取得済みの一覧は `opensrc list` で確認する。調査結果を残すときは、パッケージの版、上流コミット、参照したファイルをMarkdownに記録する。[opensrcのCLI手順](https://github.com/vercel-labs/opensrc/blob/main/packages/opensrc/README.md)

2027-01-01、Proot Ubuntu 26.04.1 LTS（ARM64、Node.js 26.15.1、HEAD `0ce02f4`、文書と共通スキルに未コミット変更あり）で `opensrc 0.7.3` を試験した。npmアーカイブはレジストリのSHA-512、同梱の `opensrc-linux-arm64` は公式リリースのSHA-256と一致した。`npm install --offline --ignore-scripts` で一時領域に導入し、`opensrc --version` が `0.7.3` を返した。[npmの固定版](https://www.npmjs.com/package/opensrc/v/0.7.3)・[公式リリース](https://github.com/vercel-labs/opensrc/releases/tag/v0.7.3)

試験では `OPENSRC_HOME` を同じ一時領域内に指定した。`opensrc path kleur@4.1.5` で取得した全25ファイルは、上流タグ `v4.1.5` が指すコミット `fa3454483899ddab550d08c18c028e6db1aab0e5` のアーカイブと一致した。ソケット作成を禁止した状態でも、同じ `path` が保存先を返し、`opensrc list` に `kleur@4.1.5` が表示された。[kleurの上流タグ](https://github.com/lukeed/kleur/tree/v4.1.5)

同日、Proot Ubuntuの実環境でmise設定と `update_apps` を限定適用し、mise 2026.12.15で `npm:opensrc` だけを導入した。`MISE_AUTO_INSTALL=0` で `opensrc --version` が `0.7.3` を返し、miseの管理下にある実行ファイルが選ばれた。Proot専用のnpm CLI設定を外した隔離HOMEでも、miseの既定バックエンドで同じ版を導入して起動できた。Ubuntuのネイティブ・WSL・QEMUでの設定は隔離展開で確認した。

2027-01-01、ネイティブTermux（HEAD `aea02ff`）のNode.js v24.24.0で、OSは `android`、CPUは `arm64` と確認した。公式リリースとnpmアーカイブのどちらにも、インストーラーが探す `opensrc-android-arm64` はなかった。npm版の起動スクリプトも `android` をサポートしていない。[公式リリース v0.7.3](https://github.com/vercel-labs/opensrc/releases/tag/v0.7.3)・[npm版 0.7.3](https://www.npmjs.com/package/opensrc/v/0.7.3)

Android arm64への対応を確認できるまで、ネイティブTermuxへの導入は保留する。今回の調査は配布物とスクリプトの確認までで、導入・起動試験は未実施。Termux専用パッケージの有無とソースからのビルド可否は未確認。
