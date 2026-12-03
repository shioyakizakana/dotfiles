# Yazi公開プラグインの動作確認

Git状態表示・toggle-pane・chmod・sessionを確認する。通常設定を使う実機確認は、下の準備と対象項目の手順に従い、[記録用フォーマット](yazi-public-plugins-record.md)を作業用の場所へコピーして記入する。

- 操作対象は、この手順で作るダミーファイルだけにする。
- sessionの確認前に通常利用中のYaziを終了し、検証用の2プロセスだけを起動する。
- プラグインの取得・更新・既存設定の上書きは、この手順に含めない。不足があれば記録して止め、版の違いは自動更新せず記録する。

## Codexによる隔離確認（2026-12-01）

Linux ARM64の作業環境で、Yazi・ya `26.9.1 (8dd895c)`を使用した。追加プラグインはmanifestの固定コミット `1ef5fe02a6122f8f3bb47a41056aab3f4b8598bf`、sessionは同じYaziに組み込まれた実装を使った。

HOME・XDGの設定、データ、状態、キャッシュ、ランタイム、一時領域とPATHを隔離した。Git設定も隔離し、一時リポジトリだけにダミーの初回コミットを作成した。私的設定・bunny-private・実際の履歴は使っていない。外部取得は公開ソースの固定コミットの確認と一時領域への取得だけで、実環境への導入・設定適用は行っていない。

管理ソースのkeymapと、`termux = false`で隔離展開したyazi.tomlを使用した。init.luaは対象のgitとsessionだけを初期化する検証用設定にし、対象外のプラグインとflavorは読み込まない。Gitの表示記号は判別しやすいASCIIへ置き換えた。疑似端末で入力間隔を設け、観測用プラグインで選択中のURLと状態を確認してから操作した。

キーを一括入力した初回の試行では、カーソルが先頭へ戻り、対象ファイルの権限変更を確認できなかった。通常操作での再現性は未確認で、以下の成功結果は入力間隔と選択URLの確認を入れた試行に限る。

| 対象 | 確認内容 | 結果 |
| --- | --- | --- |
| Git | 実Gitで変更済み・追加済み・未追跡のファイルを作り、fetcherの状態と表示記号を確認 | 成功。変更済み5、追加済み3、未追跡6を取得し、対応する表示を描画 |
| toggle-pane | `Ctrl+p`を2回送り、プレビュー領域の最大化・復帰を確認 | 成功。比率が`[1, 4, 3]`→`[1, 4, 9999]`→`[1, 4, 3]`へ変化 |
| chmod | `40-mode.txt`を選び、`c m`で`640`を入力 | 成功。権限が`600`→`640`へ変化し、Gitのindex内容は維持 |
| session | 2つの実Yaziを起動し、Aで`50-session.txt`をコピー、Bで`target/`へ貼り付け | 成功。コピー対象の共有と貼り付け後の内容一致を確認 |

sessionの通信先は専用の`XDG_RUNTIME_DIR`以下にあるソケットに限定した。[固定版のパス定義](https://github.com/sxyazi/yazi/blob/8dd895c695a5950330c2623eb43debf323b60654/yazi-fs/src/xdg.rs)と[接続先の実装](https://github.com/sxyazi/yazi/blob/8dd895c695a5950330c2623eb43debf323b60654/yazi-dds/src/stream.rs)を確認し、通常利用中のYaziとは接続していない。

既存の`tests/test_yazi_config.py`は6件、`tests/test_optional_dependencies.py`は9件成功し、skipはともに0件。これらの既存テストと、上の公開プラグイン本体を使った操作確認は別の結果である。下のダミーデータ準備コマンドも、一時HOMEのBash・Zshで実行し、想定したGit状態と初期権限を確認した。

### 既存コピーと固定revisionの違い

この環境の既存`git.yazi/main.lua`は固定revisionと異なっていた。固定版は`unstaged`・`staged`を分け、既存コピーは`modified`へまとめる実装だった。変更元や導入時期は未確認。既存コピーは変更せず、上表は取得した固定版の結果として記録する。toggle-paneとchmodのmain.luaは固定版と一致した。

既存gitプラグインも一時領域へコピーして同じ4操作を実行し、すべて成功した。Gitの状態値は変更済み4、追加済み3、未追跡5で、表示記号・権限変更・コピー対象共有を確認し、2プロセスとも終了コード0で終了した。既存gitのmain.luaのSHA256は`7e992f9814ee5c46ddc7e8b9391396bf4b6c3b3c9e2269293fa893a4733923f5`。この成功を、固定revisionとの一致や他端末での成功とは扱わない。

固定版のmain.luaのSHA256は次のとおり。main.luaだけの識別用で、manifestの`hash`とは別の値である。

| プラグイン | SHA256 |
| --- | --- |
| git | `da7bb904295aa11795fbfac1f72a96ff041ade50ddef9c7f6dd3463550141024` |
| toggle-pane | `7406ae1d4cff9b96f05a884720ded799245ee2fbddd58d1cb664bbebe12f28e7` |
| chmod | `c2da2be7ef73fd0f44204eb6e6d93cd90cd9eb9aa257608b397d043014aee430` |

## proot Ubuntuの実機確認（2026-12-03）

利用者が`~/tmp/yazi-public-plugins-record.md`へ記入した結果を反映した。Codexによる実機操作の再実行は行っていない。

| 項目 | 利用者の記録 |
| --- | --- |
| 確認時刻 | 2026-12-03 07:58。タイムゾーンは未記入 |
| 環境 | proot Ubuntu、Linux aarch64、Android 16 |
| dotfiles | `3caa6f8e73b2d70e38ed993e6e2e70f9a0466aba` |
| Yazi・ya | 両方とも`26.9.1 (8dd895c 2026-09-01)` |
| tmux・フォント | tmux 3.8、HackGen35 Console NF。端末アプリ名は未記入 |
| 通常設定からの追加変更 | なし |
| ランタイム | A・Bで同一のパスを指定、権限700 |
| 公開プラグイン | main.luaのSHA256は、上記の既存gitコピーと固定版toggle-pane・chmodに一致 |

| ID | 利用者の判定 | 記録内容と確認範囲 |
| --- | --- | --- |
| YP-01 | OK | Git状態表示を確認。記号は原文の表記で「追跡済:緑の+ / 変更済:黄色の・ / 未追跡：ピンクの?」 |
| YP-02 | OK | toggle-paneを確認。補足欄は「プレビュー」と記載 |
| YP-03 | OK | 権限変更を確認済みと報告。個々の権限値・コマンド出力の補足欄は未記入 |
| YP-04 | OK | コピー対象共有・貼り付けを確認済みと報告。`cmp`の終了コードなどの補足欄は未記入 |

検証用Yaziの終了、記録ファイルの検証ディレクトリ外への保存、ダミーデータの削除も完了と記録されている。今回の4項目はproot Ubuntuで利用者確認済みとする。固定revisionと異なる既存gitコピーでの結果であり、固定版gitの実機結果へは読み替えない。Termux本体の結果は次節を参照する。

## Termux本体の実機確認（2026-12-04）

利用者が`~/tmp/yazi-public-plugins-record-termux.md`へ記入した結果を反映した。Codexによる実機操作の再実行は行っていない。

| 項目 | 利用者の記録 |
| --- | --- |
| 確認時刻 | 2026-12-04 07:59（GMT+9） |
| 環境 | Termux本体、Linux aarch64、Android 16 |
| dotfiles | `731ebf3e0668ec0ca33f0f49863b1577177f6296` |
| Yazi・ya | ともに26.9.1。Termuxビルドの表記は2026-10-01 |
| tmux・フォント | tmux 3.8、HackGen35 Console NF。端末アプリ名は未記入 |
| 通常設定からの追加変更 | なし |
| ランタイム | A・Bで同一のパスを指定、権限700 |
| 公開プラグイン | git・toggle-pane・chmodのmain.lua SHA256が、上記の固定版3件に一致 |

| ID | 利用者の判定 | 記録内容と確認範囲 |
| --- | --- | --- |
| YP-01 | OK | Git状態表示を確認。原文は「追跡済:緑の+ / 変更済:黄色の・ / 未追跡：ピンクの?」 |
| YP-02 | OK | 「プレビューが最大化、再度押すと復帰」と記載 |
| YP-03 | OK | 権限変更を確認済みと報告。具体的な出力の補足欄は空欄 |
| YP-04 | OK | コピー対象共有・貼り付けを確認済みと報告。補足欄は未記入 |

検証用Yaziの終了、記録ファイルの検証ディレクトリ外への保存、ダミーデータの削除も完了と記録されている。今回の4操作は、proot UbuntuとTermux本体の双方で利用者確認済みとする。Termuxでは対象3件のmain.luaが固定版に一致するが、公開依存すべてのrevision一致を確認した結果ではない。

## 実機確認の準備

対象環境ごとに記録用フォーマットをコピーする。まず、実行版を確認する。

```shell
MISE_AUTO_INSTALL=0 yazi --version
MISE_AUTO_INSTALL=0 ya --version
git --version
uname -sm
```

Yaziとyaの版が異なる場合は、その状態を記録して確認を止める。公開依存が未導入なら、[依存一覧](../setup/yazi-dependencies.md)に従って別途準備する。この確認のために自動で再導入しない。

既存プラグインの識別には、次の値を記録する。固定版と違う場合も、ここでは既存ファイルを差し替えない。

```shell
yazi_check_config="${YAZI_CONFIG_HOME:-${XDG_CONFIG_HOME:-$HOME/.config}/yazi}"
sha256sum "$yazi_check_config/plugins/git.yazi/main.lua" \
  "$yazi_check_config/plugins/toggle-pane.yazi/main.lua" \
  "$yazi_check_config/plugins/chmod.yazi/main.lua"
```

以下をBashまたはZshで実行する。TermuxでもUnixの権限を変更できるホーム配下を使い、共有ストレージは使わない。

```shell
mkdir -p "$HOME/tmp" &&
yazi_check_dir=$(mktemp -d "$HOME/tmp/yazi-public.XXXXXX") &&
(
  set -eu
  export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
  mkdir -p "$yazi_check_dir/repo/target"
  cd "$yazi_check_dir/repo"
  git init -q
  printf 'clean\npreview line 2\n' > 00-clean.txt
  printf 'original\n' > 10-modified.txt
  printf 'mode fixture\n' > 40-mode.txt
  printf 'session fixture\n' > 50-session.txt
  chmod 600 40-mode.txt
  git add 00-clean.txt 10-modified.txt 40-mode.txt 50-session.txt
  git -c core.hooksPath=/dev/null -c commit.gpgsign=false \
    -c user.name=YaziCheck -c user.email=yazi-check@example.invalid \
    commit -qm 'Yazi verification fixture'
  printf 'modified\n' >> 10-modified.txt
  printf 'added\n' > 20-added.txt
  git add 20-added.txt
  printf 'untracked\n' > 30-untracked.txt
  git status --short
)
```

準備が終了コード0で完了したことを確認し、`printf '%s\n' "$yazi_check_dir"`で検証ディレクトリを控える。途中で失敗した場合は、そのディレクトリを再利用せず失敗箇所を記録する。

## 操作と合格条件

### YP-01：Git状態表示

```shell
yazi "$yazi_check_dir/repo"
```

`10-modified.txt`・`20-added.txt`・`30-untracked.txt`に、それぞれ変更済み・追加済み・未追跡に対応する状態記号が表示されるか確認する。`00-clean.txt`と比較する。記号や色はプラグイン版とテーマによって異なるため、具体的な表示も記録する。

文字化け・記号の重なりがあれば、状態取得の失敗と分けて記録する。可能なら表示が落ち着いてからウィンドウを再描画し、同じ状態が維持されるかも確認する。

### YP-02：toggle-pane

`00-clean.txt`へカーソルを合わせ、右側にテキストのプレビューが表示された状態で`Ctrl+p`を押す。プレビュー領域が広がり、もう一度押すと元の配置へ戻ることを確認する。

端末アプリやtmuxがキーを処理してYaziへ届かない場合は、その条件を記録する。プレビュー自体が出ない場合も、領域の切り替えとは別の結果として残す。

### YP-03：chmod

他のファイルを選択していないことを確認し、`40-mode.txt`にカーソルを合わせる。`c`、`m`の順に押し、入力欄へ`640`を入力してEnterで確定する。別のシェルで結果を確認する。

```shell
stat -c '%a %n' "$yazi_check_dir/repo/40-mode.txt"
```

`640`なら合格。続けて`c m`で`600`へ戻し、同じコマンドで確認する。表示上の選択対象と、実際に変更されたファイルを区別して記録する。

### YP-04：session

同じtmuxセッションの2ウィンドウ、または2ペインをA・Bとして使う。tmuxセッションを分ける必要はない。両方とも同じ環境・同じOSユーザーのシェルを使い、Termux本体とproot Ubuntuを混在させない。ここでいう2プロセスは、独立して起動した2つのYaziを指す。

既に起動済みの検証用Yaziもいったん終了し、以下の値を指定して起動し直す。シェルで変数を設定しても、起動済みのYaziの環境は変わらない。

#### A：共有するランタイムディレクトリを作る

ダミーデータの準備を行ったシェルをAにする。Yaziを起動する前に、次を1回実行する。`yazi_check_dir`は準備時の検証ディレクトリで、`yazi_check_runtime`は今回の2プロセスが通信に使う専用ディレクトリである。

```shell
test -n "${yazi_check_dir:-}" &&
test -d "$yazi_check_dir/repo/target" &&
yazi_check_runtime=$(mktemp -d "$yazi_check_dir/runtime.XXXXXX") &&
printf 'yazi_check_dir=%q\nyazi_check_runtime=%q\n' \
  "$yazi_check_dir" "$yazi_check_runtime"
```

表示された`yazi_check_dir=...`と`yazi_check_runtime=...`の2行を控える。表示されなかった場合は起動せず、ダミーデータの準備と変数の設定を確認する。Bでは新しいランタイムディレクトリを作らず、この2行を使う。

```shell
stat -c '%a %n' "$yazi_check_runtime"
```

先頭が`700`であることを確認し、AでYaziを起動する。`env`で渡す値は、この起動から始まる検証用プロセスにだけ適用される。

```shell
printf 'XDG_RUNTIME_DIR=%s\n' "$yazi_check_runtime"
env XDG_RUNTIME_DIR="$yazi_check_runtime" yazi "$yazi_check_dir/repo"
```

#### B：Aと同じ値で起動する

Bのシェルへ、Aで表示された代入文2行をそのまま貼り付ける。Aのシェル変数は、新しいtmuxウィンドウへ自動では引き継がれないため、この操作が必要になる。

続けて次を実行する。表示された`XDG_RUNTIME_DIR=...`のパスが、Aで表示されたパスと完全に同じであることを確認する。

```shell
printf 'XDG_RUNTIME_DIR=%s\n' "$yazi_check_runtime"
env XDG_RUNTIME_DIR="$yazi_check_runtime" yazi "$yazi_check_dir/repo"
```

#### コピー対象の共有を確認する

1. Aで他の選択を解除し、`50-session.txt`にカーソルを合わせて`y`を押す。
2. Bで`target/`に入り、`p`を押す。
3. 別のシェルで、貼り付けられた内容を確認する。

```shell
cmp "$yazi_check_dir/repo/50-session.txt" \
  "$yazi_check_dir/repo/target/50-session.txt"
```

`cmp`の終了コードが0なら合格。AからBへ共有されない場合は、Yazi・yaの版、A・Bで表示したランタイムディレクトリ、権限を記録する。環境変数全体や実際のコピー履歴を報告へ貼り付けない。

## 記録と後片付け

各項目を「成功・失敗・未実施」のいずれかで記録し、未実施には理由を添える。[記録用フォーマット](yazi-public-plugins-record.md)の各欄を埋め、失敗した操作と期待との差を開発相談へ共有する。

検証用Yaziを終了してから、控えた`yazi_check_dir`以下が今回作ったダミーデータだけであることを確認する。そのディレクトリは保存不要になった時点で削除できる。記録用Markdownは検証ディレクトリの外へ保存する。

Codexの隔離確認はLinux ARM64での結果に限る。通常設定での実機確認は上記のproot UbuntuとTermux本体の利用者報告を参照し、WSL・QEMU・ネイティブUbuntuには結果を一般化しない。
