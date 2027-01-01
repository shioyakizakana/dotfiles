# Termux実機確認の手順と記録

DF-04・DF-09の実機確認は、基礎ツール、Git hooks、共通テスト、アプリの順に分ける。以下のチェックリスト全体の完了報告は受けていない。Termux本体とproot Ubuntuの結果を別々に記録する。

prootでのProton Pass認証・補完・鍵キャッシュについては、別途[利用者の実機成功報告](../setup/proton-pass.md#現在の状態)がある。下記の基礎導入・Git hooks・アプリ確認の結果欄とは分けて扱う。

ネイティブTermuxのUSB・SFTP・rcloneの手動設定と一般ファイル往復は、[USB検証記録](termux-usb-storage.md)へ整理した。2026-12-26に同一端末で[USB経由のダミーバックアップ復元](termux-usb-recovery.md)に成功した。USB設定の自動展開は未実装である。

## 確認前の条件

- APT/dpkg方式のTermuxを使う。通常ユーザーで操作し、作業コピーはTermuxのホーム配下に置く。共有ストレージでの実行属性やリンクの制約を避ける。
- 作業内容と未コミット変更を確認する。認証情報・環境変数全体・秘密鍵・復号済み設定は表示しない。
- 基礎導入は[既存の導入手順](../setup/dependencies.md#termuxでの導入と実機確認)、hookの準備は[Git hooksの手順](git-hooks.md)に従う。導入操作は利用者が選択して実施する。

## 1. 環境と基礎ツール

Termux本体でリポジトリルートから実行する。`--check`は導入や認証を行わない。

```shell
uname -sm
dpkg --print-architecture
git rev-parse HEAD
bash bootstrap/bootstrap-tools.sh --check
command -v bash git chezmoi age python3 make openssl wget flock mise
python3 --version
chezmoi --version
```

Termuxと判定され、Pythonが3.11以上で、必要な実行ファイルがTermux用に準備されていることを確認する。不足があれば導入手順へ戻る。`[--] pkg:名前`は未導入を示す。Proton Pass CLIとpkg対応開発ツールもbootstrapの導入対象だが、認証は今回の確認に含めず、以降のテストにも実認証は不要。

proot Ubuntuを確認する場合はゲスト内で別途実行し、Ubuntuと判定されることを確認する。Termuxの実行ファイルや生成hookをゲストのものと共用しない。

## 2. Git hooks

lefthook 2.2.2と検証ツールを準備する。生成hookのシバン補正が必要な場合は既存手順に従う。次のコマンドを実行し、終了状態と失敗した処理を記録する。

```shell
lefthook version
lefthook validate
lefthook run pre-commit
lefthook run pre-push --force </dev/null
```

空stageのpre-commitが成功しても、変更したソースの静的検証を実施したことにはならない。上記のpre-push手動実行はGitの入力がないため`make test`を実行し、時間がかかる。通常のpushで文書だけの場合に全テストを省く条件は[Git hooksの説明](git-hooks.md#文書変更だけのpush)を参照する。`--force`はこのジョブを実行させる指定で、Gitの強制pushではない。

上記はlefthookの直接起動であり、Gitが生成hookを起動した証拠とは分ける。次回の通常のcommit・pushでhookが動くことを確認し、対応するPR番号と結果を記録する。確認のためだけに空コミットやpushは行わない。

## 3. 共通テスト

pre-pushで`make test`が実行済みなら、`make lint`で残る静的検証を行い、テスト結果を再利用する。テストが未実行なら[必要なツール](checks.md)を確認してから`make check`を実行する。依存不足をテストのskipや成功として処理しない。

合格条件は静的検証・unittest・Batsの成功。任意skipはYazi実起動の1件だけで、識別子と理由を記録する。ホストLinuxでの成功とTermuxでの成功は別に記録する。失敗時は、秘密情報を除いた失敗テスト名・終了状態・ツールの版だけを共有する。

## 4. 設定・アプリの確認

ここからは、対象の設定がすでに適用された環境での確認となる。設定適用が必要なら、内容と対象を確認して別途実施する。共通テストのために`chezmoi apply`や認証処理を実行しない。

| 対象 | 確認する動作 | 不足・失敗時の扱い |
| --- | --- | --- |
| Bash・Zsh | 起動、新しいシェルでのPATH・共通エイリアス、再読み込み | 設定の読み込み失敗と任意ツール不足を分ける |
| tmux | 新規ペインでTermuxのZshを起動、補助キーの動作 | Ubuntu固定パスを使っていないか確認する。Zsh未導入の既定動作と区別する |
| Yazi | 起動、移動、終了、導入済みプラグインのキー操作 | 未導入プラグインの操作は未確認と記録し、成功扱いしない |
| プレビュー | 秘密情報を含まないサンプル画像・PDFなどの表示 | chafa・resvgなどの不足と、端末の描画対応を分ける。miseへのchafa追加は自動で行わない |

### zenoのSQLite読み込み

利用者は設定適用後にzenoのソケット不具合が再発していないと報告した。展開済みの共通PATH設定はソースと一致し、隔離環境でBash・ZshのPATH回帰テスト5件が成功した。実SQLiteの読み込みを単独で再検証した記録はない。対象コミットは未記録。[当時の報告](https://github.com/shioyakizakana/dotfiles/blob/09101ae586bfc7aa5be8c46807ec94cf47458670/docs/CODEX_TERMUX_HANDOFF.md?plain=1#L40)

### zeno・fzfのスニペット展開と補完

利用者から、Proot UbuntuとTermuxネイティブの両環境でzenoによるスニペット展開が正常に動作したと報告を受けた。`.zshrc`末尾にfzfの二重ロード防止とキーバインド診断を追加した後、環境へ適用し、fzfによるzenoのファジー補完も両環境で正常に動作したと報告を受けた。

| 確認環境 | スニペット展開 | 二重ロード防止の適用後のファジー補完 |
| --- | --- | --- |
| Proot Ubuntu | 利用者確認済み | 利用者確認済み |
| Termuxネイティブ | 利用者確認済み | 利用者確認済み |

Codexの隔離テストでは、両環境のフラグで`.zshrc`を展開し、fzf初期化済みの場合のキー保持、未初期化時の旧設定の読み込み、旧設定の欠落、診断出力の有効・無効を確認した。実プラグインと実サービスは使わず、旧設定はキーを書き換えるダミーに置き換えた。実際の展開と補完の成功は上記の利用者報告に基づき、自動テストの結果とは区別する。

読み込み条件と診断コマンドは[共通シェルの仕様](../setup/dependencies.md#zenofzfの診断)を参照する。

### Nerd Fontの自動適用

自動適用の対象はHackGen35 Console NF Regular v2.10.0。[導入・復旧手順](../setup/dependencies.md#termuxのフォント自動適用)に沿ってTermux本体で確認する。

- 通常適用が成功し、`~/.termux/font.ttf`のSHA256が手順書の期待値と一致する。
- フォントが差し替わった場合に、元のフォントの退避先が表示され、そのファイルが残る。
- 再適用ではZIPの取得表示が出ず、再読み込みが成功する。
- 日本語・英数字・プロンプトのNerd Fontアイコンが正しく表示される。tmuxやNeovimで使う文字も確認する。

2026-11-29に、利用者からTermuxのPython 3.14で自動適用が失敗したと報告を受けた。ZIP取得後、バックアップ作成の`Path.hardlink_to()`が`pathlib.UnsupportedOperation`となり、フォント差し替え・再読み込みに進めなかった。ハードリンク依存はCodexのモックテストでも再現し、排他的な新規ファイルへのコピーへ修正した。ハードリンク非対応でも退避・配置できることと、コピーの部分失敗時に元のフォントを残し、再試行できることを隔離テストで確認した。

同日、利用者が修正をTermuxへ適用して再実行し、ダウンロードとフォントの適用が正常に完了したと報告した。これにより、自動ダウンロードから適用までの実機確認を完了とする。再適用時の取得省略、バックアップの個別確認、日本語やNerd Fontアイコンなどの文字ごとの描画結果は未報告。Codexによる実機での再実行や、共通テストをTermuxで実行した結果とは区別する。

Codexでは公式ZIPの収録名・内部フォント名・SHA256と、一時領域への配置・退避・再実行を確認済み。失敗時の保護と環境別除外、TermuxのPREFIXを使うシバンも隔離テストで検証した。実際の`termux-reload-settings`は実行していない。既存の手動適用の報告とは分けて扱う。

### Neovimの起動確認

Termux本体では `ja_JP.utf8` の指定で起動時に `E197` が発生した。chezmoiの `termux` フラグが有効な場合は `C.UTF-8` を指定する。proot Ubuntuなどでは従来の指定を使う。

Termux本体のNeovimで、隔離環境に展開した基本設定の読み込みとUTF-8の文字コードを確認した。PR #18の修正適用後、利用者は通常起動で `E197` が解消したことを確認した。

#### barbar.nvimの更新（2026-12-27）

ネイティブTermuxのNeovim 0.13.0で、テキストファイルを指定するとbarbar.nvim v1.9.1（`53b5a2f`）が `BufModifiedSet` の登録に失敗した。利用者はファイルを指定しない起動ではエラーが出ないことを確認した。

Codexは[barbar.nvimの更新手順](../setup/neovim-dependencies.md#barbar-neovim-013)に沿って `barbar.lua` だけを適用し、barbar.nvimを `master` の `337ecfa` に更新した。実環境の `lazy-lock.json` にはbarbar.nvimの変更だけを反映した。

- 利用者は更新後にテキストファイルを指定して起動し、エラーの解消を確認した。
- Codexは実設定のヘッドレス起動で、ファイル指定なし、既存ファイル指定、新規ファイル指定の3通りを確認した。一時ファイルの編集・保存に伴う未保存マークの表示・解除、バッファの切り替えと削除も成功した。

この時点ではProot Ubuntuでの動作は未確認だった。その後の結果は次節に記載する。

<a id="termux-proot-editprompt"></a>

#### Proot Ubuntuでのbarbar.nvim再発とeditpromptの起動環境（2026-12-28）

調査時の作業ブランチは `fix/neovim-barbar-editprompt-snippets`、基点は `ae4a7c7`。ネイティブTermux側とProot Ubuntu側の展開先を調べた。

| 症状 | 確認した原因と対応 |
| --- | --- |
| Proot Ubuntuでファイルを指定すると `BufModifiedSet` のエラーが出る | PR #46の設定は展開済みだったが、barbar.nvim本体とlockfileは旧版の `53b5a2f` を指していた。ネイティブTermux側の本体は修正版の `337ecfa` だった |
| editpromptでCodexスニペットが出ない | 編集ペインはネイティブTermux側のNeovimで開いていた。開き直してもMarkdownとして判定され、JSONも読めたが、Termux側の作業ツリーはPR #49より前の `16e7dea` で、展開済みJSONには `cxissue` がなかった |
| Proot UbuntuのシェルからAlt+qを押すとTermux側のNeovimが開く | 利用者はTermuxで起動したtmuxのペイン内からProot Ubuntuに入っていた。外側のtmuxが編集ペインを作るため、作業シェルと編集ペインの環境が分かれていた。[起動手順](../setup/neovim-dependencies.md#editprompt-proot-tmux)に従い、`tmux_proot` が開くProot専用のtmuxへAlt+qを転送するようにした |

**利用者による実機確認**

ネイティブTermuxのdotfilesを更新して `chezmoi apply` を実行し、両環境でNeovimのプラグインを更新した。利用者は両環境でbarbar.nvimのエラー解消とNeovimの正常起動を確認し、editpromptではCodex用スニペットがすべて展開対象になったと報告した。更新後のプラグインのコミットは未記録。

利用者は、`tmux_proot` の変更を適用して設定を読み直した後、ネイティブTermuxとProot Ubuntuの両方でAlt+qの転送とクリップボード連携を確認した。両環境でデタッチ後に復帰し、editpromptの入力内容がCodexのプロンプトへ届くことも確認した。実機で確認したHEADは未記録。

**Codexによる隔離検証**

Neovim 0.13で、旧版のbarbar.nvimによるエラーと、修正版での解消を確認した。editprompt 2.1.0では、現行JSONのCodex用9件の登録、`cxissue` の補完候補への表示と展開を確認した。

`tmux_proot` の変更を含む作業ツリーでは、別々のソケットを使う二重tmuxとダミーの編集コマンドで、Alt+qの到達先がTermux側、Proot側、デタッチ後はTermux側になることを確認した。Bash・Zshでは起動失敗時の転送解除と、Termux側の `nvim` を検出した場合の停止を確認した。共通シェル34件、環境別制御35件、文書設定24件が成功した。その後のpre-pushでは、Git管理外の一時領域でunittest 572件とBats 18件が成功した（`f044d2b`）。

2026-12-28に、Proot Ubuntu 26.04.1 LTS（ARM64）の `main` の `e04d346` で、`f044d2b` 以降の実装差分が `tmux_proot` の `case` 節の整形だけであることを確認した。隔離HOMEとダミーコマンドを使った `python3 -B -m unittest discover -s tests -p test_shell_config.py -k proot_tmux -v` は1件成功し、Bash・Zshでtmuxの起動失敗時に転送設定を解除することと、Termux側の `nvim` を検出したときに停止することを確認した。`env.sh.tmpl` は `termux=false` とし、`prootUbuntu` の有効・無効それぞれの出力でBash・Zshの構文確認、ShellCheck、shfmtが通った。全件テストと実機操作は再実施していない。

### プロジェクト別Proton Passの確認

Termux本体では、Androidが管理する親ディレクトリの権限が従来の条件に合わず、プロジェクト別の初期登録と鍵キャッシュのテストが失敗していた。Termux設定と実行時のAndroid判定が一致する場合に限り、標準のアプリ領域へのパス上で、指定の場所・所有者・グループ・モードを満たす親ディレクトリを許可する。秘密ファイルと専用領域には従来の権限条件を適用する。

### Yaziのプラグインとflavor

利用者がTermux本体の通常設定で、以下の操作を確認した。

- `fzf` はショートカットから起動し、検索できた。
- `zoxide` はショートカットから起動し、指定したパスに移動できた。
- `smart-enter.yazi` は `yazi.toml` で指定したファイル種別ごとの処理を実行できた。
- `full-border` は設定どおりに枠線を表示した。
- `bunny.yazi` はショートカットから設定済みのパスに移動できた。
- CatppuccinのLatteとMochaはエラーなく適用できた。

2026-12-04に、Git状態表示・toggle-pane・chmod・sessionの追加確認も利用者がすべてOKと記録した。Yazi・ya 26.9.1、tmux 3.8、対象3件のmain.luaは固定版と同じSHA256。2プロセスのランタイムパス一致と権限700、検証後の後片付けも記録済み。[実機結果と確認範囲](yazi-public-plugins.md#termux本体の実機確認2026-12-04)を参照する。

### 追加CLIの導入確認

2026-11-28に、利用者から`feat/cli-tools-and-tlrc`のTermux実機確認結果を受領した。利用者が`make bootstrap-tools`を実行し、ツールが新規導入されたことと、Termuxで除外されているツールがインストールされていないことを確認した。

設定上の追加対象はsd・dust・xh・doggo・hyperfine・navi・moor・glowの8ツール。対象外のツールと、tealdeerを維持する方針は[環境別一覧](../setup/dependencies.md#追加cliの導入対象)を参照する。

今回の報告により、追加CLIの導入と除外の確認を完了とする。実行日時・対象コミットSHA・端末やツールの版・個々の機能の結果は未記録。Codexによる実機での再実行や、下記の共通テストをTermuxで再実行した結果とは区別する。

## フック見直し後のTermux検証（2026-11-29）

利用者が`make lint`の成功を確認した。その後の`make check`では、unittest 427件のうちProton Passの復旧テスト6件が共通の準備処理で失敗した。skipは0件。ソケットパスが長すぎるというエラーであり、Batsは単体テストの失敗により未実施。

Termux標準の一時ディレクトリと同じ長さの隔離環境で、Codexが同じ失敗を再現した。テスト用HOMEに追加した`home space`の階層が、Unixソケットの107バイト制限を超える原因だった。最初の修正`635dfb6`では、一時ディレクトリそのものをHOMEに使い、名前の接頭辞に空白を入れた。Linux上の同じ長さの私有一時領域では、復旧6件と鍵キャッシュ32件が成功し、skipは0件だった。

その後のTermux実機での再実行では、unittest 427件のうち同じ6件が`PermissionError: [Errno 13]`で起動に失敗した。skipは0件で、Batsは未実施。空白を入れた一時パスがテスト用PREFIXにも含まれ、Termux用シバンのインタープリターのパスを正しく解釈できなくなっていた。Linux側の検証ではTermux用シバンを実行しておらず、この不備を検出できていなかった。

今回の修正では、一時ディレクトリとPREFIXから空白を除き、HOMEだけに短い`h s`という名前を使う。既存の復旧6件はLinuxでもTermux用シバンを展開・実行する形に変更した。製品側の長さ制限と、空白を含むHOMEの検証は維持している。

今回の修正後は、Linux上でTermux相当の長い一時パスとTermux用シバンを同時に使い、関連38件が成功した。skipは0件。

その後、利用者がTermux本体で修正後の`make check`を実行し、すべて成功したことを確認した。静的検証・unittest・Batsの成功を、Linux側の検証とは別の実機結果として記録する。通常のcommit・pushからの新しいフックの起動と待ち時間は未確認。

## 共通テストのTermux対応（2026-12-26）

ネイティブTermuxで`27aaf91`をpushする際、pre-pushでunittest 568件を実行し、失敗8件とエラー1件を確認した。Batsは未実施。文書だけを変更した同コミットは、ブランチ名を指定して再度pushし、文書限定の検証を通過した。

対象の5テストで同じ問題を再現し、テスト環境の準備処理を修正した。

| 対象 | 原因と修正 |
| --- | --- |
| Proton Drive（失敗6件） | 模擬CLIのシバンが`/usr/bin/python3`を指定していた。テストを実行中のPythonを`sys.executable`で指定するようにした |
| Proton Pass（エラー1件） | シバン検証用の一時領域を`/tmp`に作成できなかった。Pythonの`tempfile`に作成先の選択を任せた |
| Bash・Zsh（失敗2件） | Ubuntu用の模擬パスもTermuxの一時領域にあり、実機のfzfが優先された。作業ディレクトリを固定し、模擬HOMEとコマンドの場所を相対パスで指定した |

製品コードとテストの期待値は変更していない。修正後は対象5テストが通り、Termux本体の`make check`でも静的検証、unittest 568件、Bats 18件がすべて成功した。skipは0件。

<a id="termux-common-tests-2026-12-27"></a>

## バックアップとProton Driveの修正後の共通テスト（2026-12-27）

ネイティブTermuxの `make check` で、バックアップのパス検証とProton Driveの末尾空白の扱いを修正した後に、静的検証・unittest 570件・Bats 18件が成功した。skipは0件。実行対象コミットは未記録。[当時の報告](https://github.com/shioyakizakana/dotfiles/blob/09101ae586bfc7aa5be8c46807ec94cf47458670/docs/CODEX_HANDOFF.md?plain=1#L15)

前日の[USBダミー復元](termux-usb-recovery.md)には、修正前の `b5d10e1` が使われた。修正後の結果は共通テストの記録であり、USB経由の復元を再試験した記録はない。

## 結果の記録欄

実機確認後に利用者が記入する。公開する前に端末名・個人パス・ログに秘密情報が含まれていないか確認する。

| 項目 | 結果 |
| --- | --- |
| 確認日・対象コミット | 初回は2026-11-21、`e20eeb3`（PR #19のマージ後）。SVG対応後の共通テスト結果などは各行に追記。Proton Passの後続結果は[専用記録](../reviews/proton-pass-history.md#利用者の実機確認結果)を参照 |
| Termux本体 / proot Ubuntu、CPU、OS・Termuxの版 | 以下はTermux本体の結果。各確認時のCPU・OS・Termuxの版は未記録。後続のProton Pass検証ではTermux 0.118.3を記録しているが、下記の全確認と同一条件とは扱わない |
| 基礎確認・不足ツール | 基礎パッケージ・pkg対応開発ツールとBatsの導入、共通テストの成功を報告済み。個別の不足一覧は未記録。Neovim用ツールの初回一括導入は[保留中](../setup/dependencies.md#neovim用ツールの一括導入) |
| lefthookの版・直接起動 | Termux本体で2.2.2。設定検証とpre-commitの直接起動に成功。直接起動時はステージ済みファイルがなく、差分検証はskip。利用者は `TMPDIR="$PREFIX/tmp" lefthook run pre-push --force` でテストの通過を確認した |
| 通常commit・pushでのhook起動、PR番号 | Gitからpre-commitとpre-pushが起動し、検証に成功。PR #19のGitHub Actionsも利用者が成功を確認した |
| make checkの結果・件数・skip理由 | Termux本体で `TMPDIR="$PREFIX/tmp" make check` が成功。SVG対応後の `49dc9ec` では静的検証、unittest 362件、Bats 18件が通過し、skipは0件。Proton Passはダミーデータで確認した。[12月26日の再検証](#共通テストのtermux対応2026-12-26)も参照する |
| シェル・tmux | 利用者がTermux本体の通常設定でZshの起動、ウィンドウの追加・削除、ペイン分割を確認 |
| Yazi・プレビュー・プラグイン | 利用者が `ya pkg install` でプラグインを導入し、PNG・PDFのプレビューに成功。Termux向けの `magick` 設定を適用した後、通常起動したYaziでSVGのプレビューにも成功。確認済みのプラグインとflavorは上記に記載 |
| resvgの導入・更新 | 隔離HOMEで、旧版を模した実行ファイルからTermuxでビルドした0.50.0への切り替えとSVGからPNGへの変換に成功。同じ版では再ビルドせず、依存を取得できない場合は旧実行ファイルが残ることを確認 |
| Neovimスナップショット | 展開済みコマンドと実際のlockfileを使い、一時保存先に保存して一覧に表示されることを確認 |
| プロジェクト別Proton Pass | 利用者がTermux本体で検証用PATを登録。グローバルでログイン後、`info` をグローバル、検証用プロファイル、グローバルの順に実行し、前後のグローバルの認証先が一致することを確認。検証用プロファイルの `vault list` には許可した保管庫1件だけが表示された |

<a id="termux-dev-directories"></a>

## 開発ディレクトリの移行（2027-01-01）

ネイティブTermux（HEAD `aea02ff`、引き継ぎと依存手順に未コミット変更あり）で、既存の `~/repo` と `~/workspace` を `~/00-mydev/` 配下へ移した。旧パスには互換リンクを置き、移行前と同じディレクトリを参照できることを確認した。`workspace/sandbox` のTideFTP検証用ディレクトリも引き継いだ。

`ghq list` は移行前後とも `github.com/allisonhere/TideFTP` を1件返した。TideFTPの作業ツリーはクリーンで、HEADは移行前と同じ `2ef198b` だった。TermuxのNeovimをヘッドレスで起動し、展開済みのキーマップを読み込んで `<leader>dev` を入力すると、作業ディレクトリが `~/00-mydev` に変わった。

移行後、`~/.gitconfig` だけに `chezmoi apply` を実行した。`git config --global --get-all ghq.root` は `~/00-mydev/repo`、`~/repo` の順に返した。旧パスは新ルートへの互換リンクなので、`ghq root --all` が返した実体は1件だった。適用後も `ghq list` でTideFTPを確認できた。

<a id="termux-ponytail-install"></a>

## Codex用Ponytailの固定版導入（2027-01-01）

ネイティブTermuxのCodex CLI 0.180.0で、HEAD `aea02ff` に導入処理の未コミット差分を加えて検証した。隔離したHOMEとCODEX_HOMEを使い、Gitの取得先を手元のリポジトリに限定した。検証用の `main` を固定コミットより先に進めても、`make install-ponytail` は指定した `c01848810e995f356b91dfcf5d1d24fa8c5dda67` を取得した。Codexの一覧には `ponytail@ponytail` が有効な状態で表示された。隔離先のCodexはPonytailのスキル7件を認識し、3種類のフックはいずれも未信頼だった。Gitの通信を禁止して再実行しても成功し、Codexの設定ファイルは初回導入後と一致した。実環境のフックの信頼設定は変更していない。[導入手順](../setup/dependencies.md#codex用ponytailの導入)

Termuxのmise 2026.12.18でも、隔離先で `mise run codex:install-ponytail` による初回導入と再実行を確認した。手動導入済みの実環境では、Codexの変更操作とGitの通信を禁止してMakeターゲットを実行し、既存の5.4.0を確認して終了した。Ubuntu系での実行とGitHubからの新規取得は未検証。
