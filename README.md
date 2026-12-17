# Display Modes for Omarchy

[![CI](https://github.com/sumoward/omarchy-display-modes/actions/workflows/ci.yml/badge.svg)](https://github.com/sumoward/omarchy-display-modes/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-1f7a4c.svg)](LICENSE)
[![Omarchy](https://img.shields.io/badge/Omarchy-Quattro%204.5%2B%20%7C%20Waybar-2b6777.svg)](https://omarchy.org)

Windows/Ubuntu-style **`SUPER+P` Display Mode Switcher** overlay, Quattro bar widget, one-key **Monitor Workspace Swap**, and CLI (`omarchy-display-modes`) for [Omarchy](https://omarchy.org) on Hyprland.

![Preview](preview.png)

## Why Display Modes?

Connecting a laptop to a projector or desk monitor on Hyprland normally means editing `monitors.conf` or typing `hyprctl keyword monitor` rules by hand. Display Modes brings instant, keyboard-first display switching and workspace swapping directly to Omarchy:

- **4 display modes**: **Mirror**, **Extend**, **External Only**, and **Built-in Only**.
- **Dynamic display detection**: queries `hyprctl monitors all -j` (including disabled outputs) to classify built-in laptop panels (`eDP-*`, `LVDS-*`, `DSI-*`) vs external monitors automatically.
- **Smart dimming & active checkmark**: unavailable modes (such as *External Only* when no external monitor is attached) are dimmed with an explanation, and the active mode is checkmarked.
- **One-key Monitor Workspace Swap**: swaps active workspaces between two active monitors (`hyprctl dispatch swapactiveworkspaces <m1> <m2>`) from the bar widget, overlay (`S`), or `SUPER+SHIFT+P`.
- **Safe automatic rollback**: snapshots the current monitor layout before switching and restores it automatically if any `hyprctl` command fails or leaves zero active displays.
- **Qt 6.12 ready**: uses qualified `import qs.Commons as Commons` (`Commons.Color.*`, `Commons.Theme.*`) throughout QML.

## Dependencies

- **Desktop**: Omarchy Quattro (4.5 / 4.6+) with Quickshell, or Omarchy 3.x with Waybar.
- **Compositor**: Hyprland (`hyprctl`).
- **Runtime**: Python 3.10+ (standard library only; no third-party Python packages).
- **Optional notifications**: `omarchy-notification-send` or `notify-send`.

## Installation

### Quattro Marketplace / Plugin Manager (recommended)

```sh
omarchy plugin add https://github.com/sumoward/omarchy-display-modes
```

### Full install (Quattro plugin + `~/.local/bin/omarchy-display-modes` CLI)

```sh
git clone https://github.com/sumoward/omarchy-display-modes.git
cd omarchy-display-modes
./install.sh
```

No `sudo` is needed. `./install.sh` installs the CLI into `~/.local/bin/omarchy-display-modes` and enables the Quattro bar widget when Omarchy's plugin manager is present. Use `./install.sh native`, `./install.sh waybar`, or `./install.sh cli` to pick a mode explicitly.

## Removal

### Quattro Plugin Manager

```sh
omarchy plugin remove sumoward.display-modes
```

### Full uninstall (CLI + Quattro plugin)

```sh
./uninstall.sh
```

## Keybindings

### Omarchy Quattro (`~/.config/hypr/bindings.lua`)

```lua
o.bind("SUPER + P", "Display mode switcher", "~/.local/bin/omarchy-display-modes overlay")
o.bind("SUPER + SHIFT + P", "Swap monitor workspaces", "~/.local/bin/omarchy-display-modes swap")
```

To cycle modes directly without opening the overlay, bind `SUPER + P` to `~/.local/bin/omarchy-display-modes cycle`.

### Omarchy 3.x (`~/.config/hypr/bindings.conf`)

```ini
bindd = SUPER, P, Cycle display mode, exec, ~/.local/bin/omarchy-display-modes cycle
bindd = SUPER SHIFT, P, Swap monitor workspaces, exec, ~/.local/bin/omarchy-display-modes swap
```

Reload Hyprland after editing bindings:

```sh
hyprctl reload
```

## Bar Widget & Overlay Controls

| Action | Bar widget | Overlay (`SUPER+P`) |
| --- | --- | --- |
| Open / close switcher | Left-click mode pill | `Esc` or click outside |
| Select mode | — | `↑` / `↓` / `←` / `→` / `Tab` / `P` |
| Apply mode | — | `Enter` / `Space` or keys `1`–`4` |
| Cycle next available mode | Middle-click mode pill | — |
| Swap monitor workspaces | Click `⇄` button or right-click pill | `S` or click swap bar |

## CLI Reference

```sh
omarchy-display-modes status [--json]
omarchy-display-modes cycle [--json] [--no-notify]
omarchy-display-modes set <mirror|extend|external|internal> [--json] [--no-notify]
omarchy-display-modes swap [--json] [--no-notify]
omarchy-display-modes overlay
omarchy-display-modes rollback [--json] [--no-notify]
```

## Configuration

Optional settings live in `${XDG_CONFIG_HOME:-~/.config}/omarchy/display-modes/config`:

```ini
# Where external monitors are placed relative to the built-in display in Extend mode
# Options: right, left, above, below
extend_position=right

# Preferred monitor scale ("auto" keeps each monitor's current scale, or set e.g. 1, 1.25, 1.5, 2)
preferred_scale=auto

# Show desktop notifications on mode changes and rollbacks (on or off)
notifications=on

# Comma-separated connector prefixes treated as built-in laptop panels
internal_prefixes=eDP-,LVDS-,DSI-
```

Runtime state and pre-switch rollback snapshots are stored under `${XDG_STATE_HOME:-~/.local/state}/omarchy/display-modes/`.

## Waybar Integration (Omarchy 3.x)

Add `"custom/display-modes"` to `~/.config/waybar/config.jsonc`:

```json
"custom/display-modes": {
  "exec": "~/.local/bin/omarchy-display-modes status --json",
  "return-type": "json",
  "interval": 3,
  "on-click": "~/.local/bin/omarchy-display-modes cycle",
  "on-click-right": "~/.local/bin/omarchy-display-modes swap"
}
```

## Development

```sh
make check
```

Runs `shellcheck`, JSON and Qt 6 `qmlformat` validation, Python unit/integration tests, static QML/security checks, and installer tests.

## Documentation

- [Wiki seed pages](wiki/Home.md), including [AI Lessons Learned](wiki/AI-Lessons-Learned.md) — to be published to the GitHub wiki
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [Code of Conduct](CODE_OF_CONDUCT.md)

## License

MIT — see [LICENSE](LICENSE).

## Styling

Financial Times look and feel: salmon paper (`#fff1e5`), dark ink (`#33302e`), claret (`#990f3d`) and teal (`#0d7680`) accents, clean rules and serif display headings. Status colours for warnings/errors are retained. Preview images may need recapture on Omarchy to reflect the current styling.
