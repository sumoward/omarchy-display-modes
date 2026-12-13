#!/bin/bash
set -euo pipefail

root=$(realpath "$(dirname "$0")/..")
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT

export HOME="$scratch/home"
export XDG_CONFIG_HOME="$scratch/config"
export XDG_STATE_HOME="$scratch/state"
export PATH="$scratch/bin:$PATH"
mkdir -p "$HOME" "$XDG_CONFIG_HOME/omarchy/plugins" "$scratch/bin"

cat <<'EOF' > "$scratch/bin/omarchy"
#!/bin/bash
printf '%s\n' "$*" >> "$HOME/omarchy.log"
if [[ $1 == plugin && $2 == add ]]; then
  mkdir -p "$XDG_CONFIG_HOME/omarchy/plugins/sumoward.display-modes"
elif [[ $1 == plugin && $2 == remove ]]; then
  rm -rf "$XDG_CONFIG_HOME/omarchy/plugins/sumoward.display-modes"
fi
EOF
chmod +x "$scratch/bin/omarchy"

"$root/install.sh" native >/dev/null
[[ -L "$HOME/.local/bin/omarchy-display-modes" ]]
[[ -x "$HOME/.local/share/omarchy-display-modes/omarchy-display-modes" ]]
[[ -d "$XDG_CONFIG_HOME/omarchy/plugins/sumoward.display-modes" ]]
grep -F "plugin add $root --enable --yes" "$HOME/omarchy.log" >/dev/null

"$root/uninstall.sh" >/dev/null
[[ ! -e "$HOME/.local/bin/omarchy-display-modes" ]]
[[ ! -e "$HOME/.local/share/omarchy-display-modes/omarchy-display-modes" ]]
[[ ! -d "$XDG_CONFIG_HOME/omarchy/plugins/sumoward.display-modes" ]]
grep -F "plugin remove sumoward.display-modes --yes" "$HOME/omarchy.log" >/dev/null

printf 'PASS: install.sh and uninstall.sh\n'
