import json
import re
from dataclasses import asdict
from datetime import UTC
from html import escape

from .insights import Summary, fix_plan, grade, health_score, offline_summary
from .models import Report, Status

LABELS = {
    Status.PASS: "HEALTHY",
    Status.WARN: "ATTENTION",
    Status.FAIL: "ACTION NEEDED",
    Status.SKIP: "CHECKS SKIPPED",
}
FOOTER = "PC Health Check — read-only diagnostics. This report does not change any system settings."
CSS = """
:root { --bg: #F4F6F8; --card: #FFFFFF; --text: #0F172A; --muted: #475569; --line: #DBE3EB;
        --hero: #0F172A; --hero-text: #CBD5E1; color-scheme: light dark; }
@media (prefers-color-scheme: dark) {
  :root { --bg: #0B1120; --card: #111827; --text: #E2E8F0; --muted: #94A3B8;
          --line: #1F2937; --hero: #020617; --hero-text: #94A3B8; }
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--text);
       font: 16px/1.6 "Segoe UI", system-ui, -apple-system, sans-serif; }
main { max-width: 920px; margin: auto; padding: 32px 20px; }
header { background: var(--hero); color: white; border-radius: 16px; padding: 28px 32px;
         display: flex; flex-wrap: wrap; align-items: center; gap: 24px; }
header .title { flex: 1 1 320px; }
header p { margin: 4px 0 0; color: var(--hero-text); }
h1, h2, h3, p { margin: 0; }
h1 { font-size: clamp(1.8rem, 5vw, 2.5rem); line-height: 1.2; }
h2.section { font-size: 1.05rem; letter-spacing: .06em; text-transform: uppercase;
             color: var(--muted); margin: 28px 0 0; }
.demo { display: inline-block; border: 1px solid #FBBF24; color: #FDE68A;
        margin-bottom: 12px; padding: 2px 10px; border-radius: 20px;
        font-size: .75rem; font-weight: 700; letter-spacing: .08em; }
.pass { --accent: #059669; --ink: #065F46; --tint: #ECFDF5; }
.warn { --accent: #D97706; --ink: #92400E; --tint: #FFFBEB; }
.fail { --accent: #DC2626; --ink: #991B1B; --tint: #FEF2F2; }
.skip { --accent: #64748B; --ink: #475569; --tint: #F1F5F9; }
.score { --pct: 0; width: 132px; height: 132px; border-radius: 50%; flex: none;
         display: grid; place-items: center; text-align: center;
         background: conic-gradient(var(--accent) calc(var(--pct) * 1%), #334155 0); }
.score div { width: 104px; height: 104px; border-radius: 50%; background: var(--hero);
             display: grid; place-content: center; }
.score strong { font-size: 2.2rem; line-height: 1; }
.score span { color: var(--hero-text); font-size: .8rem; }
.overall, article, .plain, .plan { margin-top: 16px; padding: 22px 26px; border-radius: 12px;
                                   border: 1px solid var(--line); background: var(--card); }
.overall { background: var(--tint); color: #0F172A; border-left: 5px solid var(--accent); }
.overall h2 { color: var(--ink); font-size: 1.65rem; letter-spacing: .035em; }
.counts { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
.counts span, .badge { color: var(--ink); background: var(--tint);
                      border: 1px solid var(--accent); padding: 2px 9px;
                      border-radius: 8px; font-size: .82rem; font-weight: 700; }
.plain p { font-size: 1.08rem; }
.source { margin-top: 10px; color: var(--muted); font-size: .82rem; }
.plan ol { margin: 0; padding-left: 0; list-style: none; counter-reset: step; }
.plan li { counter-increment: step; display: grid; grid-template-columns: 36px 1fr auto;
           gap: 4px 12px; padding: 10px 0; border-top: 1px solid var(--line); }
.plan li:first-child { border-top: 0; }
.plan li::before { content: counter(step); grid-row: span 2; width: 28px; height: 28px;
                   border-radius: 50%; display: grid; place-items: center; font-weight: 700;
                   color: white; background: var(--accent); }
.plan small { grid-column: 2; color: var(--muted); }
.plan .time { grid-row: 1; grid-column: 3; color: var(--muted); font-size: .85rem; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(380px, 1fr)); gap: 0 16px; }
article.skip { color: var(--muted); }
article { border-top: 4px solid var(--accent); }
.heading { display: flex; align-items: center; gap: 12px; margin-bottom: 4px; }
h3 { font-size: 1.16rem; }
details { margin-top: 10px; }
summary { cursor: pointer; color: var(--muted); font-size: .9rem; }
ul { margin: 6px 0 0; padding-left: 22px; color: var(--muted); overflow-wrap: anywhere; }
.tip { margin-top: 14px; border-left: 3px solid var(--accent); background: var(--tint);
       color: #0F172A; padding: 9px 14px; border-radius: 4px; }
.tip strong { display: block; color: var(--ink); }
footer { margin: 24px 0 0; color: var(--muted); font-size: .85rem; }
@media (max-width: 500px) {
  main { padding: 14px; }
  header, .overall, article, .plain, .plan { padding: 16px; }
  .grid { grid-template-columns: 1fr; }
}
@media print {
  :root { --bg: white; --card: white; --text: #0F172A; --muted: #334155; --hero: white;
          --hero-text: #334155; }
  main { max-width: none; padding: 0; }
  header, .demo { color: #0F172A; border: 1px solid var(--line); }
  details > ul { display: block; }
  article, .overall, .plan li { break-inside: avoid; }
}
"""
GRADE_CLASS = {"Excellent": "pass", "Good": "pass", "Fair": "warn", "Poor": "fail"}


def timestamp(report: Report) -> str:
    return report.generated_at.astimezone(UTC).strftime("%d %b %Y, %H:%M UTC")


def render_html(report: Report, summary: Summary | None = None) -> str:
    summary = summary or offline_summary(report)
    score = health_score(report)
    label = grade(score)
    chips = "".join(
        f'<span class="{status.value}">{status.value.title()} {report.counts()[status]}</span>'
        for status in (Status.PASS, Status.WARN, Status.FAIL)
    )
    steps = "".join(
        f'<li class="{action.status.value}"><strong>{escape(action.title)}</strong>'
        f'<span class="time">{escape(action.minutes)}</span>'
        f"<small>{escape(action.why)}</small></li>"
        for action in fix_plan(report)
    )
    plan = (
        f'<h2 class="section">Fix these first</h2><section class="plan" '
        f'aria-label="Fix plan"><ol>{steps}</ol></section>'
        if steps
        else ""
    )
    cards = []
    for check in report.results:
        status = check.status.value
        details = "".join(f"<li>{escape(detail)}</li>" for detail in check.details)
        listing = (
            f"<details><summary>Details ({len(check.details)})</summary><ul>{details}</ul>"
            "</details>"
            if details
            else ""
        )
        tip = (
            f'<div class="tip"><strong>What to do</strong>{escape(check.suggestion)}</div>'
            if check.suggestion
            else ""
        )
        cards.append(f"""
<article class="{status}">
  <div class="heading"><span class="badge">{status.upper()}</span>
  <h3>{escape(check.name)}</h3></div>
  <p>{escape(check.summary)}</p>{tip}{listing}
</article>""")
    demo = '<span class="demo">DEMO REPORT</span>' if report.mode == "demo" else ""
    worst = report.worst_status()
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PC Health Check</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
  <div class="title">
  {demo}
  <h1>PC Health Check</h1>
  <p>{escape(report.hostname)} · {escape(report.os_name)} ({escape(report.os_version)})
     · {escape(timestamp(report))}</p>
  </div>
  <div class="score {GRADE_CLASS[label]}" style="--pct: {score}" role="img"
       aria-label="Health score {score} out of 100, {label}">
    <div><strong>{score}</strong><span>/100 · {label}</span></div>
  </div>
</header>
<section class="overall {worst.value}" aria-label="Overall status">
  <h2>{LABELS[worst]}</h2>
  <p>{escape(report.overall_summary())}</p>
  <div class="counts">{chips}</div>
</section>
<h2 class="section">In plain English</h2>
<section class="plain" aria-label="Plain-English summary">
  <p>{escape(summary.text)}</p>
  <p class="source">Summary: {escape(summary.source)}. Check the results below before acting.</p>
</section>
{plan}
<h2 class="section">All checks</h2>
<section class="grid" aria-label="Check results">
{"".join(cards)}
</section>
<footer><p>{FOOTER}</p><p>Generated for personal / helpdesk use.</p></footer>
</main>
</body>
</html>
"""


def markdown_text(value: str) -> str:
    return re.sub(r"([\\`*_{}\[\]()#!|~])", r"\\\1", escape(" ".join(value.split()), quote=False))


def render_markdown(report: Report, summary: Summary | None = None) -> str:
    summary = summary or offline_summary(report)
    score = health_score(report)
    lines = ["# PC Health Check", ""]
    if report.mode == "demo":
        lines += ["**DEMO REPORT**", ""]
    lines += [
        f"- **Computer** · {markdown_text(report.hostname)}",
        f"- **OS** · {markdown_text(report.os_name)} ({markdown_text(report.os_version)})",
        f"- **Generated** · {timestamp(report)}",
        "",
        f"- **Health score** · {score}/100 ({grade(score)})",
        "",
        f"**{LABELS[report.worst_status()]}** · {report.overall_summary()}",
        "",
        "## In plain English",
        "",
        markdown_text(summary.text),
        "",
        f"_Summary: {markdown_text(summary.source)}. Check the results below before acting._",
    ]
    plan = fix_plan(report)
    if plan:
        lines += ["", "## Fix these first", ""]
        lines += [
            f"{index}. **{markdown_text(action.title)}** ({markdown_text(action.minutes)}) · "
            f"{markdown_text(action.why)}"
            for index, action in enumerate(plan, 1)
        ]
    for check in report.results:
        lines += [
            "",
            f"## {check.status.value.upper()} · {markdown_text(check.name)}",
            "",
            markdown_text(check.summary),
        ]
        if check.details:
            lines += ["", *(f"- {markdown_text(detail)}" for detail in check.details)]
        if check.suggestion:
            lines += ["", f"**What to do** · {markdown_text(check.suggestion)}"]
    lines += ["", "---", "", FOOTER, "", "Generated for personal / helpdesk use.", ""]
    return "\n".join(lines)


def report_data(report: Report, summary: Summary | None = None) -> dict[str, object]:
    summary = summary or offline_summary(report)
    score = health_score(report)
    return {
        "tool": "pc-health-check",
        "mode": report.mode,
        "generated_at": report.generated_at.isoformat(),
        "hostname": report.hostname,
        "os": {"name": report.os_name, "version": report.os_version},
        "overall": {
            "status": report.worst_status().value,
            "label": LABELS[report.worst_status()],
            "summary": report.overall_summary(),
            "score": score,
            "grade": grade(score),
        },
        "plain_summary": {"text": summary.text, "source": summary.source},
        "fix_plan": [
            {**asdict(action), "status": action.status.value} for action in fix_plan(report)
        ],
        "results": [{**asdict(check), "status": check.status.value} for check in report.results],
    }


def render_json(report: Report, summary: Summary | None = None) -> str:
    data = report_data(report, summary)
    return json.dumps(data, indent=2, ensure_ascii=False, default=str) + "\n"
