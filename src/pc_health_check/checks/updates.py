from datetime import date

from .. import windows
from ..models import CheckResult, Status, worst
from .base import Context, guarded, high

ID, NAME = "updates", "Windows Update"
SUGGESTION = "Open Settings → Windows Update and install pending updates, then restart."


def collect() -> dict:
    installed = None
    try:
        installed = windows.query_json(
            "Get-HotFix | Where-Object InstalledOn | Sort-Object InstalledOn -Descending | "
            "Select-Object -First 1 | ForEach-Object { $_.InstalledOn.ToString('yyyy-MM-dd') } "
            "| ConvertTo-Json -Compress"
        )
    except windows.WindowsQueryError:
        pass
    pending = None
    try:
        pending = windows.query_json(
            "$session = New-Object -ComObject Microsoft.Update.Session; "
            "$searcher = $session.CreateUpdateSearcher(); "
            "$updates = $searcher.Search('IsInstalled=0 and IsHidden=0'); "
            "if ($updates.ResultCode -ne 2) { throw 'Windows Update search did not succeed' }; "
            "ConvertTo-Json -Compress -InputObject @($updates.Updates | "
            "ForEach-Object { $_.Title })",
            timeout=45,
        )
        if not isinstance(pending, list):
            pending = None
    except windows.WindowsQueryError:
        pass
    return {"installed": installed, "pending": pending}


@guarded(ID, NAME)
def run(ctx: Context) -> CheckResult:
    data = ctx.data[ID] if ctx.demo else collect()
    installed, pending = data["installed"], data["pending"]
    age = (ctx.generated_at.date() - date.fromisoformat(installed)).days if installed else None
    status = worst(
        [
            Status.WARN if age is None else high(age, 30, 90),
            Status.WARN if pending is None else high(len(pending), 1, 10),
        ]
    )
    details = [
        f"Last installed update · {installed} ({age} days ago)"
        if installed
        else "Last installed update date could not be read.",
        f"Pending updates · {len(pending)}"
        if pending is not None
        else "Pending updates could not be queried.",
    ]
    details.extend(pending or [])
    age_text = f"Last update {age} days ago" if age is not None else "Last update date unavailable"
    pending_text = (
        f"{len(pending)} pending" if pending is not None else "pending updates could not be queried"
    )
    return CheckResult(
        ID,
        NAME,
        status,
        f"{age_text}; {pending_text}.",
        "" if status is Status.PASS else SUGGESTION,
        details,
    )
