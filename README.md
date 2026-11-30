# PC Health Check

[![CI](https://github.com/1rayhan-r/pc-health-check/actions/workflows/ci.yml/badge.svg)](https://github.com/1rayhan-r/pc-health-check/actions/workflows/ci.yml)

PC Health Check is a Python CLI for practising first-pass Windows helpdesk diagnostics. It checks nine common areas and produces readable reports with suggested next steps. Rayhan Robin, a Grade 12 student in Edmonton, built it as an IT support portfolio project.

Built with AI-assisted development (OpenAI Codex); I designed, tested and reviewed it. The GenHacks update (health score, plain-English summary, demo scenarios, report redesign and submission docs) was developed with Devin (Cognition AI).

## Demo report

![Demo PC Health Check HTML report showing attention-needed status and per-check results](docs/report.png)

[Sample HTML report](docs/pc-health-report-20261130-160000.html) · [Sample Markdown report](docs/pc-health-report-20261130-160000.md)

## GenHacks 2026 submission

PC Health Check is entered in [GenHacks](https://genhacks-open.devpost.com/) in the **AI, Agentic Systems, Cybersecurity, and Dev Tools** track.

**The problem:** most people only notice an unhealthy PC when it is slow or unsafe. The information that explains why is spread across Task Manager, services.msc and Windows Security, and is written for IT staff.

**The solution:** one read-only command that runs nine helpdesk checks and answers three questions in plain English: how healthy is this PC, what matters most, and what should I do first?

| Feature | What it does |
| --- | --- |
| Health score | 0–100 score and grade; security and connectivity problems weigh more |
| Plain-English summary | Offline rules by default; optional local AI with `--ai ollama` |
| Fix plan | Problems ordered by importance, each with a reason and a rough time |
| Demo scenarios | `--demo healthy`, `typical` or `critical`: fictional data, no network, any OS |
| Reports | Self-contained HTML (dark mode, mobile, print), Markdown and JSON |
| Safety | Read-only checks; AI only talks to localhost and never sees names, IPs or processes |

**Try it in 30 seconds** (Windows, macOS or Linux, Python 3.11+):

```sh
pip install git+https://github.com/1rayhan-r/pc-health-check
pc-health-check --demo --open
pc-health-check --demo critical --open
```

Sample reports: [typical](docs/pc-health-report-20261130-160000.html) · [healthy](docs/samples/healthy.html) · [critical](docs/samples/critical.html) · [JSON](docs/pc-health-report-20261130-160000.json)

Hackathon docs: [rules and judging summary](docs/GENHACKS.md) · [demo video script](docs/DEMO-SCRIPT.md) · [Devpost write-up draft](docs/SUBMISSION.md)

**Tools used:** Python, psutil, PowerShell/CIM, pytest, ruff, GitHub Actions, optional Ollama; AI-assisted development with OpenAI Codex and Devin.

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

Health score: 61/100 (Fair)
In plain English (built-in offline rules): This computer scores 61/100, which is fair. Nothing is urgent, but 7 areas could use attention. ...
```

| Option | Effect |
| --- | --- |
| `--demo [healthy\|typical\|critical]` | Use a fictional laptop instead of this PC (default scenario: `typical`) |
| `--output DIR` | Save reports in `DIR` (default: current directory) |
| `--format html\|markdown\|json\|both\|all` | `both` is HTML and Markdown (default); `all` adds JSON |
| `--open` | Open the HTML report in your browser |
| `--ai off\|ollama` | Summary engine; `off` uses offline rules (default) |
| `--ai-model NAME`, `--ai-url URL` | Ollama model (default `llama3.2`) and local URL (default `http://127.0.0.1:11434`) |

Exit codes are 0 for pass or skip, 1 for warnings, 2 for failures, and 3 for usage or environment errors. The `typical` demo exits 1, `healthy` exits 0 and `critical` exits 2.

## Health score and fix plan

Each warning or failure removes a share of the remaining score (6% or 15%), multiplied by a weight: 1.6 for Defender, 1.5 for Windows Update, 1.25 for network and disk, 1.1 for services and 1.0 for the rest. Skipped checks do not count. Grades are Excellent (90+), Good (75+), Fair (50+) and Poor. The fix plan lists failures first, then warnings, highest weight first.

## Optional local AI summary

The plain-English summary is written offline by fixed rules unless you ask for AI. To use a local model, install [Ollama](https://ollama.com), run `ollama pull llama3.2`, then:

```sh
pc-health-check --ai ollama
```

The prompt contains only check names, statuses, summaries and suggestions, not the computer name, IP addresses, process names or startup commands. `--ai-url` must be a localhost address, so report data stays on the computer. If the model is not running or returns nothing, the tool uses the offline summary and the report says so. AI text can be wrong; check the results before acting.

## Reports

The HTML report is self-contained and supports dark mode, small screens and printing. The Markdown report works on GitHub, and the JSON report suits scripts and ticketing tools. Diagnostics are read-only. The CLI writes only the requested reports.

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
