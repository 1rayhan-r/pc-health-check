# Demo video script (2 minutes)

GenHacks allows up to 3 minutes; this script runs about 2:00. It uses demo mode, so it works on any computer, shows no personal data and needs no internet. Say on screen that the data is fictional.

**Before recording**

- `pip install .` in a fresh virtual environment, then run each command once so nothing is slow on camera.
- Use a large terminal font (18 pt or more) and a clean browser window.
- Record with OBS Studio (listed in the GenHacks resources) at 1080p. Upload to YouTube or Vimeo with embedding turned on.

| Time | On screen | Narration |
| --- | --- | --- |
| 0:00–0:12 | Title card: "PC Health Check — a read-only PC check-up in plain English" | "When a computer gets slow or unsafe, most people don't know where to start. PC Health Check runs a safe, read-only check-up on a Windows PC and explains the results in plain English." |
| 0:12–0:30 | Terminal: `pc-health-check --demo --open` | "This is demo mode, with a fictional laptop, so you can try it on any computer. Nine checks run in seconds: disk, memory and CPU, uptime, startup apps, network, Windows Update, services, battery and Microsoft Defender. Nothing on the computer is changed." |
| 0:30–0:55 | Browser: HTML report header, score ring, "In plain English" card | "The report gives a health score out of 100 and a short summary anyone can read. This laptop scores 61, fair: nothing is urgent, but seven areas need attention." |
| 0:55–1:15 | Scroll to "Fix these first", then open one check card and its details | "Next is a fix plan, ordered by importance, with rough times. Security comes first: installing pending updates matters more than a slow boot. Each check has the evidence and a step-by-step tip." |
| 1:15–1:35 | Terminal: `pc-health-check --demo critical --open`, then the red report | "Here is a laptop in trouble. Real-time antivirus protection is off, the drive is almost full and the last update was over three months ago. The score drops to 21 and the first step is to turn Defender back on." |
| 1:35–1:50 | Terminal: `pc-health-check --demo --ai ollama` (only if Ollama is installed; otherwise show the `--help` text for `--ai`) | "If you want an AI-written summary, it can ask a local model through Ollama. Only check names and summaries are sent, and only to localhost. If no model is running, it falls back to the offline summary." |
| 1:50–2:00 | GitHub repo page with the CI badge or Actions tab | "It's open source, tested in CI, and on a real Windows PC you just run `pc-health-check`. Thanks for watching." |

**Tips**

- Only show the AI step if you actually run it on camera. Do not claim results you did not record.
- If you film live mode on your own PC, blur the computer name, IP addresses and startup commands first.
- Keep cuts tight. Judges score presentation at 25%, so clarity beats extra features.
