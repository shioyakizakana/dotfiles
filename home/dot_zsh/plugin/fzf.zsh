# ============================================================
# fzf
# ============================================================

# ------------------------------------------------------------
# 基本設定
# ------------------------------------------------------------

export FZF_DEFAULT_OPTS='
--multi
--height=60%
--select-1
--exit-0
--reverse
--bind=ctrl-d:preview-half-page-down,ctrl-u:preview-half-page-up
'

# ------------------------------------------------------------
# Ctrl-T: ファイル検索
# ------------------------------------------------------------

if type fd >/dev/null; then
  export FZF_CTRL_T_COMMAND='
    fd --type f \
      --hidden \
      --exclude .git
  '
else
  export FZF_CTRL_T_COMMAND='
    find . -type f \
      -not -path "*/.git/*"
  '
fi

# ------------------------------------------------------------
# Ctrl-T: preview
# ------------------------------------------------------------

export FZF_CTRL_T_OPTS='
--preview="
  if type bat > /dev/null; then
    bat --color=always --line-range :200 {}
  else
    head -200 {}
  fi
"
--preview-window="down,60%,wrap,+3/2,~3"
'

# ------------------------------------------------------------
# fzf completion
# ------------------------------------------------------------

export FZF_COMPLETION_TRIGGER='**'

# tmux
export FZF_TMUX=1
export FZF_TMUX_OPTS='-p 80%'

# ------------------------------------------------------------
# zeno.zshとの役割分担
# ------------------------------------------------------------

# Ctrl-Rはzenoに任せる
export FZF_CTRL_R_COMMAND=''

# Alt-Cはzshとzeno側に任せる
export FZF_ALT_C_COMMAND=''

# ------------------------------------------------------------
# lazy load
# ------------------------------------------------------------

function _dotfiles_fzf_log() {
  [[ "${DOTFILES_DEBUG_ZENO:-0}" == 1 ]] || return 0

  local level="$1"
  shift

  printf '[fzf][%s] %s\n' "$level" "$*" >&2
}

function _fzf_lazy_load() {
  local rc

  if [[ -n "${_FZF_LAZY_LOADED:-}" ]]; then
    _dotfiles_fzf_log DEBUG "Already loaded"
    return 0
  fi

  command -v fzf >/dev/null 2>&1 || {
    _dotfiles_fzf_log WARN "fzf not found"
    return 1
  }

  local root="$ZDIR/plugin/plugins/fzf"

  [[ -r "$root/shell/key-bindings.zsh" ]] || {
    _dotfiles_fzf_log WARN "key-bindings.zsh not found"
    return 1
  }

  [[ -r "$root/shell/completion.zsh" ]] || {
    _dotfiles_fzf_log WARN "completion.zsh not found"
    return 1
  }

  source "$root/shell/key-bindings.zsh" || {
    rc=$?
    _dotfiles_fzf_log ERROR "Key bindings failed (status=$rc)"
    return "$rc"
  }

  source "$root/shell/completion.zsh" || {
    rc=$?
    _dotfiles_fzf_log ERROR "Completion failed (status=$rc)"
    return "$rc"
  }

  _FZF_LAZY_LOADED=1

  fzf_default_completion='expand-or-complete'

  _dotfiles_fzf_log INFO "Initialization completed"
}

function _fzf_stub_file() {
  _fzf_lazy_load || return
  zle fzf-file-widget
}

if command -v fzf >/dev/null 2>&1 &&
  [[ -r "$ZDIR/plugin/plugins/fzf/shell/key-bindings.zsh" &&
    -r "$ZDIR/plugin/plugins/fzf/shell/completion.zsh" ]]; then
  zle -N _fzf_stub_file
  bindkey '^T' _fzf_stub_file
fi
:
