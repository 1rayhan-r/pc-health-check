"""Opt-in fixes for the desktop app. Checks stay read-only; fixes run only after confirmation."""

import os
import re
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import windows

GIB = 1024**3
TEMP_AGE = 2 * 24 * 3600
POWER_SAVER = "a1841308-3541-4fab-bc81-f71556f20b4a"
BALANCED = "381b4222-f694-41f0-9685-ff5bb260df2e"
# Apps that start themselves but are not needed at sign-in; never drivers or security tools.
HEAVY_APPS = (
    "adobe", "battle.net", "discord", "dropbox", "ea app", "epic games", "phone link", "skype",
    "spotify", "steam", "teams", "ubisoft", "utorrent", "xbox", "zoom",
)  # fmt: skip
DISABLED = b"\x03" + bytes(11)  # the value Task Manager writes when you disable a startup app


@dataclass
class Fix:
    id: str
    title: str
    change: str
    undo: str
    items: list[str]


def heavy(name: str) -> bool:
    return any(word in name.lower() for word in HEAVY_APPS)


def gb(size: float) -> str:
    return f"{size / GIB:.1f} GB"


class DemoMachine:
    """Applies fixes to the fictional demo data, so judges can try them on any PC."""

    def __init__(self, data: dict[str, Any]):
        self.data = data

    def temp_files(self) -> list[tuple[str, int]]:
        return list(self.data["temp"])

    def delete(self, paths: list[str]) -> int:
        freed = sum(size for path, size in self.data["temp"] if path in paths)
        self.data["temp"] = [item for item in self.data["temp"] if item[0] not in paths]
        self.data["disk"] = [
            (drive, total, round(free + freed / GIB, 1) if drive == "C:" else free)
            for drive, total, free in self.data["disk"]
        ]
        return freed

    def startup_apps(self) -> list[str]:
        return [item["Name"] for item in self.data["startup"] if item.get("Enabled", True)]

    def disable_startup(self, names: list[str]) -> list[Any]:
        for item in self.data["startup"]:
            if item["Name"] in names:
                item["Enabled"] = False
        return names

    def restore_startup(self, saved: list[Any]) -> None:
        for item in self.data["startup"]:
            if item["Name"] in saved:
                item["Enabled"] = True

    def power_plan(self) -> str:
        return self.data["power_plan"]

    def set_power_plan(self, guid: str) -> None:
        self.data["power_plan"] = guid

    def restore_point(self) -> str:
        return "Demo restore point created. Nothing on this PC changed."


class WindowsMachine:
    """Current user's Temp folder, HKCU startup entries and the active power plan."""

    def __init__(self) -> None:
        self.temp = Path(tempfile.gettempdir()).resolve()

    def temp_files(self) -> list[tuple[str, int]]:
        cutoff, found = time.time() - TEMP_AGE, []
        for folder, _, names in os.walk(self.temp):
            for name in names:
                try:
                    stat = os.lstat(path := os.path.join(folder, name))
                except OSError:
                    continue
                if stat.st_mtime < cutoff and not os.path.islink(path):
                    found.append((path, stat.st_size))
        return found

    def delete(self, paths: list[str]) -> int:
        freed = 0
        for path in paths:
            target = Path(path)
            if target.is_symlink() or not target.resolve().is_relative_to(self.temp):
                continue
            try:
                size = target.stat().st_size
                target.unlink()
            except OSError:
                continue  # in use by a running app; Windows will clear it later
            freed += size
        return freed

    def startup_apps(self) -> list[str]:
        disabled = windows.disabled_startup()
        return [name for _, name in windows.user_startup() if name.lower() not in disabled]

    def disable_startup(self, names: list[str]) -> list[Any]:
        saved = []
        for key, name in windows.user_startup():
            if name in names:
                previous = windows.approved(key, name)
                windows.set_approved(key, name, DISABLED)
                saved.append([key, name, previous.hex() if previous is not None else None])
        return saved

    def restore_startup(self, saved: list[Any]) -> None:
        for key, name, previous in saved:
            windows.set_approved(key, name, bytes.fromhex(previous) if previous else None)

    def power_plan(self) -> str:
        output = powercfg("/getactivescheme")
        match = re.search(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", output, re.I)
        return match.group(0).lower() if match else ""

    def set_power_plan(self, guid: str) -> None:
        powercfg("/setactive", guid)

    def restore_point(self) -> str:
        windows.run_powershell(
            "Checkpoint-Computer -Description 'PC Health Check' -RestorePointType MODIFY_SETTINGS",
            timeout=180,
        )
        return "Restore point created. Use System Restore to roll back if anything feels wrong."


def powercfg(*args: str) -> str:
    try:
        result = subprocess.run(
            ["powercfg", *args], capture_output=True, text=True, timeout=15, check=True
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise windows.WindowsQueryError(f"powercfg failed: {exc}") from exc
    return result.stdout


Machine = DemoMachine | WindowsMachine


def available(machine: Machine) -> list[Fix]:
    fixes = []
    if files := machine.temp_files():
        size = sum(size for _, size in files)
        fixes.append(
            Fix(
                "temp-files",
                "Clear old temporary files",
                f"Delete {len(files)} temporary files older than 2 days ({gb(size)}).",
                "Deleted files cannot be restored. Apps recreate the ones they need.",
                [],
            )
        )
    if apps := [name for name in machine.startup_apps() if heavy(name)]:
        fixes.append(
            Fix(
                "startup-apps",
                "Stop heavy apps opening at sign-in",
                f"Turn off {len(apps)} startup apps. "
                "They stay installed and open when you need them.",
                "Undo turns them back on, the same as Task Manager.",
                apps,
            )
        )
    if machine.power_plan() == POWER_SAVER:
        fixes.append(
            Fix(
                "power-plan",
                "Switch to the Balanced power plan",
                "Change the power plan from Power saver to Balanced, which runs faster.",
                "Undo switches back to Power saver.",
                [],
            )
        )
    return fixes


def apply(machine: Machine, fix_id: str, undo_log: dict[str, Any]) -> str:
    """Run one fix the user has confirmed. Saves what Undo needs in undo_log."""
    if fix_id == "temp-files":
        files = machine.temp_files()
        freed = machine.delete([path for path, _ in files])
        return f"Freed {gb(freed)}. Files still in use were left alone."
    if fix_id == "startup-apps":
        apps = [name for name in machine.startup_apps() if heavy(name)]
        undo_log[fix_id] = machine.disable_startup(apps) + undo_log.get(fix_id, [])
        return f"Turned off {len(apps)} startup apps. They take effect at your next sign-in."
    if fix_id == "power-plan":
        undo_log[fix_id] = machine.power_plan()
        machine.set_power_plan(BALANCED)
        return "Switched to the Balanced power plan."
    raise ValueError(f"Unknown fix: {fix_id}")


def undo(machine: Machine, fix_id: str, undo_log: dict[str, Any]) -> str:
    if fix_id not in undo_log:
        raise ValueError(f"Nothing to undo for {fix_id}.")
    saved = undo_log.pop(fix_id)
    if fix_id == "startup-apps":
        machine.restore_startup(saved)
        return "Turned the startup apps back on."
    machine.set_power_plan(saved)
    return "Switched back to your previous power plan."
