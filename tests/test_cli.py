"""Unit and integration tests for the omarchy-display-modes CLI."""

from __future__ import annotations

import fcntl
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
CLI_PATH = REPO_ROOT / "omarchy-display-modes"


def load_cli_module():
    loader = importlib.machinery.SourceFileLoader("omarchy_display_modes", str(CLI_PATH))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


CLI_MOD = load_cli_module()


MOCK_HYPRCTL = """#!/usr/bin/env python3
import json
import os
import sys
import time
from pathlib import Path

state_file = Path(os.environ["MOCK_HYPR_STATE"])
log_file = Path(os.environ["MOCK_HYPR_LOG"])
args = sys.argv[1:]

with log_file.open("a", encoding="utf-8") as fh:
    fh.write(" ".join(args) + "\\n")

state = json.loads(state_file.read_text(encoding="utf-8"))

if args[:2] == ["monitors", "all"] or args[:2] == ["monitors", "-j"]:
    print(json.dumps(state["monitors"]))
    sys.exit(0)

if args[:2] == ["keyword", "monitor"]:
    rule = args[2]
    delay_rule = os.environ.get("MOCK_HYPR_DELAY_RULE", "")
    if delay_rule and delay_rule in rule:
        marker = os.environ.get("MOCK_HYPR_MARKER", "")
        if marker:
            Path(marker).write_text(rule, encoding="utf-8")
        delay_sec = float(os.environ.get("MOCK_HYPR_DELAY_SEC", "0"))
        if delay_sec > 0:
            time.sleep(delay_sec)
    fail_on = os.environ.get("MOCK_HYPR_FAIL_RULE", "")
    if fail_on and fail_on in rule:
        print("err: invalid monitor rule")
        sys.exit(1)

    parts = rule.split(",")
    name = parts[0]
    for mon in state["monitors"]:
        if mon["name"] != name:
            continue
        if len(parts) >= 2 and parts[1] == "disable":
            mon["disabled"] = True
            mon["mirrorOf"] = "none"
        else:
            mon["disabled"] = False
            mon["mirrorOf"] = "none"
            if "mirror" in parts:
                idx = parts.index("mirror")
                if idx + 1 < len(parts):
                    mon["mirrorOf"] = parts[idx + 1]
    if os.environ.get("MOCK_HYPR_BLANK_ALL") == "1":
        for mon in state["monitors"]:
            mon["disabled"] = True
    state_file.write_text(json.dumps(state), encoding="utf-8")
    print("ok")
    sys.exit(0)

if args[:2] == ["dispatch", "swapactiveworkspaces"]:
    m1, m2 = args[2], args[3]
    by_name = {m["name"]: m for m in state["monitors"]}
    if m1 not in by_name or m2 not in by_name:
        print("err: unknown monitor")
        sys.exit(1)
    ws1 = by_name[m1].get("activeWorkspace")
    ws2 = by_name[m2].get("activeWorkspace")
    by_name[m1]["activeWorkspace"] = ws2
    by_name[m2]["activeWorkspace"] = ws1
    state_file.write_text(json.dumps(state), encoding="utf-8")
    print("ok")
    sys.exit(0)

print("err: unsupported mock command", file=sys.stderr)
sys.exit(1)
"""


def make_monitor(
    name: str,
    *,
    width: int = 1920,
    height: int = 1080,
    rate: float = 60.0,
    x: int = 0,
    y: int = 0,
    scale: float = 1.0,
    disabled: bool = False,
    focused: bool = False,
    mirror_of: str = "none",
    ws_id: int = 1,
) -> dict:
    return {
        "name": name,
        "description": f"Mock {name}",
        "width": width,
        "height": height,
        "refreshRate": rate,
        "x": x,
        "y": y,
        "scale": scale,
        "transform": 0,
        "disabled": disabled,
        "focused": focused,
        "mirrorOf": mirror_of,
        "activeWorkspace": {"id": ws_id, "name": str(ws_id)},
    }


class DisplayModesCLITest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.bin_dir = self.root / "bin"
        self.bin_dir.mkdir()
        self.state_file = self.root / "hypr_state.json"
        self.log_file = self.root / "hypr.log"
        self.notify_log = self.root / "notify.log"
        self.xdg_config = self.root / "config"
        self.xdg_state = self.root / "state"

        hyprctl_path = self.bin_dir / "hyprctl"
        hyprctl_path.write_text(MOCK_HYPRCTL, encoding="utf-8")
        hyprctl_path.chmod(hyprctl_path.stat().st_mode | stat.S_IEXEC)

        notify_path = self.bin_dir / "omarchy-notification-send"
        notify_path.write_text(
            "#!/bin/bash\nprintf '%s\\n' \"$*\" >> \"$MOCK_NOTIFY_LOG\"\n",
            encoding="utf-8",
        )
        notify_path.chmod(notify_path.stat().st_mode | stat.S_IEXEC)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write_monitors(self, monitors: list[dict]) -> None:
        self.state_file.write_text(json.dumps({"monitors": monitors}), encoding="utf-8")

    def run_cli(
        self, *args: str, extra_env: dict[str, str] | None = None
    ) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env.update(
            {
                "HOME": str(self.root / "home"),
                "XDG_CONFIG_HOME": str(self.xdg_config),
                "XDG_STATE_HOME": str(self.xdg_state),
                "PATH": f"{self.bin_dir}:{env.get('PATH', '')}",
                "MOCK_HYPR_STATE": str(self.state_file),
                "MOCK_HYPR_LOG": str(self.log_file),
                "MOCK_NOTIFY_LOG": str(self.notify_log),
            }
        )
        if extra_env:
            env.update(extra_env)
        return subprocess.run(
            [sys.executable, str(CLI_PATH), *args],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )

    def test_single_laptop_dims_unavailable_modes(self) -> None:
        self.write_monitors([make_monitor("eDP-1", focused=True, ws_id=1)])
        res = self.run_cli("status", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertEqual(data["activeMode"], "internal")
        self.assertFalse(data["canSwap"])
        self.assertEqual(data["swapPair"], [])

        modes = {m["id"]: m for m in data["modes"]}
        self.assertTrue(modes["internal"]["available"])
        self.assertTrue(modes["internal"]["active"])
        for unavail in ("mirror", "extend", "external"):
            self.assertFalse(modes[unavail]["available"])
            self.assertTrue(modes[unavail]["reason"])

        # Explicitly requesting unavailable external mode fails cleanly
        fail = self.run_cli("set", "external")
        self.assertNotEqual(fail.returncode, 0)
        self.assertIn("external", fail.stderr.lower())

    def test_dual_display_extend_mirror_external_internal_and_cycle(self) -> None:
        self.write_monitors(
            [
                make_monitor("eDP-1", width=1920, height=1200, x=0, focused=True, ws_id=1),
                make_monitor("DP-1", width=3840, height=2160, x=1920, scale=1.5, ws_id=2),
            ]
        )

        status = json.loads(self.run_cli("status", "--json").stdout)
        self.assertEqual(status["activeMode"], "extend")
        self.assertTrue(status["canSwap"])
        self.assertEqual(status["swapPair"], ["eDP-1", "DP-1"])
        self.assertTrue(all(m["available"] for m in status["modes"]))

        # Cycle: extend -> mirror -> external -> internal -> extend
        for expected in ("mirror", "external", "internal", "extend"):
            res = self.run_cli("cycle", "--json")
            self.assertEqual(res.returncode, 0, res.stderr)
            out = json.loads(res.stdout)
            self.assertEqual(out["activeMode"], expected)

        # State file persisted under XDG_STATE_HOME/omarchy/display-modes/
        state_json = self.xdg_state / "omarchy" / "display-modes" / "state.json"
        self.assertTrue(state_json.is_file())
        self.assertEqual(json.loads(state_json.read_text(encoding="utf-8"))["activeMode"], "extend")

    def test_swap_workspaces_dispatches_hyprctl(self) -> None:
        self.write_monitors(
            [
                make_monitor("eDP-1", focused=True, ws_id=1),
                make_monitor("HDMI-A-1", x=1920, ws_id=4),
            ]
        )
        res = self.run_cli("swap", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        by_name = {m["name"]: m for m in data["monitors"]}
        self.assertEqual(by_name["eDP-1"]["activeWorkspaceId"], 4)
        self.assertEqual(by_name["HDMI-A-1"]["activeWorkspaceId"], 1)

        log_text = self.log_file.read_text(encoding="utf-8")
        self.assertIn("dispatch swapactiveworkspaces eDP-1 HDMI-A-1", log_text)

    def test_swap_rejected_in_mirror_mode(self) -> None:
        self.write_monitors(
            [
                make_monitor("eDP-1", focused=True, ws_id=1),
                make_monitor("DP-1", mirror_of="eDP-1", ws_id=1),
            ]
        )
        res = self.run_cli("swap")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("two active, non-mirrored monitors", res.stderr)

    def test_automatic_rollback_on_hyprctl_failure(self) -> None:
        self.write_monitors(
            [
                make_monitor("eDP-1", width=1920, height=1200, x=0, focused=True, ws_id=1),
                make_monitor("DP-1", width=2560, height=1440, x=1920, ws_id=2),
            ]
        )
        # Fail when disabling eDP-1 during `set external`
        res = self.run_cli(
            "set",
            "external",
            extra_env={"MOCK_HYPR_FAIL_RULE": "eDP-1,disable"},
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("restored previous layout", res.stderr)

        # Verify both monitors remain enabled after rollback
        after = json.loads(self.run_cli("status", "--json").stdout)
        self.assertEqual(after["activeMode"], "extend")
        self.assertTrue(all(not m["disabled"] for m in after["monitors"]))

    def test_automatic_rollback_when_zero_monitors_enabled(self) -> None:
        self.write_monitors(
            [
                make_monitor("eDP-1", x=0, focused=True, ws_id=1),
                make_monitor("DP-1", x=1920, ws_id=2),
            ]
        )
        res = self.run_cli(
            "set",
            "internal",
            extra_env={"MOCK_HYPR_BLANK_ALL": "1"},
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("zero active displays", res.stderr.lower())

        # Manual rollback also works from saved last-good.json
        rb = self.run_cli("rollback", "--json")
        self.assertEqual(rb.returncode, 0, rb.stderr)

    def test_overlay_command_writes_trigger_file(self) -> None:
        res = self.run_cli("overlay")
        self.assertEqual(res.returncode, 0, res.stderr)
        trigger = self.xdg_state / "omarchy" / "display-modes" / "overlay-trigger"
        self.assertTrue(trigger.is_file())
        self.assertTrue(trigger.read_text(encoding="utf-8").strip().isdigit())

    def test_config_file_extend_position_and_malformed_rejection(self) -> None:
        cfg_dir = self.xdg_config / "omarchy" / "display-modes"
        cfg_dir.mkdir(parents=True)
        cfg_file = cfg_dir / "config"
        cfg_file.write_text(
            "extend_position=left\npreferred_scale=1.25\nnotifications=off\ninternal_prefixes=LVDS-,eDP-\n",
            encoding="utf-8",
        )
        self.write_monitors(
            [
                make_monitor("LVDS-1", x=0, focused=True),
                make_monitor("HDMI-A-1", x=1920),
            ]
        )
        res = self.run_cli("set", "extend", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        log_text = self.log_file.read_text(encoding="utf-8")
        self.assertIn("keyword monitor HDMI-A-1,preferred,auto-left,1.25", log_text)
        self.assertFalse(self.notify_log.exists())

        cfg_file.write_text("bad_key=123\n", encoding="utf-8")
        bad = self.run_cli("status")
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("Unknown config key", bad.stderr)

    def test_monitor_name_injection_rejected(self) -> None:
        with self.assertRaises(CLI_MOD.DisplayModesError):
            CLI_MOD.validate_monitor_name("eDP-1; rm -rf /")
        with self.assertRaises(CLI_MOD.DisplayModesError):
            CLI_MOD.validate_monitor_name("$(whoami)")
        self.assertEqual(CLI_MOD.validate_monitor_name("HDMI-A-1"), "HDMI-A-1")

    def _cli_env(self, extra_env: dict[str, str] | None = None) -> dict[str, str]:
        env = os.environ.copy()
        env.update(
            {
                "HOME": str(self.root / "home"),
                "XDG_CONFIG_HOME": str(self.xdg_config),
                "XDG_STATE_HOME": str(self.xdg_state),
                "PATH": f"{self.bin_dir}:{env.get('PATH', '')}",
                "MOCK_HYPR_STATE": str(self.state_file),
                "MOCK_HYPR_LOG": str(self.log_file),
                "MOCK_NOTIFY_LOG": str(self.notify_log),
            }
        )
        if extra_env:
            env.update(extra_env)
        return env

    def test_mutation_lock_permissions_and_serialization(self) -> None:
        self.write_monitors(
            [
                make_monitor("eDP-1", x=0, focused=True, ws_id=1),
                make_monitor("DP-1", x=1920, ws_id=2),
            ]
        )
        seed = self.run_cli("set", "extend", "--json", "--no-notify")
        self.assertEqual(seed.returncode, 0, seed.stderr)
        self.log_file.write_text("", encoding="utf-8")

        state_dir = self.xdg_state / "omarchy" / "display-modes"
        lock_path = state_dir / "mutation.lock"
        self.assertTrue(lock_path.is_file())
        self.assertEqual(stat.S_IMODE(state_dir.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(lock_path.stat().st_mode), 0o600)

        env = self._cli_env()
        for batch in (
            (("set", "extend"), ("rollback",), ("swap",)),
            (("cycle",), ("set", "mirror")),
        ):
            self.log_file.write_text("", encoding="utf-8")
            with open(lock_path, "r+b") as lock_fh:
                fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
                try:
                    procs = [
                        subprocess.Popen(
                            [sys.executable, str(CLI_PATH), *cmd, "--json", "--no-notify"],
                            env=env,
                            stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE,
                            text=True,
                        )
                        for cmd in batch
                    ]
                    time.sleep(0.25)
                    for proc in procs:
                        self.assertIsNone(proc.poll())
                    self.assertEqual(self.log_file.read_text(encoding="utf-8"), "")
                finally:
                    fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)

                for proc in procs:
                    _out, err = proc.communicate(timeout=5)
                    self.assertEqual(proc.returncode, 0, err)

    def test_failed_mutation_rollback_does_not_overlap_concurrent_switch(self) -> None:
        self.write_monitors(
            [
                make_monitor("eDP-1", x=0, focused=True, ws_id=1),
                make_monitor("DP-1", x=1920, ws_id=2),
            ]
        )
        marker = self.root / "in_flight.marker"
        proc_fail = subprocess.Popen(
            [sys.executable, str(CLI_PATH), "set", "external", "--json", "--no-notify"],
            env=self._cli_env(
                {
                    "MOCK_HYPR_DELAY_RULE": "DP-1,preferred",
                    "MOCK_HYPR_DELAY_SEC": "0.35",
                    "MOCK_HYPR_MARKER": str(marker),
                    "MOCK_HYPR_FAIL_RULE": "eDP-1,disable",
                }
            ),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

        deadline = time.monotonic() + 5.0
        while not marker.exists() and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertTrue(marker.exists(), "First mutation did not enter critical section")

        proc_ok = subprocess.Popen(
            [sys.executable, str(CLI_PATH), "set", "mirror", "--json", "--no-notify"],
            env=self._cli_env(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

        _out_fail, err_fail = proc_fail.communicate(timeout=5)
        out_ok, err_ok = proc_ok.communicate(timeout=5)

        self.assertNotEqual(proc_fail.returncode, 0)
        self.assertIn("restored previous layout", err_fail)
        self.assertEqual(proc_ok.returncode, 0, err_ok)
        self.assertEqual(json.loads(out_ok)["activeMode"], "mirror")

        # Final Hyprland state must reflect the newer successful switch, not the older rollback.
        final_status = json.loads(self.run_cli("status", "--json").stdout)
        self.assertEqual(final_status["activeMode"], "mirror")

        # Verify rollback completed strictly before the mirror switch began.
        log_lines = self.log_file.read_text(encoding="utf-8").splitlines()
        rollback_idx = max(
            i for i, line in enumerate(log_lines) if "keyword monitor DP-1,1920x1080@60.00,1920x0,1" in line
        )
        mirror_idx = next(
            i for i, line in enumerate(log_lines) if "keyword monitor DP-1,preferred,auto,1,mirror,eDP-1" in line
        )
        self.assertLess(rollback_idx, mirror_idx)

        # Recovery snapshot must be valid JSON from the second locked transaction.
        snapshot_path = self.xdg_state / "omarchy" / "display-modes" / "last-good.json"
        snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
        self.assertEqual(len(snapshot["monitors"]), 2)
        self.assertTrue(all(not m["disabled"] for m in snapshot["monitors"]))

    def test_lock_timeout_preserves_recovery_snapshot(self) -> None:
        self.write_monitors(
            [
                make_monitor("eDP-1", x=0, focused=True, ws_id=1),
                make_monitor("DP-1", x=1920, ws_id=2),
            ]
        )
        seed = self.run_cli("set", "extend", "--json", "--no-notify")
        self.assertEqual(seed.returncode, 0, seed.stderr)
        self.log_file.write_text("", encoding="utf-8")

        state_dir = self.xdg_state / "omarchy" / "display-modes"
        snapshot_path = state_dir / "last-good.json"
        lock_path = state_dir / "mutation.lock"
        before_snapshot = snapshot_path.read_bytes()

        with open(lock_path, "r+b") as lock_fh:
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
            try:
                res = self.run_cli(
                    "set",
                    "mirror",
                    "--json",
                    "--no-notify",
                    extra_env={"OMARCHY_DISPLAY_MODES_LOCK_TIMEOUT": "0.15"},
                )
            finally:
                fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)

        self.assertNotEqual(res.returncode, 0)
        self.assertIn("timed out", res.stderr.lower())
        self.assertEqual(self.log_file.read_text(encoding="utf-8"), "")
        self.assertEqual(snapshot_path.read_bytes(), before_snapshot)


if __name__ == "__main__":
    unittest.main()
