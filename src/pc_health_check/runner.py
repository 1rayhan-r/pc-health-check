import platform
from datetime import UTC, datetime
from typing import Any

from . import demo_data, windows
from .checks import battery, defender, disk, memory_cpu, network, services, startup, updates, uptime
from .checks.base import Context, incomplete
from .models import Report

CHECKS = (disk, memory_cpu, uptime, startup, network, updates, services, battery, defender)


def run_all(demo: bool, scenario: str = "typical", data: dict[str, Any] | None = None) -> Report:
    """Run every check. Demo mode reads `data` (default: a fresh scenario snapshot)."""
    if demo:
        ctx = Context(True, demo_data.GENERATED_AT, data or demo_data.snapshot(scenario))
        report = Report(
            ctx.generated_at,
            demo_data.HOSTNAME,
            demo_data.OS_NAME,
            demo_data.OS_VERSION,
            "demo",
            [],
        )
    else:
        if platform.system() != "Windows":
            raise OSError("Live checks require Windows.")
        ctx = Context(False, datetime.now(UTC))
        info = platform.win32_ver()
        os_name, version = f"Microsoft Windows {info[0]}".strip(), info[1]
        try:
            os_info = windows.query_json(
                "Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version "
                "| ConvertTo-Json -Compress"
            )
            if os_info:
                os_name = os_info.get("Caption") or os_name
                version = os_info.get("Version") or version
        except windows.WindowsQueryError:
            pass
        report = Report(ctx.generated_at, platform.node(), os_name, version, "live", [])
    for check in CHECKS:
        try:
            result = check.run(ctx)
        except Exception as exc:
            result = incomplete(check.ID, check.NAME, exc)
        report.results.append(result)
    return report
