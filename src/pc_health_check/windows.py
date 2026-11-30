import json
import os
import subprocess
from pathlib import Path
from typing import Any


class WindowsQueryError(RuntimeError):
    """A read-only Windows query failed."""


def run_powershell(script: str, timeout: int = 15) -> str:
    command = [
        "powershell.exe",
        "-NoProfile",
        "-NonInteractive",
        "-ExecutionPolicy",
        "Bypass",
        "-Command",
        "$ErrorActionPreference = 'Stop'; "
        "[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new(); " + script,
    ]
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise WindowsQueryError(f"PowerShell query timed out after {timeout}s") from exc
    except OSError as exc:
        raise WindowsQueryError(str(exc)) from exc
    if result.returncode:
        reason = next(iter(result.stderr.strip().splitlines()), f"exit {result.returncode}")
        raise WindowsQueryError(reason)
    return result.stdout.strip()


def query_json(script: str, timeout: int = 15) -> Any:
    raw = run_powershell(script, timeout)
    try:
        return json.loads(raw) if raw else None
    except ValueError as exc:
        raise WindowsQueryError("PowerShell returned invalid JSON") from exc


def rows(value: Any) -> list[dict[str, Any]]:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
APPROVED = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved"


def user_startup() -> list[tuple[str, str]]:
    """(StartupApproved key, name) for the user's Run entries and Startup folder shortcuts."""
    import winreg

    items = []
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN) as key:
            count = winreg.QueryInfoKey(key)[1]
            items = [("Run", winreg.EnumValue(key, i)[0]) for i in range(count)]
    except OSError:
        pass
    folder = Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs/Startup"
    if os.environ.get("APPDATA") and folder.is_dir():
        items += [("StartupFolder", p.name) for p in folder.iterdir() if p.suffix.lower() == ".lnk"]
    return items


def approved(key: str, name: str) -> bytes | None:
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, f"{APPROVED}\\{key}") as handle:
            return bytes(winreg.QueryValueEx(handle, name)[0])
    except OSError:
        return None


def set_approved(key: str, name: str, value: bytes | None) -> None:
    """Write a StartupApproved value, or delete it when None (Windows then treats it as on)."""
    import winreg

    path = f"{APPROVED}\\{key}"
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE) as handle:
        if value is not None:
            winreg.SetValueEx(handle, name, 0, winreg.REG_BINARY, value)
            return
        try:
            winreg.DeleteValue(handle, name)
        except FileNotFoundError:
            pass


def disabled_startup() -> set[str]:
    """Lower-case names of startup items turned off in Task Manager or by this app."""
    try:
        import winreg
    except ImportError:
        return set()
    names = set()
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for key in ("Run", "Run32", "StartupFolder"):
            try:
                with winreg.OpenKey(hive, f"{APPROVED}\\{key}") as handle:
                    for index in range(winreg.QueryInfoKey(handle)[1]):
                        name, data, _ = winreg.EnumValue(handle, index)
                        if data and data[0] & 1:
                            names |= {name.lower(), name.lower().removesuffix(".lnk")}
            except OSError:
                continue
    return names
