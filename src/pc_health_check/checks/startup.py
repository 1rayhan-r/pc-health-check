from .. import windows
from ..models import CheckResult, Status
from .base import Context, guarded, high

ID, NAME = "startup", "Startup apps"


@guarded(ID, NAME)
def run(ctx: Context) -> CheckResult:
    if ctx.demo:
        items = [item for item in ctx.data[ID] if item.get("Enabled", True)]
    else:
        disabled = windows.disabled_startup()
        query = (
            "Get-CimInstance Win32_StartupCommand | Select-Object Name,Command,Location "
            "| ConvertTo-Json -Compress"
        )
        items = [
            item
            for item in windows.rows(windows.query_json(query))
            if str(item.get("Name", "")).lower() not in disabled
        ]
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
        f"{len(items)} apps open at sign-in.",
        "" if status is Status.PASS else suggestion,
        details,
    )
