import ipaddress
import socket
import subprocess
import urllib.request

import psutil

from .. import windows
from ..models import CheckResult, Status
from .base import Context, guarded

ID, NAME = "network", "Network connectivity"
URL = "http://www.msftconnecttest.com/connecttest.txt"


def collect() -> dict:
    routes = windows.rows(
        windows.query_json(
            "Get-NetIPConfiguration | Where-Object IPv4DefaultGateway | "
            "Sort-Object { $_.NetIPv4Interface.InterfaceMetric + "
            "$_.IPv4DefaultGateway.RouteMetric } | Select-Object InterfaceAlias, "
            "@{Name='Gateway';Expression={$_.IPv4DefaultGateway.NextHop | "
            "Select-Object -First 1}} | ConvertTo-Json -Compress"
        )
    )
    stats = psutil.net_if_stats()
    addresses: dict[str, str] = {}
    for name, entries in psutil.net_if_addrs().items():
        if name not in stats or not stats[name].isup:
            continue
        for entry in entries:
            if entry.family == socket.AF_INET:
                ip = ipaddress.IPv4Address(entry.address)
                if not (ip.is_loopback or ip.is_link_local or ip.is_unspecified):
                    addresses.setdefault(name, str(ip))
    route = next((item for item in routes if item["InterfaceAlias"] in addresses), {})
    adapter = route.get("InterfaceAlias") or next(iter(addresses), None)
    gateway = route.get("Gateway")
    data = {
        "adapter": adapter,
        "ip": addresses.get(adapter or ""),
        "gateway": gateway,
        "ping": False,
        "dns": False,
        "internet": False,
    }
    if not adapter:
        return data
    if gateway:
        try:
            reply = subprocess.run(
                ["ping.exe", "-n", "2", "-w", "1000", str(ipaddress.IPv4Address(gateway))],
                capture_output=True,
                timeout=4,
                check=False,
            )
            data["ping"] = reply.returncode == 0 and b"TTL=" in reply.stdout.upper()
        except (OSError, subprocess.TimeoutExpired):
            pass
    try:
        data["dns"] = bool(socket.getaddrinfo("example.com", None))
    except OSError:
        pass
    try:
        with urllib.request.urlopen(URL, timeout=5) as response:
            data["internet"] = (
                response.geturl() == URL and b"Microsoft Connect Test" in response.read(1024)
            )
    except OSError:
        pass
    return data


@guarded(ID, NAME)
def run(ctx: Context) -> CheckResult:
    data = ctx.data[ID] if ctx.demo else collect()
    if not data["ip"]:
        status, summary = Status.FAIL, "No usable IPv4 address was found."
        suggestion = "Check the Ethernet cable or reconnect to Wi-Fi, then run this check again."
    elif not data["internet"]:
        status, summary = Status.FAIL, "The internet connectivity test failed."
        suggestion = (
            "Check Wi-Fi or Ethernet, sign in if the network requires it, and try again."
            if data["dns"]
            else "Check your connection and DNS settings, then try the test again."
        )
    elif not (data["adapter"] and data["ping"] and data["dns"]):
        status, summary = Status.WARN, "Internet works, but a local network test failed."
        suggestion = (
            "Check your DNS settings. If permitted, try a resolver such as 1.1.1.1."
            if not data["dns"]
            else "Check the default gateway and whether the router responds to ping."
        )
    else:
        status, summary, suggestion = Status.PASS, "Network and internet tests passed.", ""
    details = [
        f"Adapter · {data['adapter'] or 'Unavailable'}",
        f"IPv4 · {data['ip'] or 'Unavailable'}",
        f"Gateway · {data['gateway'] or 'Unavailable'}",
        f"Gateway ping · {'OK' if data['ping'] else 'No reply'}",
        f"DNS (example.com) · {'OK' if data['dns'] else 'Unavailable'}",
        f"Microsoft connectivity test · {'OK' if data['internet'] else 'Unavailable'}",
    ]
    if data.get("latency") is not None:
        details[3] += f" ({data['latency']} ms)"
    return CheckResult(ID, NAME, status, summary, suggestion, details, data)
