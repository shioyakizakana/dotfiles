#!/usr/bin/env bash
set -euo pipefail

log() {
  printf "\n=== %s\n" "$*"
}

INSTALL_APPROVED=0
INSTALL_CANCELLED=0

list_missing_mise_tools() {
  local diagnostics missing status=0
  diagnostics="$(mktemp)" || return "$?"
  missing="$(mise --cd "$HOME" ls --missing --no-header 2>"$diagnostics")" || status=$?
  # mise lsは未解決ツールを一覧から落とし、警告だけで正常終了する場合がある。
  if [[ -s "$diagnostics" ]]; then
    printf '%s\n' "$(<"$diagnostics")" >&2
    [[ "$status" != 0 ]] || status=1
  fi
  rm -f -- "$diagnostics" || return "$?"
  if [[ "$status" != 0 ]]; then
    log "miseの不足確認を完了できないため停止しました。診断内容を確認して再実行してください。" >&2
    return "$status"
  fi
  printf '%s\n' "$missing"
}

confirm_install() {
  local answer
  [[ "$INSTALL_APPROVED" == 1 ]] && return 0
  if ! read -rp "不足している開発ツールを導入しますか? [y/N]: " answer; then
    log "確認入力を取得できないため中止します。" >&2
    return 1
  fi
  if [[ ! "$answer" =~ ^[Yy]$ ]]; then
    log "導入を中止しました。次回の適用で再試行できます。"
    INSTALL_CANCELLED=1
    # 内部では中止を区別し、CLIでは正常な辞退として扱う。
    return 20
  fi
  INSTALL_APPROVED=1
}

# rustupコンポーネントの導入
install_rustup_component() {
  local component="$1"
  local installed name _

  if ! command -v rustup >/dev/null 2>&1; then
    log "rustupが見つかりません。"
    return 1
  fi

  if ! installed=$(rustup component list --installed); then
    log "rustupのコンポーネント一覧取得に失敗しました。"
    return 1
  fi

  # 一覧取得後に比較し、パイプの途中終了を未導入と取り違えない。
  while read -r name _; do
    if [[ "$name" == "$component" || "$name" == "$component"-* ]]; then
      log "${component} はインストール済みです。"
      return 0
    fi
  done <<<"$installed"

  log "${component} をインストールします。"
  confirm_install || return "$?"
  rustup component add "$component"
}

# LuaRocksパッケージを未インストールの場合のみ導入する
install_luarock() {
  local package="$1"
  local lua_version="${2:-5.1}"
  local installed name _

  if ! command -v luarocks >/dev/null 2>&1; then
    log "luarocksが見つかりません。Lua 5.1向けの準備手順はdocs/setup/dependencies.mdを参照してください。"
    return 1
  fi

  if ! installed=$(luarocks --lua-version="$lua_version" list --porcelain); then
    log "LuaRocksのパッケージ一覧取得に失敗しました。"
    return 1
  fi

  while read -r name _; do
    if [[ "$name" == "$package" ]]; then
      log "${package} はインストール済みです。"
      return 0
    fi
  done <<<"$installed"

  log "${package} をインストールします。"
  confirm_install || return "$?"
  luarocks --lua-version="$lua_version" install "$package"
}

check_nimlsp_version() {
  local compiler_info server_info compiler_version server_version
  if ! command -v nim >/dev/null 2>&1 || ! command -v nimlsp >/dev/null 2>&1; then
    log "nimまたはnimlspが見つかりません。導入状態とPATHを確認してください。" >&2
    return 1
  fi
  if ! compiler_info=$(nim --version) || ! server_info=$(nimlsp --version); then
    log "NimまたはNimLSPのバージョン取得に失敗しました。" >&2
    return 1
  fi
  if [[ "$compiler_info" =~ Nim\ Compiler\ Version\ ([0-9]+\.[0-9]+\.[0-9]+) ]]; then
    compiler_version="${BASH_REMATCH[1]}"
  else
    log "Nimのバージョンを判定できません。" >&2
    return 1
  fi
  if [[ "$server_info" =~ built\ for\ Nim\ version\ ([0-9]+\.[0-9]+\.[0-9]+) ]]; then
    server_version="${BASH_REMATCH[1]}"
  else
    log "NimLSPのビルド時バージョンを判定できません。" >&2
    return 1
  fi
  if [[ "$compiler_version" != "$server_version" ]]; then
    log "Nim ${compiler_version}とNimLSPのビルド時${server_version}が一致しません。docs/testing/neovim-nim-rust.mdの再ビルド手順を確認してください。" >&2
    return 1
  fi
}

install_nimlsp() {
  local installed name _
  command -v nimble >/dev/null 2>&1 || {
    log "nimbleが見つかりません。" >&2
    return 1
  }
  installed="$(nimble list --installed)" || return "$?"
  while read -r name _; do
    if [[ "$name" == nimlsp ]]; then
      check_nimlsp_version
      return "$?"
    fi
  done <<<"$installed"
  confirm_install || return "$?"
  nimble install -y nimlsp || return "$?"
  check_nimlsp_version
}

main() {
  local missing remaining tool_paths installer tool
  INSTALL_APPROVED=0
  INSTALL_CANCELLED=0
  export PATH="$HOME/.local/bin:$PATH"
  if [[ ! -f "$HOME/.config/mise/config.toml" ]]; then
    log "管理対象のmise設定がありません。設定を展開してから再実行してください。" >&2
    return 1
  fi
  if ! command -v mise >/dev/null 2>&1; then
    confirm_install || return "$?"
    mkdir -p "$HOME/.local/bin" || return "$?"
    installer="$(curl -fsSL https://mise.run)" || return "$?"
    MISE_INSTALL_PATH="$HOME/.local/bin/mise" bash -c "$installer" || return "$?"
    command -v mise >/dev/null 2>&1 || {
      log "miseの導入後に実行ファイルが見つかりません。" >&2
      return 1
    }
  fi

  # 作業中のプロジェクトに影響されず、ホームのツール設定を確認する。
  missing="$(list_missing_mise_tools)" || return "$?"
  if [[ -n "$missing" ]]; then
    log "未導入のmiseツール:
$missing"
    confirm_install || return "$?"
    mise --cd "$HOME" install || return "$?"
    remaining="$(list_missing_mise_tools)" || return "$?"
    if [[ -n "$remaining" ]]; then
      log "未導入のツールが残っています:
$remaining" >&2
      return 1
    fi
  fi

  for tool in codex oxlint tsc tideftp opensrc; do
    log "起動確認: $tool --version"
    MISE_AUTO_INSTALL=0 mise --cd "$HOME" exec -- "$tool" --version || return "$?"
  done

  # env全体には秘密値も含まれ得るため、PATHだけを取得する。
  tool_paths="$(mise --cd "$HOME" env --paths)" || return "$?"
  if [[ -n "$tool_paths" ]]; then
    export PATH="${tool_paths//$'\n'/:}:$PATH"
  fi
  install_rustup_component rust-analyzer || return "$?"
  install_luarock luacheck || return "$?"
  install_nimlsp || return "$?"
  log "開発ツールの確認が完了しました。"
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  if main "$@"; then
    exit 0
  else
    status=$?
    [[ "$INSTALL_CANCELLED" == 1 ]] && exit 0
    exit "$status"
  fi
fi
