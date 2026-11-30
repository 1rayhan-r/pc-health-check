from datetime import UTC, datetime

import psutil

from ..models import CheckResult, Status
from .base import Context, guarded, high

ID, NAME = "uptime", "System uptime"


@guarded(ID, NAME)
def run(ctx: Context) -> CheckResult:
    boot = ctx.data[ID] if ctx.demo else psutil.boot_time()
    seconds = max(0, ctx.generated_at.timestamp() - boot)
    status = high(seconds / 86400, 7, 30)
    days, hours = int(seconds // 86400), int(seconds % 86400 // 3600)
    suggestion = (
        "Restart Windows to finish pending updates and clear stuck memory. Save your work first."
    )
    return CheckResult(
        ID,
        NAME,
        status,
        f"Windows has been running for {days} day{'' if days == 1 else 's'}, "
        f"{hours} hour{'' if hours == 1 else 's'}.",
        "" if status is Status.PASS else suggestion,
        [f"Last boot · {datetime.fromtimestamp(boot, UTC):%d %b %Y, %H:%M UTC}"],
    )
