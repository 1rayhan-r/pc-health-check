# PC Health Check

PC Health Check is a Python CLI for practising first-pass Windows helpdesk diagnostics. It checks nine common areas and produces readable reports with suggested next steps. Rayhan Robin, a Grade 12 student in Edmonton, built it as an IT support portfolio project.

Built with AI-assisted development (OpenAI Codex); I designed, tested and reviewed it.

## Demo report

![Demo PC Health Check HTML report showing attention-needed status and per-check results](docs/report.png)

[Sample HTML report](docs/pc-health-report-20261130-160000.html) · [Sample Markdown report](docs/pc-health-report-20261130-160000.md)

## What it checks

- **Disk space** warns below 15 GiB or 20% free on any fixed drive and fails below 5 GiB or 10%.
- **Memory and CPU** warns at 80% RAM or 85% CPU and fails at 90% RAM or 95% CPU.
- **Uptime** warns at 7 days and fails at 30 days.
- **Startup apps** warns at 15 entries and fails at 30.
- **Network** warns if internet works but gateway ping or DNS fails. It fails without a usable IPv4 address or when the internet probe fails.
- **Windows Update** warns at 30 days since the last update, with 1 or more pending updates, or when a query is unavailable. It fails at 90 days or 10 pending updates.
- **Windows services** warns when a non-critical automatic service stops and fails when a critical automatic service stops.
- **Battery** warns below 80% health or when capacity is unavailable and fails below 60%.
- **Microsoft Defender** warns at 7 days since the last signature update or when status is unavailable. It fails at 14 days or when real-time protection or antivirus is off.

A system without a reported battery skips that check. The memory and CPU check lists the top five processes for each resource.

## Install and use

Requires Python 3.11 or newer. In Windows PowerShell, from the project directory:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\pc-health-check.exe
```

With the virtual environment activated, run `pc-health-check` on Windows or `pc-health-check --demo` on Windows, macOS, or Linux. On macOS and Linux, use `source .venv/bin/activate` after creating the environment, then run `pip install .`. The module entry point is `python -m pc_health_check`.

```text
Check                 Status  Summary
--------------------  ------  -------
Disk space            WARN    C: running low on free space.
Memory and CPU        WARN    RAM is 84.4% used and CPU is at 32%.
System uptime         WARN    Windows has been running for 11 days, 4 hours.
Startup apps          WARN    18 startup apps are registered.
Network connectivity  PASS    Network and internet tests passed.
Windows Update        WARN    Last update 49 days ago; 3 pending.
Windows services      WARN    2 stopped automatic services need review.
Battery health        WARN    Battery health is 77.9% of design capacity.
Microsoft Defender    PASS    Protection is on and signatures are 5 days old.
```

Use `--output DIR` to choose a directory and `--format html` or `--format markdown` to save one report. Exit codes are 0 for pass or skip, 1 for warnings, 2 for failures, and 3 for usage or environment errors. The demo exits 1.

## Reports

The HTML report is self-contained, and the Markdown report works on GitHub. Diagnostics are read-only. The CLI writes only the requested reports.

## Tests and lint

```sh
pip install -e ".[dev]"
pytest
ruff check .
```

## Limitations

Live mode runs on Windows. WMI and Windows Update queries can fail or time out depending on device policy. Use this helper for initial diagnosis alongside professional IT tools. The tool collects no telemetry. Live reports can include computer names, IP addresses, and startup commands, so review them before sharing.

## License

MIT. See [LICENSE](LICENSE).
