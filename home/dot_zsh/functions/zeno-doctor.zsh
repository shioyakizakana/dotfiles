# ============================================================
# zeno-doctor
# ============================================================

function zeno-doctor() {
  emulate -L zsh

  local tool path_value name target
  local plugin_root="${ZDIR:-$HOME/.zsh}/plugin/plugins"
  local zeno_root="${ZENO_ROOT:-$plugin_root/zeno}"
  local config_root="${ZENO_HOME:-$HOME/.config/zeno}"

  print -r -- '=== Platform ==='
  printf 'OS:           %s\n' "$(uname -s)"
  printf 'Architecture: %s\n' "$(uname -m)"
  printf 'Zsh:          %s\n' "$ZSH_VERSION"

  print
  print -r -- '=== Executables ==='

  for tool in deno fzf mise; do
    if path_value=$(whence -p "$tool"); then
      printf '[OK] %-8s %s\n' "$tool" "$path_value"
      command "$tool" --version || {
        printf '[WARN] %s --version failed\n' "$tool"
      }
    else
      printf '[NG] %s not found\n' "$tool"
    fi
  done

  print
  print -r -- '=== Plugin revisions ==='

  for name in zeno fzf; do
    target="$plugin_root/$name"

    if command -v git >/dev/null 2>&1 &&
      [[ -d "$target" ]]; then
      if path_value=$(git -C "$target" rev-parse --short HEAD 2>/dev/null); then
        printf '%-8s %s\n' "$name" "$path_value"
      else
        printf '[WARN] %s revision unavailable\n' "$name"
      fi
    else
      printf '[WARN] %s revision unavailable\n' "$name"
    fi
  done

  print
  print -r -- '=== Plugin files ==='

  for target in \
    "$zeno_root/zeno-bootstrap.zsh" \
    "$zeno_root/zeno.zsh" \
    "$plugin_root/fzf/shell/key-bindings.zsh" \
    "$plugin_root/fzf/shell/completion.zsh" \
    "$config_root/git.yml" \
    "$config_root/snippets.yml" \
    "$config_root/cli-snippets.yml"
  do
    if [[ -r "$target" ]]; then
      printf '[OK] %s\n' "$target"
    else
      printf '[NG] %s\n' "$target"
    fi
  done

  print
  print -r -- '=== Environment ==='

  for name in \
    DOTFILES_DEBUG_ZENO \
    ZENO_HOME \
    ZENO_ROOT \
    ZENO_BOOTSTRAPPED \
    ZENO_LOADED \
    ZENO_ENABLE \
    ZENO_DISABLE_SOCK \
    DENO_SQLITE_PATH \
    TMPDIR \
    PREFIX \
    _FZF_LAZY_LOADED
  do
    printf '%-25s %s\n' "$name" "${(P)name:-<unset>}"
  done

  print
  print -r -- '=== Functions ==='

  for name in \
    _fzf_lazy_load \
    zeno-register-lazy-widgets
  do
    if (($+functions[$name])); then
      printf '[OK] %s\n' "$name"
    else
      printf '[NG] %s\n' "$name"
    fi
  done

  print
  print -r -- '=== ZLE widgets ==='

  if ! zle -l | grep '^zeno-'; then
    print -r -- '[WARN] No zeno widgets found'
  fi

  print
  print -r -- '=== Current key bindings ==='

  bindkey ' '
  bindkey '^m'
  bindkey '^i'
  bindkey '^r'
  bindkey '^xx'
  bindkey '^x '
  bindkey '^x^z'

  print
  print -r -- '=== Diagnosis completed ==='

  return 0
}
