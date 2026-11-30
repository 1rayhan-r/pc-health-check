# Demo video script (2 minutes)

GenHacks allows up to 3 minutes; this script runs about 2:00. It uses demo mode, so it works on any computer, shows no personal data and needs no internet. Say on screen that the data is fictional.

**Before recording**

- `pip install .` in a fresh virtual environment, then open `pc-health-check --gui --demo` once so nothing is slow on camera.
- Use a 1920x1080 screen, the app window at about 1280x800, and a large terminal font (18 pt or more).
- Record with OBS Studio (listed in the GenHacks resources) at 1080p. Upload to YouTube or Vimeo with embedding turned on.

## Script

| Time | Shot | On screen | Narration |
| --- | --- | --- | --- |
| 0:00–0:10 | 1. Title card | "PC Health Check: find out why your laptop is slow" | "Lots of students study on old laptops that take forever to start. PC Health Check finds out why, in plain English, and fixes the common causes safely." |
| 0:10–0:25 | 2. Terminal, then app window | Type `pc-health-check --gui --demo`; the window opens and the score ring fills to 61 | "This is demo mode: a fictional laptop, so you can try it anywhere. Nine read-only checks run in seconds and give a score out of 100. This one is fair, 61." |
| 0:25–0:40 | 3. Hero, demo switcher | Click Critical, then Typical | "Judges can switch between a healthy, a typical and a critical laptop. The critical one scores 21 because antivirus protection is off." |
| 0:40–1:05 | 4. Fixes section | Click Review 3 fixes; pause on the startup-apps card and its list of apps | "Here are the fixes. Each card says exactly what it changes: these ten apps open at sign-in and slow everything down. They stay installed." |
| 1:05–1:25 | 5. Confirmation, toast, Undo | Click Fix it on startup apps, read the dialog, click Turn off apps; the card changes to Undo this fix | "Nothing happens until you confirm. The dialog repeats what changes and how to undo it. Done, and Undo is right there. On Windows it works the same way Task Manager does." |
| 1:25–1:40 | 6. Restore point and temp files | Point at Restore point first, then Fix it on temporary files and its warning | "You can make a System Restore point first. Deleting temp files can't be undone, so the dialog says that before you agree." |
| 1:40–1:52 | 7. Checks and plan | Scroll through the nine check cards, open one "What to do", then the plan | "Every check is explained in plain English, with a plan ordered by what matters most." |
| 1:52–2:00 | 8. GitHub repo | Repo page with the CI badge | "It's open source and tested on Windows in CI. On your own laptop, just run pc-health-check-gui. Thanks for watching." |

## Shot list

1. Title card, static, 10 s.
2. Terminal typing the command, cut to the app window as the score ring animates.
3. Close-up of the score card while switching demo laptops.
4. Slow scroll to the fixes; hold on the startup-apps card.
5. Confirmation dialog full frame; then the toast and the Undo card.
6. Restore-point card; temp-files dialog with "cannot be restored" visible.
7. Checks section on the dark background; one card expanded; plan list.
8. Browser on the GitHub repo, CI badge in view.

**Tips**

- If you film live mode on your own PC, blur the computer name, IP addresses and startup app names first, and only click fixes you really want applied.
- Do not claim results you did not record.
- Keep cuts tight. Judges score presentation at 25%, so clarity beats extra features.
