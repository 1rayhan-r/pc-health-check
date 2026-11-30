import json
import subprocess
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
