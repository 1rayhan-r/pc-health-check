# Devpost submission draft

Draft text for the GenHacks Devpost project page. Edit it into your own words before submitting, add screenshots from `docs/`, and check every statement is still true. Nothing here has been submitted.

**Project name:** PC Health Check

**Tagline:** Find out why your laptop is slow, in plain English, and fix it safely with one click and an Undo button.

**Track:** AI, Agentic Systems, Cybersecurity, and Dev Tools

**Links:** code at https://github.com/1rayhan-r/pc-health-check · demo video: _add YouTube or Vimeo link_

---

## Inspiration

Lots of students study on old, hand-me-down laptops that take minutes to start and freeze during class. Usually the cause is simple: a full drive, a dozen apps opening at sign-in, Power saver left on, months of missed updates, or antivirus that quietly turned off. The tools that show this information, such as Task Manager, services.msc and Windows Security, are spread across Windows and written for IT staff. I am a Grade 12 student learning IT support, and I wanted one safe tool that runs the first checks a helpdesk technician would run and explains the results to anyone.

## What it does

PC Health Check is a desktop app and command-line tool for Windows. It runs nine read-only checks:

- disk space, memory and CPU, uptime and startup apps
- network connectivity (IP address, gateway, DNS and an internet test)
- Windows Update, stopped automatic services, battery wear and Microsoft Defender

It then produces:

- a **health score** out of 100 that weighs security and connectivity problems more heavily
- a **plain-English summary**, written offline by built-in rules by default, or by a local AI model through Ollama if you opt in with `--ai ollama`
- a **fix plan** ordered by importance, with a reason and a rough time for each step
- a self-contained **HTML report** (dark mode, mobile and print friendly), a **Markdown** report for GitHub, and a **JSON** export for scripts

The **desktop app** shows the score, the fixes, every check and the plan in one window. Its **Fix-it actions** clear old temporary files, turn off heavy apps that open at sign-in, switch from Power saver to Balanced and create a System Restore point. Each card lists exactly what changes, a dialog asks before anything runs, and the startup and power-plan fixes have an Undo button that works after a restart.

A **demo mode** with three fictional laptops (`healthy`, `typical`, `critical`) runs on Windows, macOS or Linux with no network access, so anyone can try it in seconds, including every Fix-it button, which then changes only the fictional laptop.

## How I built it

- A desktop window from [pywebview](https://pywebview.flowrl.com) on Windows; on other systems the same page is served on 127.0.0.1 with a one-time token. Plain HTML, CSS and JavaScript, Lucide icons, no front-end framework.
- Fixes use Windows' own mechanisms: the StartupApproved registry values Task Manager uses, `powercfg`, and `Checkpoint-Computer`. Temp cleanup deletes only files older than 2 days inside the user's Temp folder and skips links.
- Python 3.11+, with [psutil](https://github.com/giampaolo/psutil) for disk, memory, CPU, process and network data.
- Read-only PowerShell and CIM queries for Windows Update, services, battery, startup apps and Defender. Every query runs without a shell and with a timeout; a failed check becomes a warning, so the scan never crashes.
- Each check returns a status, summary, suggestion and details. A shared layer turns those into the score, summary and fix plan, and renderers create the HTML, Markdown and JSON reports.
- The optional AI summary calls Ollama's local `/api/generate` endpoint with the Python standard library. The tool refuses non-loopback URLs, and the prompt includes only check names, statuses, summaries and suggestions. The computer name, IP addresses, process names and startup commands stay out.
- pytest suite (threshold boundaries, mocked Windows queries, HTML and Markdown escaping, offline demo guarantees, AI fallback) fix safety tests (path containment, symlinks, registry undo, confirmation), ruff and mypy, run in GitHub Actions on Ubuntu and Windows with Python 3.11 and 3.13.

**AI tools and libraries used (as required by the GenHacks rules):** OpenAI Codex and Devin (Cognition AI) for AI-assisted development; psutil; pytest and ruff for testing; Ollama is an optional local runtime that users install themselves.

## Challenges I ran into

- Windows queries fail in many ways (policy blocks, missing WMI classes, slow Windows Update searches). Each check needed timeouts and a clear "could not complete" result.
- Deciding what "healthy" means. Thresholds are documented in the README and covered by boundary tests.
- Making fixes safe for people who can't judge the risk. Every fix lists what it changes, asks first, and saves what Undo needs before it acts.
- Adding AI without risking privacy. The fix was local-only models, a minimal prompt and an offline fallback that always works.

## Accomplishments that I'm proud of

- The checks never change settings, the fixes never run without a confirmation, and demo mode makes zero system or network calls, which a test checks.
- Non-technical people get a clear answer and a first step, while technicians still get the full evidence.
- It works offline by default, and the AI option keeps data on the computer.

## What I learned

- How Windows exposes health data through CIM, PowerShell and the Windows Update API.
- How to write untrusted text safely into HTML and Markdown.
- How to test system tools without the real system, using mocks and fixed demo data.

## What's next for PC Health Check

- More checks, such as BitLocker status, firewall profiles and SMART disk health.
- A simple Windows installer or single-file executable.
- More fixes, such as cleaning the Downloads folder with a preview.
- Comparing two reports to show what changed after a fix.

---

**Before submitting**

- [ ] Record and upload the demo video (see `docs/DEMO-SCRIPT.md`), embedding on, 3 minutes or less.
- [ ] Add screenshots: `docs/gui-score.png`, `docs/gui-confirm.png`, `docs/gui-checks.png`, `docs/gui-demo.gif` and `docs/report.png`.
- [ ] Try each Fix-it action on a real Windows laptop before claiming it in the video.
- [ ] Pick the track and add every team member on Devpost.
- [ ] Confirm the repository is public.
- [ ] Re-read `docs/GENHACKS.md` and the official rules for any updates.
