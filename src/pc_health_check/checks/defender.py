from datetime import date

from .. import windows
from ..models import CheckResult, Status
from .base import Context, guarded, high

ID, NAME = "defender", "Microsoft Defender"
SUGGESTION = (
    "Open Windows Security → Virus & threat protection, turn on real-time protection, "
    "and click Check for updates."
)


@guarded(ID, NAME)
def run(ctx: Context) -> CheckResult:
    try:
        data = (
            ctx.data[ID]
            if ctx.demo
            else windows.query_json(
                "Get-MpComputerStatus | Select-Object "
                "@{Name='realtime';Expression={$_.RealTimeProtectionEnabled}}, "
                "@{Name='antivirus';Expression={$_.AntivirusEnabled}}, "
                "@{Name='updated';Expression={if ($_.AntivirusSignatureLastUpdated) { "
                "([datetime]$_.AntivirusSignatureLastUpdated).ToString('yyyy-MM-dd') }}} "
                "| ConvertTo-Json -Compress"
            )
        )
    except windows.WindowsQueryError:
        data = None
    if not data:
        return CheckResult(
            ID,
            NAME,
            Status.WARN,
            "Windows Defender status could not be read.",
            "Check protection status in Windows Security.",
            [],
        )
    realtime, antivirus, updated = data["realtime"], data["antivirus"], data["updated"]
    age = (ctx.generated_at.date() - date.fromisoformat(updated)).days if updated else None
    details = [
        f"Real-time protection · {'On' if realtime else 'Off'}",
        f"Antivirus · {'On' if antivirus else 'Off'}",
        f"Signatures · {updated} ({age} days ago)" if updated else "Signature date unavailable",
    ]
    if not realtime or not antivirus:
        status, summary = Status.FAIL, "Real-time protection or antivirus is off."
    elif age is None:
        status, summary = Status.WARN, "Protection is on, but the signature date is unavailable."
    else:
        status = high(age, 7, 14)
        summary = f"Protection is on and signatures are {age} day{'' if age == 1 else 's'} old."
    return CheckResult(
        ID, NAME, status, summary, "" if status is Status.PASS else SUGGESTION, details
    )
