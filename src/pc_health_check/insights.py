"""Health score, fix plan and the offline plain-English summary."""

from dataclasses import dataclass

from .models import CheckResult, Report, Status

# Security and connectivity problems matter more than slow boots.
WEIGHTS = {"defender": 1.6, "updates": 1.5, "network": 1.25, "disk": 1.25, "services": 1.1}
PENALTY = {Status.PASS: 0, Status.SKIP: 0, Status.WARN: 0.06, Status.FAIL: 0.15}
GRADES = ((90, "Excellent"), (75, "Good"), (50, "Fair"), (0, "Poor"))

# Per-check plain-English text: (topic, action, why it matters, rough time to fix).
PLAIN = {
    "disk": (
        "storage",
        "Free up space on the nearly full drive",
        "Windows needs spare room for updates and temporary files.",
        "10 min",
    ),
    "memory_cpu": (
        "memory and processor load",
        "Close the apps using the most memory",
        "When memory runs out, everything slows down.",
        "2 min",
    ),
    "uptime": (
        "time since the last restart",
        "Restart the computer",
        "A restart finishes updates and clears stuck programs.",
        "5 min",
    ),
    "startup": (
        "startup apps",
        "Turn off startup apps you do not need",
        "Fewer startup apps means a faster boot.",
        "5 min",
    ),
    "network": (
        "network connection",
        "Check the Wi-Fi or cable and DNS settings",
        "A weak connection breaks updates, browsing and sign-ins.",
        "5 min",
    ),
    "updates": (
        "Windows updates",
        "Install pending Windows updates",
        "Updates patch security holes that attackers use.",
        "20 min",
    ),
    "services": (
        "background services",
        "Review stopped Windows services",
        "Stopped services can turn off search, security or networking features.",
        "10 min",
    ),
    "battery": (
        "battery health",
        "Plan for a battery replacement",
        "A worn battery runs out faster and can shut the laptop down suddenly.",
        "Plan ahead",
    ),
    "defender": (
        "antivirus protection",
        "Turn on Microsoft Defender and update it",
        "Antivirus blocks malware before it can run.",
        "3 min",
    ),
}


SOURCE = "built-in offline rules"
FALLBACK = ("another area", "Review the flagged check below", "This area did not pass.", "5 min")


@dataclass
class Action:
    check_id: str
    status: Status
    title: str
    why: str
    minutes: str


@dataclass
class Summary:
    text: str
    source: str


def weight(check: CheckResult) -> float:
    return WEIGHTS.get(check.id, 1.0)


def health_score(report: Report) -> int:
    """Each problem removes a share of the remaining score, so it never drops below zero."""
    score = 100.0
    for check in report.results:
        score *= 1 - min(1.0, PENALTY[check.status] * weight(check))
    return round(score)


def grade(score: int) -> str:
    return next(label for floor, label in GRADES if score >= floor)


def plain(check_id: str) -> tuple[str, str, str, str]:
    return PLAIN.get(check_id, FALLBACK)


def fix_plan(report: Report, limit: int | None = None) -> list[Action]:
    problems = [check for check in report.results if check.status in (Status.WARN, Status.FAIL)]
    problems.sort(key=lambda check: (check.status is not Status.FAIL, -weight(check)))
    actions = []
    for check in problems[:limit]:
        _, title, why, minutes = plain(check.id)
        actions.append(Action(check.id, check.status, title, why, minutes))
    return actions


def join(items: list[str]) -> str:
    if len(items) <= 1:
        return "".join(items)
    return f"{', '.join(items[:-1])} and {items[-1]}"


def offline_summary(report: Report) -> Summary:
    """Write a short plain-English summary with fixed rules. No network access."""
    score = health_score(report)
    counts = report.counts()
    failures, warnings = counts[Status.FAIL], counts[Status.WARN]
    plan = fix_plan(report)
    passed = [plain(c.id)[0] for c in report.results if c.status is Status.PASS]
    sentences = [f"This computer scores {score}/100, which is {grade(score).lower()}."]
    if not plan:
        sentences.append("Every check passed, so no action is needed right now.")
    else:
        problems = failures + warnings
        areas = f"{problems} area{'' if problems == 1 else 's'}"
        if failures:
            needs = "needs" if problems == 1 else "need"
            urgent = "is" if failures == 1 else "are"
            sentences.append(f"{areas} {needs} attention and {failures} {urgent} urgent.")
        else:
            sentences.append(f"Nothing is urgent, but {areas} could use attention.")
        top = [plain(action.check_id)[0] for action in plan[:3]]
        sentences.append(f"The most important {'is' if len(top) == 1 else 'are'} {join(top)}.")
        if passed:
            fine = join(passed)
            verb = "looks" if len(passed) == 1 else "look"
            sentences.append(f"{fine[0].upper()}{fine[1:]} {verb} fine.")
        sentences.append(f"Start here: {plan[0].title}. {plan[0].why}")
    if counts[Status.SKIP]:
        skipped = counts[Status.SKIP]
        sentences.append(f"{skipped} check{'' if skipped == 1 else 's'} did not apply.")
    return Summary(" ".join(sentences), SOURCE)
