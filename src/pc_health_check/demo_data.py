from copy import deepcopy
from datetime import UTC, datetime, timedelta
from typing import Any

from .fixes import BALANCED, GIB, POWER_SAVER

GENERATED_AT = datetime(2026, 11, 30, 16, tzinfo=UTC)
HOSTNAME = "RAYHAN-LAPTOP"
OS_NAME = "Microsoft Windows 11 Home"
OS_VERSION = "10.0.22631"
TEMP = "C:\\Users\\Rayhan\\AppData\\Local\\Temp\\"


def typical() -> dict[str, Any]:
    names = (
        "OneDrive",
        "Discord",
        "Steam",
        "Spotify",
        "Adobe Updater",
        "Microsoft Teams",
        "NVIDIA App",
        "Realtek HD Audio",
        "Windows Security",
        "Phone Link",
        "Zoom",
        "Dropbox",
        "Epic Games Launcher",
        "Logitech Options+",
        "Intel Graphics Command Center",
        "Microsoft Edge",
        "PowerToys",
        "Xbox",
    )
    return {
        "disk": [("C:", 256, 28.4), ("D:", 512, 240)],
        "memory_cpu": {
            "total": 16,
            "used": 13.5,
            "ram": 84.375,
            "cpu": 32,
            "top_memory": [
                ("Msedge.exe", 4216, 13.125, 2.1),
                ("Chrome.exe", 8240, 9.375, 1.5),
                ("Teams.exe", 5160, 6.875, 1.1),
                ("Python.exe", 9204, 3.75, 0.6),
                ("Explorer.exe", 1520, 2.5, 0.4),
            ],
            "top_cpu": [
                ("Msedge.exe", 4216, 12),
                ("Chrome.exe", 8240, 7),
                ("Teams.exe", 5160, 4),
                ("Python.exe", 9204, 3),
                ("Explorer.exe", 1520, 1),
            ],
        },
        "uptime": (GENERATED_AT - timedelta(days=11, hours=4)).timestamp(),
        "startup": [{"Name": name} for name in names],
        "network": {
            "adapter": "Wi-Fi",
            "ip": "192.168.1.84",
            "gateway": "192.168.1.1",
            "ping": True,
            "latency": 12,
            "dns": True,
            "internet": True,
        },
        "updates": {
            "installed": "2026-10-12",
            "pending": [
                "2026-11 Cumulative Update for Windows 11 Version 23H2",
                ".NET Framework Security Update",
                "Microsoft Defender Antivirus Security Intelligence Update",
            ],
        },
        "services": [
            {"Name": "SysMain", "DisplayName": "SysMain", "StartMode": "Auto", "State": "Stopped"},
            {
                "Name": "WSearch",
                "DisplayName": "Windows Search",
                "StartMode": "Auto",
                "State": "Stopped",
            },
        ],
        "battery": {"design": 56.2, "full": 43.8, "charge": 64, "state": "Discharging"},
        "defender": {"realtime": True, "antivirus": True, "updated": "2026-11-25"},
        "temp": [
            (TEMP + "SteamSetup\\depot_cache.bin", round(11.2 * GIB)),
            (TEMP + "Zoom\\installer_6.2.msi", round(5.8 * GIB)),
            (TEMP + "chrome_crashpad\\reports.dmp", round(4.1 * GIB)),
            (TEMP + "WinGet\\cache.tmp", round(2.4 * GIB)),
            (TEMP + "Teams\\logs.zip", round(1.1 * GIB)),
        ],
        "power_plan": POWER_SAVER,
    }


def healthy() -> dict[str, Any]:
    data = typical()
    data["disk"] = [("C:", 512, 214.6), ("D:", 1024, 610)]
    data["memory_cpu"].update(used=7.2, ram=45.0, cpu=9)
    data["uptime"] = (GENERATED_AT - timedelta(days=1, hours=3)).timestamp()
    data["startup"] = data["startup"][:8]
    data["updates"] = {"installed": "2026-11-24", "pending": []}
    data["services"] = []
    data["battery"].update(full=53.1, charge=91, state="Charging")
    data["defender"]["updated"] = "2026-11-29"
    data["temp"] = []
    data["power_plan"] = BALANCED
    return data


def critical() -> dict[str, Any]:
    data = typical()
    data["disk"] = [("C:", 256, 3.1), ("D:", 512, 240)]
    data["memory_cpu"].update(used=15.1, ram=94.4, cpu=97)
    data["uptime"] = (GENERATED_AT - timedelta(days=41, hours=7)).timestamp()
    data["network"].update(dns=False)
    data["updates"] = {
        "installed": "2026-08-18",
        "pending": [f"Security update KB50{index:05d}" for index in range(12)],
    }
    data["services"].append(
        {
            "Name": "WinDefend",
            "DisplayName": "Microsoft Defender Antivirus Service",
            "StartMode": "Auto",
            "State": "Stopped",
        }
    )
    data["battery"].update(full=30.4, charge=22)
    data["defender"] = {"realtime": False, "antivirus": True, "updated": "2026-11-02"}
    return data


SCENARIOS = {"typical": typical, "healthy": healthy, "critical": critical}


def snapshot(scenario: str = "typical") -> dict[str, Any]:
    """Return fictional laptop data for a demo scenario."""
    return deepcopy(SCENARIOS[scenario]())
