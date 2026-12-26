# ============================================================
# zeno.zsh
# ============================================================

# ------------------------------------------------------------
# 診断ログ
# ------------------------------------------------------------

function _dotfiles_zeno_log() {
  [[ "${DOTFILES_DEBUG_ZENO:-0}" == 1 ]] || return 0

  local level="$1"
  shift

  printf '[zeno][%s] %s\n' "$level" "$*" >&2
}

_dotfiles_zeno_log DEBUG "Initialization started"

# ------------------------------------------------------------
# 依存関係の確認
# ------------------------------------------------------------

command -v deno >/dev/null 2>&1 || {
  _dotfiles_zeno_log WARN "deno not found"
  return 0
}

command -v fzf >/dev/null 2>&1 || {
  _dotfiles_zeno_log WARN "fzf not found"
  return 0
}

if [[ "${DOTFILES_DEBUG_ZENO:-0}" == 1 ]]; then
  _dotfiles_zeno_log INFO "deno: $(command -v deno)"
  _dotfiles_zeno_log INFO "fzf: $(command -v fzf)"
fi

[[ -r "$ZDIR/plugin/plugins/zeno/zeno-bootstrap.zsh" ]] || {
  _dotfiles_zeno_log WARN "zeno-bootstrap.zsh not found"
  return 0
}

(($+functions[_fzf_lazy_load])) || {
  _dotfiles_zeno_log WARN "_fzf_lazy_load not defined"
  return 0
}

# ------------------------------------------------------------
# 基本設定
# ------------------------------------------------------------

export ZENO_HOME="$HOME/.config/zeno"
export ZENO_ROOT="$ZDIR/plugin/plugins/zeno"

if command -v bat >/dev/null 2>&1; then
  export ZENO_GIT_CAT="bat --color=always"
else
  export ZENO_GIT_CAT="cat"
fi

_dotfiles_zeno_log DEBUG "ZENO_HOME=$ZENO_HOME"
_dotfiles_zeno_log DEBUG "ZENO_ROOT=$ZENO_ROOT"
_dotfiles_zeno_log DEBUG "DENO_SQLITE_PATH=${DENO_SQLITE_PATH:-<unset>}"
_dotfiles_zeno_log DEBUG "TMPDIR=${TMPDIR:-<unset>}"
_dotfiles_zeno_log DEBUG "ZENO_DISABLE_SOCK=${ZENO_DISABLE_SOCK:-<unset>}"

if [[ ! -d "$ZENO_HOME" ]]; then
  _dotfiles_zeno_log WARN "Configuration directory not found"
fi

# ------------------------------------------------------------
# fzf の初期化
# ------------------------------------------------------------

_dotfiles_zeno_log DEBUG "Loading fzf integration"

_fzf_lazy_load || {
  _dotfiles_zeno_log ERROR "fzf initialization failed (status=$?)"
  return 0
}

_dotfiles_zeno_log INFO "fzf integration loaded"

# ------------------------------------------------------------
# zeno bootstrap
# ------------------------------------------------------------
_dotfiles_zeno_log DEBUG "Loading zeno bootstrap"

source "$ZENO_ROOT/zeno-bootstrap.zsh" || {
  _dotfiles_zeno_log ERROR "Bootstrap failed (status=$?)"
  return 0
}

if [[ -z "${ZENO_BOOTSTRAPPED:-}" ]]; then
  _dotfiles_zeno_log WARN "ZENO_BOOTSTRAPPED is not set"
  return 0
fi

_dotfiles_zeno_log INFO "Bootstrap completed"

# ------------------------------------------------------------
# 遅延ロード用ウィジェットの登録
# ------------------------------------------------------------

zeno-register-lazy-widgets \
  zeno-auto-snippet \
  zeno-auto-snippet-and-accept-line \
  zeno-completion \
  zeno-insert-snippet \
  zeno-history-selection || {
    _dotfiles_zeno_log ERROR "Widget registration failed (status=$?)"
    return 0
  }

_dotfiles_zeno_log INFO "Lazy widgets registered"

# ------------------------------------------------------------
# キーバインド
# ------------------------------------------------------------

bindkey ' ' zeno-auto-snippet
bindkey '^m' zeno-auto-snippet-and-accept-line
bindkey '^i' zeno-completion
bindkey '^xx' zeno-insert-snippet

bindkey '^x ' zeno-insert-space
bindkey '^x^m' accept-line
bindkey '^x^z' zeno-toggle-auto-snippet

bindkey '^r' zeno-history-selection

# ------------------------------------------------------------
# 初期化結果
# ------------------------------------------------------------

if [[ "${DOTFILES_DEBUG_ZENO:-0}" == 1 ]]; then
  _dotfiles_zeno_log DEBUG "Initial key bindings:"
  bindkey ' ' >&2
  bindkey '^m' >&2
  bindkey '^i' >&2
  bindkey '^r' >&2
  bindkey '^xx' >&2
fi

_dotfiles_zeno_log INFO "Bootstrap setup completed"
