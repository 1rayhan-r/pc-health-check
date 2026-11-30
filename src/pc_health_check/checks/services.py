from fnmatch import fnmatchcase

from .. import windows
from ..models import CheckResult, Status
from .base import Context, guarded

ID, NAME = "services", "Windows services"
# These services can stop when idle or when their device or user session is absent.
IGNORED = (
    "mapsbroker",
    "sppsvc",
    "cdpusersvc*",
    "onesyncsvc*",
    "wpnuserservice*",
    "bluetoothuserservice*",
    "usersvc*",
    "userdatasvc*",
    "unistoresvc*",
    "pimindexmaintenancesvc*",
)
CRITICAL = {
    "windefend",
    "wuauserv",
    "eventlog",
    "rpcss",
    "dhcp",
    "dnscache",
    "winmgmt",
    "plugplay",
    "cryptsvc",
    "bfe",
    "mpssvc",
    "lanmanserver",
    "lanmanworkstation",
}


@guarded(ID, NAME)
def run(ctx: Context) -> CheckResult:
    services = (
        ctx.data[ID]
        if ctx.demo
        else windows.rows(
            windows.query_json(
                "Get-CimInstance Win32_Service -Filter \"StartMode='Auto' AND State='Stopped'\" | "
                "Select-Object Name,DisplayName,StartMode,State,DelayedAutoStart "
                "| ConvertTo-Json -Compress"
            )
        )
    )
    details = []
    status = Status.PASS
    for service in services:
        if service["StartMode"] != "Auto" or service["State"] != "Stopped":
            continue
        name = service["Name"].lower()
        critical = name in CRITICAL
        if not critical and (
            service.get("DelayedAutoStart")
            or any(fnmatchcase(name, pattern) for pattern in IGNORED)
        ):
            continue
        label = service.get("DisplayName") or service["Name"]
        if label != service["Name"]:
            label = f"{label} ({service['Name']})"
        details.append(f"{label} · Automatic, stopped" + (" · Critical" if critical else ""))
        if critical:
            status = Status.FAIL
        elif status is Status.PASS:
            status = Status.WARN
    suggestion = (
        "In services.msc, check why the service stopped. If it is a core Windows service, set it "
        "back to Automatic and start it, or run sfc /scannow if it keeps stopping."
    )
    summary = (
        "No unexpected stopped automatic services."
        if status is Status.PASS
        else f"{len(details)} stopped automatic services need review."
    )
    return CheckResult(
        ID,
        NAME,
        status,
        summary,
        "" if status is Status.PASS else suggestion,
        details,
    )
