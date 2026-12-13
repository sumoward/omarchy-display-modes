#!/bin/bash
set -euo pipefail

root=$(realpath -- "$(dirname -- "${BASH_SOURCE[0]}")")
config=${XDG_CONFIG_HOME:-$HOME/.config}
state=${XDG_STATE_HOME:-$HOME/.local/state}/omarchy/display-modes
bin=$HOME/.local/bin/omarchy-display-modes
program=$HOME/.local/share/omarchy-display-modes/omarchy-display-modes
plugin=sumoward.display-modes
mode=${1:-auto}

if [[ $mode == auto ]]; then
  if command -v omarchy-plugin-add >/dev/null || command -v omarchy >/dev/null; then
    mode=native
  elif [[ -f $config/waybar/config.jsonc ]]; then
    mode=waybar
  else
    mode=cli
  fi
fi

if [[ $# -gt 1 || ( $mode != native && $mode != waybar && $mode != cli ) ]]; then
  echo 'Usage: ./install.sh [native|waybar|cli]' >&2
  exit 2
fi

if [[ ( -e $bin || -L $bin ) && $(readlink -- "$bin" || true) != "$program" ]]; then
  printf 'Refusing to overwrite %s\n' "$bin" >&2
  exit 1
fi
if [[ ( -e $program || -L $program ) && ! -L $bin ]]; then
  printf 'Refusing to overwrite %s\n' "$program" >&2
  exit 1
fi

mkdir -p -- "${bin%/*}" "${program%/*}" "$state"
staged_program=$(mktemp -- "${program%/*}/.omarchy-display-modes.XXXXXX")
trap 'rm -f -- "$staged_program"' EXIT
install -m 0755 -- "$root/omarchy-display-modes" "$staged_program"
mv -fT -- "$staged_program" "$program"
trap - EXIT
if [[ ! -L $bin ]]; then ln -s -- "$program" "$bin"; fi

if [[ $mode == native ]]; then
  if [[ -e $config/omarchy/plugins/$plugin ]]; then
    omarchy plugin enable "$plugin"
  else
    omarchy plugin add "$root" --enable --yes
  fi
fi

printf 'Installed Display Modes (%s). Run %s --help for commands.\n' "$mode" "$bin"
if [[ $mode == waybar ]]; then
  printf 'Add the Waybar module and Hyprland bindings from %s/README.md to %s/waybar and %s/hypr.\n' "$root" "$config" "$config"
elif [[ $mode == native ]]; then
  printf 'Add SUPER+P / SUPER+SHIFT+P bindings from %s/README.md to %s/hypr/bindings.lua, then run hyprctl reload.\n' "$root" "$config"
fi
