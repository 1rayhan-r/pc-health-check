from html import escape

import pytest

from pc_health_check.report import render_html, render_markdown
from pc_health_check.runner import run_all


def test_html_escapes_all_dynamic_text():
    report = run_all(demo=True)
    script = "<script>alert(1)</script>"
    report.hostname = script
    result = report.results[0]
    result.name = result.summary = result.suggestion = script
    result.details = [script]
    rendered = render_html(report)
    assert script not in rendered
    assert rendered.count(escape(script)) == 5


@pytest.mark.parametrize("render", [render_html, render_markdown])
def test_demo_report_content(render):
    rendered = render(run_all(demo=True))
    for expected in ("RAYHAN-LAPTOP", "DEMO REPORT", "ATTENTION", "C:", "What to do"):
        assert expected in rendered


def test_markdown_escapes_untrusted_markup():
    report = run_all(demo=True)
    report.results[0].name = "<script>alert(1)</script>"
    report.results[0].details = ["[link](https://example.com)"]
    rendered = render_markdown(report)
    assert "<script>" not in rendered
    assert r"\[link\]\(https://example.com\)" in rendered
