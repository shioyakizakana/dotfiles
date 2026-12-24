# shellcheck shell=sh
# reloadは読み込むシェルの設定ファイルで定義する。

# ========================================
# Safety
# ========================================

command -v gomi >/dev/null 2>&1 && alias rm='gomi'

# ========================================
# Applications
# ========================================

command -v proton-drive-ubuntu >/dev/null 2>&1 &&
  alias pdrive='proton-drive-ubuntu'

# ========================================
# System maintenance
# ========================================

alias upd='"$HOME/.local/bin/update_apps"'

# ========================================
# Chezmoi
# ========================================

if command -v chezmoi >/dev/null 2>&1; then
  alias cmcd='cd -- "$(chezmoi execute-template "{{ .chezmoi.workingTree }}")"'
  alias cmsd='cd -- "$(chezmoi source-path)"'

  if command -v nvim >/dev/null 2>&1; then
    alias cmlg='cd -- "$(chezmoi execute-template "{{ .chezmoi.workingTree }}")" && nvim +LazyGit'
  fi
fi

# ========================================
# Neovim
# ========================================

command -v nvim >/dev/null 2>&1 &&
  alias nvlg='nvim +LazyGit'

# 任意依存の欠落を起動設定の失敗として扱わない。
:
