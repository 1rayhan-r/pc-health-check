# GenHacks 2026: rules, judging and submission requirements

Summary of the official GenHacks pages on Devpost, read on 30 November 2026. The official pages win if anything here differs. Check them again before you submit, because organizers can post updates.

- Overview and requirements: https://genhacks-open.devpost.com/
- Rules: https://genhacks-open.devpost.com/rules
- Schedule: https://genhacks-open.devpost.com/details/dates
- Resources: https://genhacks-open.devpost.com/resources
- Updates: https://genhacks-open.devpost.com/updates

## Key dates (Eastern Time)

| Period | Starts | Ends |
| --- | --- | --- |
| Submissions | 1 Nov 2026 | **26 Dec 2026, 5:00 PM EST** |
| Judging | 26 Dec 2026, 6:00 PM EST | 7 Jan 2027, 12:00 AM EST |
| Winners announced | | 7 Jan 2027, 8:00 AM EST |

Late submissions are not judged. The rules page says submissions open 1 Nov at 5:00 PM ET, while the schedule page lists 12:00 AM EDT. Some third-party listings show a 12:00 AM deadline; Devpost's official pages say 5:00 PM EST. Plan to submit a day early.

## Eligibility

- Students aged 13 or older, at any level of school.
- Any country or territory except Devpost's standard exceptions.
- Companies and other professional organizations cannot take part.
- Solo or a team of any size. Every team member must be added to the Devpost project.

## Project rules

- Build a new software or hardware project during the hackathon (1 Nov to 26 Dec 2026). Projects started before the hackathon, or copied from someone else, are disqualified.
- Open-source libraries, APIs, templates and AI tools are allowed **if you list them in the project description**.
- You keep all rights. By submitting, you let GenHacks show the project's name, description, images and video to promote the event.
- Conduct: be respectful; no harassment, hate speech or explicit content in event chats or projects.

## What to submit

1. A Devpost project page with the project's name, what it does, how you built it and the tools you used.
2. A demo video of **up to 3 minutes** on YouTube or Vimeo, with embedding turned on, showing the project working.
3. A link to the code, such as a public GitHub repository. Hardware projects also need photos or video of the device.
4. One chosen track.
5. Every team member added to the project on Devpost.

## Tracks

| Track | Fits projects that |
| --- | --- |
| Healthcare & Environmental | improve health or wellbeing, or help the environment |
| Robotics & IoT | use hardware |
| AI, Agentic Systems, Cybersecurity, and Dev Tools | integrate AI, make software more secure, or help developers build |
| Open | do not fit the other tracks |

Organizers may move a project to a better-fitting track. Questions about tracks go to projectdextera@gmail.com.

## Judging

Judges score each project within its track, then judge the top projects overall for 1st to 3rd place. Decisions are final. The four criteria are weighted equally:

| Criterion | Weight | What judges ask |
| --- | --- | --- |
| Impact | 25% | How well does it solve a real problem for the people or area its track covers? |
| Technical execution | 25% | Does it work, and how much did the team build during the hackathon? |
| Creativity | 25% | How original is the idea or approach? |
| Presentation | 25% | How clearly do the demo video and project page show what it does and how it works? |

## Prizes

CAD 1,050 in cash plus sponsor credits and licences.

| Place | Cash |
| --- | --- |
| 1st | CAD 500 |
| 2nd | CAD 200 |
| 3rd | CAD 150 |
| Each of the four track winners | CAD 50 |

Sponsor extras include Momen, Formaloo, Deployxa, MojoAuth, CodeCrafters, Adaption Lab and Mobbin credits or licences. A Deployxa prize has details "coming soon" and requires opting in at submission if the project is deployed on Deployxa; PC Health Check is a local desktop app and CLI, so this probably does not apply.

## What this means for PC Health Check

| Requirement or criterion | How the project responds | Status |
| --- | --- | --- |
| Started during the hackathon | First commit in this repository is dated 30 Nov 2026 | Confirm the project was not started before 1 Nov 2026 |
| List AI tools and libraries | README and `docs/SUBMISSION.md` list OpenAI Codex, Devin, psutil and optional Ollama | Done; keep the list current |
| Track | Recommended: **AI, Agentic Systems, Cybersecurity, and Dev Tools** (Defender and update checks, safe Fix-it actions with Undo, optional local AI summary, scriptable CLI with JSON output) | Choose on Devpost |
| Demo video, 3 min max | `docs/DEMO-SCRIPT.md` is a 2-minute script and shot list using the desktop app in demo mode | Record and upload to YouTube or Vimeo with embedding on |
| Code link | Public GitHub repository | Make sure the repo is public before submitting |
| Project page | Draft in `docs/SUBMISSION.md` | Paste into Devpost and add screenshots |
| Impact | Plain-English summary, ordered fix plan and safe one-click fixes for students with slow laptops | Done |
| Technical execution | 9 read-only checks, Fix-it actions with confirmation and Undo, tests, mypy and CI on Ubuntu and Windows | Done; try the fixes on a real Windows laptop before recording |
| Creativity | Health score, privacy-first local AI option with offline fallback | Done |
| Presentation | Desktop app, three demo scenarios, HTML report, screenshots and GIF, demo script | Done |
| Team members | Add everyone on Devpost | To do at submission |
