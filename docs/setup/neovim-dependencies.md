# Neovimの依存関係とmiseへの移行

Masonからmiseへの段階的な移行に伴い、管理ソースにある依存と導入担当を整理した。初回調査は2026-11-13、現行説明の整理は2026-11-22。

冒頭の依存一覧とNVタスク表は現行構成を示す。移行・実装の経緯は[対応履歴](../reviews/neovim-history.md)へ分離した。当時の未完了や版固定案を現在の残件として扱わない。

現在の管理ソースはMasonに依存せず、LSPの実行ファイルをmise・補助導入・プロジェクト依存で用意する。Astroを含む24サーバーを登録する。Mason移行時は依存宣言・setup・移行用切替を除去し、利用者が各確認用プロジェクトで適用後の通常起動とMason未読み込みを確認した。過去の切替検証は履歴として保持する。

1. 既存のMasonデータと展開済み設定は直接変更しない。
2. TypeScript・Vue・Svelte・Oxlint・Go整形を含む導入担当と、環境別の未確認事項を記録する。
3. プラグイン取得・構文パーサー導入・ビルドが起こり得るため、通常設定の起動を自動テストとして扱わない。

## 起動と導入の担当

設定の起点は`home/dot_config/nvim/`。以下の短いパスは、このディレクトリを基準にしている。表中の`server-register.lua`は`lua/plugins/lsp/server-register.lua`の略。

| 処理・依存 | 現在の担当と根拠 | 移行時の扱い |
| --- | --- | --- |
| Neovim本体 | `home/dot_config/mise/config.toml.tmpl`の`neovim = "latest"` | 固定せず、miseの一括更新時に他ツールとともに最新版へ更新する |
| 起動順序 | `init.lua`→`lua/config/init.lua`→`lua/config/lazy.lua` | base・indent・ui・keymaps・filetypeもプラグインより先に読む |
| lazy.nvim | `lua/config/lazy.lua:1-41`で不足時にGit clone、`stable`ブランチ | 他プラグインの導入はlazy.nvim。miseへ移さない |
| プラグイン更新確認 | 同ファイル末尾の`checker = { enable = true }` | オフライン検証では実行しない |
| LSPの設定 | `lua/plugins/lsp/index.lua`と`after/lsp/*.lua`、nvim-lspconfig | 実行ファイルの導入とNeovimへの登録を区別する |
| LSPの有効化 | `lua/plugins/lsp/server-register.lua`の24件を`vim.lsp.enable` | リストの全件について提供元・実行パスを確認する |
| Mason | 依存宣言・setup・移行用切替を除去済み | 既存のプラグイン・ツールデータは削除しない |
| LSPのプラグイン依存 | nvim-lspconfigとblink.cmpを維持。Mason連携と、その依存配下だったnone-ls.nvimの宣言を除去 | Conform・lazydevを維持。旧_index.luaはNV-06で削除済み |
| Go・npm等のツール | miseのTOML、`home/.chezmoiscripts/run_after_install-mise.sh:100-139` | Ubuntu対象でmise installと不足分の補助導入を行う |

`lua/config/lazy.lua`は`plugins.lsp.index`を明示的にimportし、LSP設定からConform・lazydevを読み込む。Mason関連とnone-ls.nvimの依存宣言は除去済み。旧 `lsp/_index.lua`・`lsp/none-ls.lua`・`lsp/format.lua` はNV-06で削除した。

## LSPの24件を導入定義と対応させる

「mise定義あり」は管理ソース上の対応を示し、実バイナリの導入・互換性を保証しない。`cmd`を独自定義していないサーバーは、nvim-lspconfig側の定義が必要であり、以下の実行名候補は実機で確認する。

| 有効なLSP | 実行名・指定 | 導入担当・現状 | 設定の根拠 |
| --- | --- | --- | --- |
| astro | nvim-lspconfigの`astro-ls --stdio` | mise `npm:@astrojs/language-server`。プロジェクト内のTypeScriptを使う | `server-register.lua:2` |
| bashls | `bash-language-server start` | mise `npm:bash-language-server` | `after/lsp/bashls.lua:3` |
| biome | プロジェクト内の`node_modules/.bin/biome lsp-proxy`を優先し、なければPATHの`biome` | mise `biome`またはプロジェクト側。Biome設定がなければ起動しない | `after/lsp/biome.lua` |
| cssls / html / jsonls | `vscode-css-language-server` / `vscode-html-language-server` / `vscode-json-language-server`、各`--stdio` | mise `npm:vscode-langservers-extracted` | 各`after/lsp/{cssls,html,jsonls}.lua:3` |
| denols | `deno lsp` | mise `deno` | `after/lsp/denols.lua:3-6` |
| emmet_language_server | 独自cmdなし | mise `npm:@olrtg/emmet-language-server` | `after/lsp/emmet_language_server.lua:1` |
| golangci_lint_ls | 独自cmdなし | mise `go:github.com/nametake/golangci-lint-langserver`と`golangci-lint` | `after/lsp/golangci_lint_ls.lua:1` |
| gopls | 独自cmdなし | mise `go:golang.org/x/tools/gopls` | `after/lsp/gopls.lua:1-9` |
| lua_ls | `lua-language-server` | mise `lua-language-server` | `after/lsp/lua_ls.lua:16` |
| nimls | `nimlsp` | miseのNimを前提に、補助処理の`nimble install -y nimlsp` | `after/lsp/nimls.lua:3`、導入スクリプト82-93行 |
| oxlint | nvim-lspconfigの`oxlint --lsp` | mise `npm:oxlint`。導入・診断の確認範囲は[追加LSPの検証記録](../testing/neovim-extra-lsp-validation.md)を参照 | `server-register.lua:14` |
| marksman | `marksman server` | mise `marksman` | `after/lsp/marksman.lua:3` |
| basedpyright | `basedpyright-langserver --stdio` | mise `npm:basedpyright` | `after/lsp/basedpyright.lua`。型解析・補完・定義ジャンプを担当 |
| ruff | `ruff server` | mise `ruff` | `after/lsp/ruff.lua:3` |
| rust_analyzer | `rust-analyzer` | miseのRustを前提に、補助処理のrustup component追加 | `after/lsp/rust_analyzer.lua:63`、導入スクリプト136行 |
| sqls | 独自cmdなし | mise `go:github.com/sqls-server/sqls` | `after/lsp/sqls.lua:1` |
| svelte | nvim-lspconfigの`svelteserver --stdio` | mise `npm:svelte-language-server`。0.18.6をnpm経由で実導入済み、隔離LSPの初期化・整形・正常終了を確認 | `server-register.lua:21` |
| tailwindcss | 独自cmd・同名の追加設定ファイルなし | mise `npm:@tailwindcss/language-server` | `server-register.lua:22` |
| taplo | `taplo lsp stdio` | mise `taplo` | `after/lsp/taplo.lua:3` |
| vtsls | `vtsls --stdio` | mise `npm:@vtsls/language-server`を追加。Vue用プラグインの配置を解決する設定も追加 | `server-register.lua:24`、`after/lsp/vtsls.lua` |
| vue_ls | nvim-lspconfigの`vue-language-server --stdio` | mise `npm:@vue/language-server`。vue_ls・vtslsの接続は[実機確認記録](../testing/neovim-lsp-verification.md)と下記のNV-06で確認 | `server-register.lua:25` |
| yamlls | `yaml-language-server --stdio` | mise `npm:yaml-language-server` | `after/lsp/yamlls.lua:3` |

`after/lsp/ts_ls.lua:4`は`typescript-language-server`を指定するが、有効化リストは`vtsls`で、`ts_ls`を含まない。NV-02ではvtslsを継続し、ts_lsを同時有効化しない。`eslint.lua`も有効化リストにない。miseの`pipx:ty`には、このリストでの同名LSP有効化がない。他用途の可能性があるため削除しない。

Rust設定は`rustc`と`cargo`も呼ぶ（`after/lsp/rust_analyzer.lua:22-23,84-94`）。rust-analyzerの存在だけでRustプロジェクト全体を検証済みとはしない。

### Astro LSPの確認

設定適用後に、TypeScriptを導入済みのAstroプロジェクトで `.astro` ファイルを開き、`:LspInfo` で `astro` の接続とプロジェクトルートを確認する。

2026-12-28にProot Ubuntu（ARM64）で、`e04d346` にAstroの登録を加えた作業ツリーを隔離検証した。Neovim 0.13.0、nvim-lspconfig `d74c816c`、Astro Language Server 2.17.5、Node.js 24.21.0、TypeScript 6.0.3を使用した。一時プロジェクトでAstroとOxlintの接続、プロジェクト内のTypeScriptの選択、補完候補 `toUpperCase`、型診断 `TS2322` を確認した。同日にProot Ubuntuの `~/.config/nvim/lua/plugins/lsp/server-register.lua` だけをchezmoiで適用した。適用元との差分がないことと、展開済みの登録ファイルから隔離環境でAstro LSPが接続することを確認した。その後、利用者は通常のNeovim設定で、Astroプロジェクトの `.astro` ファイルを開き、`:LspInfo` に `astro` が表示されることを確認した。

保存時整形ではConformがAstro LSPを呼び出す。プロジェクトに `prettier` と `prettier-plugin-astro` が必要。依存を導入したらNeovimを開き直し、保存時の整形を確認する。

同じProot Ubuntuで、Astro LSPの接続直後に一時ファイルを保存すると、従来の1.5秒では整形がタイムアウトした。Astroファイルの待機時間を4秒に変更した作業ツリーを隔離環境で検証し、初回の保存で約2.4秒で整形され、再保存で差分が増えないことを確認した。他のファイルタイプの待機時間は1.5秒。Proot Ubuntuでは `conform.lua` だけをchezmoiで限定適用し、適用後のファイルが作業ツリーと一致することを確認した。2026-12-29に、利用者は適用後の通常のNeovimでAstroファイルを保存し、整形されることを確認した。他環境での接続と保存時整形は未確認。

## 整形・検索・デバッグにも別の依存がある

| 機能 | 外部依存と導入担当 | 根拠・未確認事項 |
| --- | --- | --- |
| Lua・Python・シェル整形 | miseのstylua・ruff・shfmt | `lua/plugins/lsp/conform.lua`。Pythonの処理順序は[専用手順](python-lsp.md)、Termuxでの保存時整形は下記のNV-06の確認範囲を参照 |
| Go整形 | mise `go:golang.org/x/tools/cmd/goimports`を追加 | 同ファイル35行。goplsやgofumptの定義と区別する |
| Web整形 | Biome設定があれば`biome-check`を優先し、なければ`prettierd` | `conform.lua`のWeb用関数。Biomeはプロジェクト内の実行ファイルによる実整形を隔離確認済み |
| Deno整形 | ConformのWebリストを空にしてLSPへfallback | `config/web-project.lua`。編集中のファイルからdeno.json/jsonc/lockを探索し、入れ子のNode lockfileを境界にする |
| Git・GitHub・検索 | gitはbootstrap、gh・lazygit・ripgrep・fdはmiseに定義 | `lua/plugins/utils/snacks/index.lua`、`lua/plugins/ui/toggleterm.lua:21`。rg・fd等の正確な要件は採用したプラグイン版で確認する。gh機能の認証は今回対象外 |
| ファイラー | mise `yazi = "26.9.1"`、lazy.nvimのyazi.nvim | `lua/plugins/ui/yazi.lua`。Yazi側の公開依存は[別一覧](yazi-dependencies.md) |
| クリップボード | `unnamedplus`。OS別providerの明示定義なし | `lua/config/ui.lua:6`。Termux・WSL・SSH・デスクトップで別確認 |
| SKK | lazy.nvimのskkelua.nvimと`~/.skk/dic/SKK-JISYO.*` | `lua/plugins/completion/skkelua.lua:8-15`。辞書取得定義は今回の管理ソースでは見つからない。rank.jsonは利用時の保存データとして内容を読まない |
| 補完用辞書 | 管理ソースの`dict/user_dict.txt` | `lua/plugins/completion/sources.lua:49-50`。実機の個人辞書は読まない |
| Python DAP | miseのpipx:debugpy専用環境と、プロジェクト側の対象Python | dap/adapters.lua。debugpy-adapterをPATHから起動し、対象はvenv・.venv・PATHで選ぶ。[導入と確認](neovim-dap.md) |
| Lua DAP | lazy.nvimのone-small-step-for-vimkindとnluaアダプター | 同ファイル3-17行。確認済み環境での停止・ステップ・変数表示・正常終了は[NV-04の結果](../testing/neovim-dap-verification.md#通常uiの確認完了2026-11-15)を参照 |

## プラグイン本体とビルドはlazy.nvimが担当する

以下は明示的なimportと依存宣言に沿った一覧。プラグイン内部の推移的依存は取得していないため含めない。省略した所有者名は、対応ファイルにあるGitHubリポジトリ名で確認できる。

| 設定ファイル（`lua/plugins/`以下） | 主なプラグイン・直接依存 | 導入時の注意 |
| --- | --- | --- |
| `completion/index.lua`・`luasnip.lua`・`skkelua.lua` | blink.cmp、blink.compat、blink-cmp-dictionary、blink-cmp-conventional-commits、LuaSnip、friendly-snippets、skkelua.nvim | blink.cmpはbuild関数を60000ms待つ。LuaSnipは`make install_jsregexp`を呼ぶ。採用版のビルド要件・Android対応は未確認 |
| `lsp/index.lua`・`conform.lua`・`lazydev.lua` | lspkind.nvim、nvim-lspconfig、blink.cmp、conform.nvim、lazydev.nvim | サーバー実行ファイルとプラグイン本体を別管理にする |
| `utils/nvim-treesitter.lua`・`editor/treesj.lua` | nvim-treesitter、nvim-treesitter-context、treesj | mainブランチ、`:TSUpdate`、config内の14言語install呼び出しがある |
| `dap/index.lua` | nvim-dap-view、nvim-dap、one-small-step-for-vimkind、nvim-dap-virtual-text | プラグイン導入だけでPythonデバッグ環境は完成しない |
| `editor/`のその他のimport | csvview.nvim、in-and-out.nvim、lsp_signature.nvim、md-render.nvim、budoux.lua、mini.surround、mini.test、nvim-autopairs、tiny-cmdline.nvim | md-renderのweb-devicons・budouxは依存宣言でoptionalとコメントされている |
| `ui/`のimport | barbar.nvim、gitsigns.nvim、web-devicons、catppuccin/nvim、indent-blankline.nvim、lualine.nvim、no-neck-pain.nvim、nvim-scrollbar、oil.nvim、quicker.nvim、rainbow-delimiters.nvim、toggleterm.nvim、winresizer、yazi.nvim | アイコン用フォントとクリップボードはOS・端末側も確認する |
| `utils/`のその他のimport | lazygit.nvim、nvim-hlslens、snacks.nvim、which-key.nvim | lazygit.nvim・yazi.nvimの依存にplenary.nvimがある |
| `lua/config/lazy.lua`の直接宣言 | plenary.nvim、web-devicons、vim-operator-replace、vim-operator-user、vimdoc-ja | lockfileの保存と復旧は下記のNV-05のスナップショット運用を使う |

現行のSKK入力はskkeluaが担当する。NV-06では旧skkeletonの設定とコメントアウトされた参照、および `lsp/_index.lua`・`lsp/none-ls.lua`・`lsp/format.lua` を削除した。

UbuntuのAPT定義にはbuild-essential・cmake・makeがあるが、全プラグインのビルド成功を保証しない。tree-sitter CLIはmise、RustコンパイラーはmiseのRustが担当する。パーサー・補完のネイティブモジュールについては、採用revisionの要件を確認して必要なC/C++コンパイラー等を確定する。

<a id="barbar-neovim-013"></a>

### Neovim 0.13でのbarbar.nvimの更新

Neovim 0.13で削除された `BufModifiedSet` をbarbar.nvim v1.9.1が登録すると、`Invalid 'event': 'BufModifiedSet'` が発生する。[設定](../../home/dot_config/nvim/lua/plugins/ui/barbar.lua)では `BufRead`・`BufNewFile` でプラグインを読み込むため、ファイルを指定せずに起動しただけでは問題が表面化しない。

[上流の修正PR #668](https://github.com/romgrk/barbar.nvim/pull/668)では、`BufModifiedSet` が使えない場合に `OptionSet` で `modified` の変化を監視する。修正を含む `master` を追従するため、`version = "^1.0.0"` を外した。以後は正式リリース前の変更も更新対象になる。

同じエラーが出たときは、展開先の `barbar.lua` に旧 `version = "^1.0.0"` が残っていないかと、barbar.nvim本体のコミットを別々に確認する。Neovimの `:lua print(vim.fn.stdpath("data"))` が示すディレクトリの `lazy/barbar.nvim` で `git rev-parse --short HEAD` を実行し、環境別の `lazy-lock.json` にも同じ版が記録されているか確認する。設定を反映済みでも、本体がv1.9.1（`53b5a2f`）なら同じエラーが出る。

1. 展開先に旧設定が残っている場合は、`chezmoi apply --include=files --refresh-externals=never "$HOME/.config/nvim/lua/plugins/ui/barbar.lua"` で設定を反映する。
2. 本体が旧版の場合は、Neovimをファイル指定なしで起動して `:Lazy update barbar.nvim` を実行する。更新後に本体と `lazy-lock.json` が互換修正（`a4bef5b`）を含むコミットを指すことを確認する。以前のlockfileを使って `:Lazy restore` を実行すると、本体もその版に戻る。
3. 既存のテキストファイルを指定してNeovimを起動し、エラーが出ないことを確認する。編集時に未保存マークが表示され、保存時に消えることも確認する。

[Termuxの実機記録](../testing/termux-checklist.md#neovimの起動確認)に更新前後の版と確認範囲を記載した。

<a id="editprompt-snippets"></a>

### editpromptでCodexスニペットが表示されないとき

`:setlocal filetype?` が `markdown` でも `:LuaSnipListAvailable` に `cxissue` が出ない場合は、そのペインで `:lua print(vim.fn.stdpath("config"))` が示す設定ディレクトリの `snippets/markdown.json` を確認する。ネイティブTermuxとProot Ubuntuでは、chezmoiのソースとNeovimの展開先がそれぞれ異なる場合がある。

1. editpromptを起動した環境で、`chezmoi source-path` が示すGitの作業ツリーにPR #49のスニペット変更（`db49db2`）が入っているか確認する。
2. 展開先が `$HOME/.config/nvim` の場合は、`chezmoi cat --refresh-externals=never "$HOME/.config/nvim/snippets/markdown.json"` の出力に `cxissue` が含まれることを確認し、次のコマンドでスニペットを反映する。

   ```shell
   chezmoi apply --include=files --refresh-externals=never "$HOME/.config/nvim/snippets/markdown.json"
   ```

3. tmuxのAlt+qは起動済みの編集ペインに戻る。編集中の内容の扱いを確認してからNeovimを終了し、Alt+qで開き直して `cxissue` の候補表示と展開を確認する。

<a id="editprompt-proot-tmux"></a>

#### TermuxのtmuxからProot Ubuntuでeditpromptを使う

Alt+qで編集ペインを作るのは、キーを受け取ったtmuxサーバーである。Termuxのtmuxペイン内でProot Ubuntuに入った直後は、Alt+qでTermux側のNeovimが起動する。

1. Termux側で `chezmoi apply --include=files --refresh-externals=never "$HOME/.config/tmux/tmux.conf"` を実行する。開いているtmuxでは `Ctrl+s`、`r` の順に押して設定を読み直す。
2. Proot Ubuntu側では、次の2ファイルを反映する。`nvim`、`tmux`、`editprompt` はProot Ubuntu側で使えるようにしておく。

   ```shell
   chezmoi apply --include=files --refresh-externals=never \
     "$HOME/.config/shell/env.sh" "$HOME/.config/tmux/tmux.conf"
   ```

3. Proot Ubuntuの対話シェルを開き直し、`tmux_proot` を実行する。外側のtmuxは、このペインのAlt+qだけをProot側のtmuxへ渡す。編集ペインで `:lua print(vim.v.progpath, vim.fn.stdpath("config"))` を実行し、両方がProot Ubuntu側を指すことを確認する。
4. Proot側のtmuxからデタッチすると転送が終わる。内側のprefixを送るには、`Ctrl+s` を2回押してから `d` を押す。

##### 利用時の注意点

- Proot Ubuntuだけで作業する日は、Termuxの通常シェルからProot Ubuntuへ入り、その中でtmuxを起動すれば、キー操作が一段で済む。Termux側のペインも使う日は `tmux_proot` でProot側のセッションを開く。
- 二重tmuxでは外側が先にキーを受け取る。上の転送は `tmux_proot` の起動中に使うペインのAlt+qだけに適用する。ほかの操作は、どちらのtmuxに届くかを確かめてから行う。
- セッションを残す場合はデタッチする。`kill-server` は対象サーバーの全セッションを終了するため、実行前に `tmux display-message -p '#{socket_path}'` で接続先を確かめる。
- コピーや貼り付けに問題がある場合は、操作したtmuxとeditpromptの起動環境を確認する。Androidとの連携に必要なツールは[Termuxでの導入手順](dependencies.md#導入対象と不足分の判定)を参照する。

##### Codexが再調査するときの確認順序

1. どの環境でtmuxを起動し、どのペインでProot Ubuntuに入ったかを確認する。対象ペインでtmuxのソケットと `command -v tmux nvim editprompt` を確認し、実際に開いた編集ペインでも上のNeovimコマンドで起動先を確かめる。
2. スニペットの欠落は、対象環境のchezmoiソース、展開済みJSONにあるトリガー、LuaSnipの登録結果の順に比較する。barbar.nvimのエラーは、展開済み設定、本体のコミット、`lazy-lock.json` を別々に確認する。
3. 再現には隔離ソケットとダミーの編集コマンドを使う。実機では入力途中のプロンプトの送信や編集ペインの終了が利用者の作業に影響するため、実行前に対象と許可を確認する。

[調査結果と検証範囲](../testing/termux-checklist.md#termux-proot-editprompt)を参照する。

### nvim-scrollbar v2への移行

`ui/nvim-scrollbar.lua` はv2の設定書式を使う。v2はすでに `main` へ統合されているため、別のブランチ指定は追加しない。必要なNeovimは0.11以上。[公式の移行案内](https://github.com/petertriho/nvim-scrollbar/issues/121)と[設定の対応表](https://github.com/petertriho/nvim-scrollbar/blob/main/docs/migration.md)を参照する。

| 以前の設定 | v2での設定 |
| --- | --- |
| `hide_if_all_visible = true` | `scrollbar.hide_if_all_visible = true` |
| `show_in_active_only = true` | `scrollbar.visibility = "active"` |
| `excluded_filetypes` | `exclude.filetypes` |

除外対象の `prompt`・`cmp_docs`・`cmp_menu`・`noice` はリスト形式で引き継ぎ、v2の既定リストを置き換える。VSCode内での無効化と `VeryLazy` での読み込みも維持する。

2026-11-23の移行前の確認では、導入済みプラグインとlockfileは通知を追加した旧版の `00fe857` を指していた。設定の修正だけでプラグイン本体がv2になるわけではない。利用者が適用するときは、次の操作を行う。

1. `chezmoi apply --exclude=scripts --refresh-externals=never "$HOME/.config/nvim/lua/plugins/ui/nvim-scrollbar.lua"` で設定を反映する。
2. Neovimで `:Lazy update nvim-scrollbar` を実行し、本体もv2の `main` へ更新する。この操作は[lockfileも更新する](https://lazy.folke.io/usage)。
3. Neovimを再起動し、通知・設定エラーが出ないこと、アクティブな画面だけに表示されること、全行が収まる場合と除外ファイルタイプで非表示になることを確認する。

Codexは実環境への適用とプラグイン更新を行っていない。検証ではv2の `4d2551c` の公開Luaソースを一時領域に置き、隔離HOMEのNeovim 0.12.6で旧設定の拒否を再現した。修正後は `setup()` が成功し、正規化後の表示条件・除外4種類・minimap無効を確認した。VSCode条件も確認済み。

その後、利用者が `chezmoi apply` と `:Lazy update nvim-scrollbar` を実行して再起動し、通知の解消とスクロールバーの正常動作を確認した。

### キーマップの衝突整理（2026-11-23）

リーダーキーはSpace。独自のグローバル設定で競合していた割り当てを次のキーへ移した。

| 操作 | 以前のキー | 変更後のキー |
| --- | --- | --- |
| CSVの表形式表示を切り替える | `<Space>sc` | `<Space>cv` |
| SnacksでLSPの参照一覧を表示する | `gr` | `grr` |
| SnacksでLSPの宣言一覧を表示する | `gD` | `<Space>lD` |
| `oldfiles` で履歴ファイルを一覧表示する | `<Space>fr` | `<Space>fR` |
| Snacksのpickerで通知履歴を検索する | `<Space>n` | `<Space>sn` |

`<Space>sc` はコマンド履歴、`<Space>fr` は最近使ったファイルのpicker、`<Space>n` は通知履歴表示として維持する。`gD` はLSP接続時のバッファ限定設定で宣言へ直接ジャンプする。Snacks内の `<Space>sb` の重複は1件へまとめた。参照一覧を `grr` へ移し、`gr` の即時実行をなくすことで、リネームの `grn` や実装ジャンプの `gri` を入力できるようにした。

Quickerは `opts.keys` からQuickfix限定の `>`・`<`・`gr` を登録する。`<C-j><Space>f` の検索では、Oilのディレクトリを優先し、それ以外では `vim.fn.expand("%:p:h")` で現在のファイルのディレクトリを取得する。LazyGitの説明文もlazy.nvimが認識する `desc` フィールドへ修正した。`oldfiles` はキー入力だけでコマンドを実行する。

回帰テストは `python3 -B -m unittest discover -s tests -p test_neovim_keymaps.py -v` で実行する。修正前は7件中6件が失敗し、修正後は7件すべてが成功した。全体の `make check` はunittest 381件・Bats 18件成功、skipなし。

別途、隔離HOMEのNeovim 0.12.6と導入済みlazy.nvimで49プラグインの定義を解析し、独自グローバルキー118件の重複がないことを確認した。LSPの処理と外部検索を記録用関数に置き換え、キー列を一括投入して、参照・リネーム・実装・宣言・CSV・履歴の実行先を確認した。Quickerでは一時ファイルだけを使い、前後の行の表示・非表示・内容更新を実プラグインで確認した。

その後、利用者が `chezmoi apply` で設定を適用し、通常画面で `grn`・`gri`・`grr` によるシンボル名のプロジェクト全体でのリネーム・実装ジャンプ・参照一覧表示を確認した。

Quickfixでは、利用者がテスト用の `sample.txt` の検索結果2件を使い、`>` による前後の行の表示、`<` による非表示、1件目の編集後の `gr` による内容更新を通常画面で確認した。LSPの3キーとQuickfixの3キーは、実機確認まで完了した。

利用者は `<Space>cv` のdescriptionが `[csv]表形式の表示切替` であることを通常画面で確認した。`<Space>lD`・`<Space>fR`・`<Space>sn` も、descriptionがそれぞれ `[lsp]宣言一覧表示`・`[file]履歴ファイルの一覧表示`・`[notification]通知履歴を検索` となり、対応する処理が実行されることを確認した。

実環境への適用は利用者が次のコマンドで行う。

```shell
chezmoi apply --exclude=scripts --refresh-externals=never \
  "$HOME/.config/nvim/lua/config/keymaps.lua" \
  "$HOME/.config/nvim/lua/plugins/editor/csvview.lua" \
  "$HOME/.config/nvim/lua/plugins/ui/quicker.lua" \
  "$HOME/.config/nvim/lua/plugins/utils/lazygit.lua" \
  "$HOME/.config/nvim/lua/plugins/utils/snacks/index.lua"
```

適用後はNeovimを再起動する。設定の再読み込みだけでは旧キーが残る場合がある。通常の編集画面で `grn`・`gri`・`grr` と表の変更後キーを確認し、Quickfixでは `>`・`<`・`gr` を確認する。Codexは実環境への適用とプラグイン更新を行っていない。

### キーマップdescriptionの日本語化

手動定義の英語descriptionを日本語へ置き換え、説明のなかった共通操作・検索・SKK切り替えなどにも `desc` を追加した。キー、モード、実行先は維持する。Oil・CSVの独自キーにも日本語の説明を指定する。

今回日本語化した説明は、Snacksと同じ `[処理の種類]処理の内容` の書式に統一する。分類は `[lsp]`・`[edit]`・`[navigation]` などのタグで明示し、補完には `[completion]`、SKKには `[input]` を使う。表示例は `[lsp]シンボル名を変更`、`[edit]囲み文字を追加`、`[completion]候補を表示・説明を表示`。既存のタグを二重に付けず、未登録の説明は原文を維持する。

内部生成される説明文は `config/keymap-descriptions.lua` で表示時に変換する。which-keyは `replace.desc`、Snacksはキーマップ一覧の `transform` を使う。Snacksでは一覧用のマップをコピーして説明欄を変換し、日本語も検索対象へ追加する。SKKの言語マップを確認できるよう、一覧の対象に `l` モードを含めた。

| 対象 | 対応する範囲 |
| --- | --- |
| 手動定義 | 共通操作、DAP、Yazi起動、Markdown、Oil、CSV、検索、SKK切り替えなどの実際の `desc` を日本語化 |
| 内部生成 | Neovim標準、blink.cmp、skkelua、mini.surround、TreeSJ、DAP画面の既知の説明をwhich-keyとSnacksの一覧で日本語表示 |
| 未登録の文言 | 原文を維持。プラグイン更新などで新しい説明が増えても表示を妨げない |

blink.cmpの `blink.cmp: `、skkeluaの `skkelua` など、内部判定に使われる元の説明は書き換えない。このため `:map` や `ExportKeymaps` では内部生成分の英語が残る。YaziのF1ヘルプなど、プラグイン専用画面に直接書かれた文章も今回の表示変換には含めない。

検証では、既存分を含むキーマップ回帰テスト11件と、全体のunittest 385件・Bats 18件が成功し、skipはなかった。変更したLua 18ファイルも警告・エラーなし。隔離HOMEのNeovim 0.12.6と実プラグインで、which-keyの既定説明155件の変換、既定の説明整形、Snacksの一覧描画と日本語の検索用テキスト、元の `desc`・キー・コールバックの維持を確認した。49プラグインの定義解析では、lazy.nvimのキー説明100件が日本語になった。

適用するときは次を実行し、Neovimを再起動する。

```shell
chezmoi apply --exclude=scripts --refresh-externals=never "$HOME/.config/nvim/lua"
```

利用者は、最初の日本語化を `chezmoi apply` で適用し、Neovim起動後に以前英語だったdescriptionが日本語になったことを確認した。その後、分類付き書式へ統一し、隔離環境でwhich-keyとSnacksの描画・検索・元のマップの維持を確認した。利用者が書式統一後の設定も適用し、通常画面で日本語descriptionが指定の書式になっていることを確認した。

通常画面では `<Space>?` のwhich-key表示と、`<Space>sk` のキーマップ一覧を確認する。補完・囲み文字・SKKが有効な状態でも分類付きの日本語表示を確認し、従来のキー操作を試す。Codexは実環境への適用を行っていない。

## 環境別に移行完了を判断する

| 環境 | 管理ソース上の状態 | 利用者が確認する範囲 |
| --- | --- | --- |
| ネイティブUbuntu・WSL Ubuntu | mise設定とAPT導入処理の対象 | PATH、LSP起動、保存整形、補完、クリップボード。WSLではWindows連携を別確認 |
| proot Ubuntu | Ubuntu用mise・APTの対象、Homebrewは除外 | ゲスト内の実行ファイルを選ぶこと、ビルド、clipboard、デバッグ接続。ホストのPREFIXとの混同を避ける |
| Termux本体 | Neovim設定は除外していないがUbuntu用mise設定と導入3スクリプトは除外 | 専用bootstrapと `make bootstrap-neovim-tools` で不足分を導入する。[導入手順](dependencies.md#neovim用ツールの一括導入)に従い、Linux ARM64配布物の流用成功を前提にしない |
| その他のLinux | Neovim設定は除外していないがUbuntu用mise・APTは対象外 | OS側の導入担当を先に決める。systemd・keyringを本タスクの前提にしない |

根拠は`home/.chezmoiignore:17-30`とAPT・mise導入スクリプト。Termuxではmise本体の初期導入と、Ubuntu向けツール一覧の適用を区別する。

## 修正候補と推奨順序

NV-01はソース修正済み。利用者から設定の実適用成功報告があり、初回取得・失敗復旧の実機確認は残る。NV-02は導入定義とVue連携を修正済み。利用者から4ツールの導入成功報告があり、Svelteは[当時の復旧記録](../reviews/neovim-history.md#svelteのaube依存解決失敗と復旧2026-11-13)で実導入と隔離起動を確認した。Vueは利用者の通常操作と依存追加後の診断確認が成功した。

NV-03は主力言語・汎用LSP・追加5サーバーの段階的な確認まで対応済み。Web分岐とBiome起動は利用者が確認し、Tailwindの依存を備えた構成の通常UI確認も成功し、Mason参照の除去はソースで対応済み。NV-03は確認済みの範囲で完了し、sqlsのDB機能と未確認環境は別途の確認対象として残す。

NV-04は設定修正・依存導入と、確認済み環境での通常UI確認まで完了した。NV-05はPython CLI・共通関数・Git除外を実装し、実機の保存・復元準備と一時領域への原本復元を確認した。利用者がLazy restore後の主要機能も確認した。NV-06は旧LSP・整形・SKK設定を削除済み。ソース上の事実と、ダミーで再現した不具合、通常設定での実機確認を区別する。

| ID | 重要度・工数 | 区分・現状 | 次の作業と受け入れ条件 |
| --- | --- | --- | --- |
| NV-01 | Medium / Small | 信頼性・ソース修正済み。利用者から設定の適用成功報告あり。修正前の取得失敗時に未定義の`out`を表示してエラーになることをダミーで再現した | 同じ親ディレクトリの一時領域へ取得し、成功後に配置する。失敗時は自分の一時領域だけを削除して非0で終了する。回帰テスト10件が成功。実通信と実機確認は未実施 |
| NV-02 | Medium / Medium | DF-09後続・導入定義とVue/vtsls連携は修正済み。確認範囲はNV-03・NV-06を参照 | 回帰テスト8件が成功。その後Svelteの実導入と隔離LSPを確認。主要言語の接続とBiomeのフォルダ内・別cwdでの起動は利用者が確認済み。残る追加サーバーと環境別の範囲はNV-03で整理する |
| NV-03 | Medium / Medium | 完了（確認済み環境・用途の範囲）。Mason依存宣言・setup・移行用切替を除去 | 23サーバーの登録と補完・整形を回帰検証。利用者が各確認用プロジェクトで接続・実行パス・root・補完・診断・保存時整形の維持とMason未読み込みを確認。sqlsのDB機能と他環境は未検証として残し、既存Masonデータは保持 |
| NV-04 | Medium / Medium | 完了（確認済み環境・用途）。登録・Python選択・UIイベント・キー操作を修正しdebugpyを導入 | 回帰22件と全体unittest 269件・Bats 18件が成功。利用者がPython・Luaの停止・ステップ・変数表示・処理完了・UI・キー操作・正常終了を確認。[結果](../testing/neovim-dap-verification.md#通常uiの確認完了2026-11-15)を参照。他環境やPython版は別途確認 |
| NV-05 | Medium / Medium | 完了（確認済み環境・用途）。スナップショット運用と実復旧後の主要機能を確認 | Neovim本体はlatestを維持し、miseの一括更新に含める。他環境と取得元消失時の復旧は別途確認 |
| NV-06 | Low / Small | 旧LSP・整形と旧skkeletonの設定6ファイル、およびコメントアウトされた参照を削除 | Termux本体の通常起動でLSP接続・保存時整形・SKK入力を確認済み |

移行開始時はNV-02→NV-03を先行し、NV-04を別PR、NV-05の版選定を後続とする案だった。現在はNV-03〜NV-06の実装と確認済み範囲での実機確認を終え、Neovim本体の固定はNV-05の残件から外している。残件はNV-01の初回取得・失敗復旧、sqlsの実DB機能、他環境の検証、取得元消失時の復旧として個別に扱う。

### NV-06適用後のTermux実機確認

2026-11-21、利用者がTermux本体のNeovim 0.12.6で、Lua・Python・Bash・ZshのLSP接続、診断の発生と解消、保存時整形を確認した。skkeluaは `<C-j>` で切り替えられ、漢字変換を含む日本語入力ができた。

- PythonはRuffの接続とimportに関する診断、保存時の未使用import削除を確認した。Goは `golangci-lint-langserver` 経由の `errcheck` 診断と、goimportsによるimport追加を確認した。
- BiomeプロジェクトではBiome LSPが接続し、保存時整形には `biome-check` が選ばれた。Denoプロジェクトには `denols` が接続し、`vtsls` は接続しなかった。YAMLは確認用の `format-check.yaml` で保存時整形ができた。
- Vueでは `vue_ls` と `vtsls` の接続を確認した。Svelteは `~/.local/bin/svelteserver` で接続し、診断と保存時整形を確認した。Tailwindは `~/.local/bin/tailwindcss-language-server` で接続し、クラス名の補完を確認した。


<a id="nv-05のスナップショット設計2026-11-17"></a>

## lockfileスナップショットの保存と復旧

必要時に各環境のlockfileを保存し、利用者が明示操作で復旧する。以下は実装済みの保存形式と操作仕様で、当時の設計・実装記録は[対応履歴](../reviews/neovim-history.md#nv-05の実装と確認記録2026-11-17)へ分離した。実機のlockfileは今回読んでいない。

### 方針と既存構成

普段は各環境でプラグインを更新し、LSP・補完・Treesitter等の変更前に手動で保存する。スナップショットと設定のGit履歴を組み合わせて復旧する。Neovim本体はlatestを維持する。外部ツールの版管理は[更新方針](tool-version-policy.md)に従い、スナップショットの操作で版を変更しない。

- `home/.chezmoiignore`は`.config/nvim/lazy-lock.json`を展開対象から除外している。Git側でも`.gitignore`にソース側の`/home/dot_config/nvim/lazy-lock.json`を明示している。既存のchezmoi除外は維持する。
- Bashは`home/dot_bashrc`、Zshは`home/dot_zsh/path.zsh`から共通の`home/dot_config/shell/env.sh.tmpl`の展開結果を読む。共通関数の定義をここから読み込めば、Zshだけのfunctionsディレクトリへ重複配置せずに済む。
- 旧手動配置の`~/scripts/shell/funciton.sh`は互換処理として維持し、今回の機能を追加しない。既存関数との名前の衝突時は上書きせず警告する。

### 保存先とファイル構成

保存先は`${XDG_STATE_HOME:-$HOME/.local/state}/dotfiles/neovim-snapshots/<app>/`。`app`は`NVIM_APPNAME`、未設定・空なら`nvim`とし、実装では単一のディレクトリ名だけを受け付ける。環境名の任意ラベルは記録用であり、chezmoiの環境判定には使わない。

```text
~/.local/state/dotfiles/neovim-snapshots/nvim/
  20261116T130000Z-a1b2c3d4/
    lazy-lock.json
    metadata.json
```

IDはUTC日時とランダム値で作り、同時保存と同秒保存でも既存データを上書きしない。メモやホスト名をパスに使わない。XDGの指定は絶対パスに限り、保存先がdotfilesのソース内になる指定は拒否する。プロファイルが同じでも、HOMEを共有する環境は同じ保存領域を使うため、必要ならラベルで区別する。

スナップショット専用ディレクトリ以下は0700、ファイルは0600で作る。XDG_STATE_HOMEとdotfilesの共用親は本人所有かつ他者の書き込み不可とし、読み取り・通過権限は許容する。条件に合わない既存領域の権限は自動変更せずエラーにする。保存先のシンボリックリンクによる意図しない書き込みを拒否し、Termuxでもアプリ専用領域を使う。共有ストレージや一時領域へは置かない。自動削除・世代数制限・クラウド同期は実装に含めない。

### 記録形式

`lazy-lock.json`は読み取ったバイト列をそのまま保存する。JSONがオブジェクトであることと、各エントリーのbranch・commitの形式を検証する。独自項目があっても書き換えない。想定外の形式は保存前に理由を示して止める。形式を変更する場合は対象lazy.nvimの仕様を確認する。

`metadata.json`はUTF-8のJSONとし、次の項目を記録する。

| 項目 | 内容 |
| --- | --- |
| `schema_version` | 初版は1。対応しない版は読み取りを止める |
| `id` / `created_at` | ディレクトリIDとUTCのISO 8601日時 |
| `label` / `note` | 利用者が明示した環境ラベルとメモ。省略可能 |
| `app_name` / `platform` / `architecture` | アプリ名・OS・CPU。ホスト名や環境変数一覧は取得しない |
| `lockfile` | 元ファイルの絶対パス・SHA256・バイト数・エントリー数 |
| `dotfiles` | 明示されたソースのコミットID、追跡対象の変更有無、未追跡ファイルの有無 |
| `neovim` | PATH上の実行ファイルのパスと`nvim --version`の先頭行 |
| `lazy_nvim` | 実配置先とGitコミットID。取得できなければnullと理由 |
| `config_application` | 常に`unverified`。ソースと展開済み設定の一致を保証しない |
| `warnings` | 未コミット変更・取得できない版情報等の説明 |

GitからはコミットIDと変更有無だけを取り、差分本文・未追跡ファイルの内容・リモートURLを保存しない。statusではfsmonitor等の外部補助処理とインデックス更新を無効にする。変更がある場合も保存は可能とするが、コミットだけでは設定を再現できない旨を表示する。大きな変更前には設定のコミットも推奨する。

版取得は通常のNeovim起動を使わず、`--version`とローカルGit参照だけで行う。版情報が不足した場合も、有効なlockfileと設定コミットがあれば警告付きで保存する。プラグインの実配置とlockfileの一致、パーサー・LSP・ビルド成果物の版は確認済みと扱わない。

### 共通関数とCLI

関数名は`nvim_snapshot`、実処理は`nvim-snapshot.py`とする。共通関数は実行ファイルの存在を確認し、引数をそのまま渡して終了コードを返す。source時にコマンドを実行せず、PATH・カレントディレクトリ・umask・シェルオプションを変更しない。

| 操作例 | 仕様 |
| --- | --- |
| `nvim_snapshot save --source /path/to/dotfiles --label proot --note "LSP変更前"` | 対象ソースを必須指定し、無関係な作業ディレクトリのコミットを記録しない。保存成功時はIDと保存先を表示 |
| `nvim_snapshot list` | 完成した保存データだけを日時順に表示。保存先がなければ作成せず、空一覧で成功 |
| `nvim_snapshot show ID` | 記録情報と整合性を表示。lockfile本文やプラグイン名一覧は通常出力しない |
| `nvim_snapshot prepare ID --source /path/to/dotfiles` | 保存時と現在の設定コミット・変更状態・版情報を比較し、復旧手順を表示。ファイルは変更しない |

lockfileの既定値は`${XDG_CONFIG_HOME:-$HOME/.config}/<app>/lazy-lock.json`。lazy.nvimの既定配置先は`${XDG_DATA_HOME:-$HOME/.local/share}/<app>/lazy/lazy.nvim`とし、使用する版の標準パスと一致するか確認する。独自設定向けに`--lockfile`と`--lazy-dir`の明示指定を用意し、広範囲の探索は行わない。

`save`では元ファイルの内容を一度だけ読み、同じバイト列からJSON検証・SHA256計算・保存を行う。Neovim終了後の保存を推奨し、読み取り中の置換・更新を検出したら再試行を案内する。保存先と同じ親の非公開一時ディレクトリで書き込みを完了し、完成したディレクトリだけを公開する。失敗時は自分の一時領域だけを後始末する。

終了コードは成功0、引数不正2、入出力・形式・整合性の失敗1とする。シェル経由のコマンド文字列やevalを使わず、引数配列で呼び出す。スナップショット内のID・パス・メモを実行命令として使わない。

Pythonは既存テストと同じ3.11以上、標準ライブラリだけを使う。既存のGit・Neovim以外の新しいツールは追加しない。source先の指定によってchezmoi設定の読み取りも不要にする。外部通信、パッケージ操作、秘密情報の取得、プラグインの起動は行わない。

### 復旧と保持する範囲

実装は復元準備までとし、自動上書きは行わない。Neovimを終了し、現在の設定変更とlockfileを退避してから、保存したコミットの設定とlockfileを組み合わせて復旧する。Git履歴は破壊せず、設定変更はレビューできる差分としてソースへ戻す。必要な適用・プラグイン取得は利用者が別操作で行う。

スナップショットはプラグイン本体のバックアップではない。取得元の消失、ローカル修正、Treesitterパーサー、外部ツール、ビルド環境の差は復元できない。lazy.nvimのコミットは記録するが自動的に切り替えず、既存配置を保護する。実際の復元コマンドと取得範囲は、対象版の公式資料と隔離環境で確認してから手順へ記載する。


### 配置と復旧の手順

以下は通常のnvimプロファイルを使う場合の手順。独自XDGやNVIM_APPNAMEがある場合は、保存記録のパスに合わせる。以下は実適用・上書き・プラグイン取得を伴う利用者向けの手順。保存IDは2026-11-17の記録例であり、実行時は自分の保存IDとパスを選ぶ。確認のためだけに正常な環境を巻き戻す必要はない。

1. 実機のenv.shに独自変更がないか、次の限定差分を確認する。問題なければ3ファイルだけを適用し、新しいBashまたはZshを開く。

   ```sh
   chezmoi diff -- ~/.config/shell/env.sh ~/.config/shell/functions.sh ~/.local/bin/nvim-snapshot.py
   chezmoi apply --include=files --refresh-externals=never ~/.config/shell/env.sh ~/.config/shell/functions.sh ~/.local/bin/nvim-snapshot.py
   type nvim_snapshot
   ```

2. dotfilesのソースをカレントディレクトリにし、次で一覧・整合性・復元準備を確認する。例に使う保存時点には未コミット変更があるため、コミットだけで当時の設定を再現できるとは扱わない。

   ```sh
   nvim_snapshot list
   nvim_snapshot show 20261117T031547Z-41a4638b
   nvim_snapshot prepare 20261117T031547Z-41a4638b --source "$PWD"
   ```

3. 実際のプラグイン復旧を試す場合だけ、Neovimを終了し、現在の設定変更を別途保全する。設定を戻す必要があれば、記録コミットを基準にソースの差分を確認してから修正する。現在のlockfileも次のsaveで退避し、表示された保存IDを控える。

   ```sh
   nvim_snapshot save --source "$PWD" --note "復旧直前の退避"
   ```

4. showで整合性を確認した保存データから、lockfileを戻す。次は既存ファイルを上書きする操作なので、手順3の退避とパスを確認してから実行する。

   ```sh
   cp -- "$HOME/.local/state/dotfiles/neovim-snapshots/nvim/20261117T031547Z-41a4638b/lazy-lock.json" "$HOME/.config/nvim/lazy-lock.json"
   ```

5. 必要な設定を適用した上でNeovimを開き、`:Lazy restore`を実行する。導入済みlazy.nvimのヘルプでは、lockfileの版へプラグインを戻す操作と説明されている。通信やビルドが発生する可能性がある。通常の起動、LSPの接続・補完・診断、保存時整形、Treesitterの表示、DAPを確認する。

6. 問題があればNeovimを終了し、手順3の保存原本と保全した設定へ戻す。確認した環境・成功・失敗・警告を記録する。現在の配置を削除するLazy cleanや、Git reset等は復旧手順に含めない。


### 保存データと復旧操作の関係

```mermaid
flowchart TD
    A[環境ごとのlazy-lock.json] -->|save: 原本を保存| S[保存IDのディレクトリ]
    M[設定コミット・版・変更有無] -->|save: 記録| S
    S --> J[lazy-lock.jsonとmetadata.json]
    J -->|show / prepare| C[整合性・現在の設定との対応を確認]
    C --> B[現在の設定とlockfileを退避]
    B --> R[利用者が原本を戻す]
    R --> L[利用者がLazy restoreを実行]
```

prepareはファイルを変更しない。保存データはプラグイン本体や外部ツールのバックアップではなく、取得元消失時の復旧を保証しない。確認済み範囲と残件は本書のNV管理表、実機の保存・復旧結果は[対応履歴](../reviews/neovim-history.md#lazy-restore後の利用者確認2026-11-17)を参照する。

## 過去の節への案内

旧リンクとの互換性のため、移管した節への案内を残す。現行の操作は本書、当時の提案・結果は履歴を参照する。

<a id="mason除去前の確認手順履歴"></a>

- [Mason除去前の確認手順（履歴）](../reviews/neovim-history.md#mason除去前の確認手順履歴)

<a id="自動検証と調査の限界"></a>

- [自動検証と調査の限界](../reviews/neovim-history.md#自動検証と調査の限界)

<a id="nv-01の修正と回帰検証2026-11-13"></a>

- [NV-01の修正と回帰検証（2026-11-13）](../reviews/neovim-history.md#nv-01の修正と回帰検証2026-11-13)

<a id="nv-02の定義追加とvue連携2026-11-13"></a>

- [NV-02の定義追加とVue連携（2026-11-13）](../reviews/neovim-history.md#nv-02の定義追加とvue連携2026-11-13)

<a id="nv-03の検証モード2026-11-13履歴"></a>

- [NV-03の検証モード（2026-11-13・履歴）](../reviews/neovim-history.md#nv-03の検証モード2026-11-13履歴)

<a id="svelteのaube依存解決失敗と復旧2026-11-13"></a>

- [Svelteのaube依存解決失敗と復旧（2026-11-13）](../reviews/neovim-history.md#svelteのaube依存解決失敗と復旧2026-11-13)

<a id="vueのaubeランチャー探索修正2026-11-14"></a>

- [Vueのaubeランチャー探索修正（2026-11-14）](../reviews/neovim-history.md#vueのaubeランチャー探索修正2026-11-14)

<a id="継続する実機確認"></a>

- [継続する実機確認](../reviews/neovim-history.md#継続する実機確認)

<a id="luaプラグインの開発用テスト"></a>

- [Luaプラグインの開発用テスト](../reviews/neovim-history.md#luaプラグインの開発用テスト)

<a id="pythonの提供元統一"></a>

- [Pythonの提供元統一](../reviews/neovim-history.md#pythonの提供元統一)

<a id="web分岐と汎用lspの継続確認2026-11-15"></a>

- [Web分岐と汎用LSPの継続確認（2026-11-15）](../reviews/neovim-history.md#web分岐と汎用lspの継続確認2026-11-15)

<a id="追加lspの用途と確認状況2026-11-15"></a>

- [追加LSPの用途と確認状況（2026-11-15）](../reviews/neovim-history.md#追加lspの用途と確認状況2026-11-15)

<a id="mason依存の除去2026-11-15"></a>

- [Mason依存の除去（2026-11-15）](../reviews/neovim-history.md#mason依存の除去2026-11-15)

<a id="本ブランチの終了範囲と引継ぎ"></a>

- [本ブランチの終了範囲と引継ぎ](../reviews/neovim-history.md#本ブランチの終了範囲と引継ぎ)

<a id="nv-04の不具合再現2026-11-15"></a>

- [NV-04の不具合再現（2026-11-15）](../reviews/neovim-history.md#nv-04の不具合再現2026-11-15)

<a id="nv-04の修正と依存導入2026-11-15"></a>

- [NV-04の修正と依存導入（2026-11-15）](../reviews/neovim-history.md#nv-04の修正と依存導入2026-11-15)

<a id="uv管理pythonの追加検証2026-11-15"></a>

- [uv管理Pythonの追加検証（2026-11-15）](../reviews/neovim-history.md#uv管理pythonの追加検証2026-11-15)

<a id="利用者による適用と通常起動の確認"></a>

[利用者による適用と通常起動の確認](../reviews/neovim-history.md#利用者による適用と通常起動の確認)を参照する。

<a id="通常起動の報告と展開状態2026-11-15"></a>

[通常起動の報告と展開状態（2026-11-15）](../reviews/neovim-history.md#通常起動の報告と展開状態2026-11-15)を参照する。
