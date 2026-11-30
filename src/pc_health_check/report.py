import re
from datetime import UTC
from html import escape

from .models import Report, Status

LABELS = {
    Status.PASS: "HEALTHY",
    Status.WARN: "ATTENTION",
    Status.FAIL: "ACTION NEEDED",
    Status.SKIP: "CHECKS SKIPPED",
}
FOOTER = "PC Health Check — read-only diagnostics. This report does not change any system settings."
CSS = """
* { box-sizing: border-box; }
body { margin: 0; background: #F4F6F8; color: #0F172A;
       font: 16px/1.6 "Segoe UI", system-ui, -apple-system, sans-serif; }
main { max-width: 880px; margin: auto; padding: 32px 20px; }
header { background: #0F172A; color: white; border-radius: 16px; padding: 32px; }
header p { margin: 4px 0 0; color: #CBD5E1; }
h1, h2, h3, p { margin: 0; }
h1 { font-size: clamp(1.8rem, 5vw, 2.5rem); line-height: 1.2; }
.demo { display: inline-block; border: 1px solid #FBBF24; color: #FDE68A;
        margin-bottom: 12px; padding: 2px 10px; border-radius: 20px;
        font-size: .75rem; font-weight: 700; letter-spacing: .08em; }
.pass { --accent: #059669; --ink: #065F46; --tint: #ECFDF5; }
.warn { --accent: #D97706; --ink: #92400E; --tint: #FFFBEB; }
.fail { --accent: #DC2626; --ink: #991B1B; --tint: #FEF2F2; }
.skip { --accent: #64748B; --ink: #475569; --tint: #F1F5F9; }
.overall, article { margin-top: 16px; padding: 22px 26px; border-radius: 12px;
                    border: 1px solid #DBE3EB; }
.overall { background: var(--tint); border-left: 5px solid var(--accent); }
.overall h2 { color: var(--ink); font-size: 1.65rem; letter-spacing: .035em; }
.counts { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
.counts span, .badge { color: var(--ink); background: var(--tint);
                      border: 1px solid var(--accent); padding: 2px 9px;
                      border-radius: 8px; font-size: .82rem; font-weight: 700; }
article { background: white; }
article.skip { background: #F8FAFC; color: #475569; }
.heading { display: flex; align-items: center; gap: 12px; margin-bottom: 4px; }
h3 { font-size: 1.16rem; }
ul { margin: 10px 0 0; padding-left: 22px; color: #334155; overflow-wrap: anywhere; }
.tip { margin-top: 14px; border-left: 3px solid var(--accent); background: var(--tint);
       padding: 9px 14px; border-radius: 4px; }
.tip strong { display: block; color: var(--ink); }
footer { margin: 24px 0 0; color: #475569; font-size: .85rem; }
@media (max-width: 500px) {
  main { padding: 14px; }
  header, .overall, article { padding: 16px; }
}
@media print {
  body { background: white; }
  main { max-width: none; padding: 0; }
  header, header p, .demo { background: white; color: #0F172A; }
  article, .overall { break-inside: avoid; }
}
"""


def timestamp(report: Report) -> str:
    return report.generated_at.astimezone(UTC).strftime("%d %b %Y, %H:%M UTC")


def render_html(report: Report) -> str:
    chips = "".join(
        f'<span class="{status.value}">{status.value.title()} {report.counts()[status]}</span>'
        for status in (Status.PASS, Status.WARN, Status.FAIL)
    )
    cards = []
    for check in report.results:
        status = check.status.value
        details = "".join(f"<li>{escape(detail)}</li>" for detail in check.details)
        listing = f"<ul>{details}</ul>" if details else ""
        tip = (
            f'<div class="tip"><strong>What to do</strong>{escape(check.suggestion)}</div>'
            if check.suggestion
            else ""
        )
        cards.append(f"""
<article class="{status}">
  <div class="heading"><span class="badge">{status.upper()}</span>
  <h3>{escape(check.name)}</h3></div>
  <p>{escape(check.summary)}</p>{listing}{tip}
</article>""")
    demo = '<span class="demo">DEMO REPORT</span>' if report.mode == "demo" else ""
    status = report.worst_status()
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
  {demo}
  <h1>PC Health Check</h1>
  <p>{escape(report.hostname)} · {escape(report.os_name)} ({escape(report.os_version)})
     · {escape(timestamp(report))}</p>
</header>
<section class="overall {status.value}" aria-label="Overall status">
  <h2>{LABELS[status]}</h2>
  <p>{escape(report.overall_summary())}</p>
  <div class="counts">{chips}</div>
</section>
<section aria-label="Check results">
{"".join(cards)}
</section>
<footer><p>{FOOTER}</p><p>Generated for personal / helpdesk use.</p></footer>
</main>
</body>
</html>
"""


def markdown_text(value: str) -> str:
    return re.sub(r"([\\`*_{}\[\]()#!|~])", r"\\\1", escape(" ".join(value.split()), quote=False))


def render_markdown(report: Report) -> str:
    lines = ["# PC Health Check", ""]
    if report.mode == "demo":
        lines += ["**DEMO REPORT**", ""]
    lines += [
        f"- **Computer** · {markdown_text(report.hostname)}",
        f"- **OS** · {markdown_text(report.os_name)} ({markdown_text(report.os_version)})",
        f"- **Generated** · {timestamp(report)}",
        "",
        f"**{LABELS[report.worst_status()]}** · {report.overall_summary()}",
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
