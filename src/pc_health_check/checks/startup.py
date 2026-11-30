from .. import windows
from ..models import CheckResult, Status
from .base import Context, guarded, high

ID, NAME = "startup", "Startup apps"


@guarded(ID, NAME)
def run(ctx: Context) -> CheckResult:
    items = (
        ctx.data[ID]
        if ctx.demo
        else windows.rows(
            windows.query_json(
                "Get-CimInstance Win32_StartupCommand | Select-Object Name,Command,Location "
                "| ConvertTo-Json -Compress"
            )
        )
    )
    status = high(len(items), 15, 30)
    details = []
    for item in items:
        name = item.get("Name") or "Unnamed startup item"
        source = item.get("Command") or item.get("Location")
        if source:
            short = source[:100] + ("…" if len(source) > 100 else "")
            name = f"{name} · {short}"
        details.append(name)
    suggestion = "Disable unused startup apps in Task Manager → Startup apps to speed up boot."
    return CheckResult(
        ID,
        NAME,
        status,
        f"{len(items)} startup apps are registered.",
        "" if status is Status.PASS else suggestion,
        details,
    )
