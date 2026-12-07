# 変更対象から検証を選ぶ

対象リポジトリの`.chezmoiroot`が`home`で、以下のテストがあることを確認する。コマンドはリポジトリルートから実行する。

最終確認には`make check`を使う。`make test`・`make test-unit`・`make test-smoke`・`make lint`で範囲を絞れる。必須依存とskipの扱い、静的検証の対象、CIの取得元は[共通検証手順](../../../../docs/testing/checks.md)を参照する。検証ターゲットは実認証・適用用ターゲットを呼ばない。

## Python unittest

| 変更対象 | 対応するテストファイル |
| --- | --- |
| 初期設定・環境フラグ・ignore・tmux・スキルの展開範囲 | `tests/test_environment_policy.py` |
| Bash・Zshの共通環境・PATH・エイリアス・共通関数・起動設定 | `tests/test_shell_config.py` |
| Neovimのlockfile保存・整合性・読取専用の復元準備 | `tests/test_neovim_snapshot.py` |
| Zshプラグイン・Yazi初期化・textlintの任意依存 | `tests/test_optional_dependencies.py` |
| YaziのTOML互換性・キー定義・公開依存manifestの固定と対応 | `tests/test_yazi_config.py` |
| 基礎ツールbootstrap | `tests/test_bootstrap_tools.py` |
| Termux・proot用TideFTPの手動起動・キーリングへの受け渡し・停止 | `tests/test_tideftp_keyring.py`、配置は`tests/test_environment_policy.py` |
| TideFTPラッパーのZsh補完・既存キャッシュへの登録・認証を実行しない動作 | `tests/test_tideftp_completion.py` |
| Termux版TideFTPの公式ソース検証・公開版選択・Goビルド・旧版退避 | `tests/test_install_termux_tideftp.py`、環境別の対象は`tests/test_environment_policy.py` |
| bootstrapのTermux・Ubuntu判定、pkg導入、リモート起動形式 | `tests/test_bootstrap_platforms.py` |
| 検証コマンドの依存不足・skip・失敗判定 | `tests/test_quality_gate.py` |
| lefthook定義・stage差分・失敗伝播・生成hook | `tests/test_git_hooks.py` |
| APT導入・proot専用のキーリング依存 | `tests/test_install_apt.py` |
| Homebrew導入 | `tests/test_install_brew.py` |
| mise導入・Rust・LuaRocks・nimlsp | `tests/test_mise_helpers.py` |
| Nimの固定版・CPU別配布URL・公式SHA256 | `tests/test_nim_config.py` |
| provider・認証前の停止・ラッパー | `tests/test_proton_pass_setup.py` |
| globalのアーカイブ保存・隔離復旧・復号確認 | `tests/test_proton_pass_backup.py`。ダミー値だけを使い、実バックアップにはアクセスしない |
| proot用Proton DriveのPATH分離・CLIへの委譲・限定展開 | `tests/test_proton_drive_wrapper.py`、環境別の対象は`tests/test_environment_policy.py` |
| Proton DriveのTOML構成・作成予定・不足フォルダ作成・再実行 | `tests/test_proton_drive_directories.py`。実接続せず偽CLIで確認する |
| Proton Driveの構造監査・設定外の許容・取得失敗時の未確認判定 | `tests/test_proton_drive_audit.py`。偽CLIで読み取り専用性と終了コードを確認する |
| Proton Driveの命名・Unicode衝突・TOMLで対象指定する日時検査 | `tests/test_proton_drive_names.py`。偽CLIで読み取り専用性・未確認・終了コードを確認する |
| Proton Driveの容量集計・契約使用量との区別・数値検証 | `tests/test_proton_drive_capacity.py`。偽CLIで未取得の扱い・読み取り専用性・限定展開を確認する |
| PAT継承・鍵キャッシュ | `tests/test_proton_pass_key_cache.py` |
| PAT更新・復旧・同時利用・実プロセスでのキャッシュ期限 | `tests/test_proton_pass_recovery.py` |
| プロジェクト初期登録の専用コマンド・Bash/Zshの補完候補と認証を実行しない動作 | `tests/test_proton_pass_completion.py` |
| 明示的なAPT・mise・TideFTP更新の対象・失敗集計 | `tests/test_update_apps.py` |
| NeovimのLSP導入定義・Masonなしの登録と旧フラグ互換・Nim探索・ハイライト・Vue連携・Go整形 | `tests/test_neovim_lsp.py` |
| basedpyrightとRuffの担当・Pythonパス変更・import整理・保存時の処理順序 | `tests/test_python_lsp.py` |
| Deno・Nodeのルート分岐・バッファごとのWeb整形・Biome起動パス | `tests/test_web_lsp.py` |
| Neovimの初回取得・失敗終了・一時領域・再試行 | `tests/test_neovim_bootstrap.py` |
| DAPの設定登録・Lua接続先・Python選択・UIイベント・キー操作 | `tests/test_neovim_dap.py` |
| mini.testの読み込み・初期化用opts・固定revision | `tests/test_neovim_plugin_tests.py` |
| 規約のUnicode文字数・リンク・フォルダごとの上限 | `tests/test_instruction_budget.py` |

```shell
# 対象に応じてファイル名を選ぶ。
python3 -B -m unittest discover -s tests -p test_environment_policy.py -v
# 複数の処理へ影響する変更や、コミット前の全体確認。
make check
```

既存テストはダミーコマンドやモックを使用するが、新規・変更されたテストは実行前に確認する。秘密情報取得、外部通信、実パッケージ操作が残っていれば実行を止める。
nimlspは導入済み判定に加え、Nimとのビルド時バージョン一致、実体欠落、版取得失敗、新規導入後の確認をモック検証する。実再ビルドやバイナリ切り替えはテストから行わない。
bootstrapの環境別テストでは、OS情報とpkg・dpkg-query・APT・sudo・ダウンロード処理をモック化する。PREFIXとHOMEは一時領域へ置き、実インストールを行わない。
Python 3.11以上とBashを前提とする。chezmoiやmakeがない場合にskipするケースもあるため、終了コードだけで成功と判断しない。
シェル起動テストはBash・Zsh・chezmoi・mkdirを必要とし、欠けていればskipする。システム補完・Homebrewの固定パス・プラグインはfixtureに置き換え、実際の初期化を避ける。
任意依存テストはZsh・Bash・Luaの利用状況に応じてskipする。Yaziのrequireと通知をモック化し、実プラグインや私的設定は読み込まない。実YaziのAPI互換性は別途確認する。
Yazi設定テストはPythonのtomllibで管理対象TOMLを解析し、キー・コマンド・引数・説明を確認する。POSIX環境でYaziが利用可能なら、疑似端末でkeymapの読み込みも確認する。HOME・XDGディレクトリとPATHを隔離し、init.luaは終了用fixtureに置き換える。実プラグインや私的設定は読み込まない。Yaziがない場合や疑似端末を作成できない場合は、その起動確認だけskipする。

## 配置と静的確認

```shell
bats tests/smoke.bats
git diff --check
```

Batsは主に配置を確認し、Brewfileの期待パスは`home/dot_Brewfile`。以前のtmplを期待するテストは修正済みだが、実行時の結果を確認し、失敗を隠さない。テスト拡充・CIなどの残件は`docs/reviews/dotfiles-audit.md`のDF-11で確認する。

| 対象 | 検証方法 |
| --- | --- |
| Bashのソース | 対象を限定してbash -n、shellcheck、shfmt -i 2 -d |
| Go templateを含むファイル | 安全なダミー展開を先に行い、出力形式に合う検証へ渡す |
| Zshのソース | Bash用の構文確認を流用せず、利用可能ならzsh -n |
| TOML | Pythonのtomllibで解析。テンプレートなら先に隔離環境で展開 |
| 日本語Markdown | プロジェクトのAGENTS.mdと共通規約に従って文章を確認 |
| Makefile | レシピを読んでから必要なターゲットだけをdry-runで確認 |

ShellCheckのSC2059は既存の固定書式ログで報告されることがある。除外する場合は該当コードと理由を確認して報告し、他の警告まで抑制しない。
`make lint`では認証bootstrapに限ってSC2059を除外する。update-agent-skillsの既存整形差分は保留し、構文とShellCheckだけを対象にする。Go templateを直接静的検証へ渡さない。
Makeのdry-runでも、変数展開中のshell関数や再帰makeなどが動く場合がある。コマンド名だけで安全と判断しない。
現在のMakefileのbootstrapは実認証、wrapperとapplyはchezmoi適用を伴うため、テスト用ターゲットとして使わない。インストールスクリプトの直接実行やupdate_appsも、検証コマンドの代わりには使わない。

## 実行結果の扱い

失敗は、今回の変更に関係するもの、既存の問題、環境不足に分けて根拠を示す。テストを通すために期待値を弱めたり、依頼がテスト実行だけの場合に無断で修正したりしない。
実認証・実インストール・Androidの実行環境は、モックによる成功とは区別する。環境別の範囲は`docs/testing/environment-matrix.md`を参照する。
