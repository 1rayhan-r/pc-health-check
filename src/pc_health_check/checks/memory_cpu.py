import psutil

from ..models import CheckResult, Status, worst
from .base import Context, guarded, high
from .disk import GIB

ID, NAME = "memory_cpu", "Memory and CPU"


def collect() -> dict:
    ram = psutil.virtual_memory()
    processes = []
    for process in psutil.process_iter():
        try:
            process.cpu_percent()
            processes.append(process)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    cpu = psutil.cpu_percent(interval=1.0)
    memory_rows, cpu_rows = [], []
    for process in processes:
        try:
            with process.oneshot():
                name = process.name()
                memory = process.memory_info().rss
                usage = process.cpu_percent()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        memory_rows.append((name, process.pid, 100 * memory / ram.total, memory / GIB))
        cpu_rows.append((name, process.pid, usage))
    return {
        "total": ram.total / GIB,
        "used": (ram.total - ram.available) / GIB,
        "ram": ram.percent,
        "cpu": cpu,
        "top_memory": sorted(memory_rows, key=lambda row: row[2], reverse=True)[:5],
        "top_cpu": sorted(cpu_rows, key=lambda row: row[2], reverse=True)[:5],
    }


@guarded(ID, NAME)
def run(ctx: Context) -> CheckResult:
    data = ctx.data[ID] if ctx.demo else collect()
    ram, cpu = data["ram"], data["cpu"]
    status = worst([high(ram, 80, 90), high(cpu, 85, 95)])
    details = [f"RAM · {data['used']:.1f} of {data['total']:g} GiB used."]
    details.extend(
        f"Memory · {name} (PID {pid}) · {percent:.1f}% ({size:.1f} GiB)"
        for name, pid, percent, size in data["top_memory"][:5]
    )
    details.extend(
        f"CPU · {name} (PID {pid}) · {percent:g}%" for name, pid, percent in data["top_cpu"][:5]
    )
    suggestion = (
        "Close unused apps and check Task Manager for the listed processes. "
        "Restart if usage stays high and the cause is unclear."
    )
    return CheckResult(
        ID,
        NAME,
        status,
        f"RAM is {ram:.1f}% used and CPU is at {cpu:g}%.",
        "" if status is Status.PASS else suggestion,
        details,
        data,
    )
