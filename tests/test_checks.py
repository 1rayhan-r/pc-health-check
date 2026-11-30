import socket
import subprocess
from contextlib import nullcontext
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from pc_health_check import windows
from pc_health_check.checks import (
    battery,
    defender,
    disk,
    memory_cpu,
    network,
    services,
    startup,
    updates,
    uptime,
)
from pc_health_check.models import Status
from pc_health_check.runner import CHECKS

PASS, WARN, FAIL = Status.PASS, Status.WARN, Status.FAIL


@pytest.mark.parametrize(
    ("total", "free", "expected"),
    [
        (20, 4.99, FAIL),
        (20, 5, WARN),
        (20, 5.01, WARN),
        (20, 14.99, WARN),
        (20, 15, PASS),
        (20, 15.01, PASS),
        (100, 9.99, FAIL),
        (100, 10, WARN),
        (100, 10.01, WARN),
        (100, 19.99, WARN),
        (100, 20, PASS),
        (100, 20.01, PASS),
    ],
)
def test_disk_thresholds(demo_context, total, free, expected):
    demo_context.data["disk"] = [("C:", total, free)]
    assert disk.run(demo_context).status is expected


def test_disk_live_uses_fixed_drives(monkeypatch, live_context):
    partitions = [
        SimpleNamespace(device="C:", mountpoint="C:/", opts="rw,fixed", fstype="NTFS"),
        SimpleNamespace(device="D:", mountpoint="D:/", opts="ro,cdrom", fstype="UDF"),
        SimpleNamespace(device="E:", mountpoint="E:/", opts="rw,removable", fstype="FAT"),
        SimpleNamespace(device="F:", mountpoint="F:/", opts="rw,fixed", fstype=""),
    ]
    monkeypatch.setattr(disk.psutil, "disk_partitions", lambda **_: partitions)
    usage = Mock(return_value=SimpleNamespace(total=32 * disk.GIB, free=16 * disk.GIB))
    monkeypatch.setattr(disk.psutil, "disk_usage", usage)
    assert disk.run(live_context).status is PASS
    usage.assert_called_once_with("C:/")


@pytest.mark.parametrize(
    ("metric", "value", "expected"),
    [
        ("ram", 79.99, PASS),
        ("ram", 80, WARN),
        ("ram", 80.01, WARN),
        ("ram", 89.99, WARN),
        ("ram", 90, FAIL),
        ("ram", 90.01, FAIL),
        ("cpu", 84.99, PASS),
        ("cpu", 85, WARN),
        ("cpu", 85.01, WARN),
        ("cpu", 94.99, WARN),
        ("cpu", 95, FAIL),
        ("cpu", 95.01, FAIL),
    ],
)
def test_memory_cpu_thresholds(demo_context, metric, value, expected):
    data = demo_context.data["memory_cpu"]
    data.update(ram=0, cpu=0)
    data[metric] = value
    assert memory_cpu.run(demo_context).status is expected


def test_live_cpu_sample_and_disappearing_process(monkeypatch, live_context):
    psutil = memory_cpu.psutil
    cpu = Mock(return_value=32)
    monkeypatch.setattr(psutil, "cpu_percent", cpu)
    monkeypatch.setattr(
        psutil, "virtual_memory", lambda: SimpleNamespace(total=100, available=60, percent=40)
    )
    live, gone = Mock(pid=4216), Mock(pid=123)
    live.oneshot.return_value = nullcontext()
    live.name.return_value = "Msedge.exe"
    live.memory_info.return_value = SimpleNamespace(rss=15)
    live.cpu_percent.side_effect = [0, 12]
    gone.oneshot.return_value = nullcontext()
    gone.name.side_effect = psutil.NoSuchProcess(123)
    monkeypatch.setattr(psutil, "process_iter", lambda: [live, gone])
    result = memory_cpu.run(live_context)
    cpu.assert_called_once_with(interval=1.0)
    assert result.status is PASS
    assert result.metrics["top_cpu"] == [("Msedge.exe", 4216, 12)]
    assert result.metrics["top_memory"][0][:3] == ("Msedge.exe", 4216, 15)


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [
        (7 * 86400 - 1, PASS),
        (7 * 86400, WARN),
        (7 * 86400 + 1, WARN),
        (30 * 86400 - 1, WARN),
        (30 * 86400, FAIL),
        (30 * 86400 + 1, FAIL),
    ],
)
def test_uptime_thresholds(demo_context, seconds, expected):
    demo_context.data["uptime"] = demo_context.generated_at.timestamp() - seconds
    assert uptime.run(demo_context).status is expected


@pytest.mark.parametrize(
    ("count", "expected"),
    [
        (0, PASS),
        (14, PASS),
        (15, WARN),
        (16, WARN),
        (29, WARN),
        (30, FAIL),
        (31, FAIL),
    ],
)
def test_startup_thresholds(demo_context, count, expected):
    demo_context.data["startup"] = [{"Name": "App", "Command": "app.exe"}] * count
    result = startup.run(demo_context)
    assert result.status is expected
    assert len(result.details) == count


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({}, PASS),
        ({"ip": None}, FAIL),
        ({"internet": False}, FAIL),
        ({"internet": False, "dns": False}, FAIL),
        ({"ping": False}, WARN),
        ({"dns": False}, WARN),
        ({"adapter": None}, WARN),
    ],
)
def test_network_health(demo_context, changes, expected):
    demo_context.data["network"].update(changes)
    assert network.run(demo_context).status is expected


def test_network_live_probes_are_mockable(monkeypatch, live_context):
    monkeypatch.setattr(
        windows, "query_json", lambda _: {"InterfaceAlias": "Wi-Fi", "Gateway": "192.168.1.1"}
    )
    monkeypatch.setattr(
        network.psutil, "net_if_stats", lambda: {"Wi-Fi": SimpleNamespace(isup=True)}
    )
    monkeypatch.setattr(
        network.psutil,
        "net_if_addrs",
        lambda: {
            "Wi-Fi": [SimpleNamespace(family=socket.AF_INET, address="192.168.1.84")],
        },
    )
    ping = Mock(return_value=SimpleNamespace(returncode=0, stdout=b"Reply: TTL=64"))
    monkeypatch.setattr(network.subprocess, "run", ping)
    dns = Mock(return_value=[object()])
    monkeypatch.setattr(network.socket, "getaddrinfo", dns)
    response = SimpleNamespace(geturl=lambda: network.URL, read=lambda _: b"Microsoft Connect Test")
    http = Mock(return_value=nullcontext(response))
    monkeypatch.setattr(network.urllib.request, "urlopen", http)
    assert network.run(live_context).status is PASS
    assert ping.call_args.args[0] == ["ping.exe", "-n", "2", "-w", "1000", "192.168.1.1"]
    dns.assert_called_once_with("example.com", None)
    http.assert_called_once_with(network.URL, timeout=5)


@pytest.mark.parametrize(
    ("age", "count", "expected"),
    [
        (29, 0, PASS),
        (30, 0, WARN),
        (31, 0, WARN),
        (89, 0, WARN),
        (90, 0, FAIL),
        (91, 0, FAIL),
        (0, 0, PASS),
        (0, 1, WARN),
        (0, 2, WARN),
        (0, 9, WARN),
        (0, 10, FAIL),
        (0, 11, FAIL),
    ],
)
def test_update_thresholds(demo_context, age, count, expected):
    installed = demo_context.generated_at.date() - timedelta(days=age)
    demo_context.data["updates"] = {
        "installed": installed.isoformat(),
        "pending": ["Security update"] * count,
    }
    assert updates.run(demo_context).status is expected


def test_pending_timeout_warns(monkeypatch, live_context):
    query = Mock(side_effect=["2026-11-25", windows.WindowsQueryError("timed out")])
    monkeypatch.setattr(windows, "query_json", query)
    result = updates.run(live_context)
    assert result.status is WARN
    assert "pending updates could not be queried" in result.summary
    assert query.call_args.kwargs["timeout"] == 45
    assert not any(detail.startswith("Pending updates ·") for detail in result.details)


@pytest.mark.parametrize(
    ("name", "start", "state", "delayed", "expected"),
    [
        ("MapsBroker", "Auto", "Stopped", False, PASS),
        ("CDPUserSvc_abc", "Auto", "Stopped", False, PASS),
        ("WSearch", "Auto", "Stopped", True, PASS),
        ("WSearch", "Auto", "Stopped", False, WARN),
        ("WinDefend", "Auto", "Stopped", False, FAIL),
        ("MpsSvc", "Auto", "Stopped", False, FAIL),
        ("WinDefend", "Auto", "Running", False, PASS),
        ("WSearch", "Manual", "Stopped", False, PASS),
    ],
)
def test_services(demo_context, name, start, state, delayed, expected):
    demo_context.data["services"] = [
        {"Name": name, "StartMode": start, "State": state, "DelayedAutoStart": delayed},
    ]
    assert services.run(demo_context).status is expected


@pytest.mark.parametrize(
    ("full", "expected"),
    [
        (59.99, FAIL),
        (60, WARN),
        (60.01, WARN),
        (79.99, WARN),
        (80, PASS),
        (80.01, PASS),
        (None, WARN),
    ],
)
def test_battery_thresholds(demo_context, full, expected):
    demo_context.data["battery"].update(design=100, full=full)
    assert battery.run(demo_context).status is expected


def test_battery_skip_when_absent(monkeypatch, live_context):
    monkeypatch.setattr(windows, "query_json", lambda _: None)
    result = battery.run(live_context)
    assert result.status is Status.SKIP
    assert result.summary == "No battery detected (desktop or battery not reported)."


@pytest.mark.parametrize(
    ("age", "realtime", "antivirus", "expected"),
    [
        (6, True, True, PASS),
        (7, True, True, WARN),
        (8, True, True, WARN),
        (13, True, True, WARN),
        (14, True, True, FAIL),
        (15, True, True, FAIL),
        (0, False, True, FAIL),
        (0, True, False, FAIL),
    ],
)
def test_defender_thresholds(demo_context, age, realtime, antivirus, expected):
    updated = demo_context.generated_at.date() - timedelta(days=age)
    demo_context.data["defender"] = {
        "updated": updated.isoformat(),
        "realtime": realtime,
        "antivirus": antivirus,
    }
    assert defender.run(demo_context).status is expected


def test_defender_unavailable(monkeypatch, live_context):
    monkeypatch.setattr(
        windows, "query_json", Mock(side_effect=windows.WindowsQueryError("Unavailable"))
    )
    result = defender.run(live_context)
    assert result.status is WARN
    assert result.summary == "Windows Defender status could not be read."


@pytest.mark.parametrize("check", CHECKS, ids=[check.ID for check in CHECKS])
def test_check_guards_unexpected_exceptions(demo_context, check):
    class BrokenData(dict):
        def __getitem__(self, key):
            raise RuntimeError("unexpected read failure")

    demo_context.data = BrokenData()
    result = check.run(demo_context)
    assert result.status is WARN
    assert result.summary == "Could not complete this check: unexpected read failure"


def test_powershell_builds_argv(monkeypatch):
    execute = Mock(return_value=subprocess.CompletedProcess([], 0, '{"ok":true}', ""))
    monkeypatch.setattr(windows.subprocess, "run", execute)
    assert windows.query_json("Get-Test | ConvertTo-Json -Compress", timeout=7) == {"ok": True}
    argv = execute.call_args.args[0]
    assert argv[:-1] == [
        "powershell.exe",
        "-NoProfile",
        "-NonInteractive",
        "-ExecutionPolicy",
        "Bypass",
        "-Command",
    ]
    assert argv[-1].endswith("Get-Test | ConvertTo-Json -Compress")
    assert not execute.call_args.kwargs.get("shell", False)
    assert execute.call_args.kwargs["timeout"] == 7


def test_powershell_allows_stderr_on_success(monkeypatch):
    execute = Mock(return_value=subprocess.CompletedProcess([], 0, '{"ok":true}', "warning"))
    monkeypatch.setattr(windows.subprocess, "run", execute)
    assert windows.query_json("Get-Test | ConvertTo-Json -Compress") == {"ok": True}


@pytest.mark.parametrize(
    "outcome",
    [
        subprocess.TimeoutExpired(["powershell.exe"], 1),
        subprocess.CompletedProcess([], 1, "", "query error"),
        FileNotFoundError("powershell.exe"),
    ],
)
def test_powershell_errors(monkeypatch, outcome):
    fake = (
        Mock(side_effect=outcome) if isinstance(outcome, Exception) else Mock(return_value=outcome)
    )
    monkeypatch.setattr(windows.subprocess, "run", fake)
    with pytest.raises(windows.WindowsQueryError):
        windows.run_powershell("Get-Test", timeout=1)
