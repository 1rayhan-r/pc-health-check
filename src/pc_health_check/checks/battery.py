from .. import windows
from ..models import CheckResult, Status
from .base import Context, guarded

ID, NAME = "battery", "Battery health"
SUGGESTION = (
    "A worn battery may need replacement. Calibrate by a full charge, and check Windows "
    "Settings → System → Power."
)
STATES = {
    1: "Discharging",
    2: "On AC power",
    3: "Fully charged",
    4: "Low",
    5: "Critical",
    6: "Charging",
    7: "Charging (high)",
    8: "Charging (low)",
    9: "Charging (critical)",
    10: "Undefined",
    11: "Partially charged",
}


def collect() -> dict | None:
    batteries = windows.rows(
        windows.query_json(
            "Get-CimInstance Win32_Battery | Select-Object EstimatedChargeRemaining,BatteryStatus "
            "| ConvertTo-Json -Compress"
        )
    )
    if not batteries:
        return None
    charge = [
        b["EstimatedChargeRemaining"]
        for b in batteries
        if b["EstimatedChargeRemaining"] is not None
    ]
    data = {
        "charge": sum(charge) / len(charge) if charge else None,
        "state": ", ".join(
            dict.fromkeys(STATES.get(b["BatteryStatus"], "Unknown") for b in batteries)
        ),
        "design": None,
        "full": None,
    }
    try:
        static = windows.rows(
            windows.query_json(
                r"Get-CimInstance -Namespace root\wmi -ClassName BatteryStaticData | "
                "Select-Object InstanceName,DesignedCapacity | ConvertTo-Json -Compress"
            )
        )
        charged = windows.rows(
            windows.query_json(
                r"Get-CimInstance -Namespace root\wmi -ClassName BatteryFullChargedCapacity | "
                "Select-Object InstanceName,FullChargedCapacity | ConvertTo-Json -Compress"
            )
        )
    except windows.WindowsQueryError:
        return data
    full_by_instance = {row["InstanceName"]: row["FullChargedCapacity"] for row in charged}
    pairs = [
        (row["DesignedCapacity"], full_by_instance.get(row["InstanceName"], 0)) for row in static
    ]
    if (
        pairs
        and len(pairs) == len(batteries)
        and all(
            design and full and 0 < design < 0xFFFFFFFF and 0 < full < 0xFFFFFFFF
            for design, full in pairs
        )
    ):
        data["design"] = sum(design for design, _ in pairs) / 1000
        data["full"] = sum(full for _, full in pairs) / 1000
    return data


@guarded(ID, NAME)
def run(ctx: Context) -> CheckResult:
    data = ctx.data[ID] if ctx.demo else collect()
    if data is None:
        return CheckResult(
            ID, NAME, Status.SKIP, "No battery detected (desktop or battery not reported).", "", []
        )
    charge = data["charge"]
    details = [
        f"Charge · {charge:g}%" if charge is not None else "Charge · Unavailable",
        f"State · {data['state']}",
    ]
    design, full = data["design"], data["full"]
    if not design or full is None:
        return CheckResult(
            ID,
            NAME,
            Status.WARN,
            "Battery health (design vs full capacity) was not reported.",
            "Check Windows Settings → System → Power for available battery information.",
            details,
        )
    health = 100 * full / design
    status = Status.FAIL if health < 60 else Status.WARN if health < 80 else Status.PASS
    details.append(f"Capacity · {full:g} Wh full charge / {design:g} Wh design")
    return CheckResult(
        ID,
        NAME,
        status,
        f"Battery health is {health:.1f}% of design capacity.",
        "" if status is Status.PASS else SUGGESTION,
        details,
        {**data, "health": health},
    )
