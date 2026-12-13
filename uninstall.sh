#!/bin/bash
set -euo pipefail

config=${XDG_CONFIG_HOME:-$HOME/.config}
bin=$HOME/.local/bin/omarchy-display-modes
program=$HOME/.local/share/omarchy-display-modes/omarchy-display-modes
plugin=sumoward.display-modes

if [[ -L $bin && $(readlink -- "$bin") == "$program" ]]; then
  rm -f -- "$bin" "$program"
  rmdir -- "${program%/*}" 2>/dev/null || true
fi

if [[ -e $config/omarchy/plugins/$plugin ]]; then
  omarchy plugin remove "$plugin" --yes
fi

printf 'Removed Display Modes. Configuration in %s/omarchy/display-modes was kept.\n' "$config"
