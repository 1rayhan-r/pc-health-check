import platform
import socket
import subprocess
import urllib.request

import psutil

from pc_health_check import demo_data, windows
from pc_health_check.models import Status
from pc_health_check.runner import run_all


def test_demo_snapshot_is_offline(monkeypatch):
    calls = []

    def forbidden(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("demo attempted live access")

    for module, names in [
        (windows, ("run_powershell", "query_json")),
        (
            psutil,
            (
                "disk_partitions",
                "disk_usage",
                "cpu_percent",
                "virtual_memory",
                "process_iter",
                "boot_time",
                "net_if_addrs",
                "net_if_stats",
            ),
        ),
        (urllib.request, ("urlopen",)),
        (socket, ("getaddrinfo",)),
        (subprocess, ("run",)),
        (platform, ("system", "node", "win32_ver")),
    ]:
        for name in names:
            monkeypatch.setattr(module, name, forbidden)
    report = run_all(demo=True)
    assert calls == []
    assert report.generated_at == demo_data.GENERATED_AT
    assert report.generated_at.isoformat() == "2026-11-30T16:00:00+00:00"
    assert (report.hostname, report.os_name, report.os_version) == (
        "RAYHAN-LAPTOP",
        "Microsoft Windows 11 Home",
        "10.0.22631",
    )
    assert len(report.results) == 9
    assert {result.id: result.status.value for result in report.results} == {
        "disk": "warn",
        "memory_cpu": "warn",
        "uptime": "warn",
        "startup": "warn",
        "network": "pass",
        "updates": "warn",
        "services": "warn",
        "battery": "warn",
        "defender": "pass",
    }
    assert report.counts()[Status.FAIL] == 0
    assert report.worst_status() is Status.WARN
