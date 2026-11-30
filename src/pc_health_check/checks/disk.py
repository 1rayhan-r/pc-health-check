import psutil

from ..models import CheckResult, Status, worst
from .base import Context, guarded

ID, NAME = "disk", "Disk space"
GIB = 1024**3


def collect() -> list[tuple[str, float, float]]:
    drives = []
    for part in psutil.disk_partitions(all=False):
        if "fixed" not in part.opts.lower().split(",") or not part.fstype:
            continue
        usage = psutil.disk_usage(part.mountpoint)
        if usage.total:
            drives.append((part.device.rstrip("\\/"), usage.total / GIB, usage.free / GIB))
    return drives


@guarded(ID, NAME)
def run(ctx: Context) -> CheckResult:
    drives = ctx.data[ID] if ctx.demo else collect()
    details, statuses, affected = [], [], []
    for drive, total, free in drives:
        percent = 100 * free / total
        if free < 5 or percent < 10:
            status = Status.FAIL
        elif free < 15 or percent < 20:
            status = Status.WARN
        else:
            status = Status.PASS
        statuses.append(status)
        details.append(f"{drive} · {free:g} GiB free of {total:g} GiB ({percent:.1f}%)")
        if status is not Status.PASS:
            affected.append(drive)
    if not drives:
        return CheckResult(ID, NAME, Status.SKIP, "No fixed local drives detected.", "", [])
    suggestion = (
        (
            f"Free up space on {', '.join(affected)} by emptying the Recycle Bin, removing unused "
            "programs, and moving large files to another drive."
        )
        if affected
        else ""
    )
    summary = (
        f"{', '.join(affected)} running low on free space."
        if affected
        else "All fixed local drives have enough free space."
    )
    return CheckResult(ID, NAME, worst(statuses), summary, suggestion, details)
