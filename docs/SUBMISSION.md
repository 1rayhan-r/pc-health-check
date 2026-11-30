# Devpost submission draft

Draft text for the GenHacks Devpost project page. Edit it into your own words before submitting, add screenshots from `docs/`, and check every statement is still true. Nothing here has been submitted.

**Project name:** PC Health Check

**Tagline:** A safe, read-only PC check-up that explains what's wrong in plain English and what to fix first.

**Track:** AI, Agentic Systems, Cybersecurity, and Dev Tools

**Links:** code at https://github.com/1rayhan-r/pc-health-check · demo video: _add YouTube or Vimeo link_

---

## Inspiration

Most people only find out their computer is unhealthy when it becomes slow or unsafe: a full drive, months of missed updates, or antivirus that quietly turned off. The tools that show this information, such as Task Manager, services.msc and Windows Security, are spread across Windows and written for IT staff. I am a Grade 12 student learning IT support, and I wanted one safe tool that runs the first checks a helpdesk technician would run and explains the results to anyone.

## What it does

PC Health Check is a Python command-line tool for Windows. It runs nine read-only checks:

- disk space, memory and CPU, uptime and startup apps
- network connectivity (IP address, gateway, DNS and an internet test)
- Windows Update, stopped automatic services, battery wear and Microsoft Defender

It then produces:

- a **health score** out of 100 that weighs security and connectivity problems more heavily
- a **plain-English summary**, written offline by built-in rules by default, or by a local AI model through Ollama if you opt in with `--ai ollama`
- a **fix plan** ordered by importance, with a reason and a rough time for each step
- a self-contained **HTML report** (dark mode, mobile and print friendly), a **Markdown** report for GitHub, and a **JSON** export for scripts

A **demo mode** with three fictional laptops (`healthy`, `typical`, `critical`) runs on Windows, macOS or Linux with no network access, so anyone can try it in seconds.

## How I built it

- Python 3.11+, with [psutil](https://github.com/giampaolo/psutil) for disk, memory, CPU, process and network data.
- Read-only PowerShell and CIM queries for Windows Update, services, battery, startup apps and Defender. Every query runs without a shell, with a timeout, and a failed check becomes a warning instead of a crash.
- Each check returns a status, summary, suggestion and details. A shared layer turns those into the score, summary and fix plan, and renderers create the HTML, Markdown and JSON reports.
- The optional AI summary calls Ollama's local `/api/generate` endpoint with the Python standard library. The tool refuses non-loopback URLs, and the prompt includes only check names, statuses, summaries and suggestions, not the computer name, IP addresses, process names or startup commands.
- pytest suite (threshold boundaries, mocked Windows queries, HTML and Markdown escaping, offline demo guarantees, AI fallback) and ruff, run in GitHub Actions on Python 3.11 and 3.13.

**AI tools and libraries used (as required by the GenHacks rules):** OpenAI Codex and Devin (Cognition AI) for AI-assisted development; psutil; pytest and ruff for testing; Ollama is an optional local runtime that users install themselves.

## Challenges I ran into

- Windows queries fail in many ways (policy blocks, missing WMI classes, slow Windows Update searches). Each check needed timeouts and a clear "could not complete" result rather than a crash.
- Deciding what "healthy" means. Thresholds are documented in the README and covered by boundary tests.
- Adding AI without risking privacy. The fix was local-only models, a minimal prompt and an offline fallback that always works.

## Accomplishments that I'm proud of

- It is read-only: it never changes settings, and demo mode makes zero system or network calls, which a test checks.
- Non-technical people get a clear answer and a first step, while technicians still get the full evidence.
- It works offline by default, and the AI option keeps data on the computer.

## What I learned

- How Windows exposes health data through CIM, PowerShell and the Windows Update API.
- How to write untrusted text safely into HTML and Markdown.
- How to test system tools without the real system, using mocks and fixed demo data.

## What's next for PC Health Check

- More checks, such as BitLocker status, firewall profiles and SMART disk health.
- A simple Windows installer or single-file executable.
- Comparing two reports to show what changed after a fix.

---

**Before submitting**

- [ ] Record and upload the demo video (see `docs/DEMO-SCRIPT.md`), embedding on, 3 minutes or less.
- [ ] Add screenshots: `docs/report.png` and the sample reports in `docs/samples/`.
- [ ] Pick the track and add every team member on Devpost.
- [ ] Confirm the repository is public.
- [ ] Re-read `docs/GENHACKS.md` and the official rules for any updates.
