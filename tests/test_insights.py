import json

import pytest

from pc_health_check import demo_data
from pc_health_check.insights import fix_plan, grade, health_score, offline_summary
from pc_health_check.models import CheckResult, Report, Status
from pc_health_check.report import render_html, render_json, render_markdown
from pc_health_check.runner import run_all


@pytest.mark.parametrize(
    ("scenario", "worst", "score", "label"),
    [
        ("healthy", Status.PASS, 100, "Excellent"),
        ("typical", Status.WARN, 61, "Fair"),
        ("critical", Status.FAIL, 21, "Poor"),
    ],
)
def test_demo_scenarios(scenario, worst, score, label):
    report = run_all(demo=True, scenario=scenario)
    assert report.worst_status() is worst
    assert health_score(report) == score
    assert grade(score) == label


def test_scenarios_do_not_share_state():
    first = demo_data.snapshot("typical")
    first["disk"].clear()
    assert demo_data.snapshot("typical")["disk"]


def test_score_bounds_and_skips():
    def report(*statuses):
        results = [CheckResult("x", "X", status, "", "", []) for status in statuses]
        return Report(demo_data.GENERATED_AT, "PC", "Windows", "11", "demo", results)

    assert health_score(report()) == 100
    assert health_score(report(Status.SKIP, Status.PASS)) == 100
    assert 0 <= health_score(report(*[Status.FAIL] * 50)) < 5
    assert health_score(report(Status.WARN)) > health_score(report(Status.FAIL))


def test_fix_plan_puts_failures_and_security_first():
    plan = fix_plan(run_all(demo=True, scenario="critical"))
    assert [action.check_id for action in plan[:2]] == ["defender", "updates"]
    assert all(action.status is Status.FAIL for action in plan[:7])
    assert [action.status for action in plan[7:]] == [Status.WARN, Status.WARN]
    assert fix_plan(run_all(demo=True, scenario="healthy")) == []


def test_offline_summary_text():
    typical = offline_summary(run_all(demo=True))
    assert typical.source == "built-in offline rules"
    assert typical.text.startswith("This computer scores 61/100, which is fair.")
    assert "Nothing is urgent, but 7 areas could use attention." in typical.text
    assert "Start here: Install pending Windows updates." in typical.text
    healthy = offline_summary(run_all(demo=True, scenario="healthy"))
    assert "Every check passed" in healthy.text
    critical = offline_summary(run_all(demo=True, scenario="critical"))
    assert "9 areas need attention and 7 are urgent." in critical.text


def test_offline_summary_avoids_personal_details():
    text = offline_summary(run_all(demo=True)).text
    for private in ("RAYHAN-LAPTOP", "192.168", "Msedge.exe", "OneDrive"):
        assert private not in text


@pytest.mark.parametrize("render", [render_html, render_markdown])
def test_reports_include_score_summary_and_plan(render):
    rendered = render(run_all(demo=True))
    for expected in ("61", "Fair", "In plain English", "Fix these first", "20 min"):
        assert expected in rendered


def test_healthy_report_has_no_fix_plan():
    assert "Fix these first" not in render_html(run_all(demo=True, scenario="healthy"))


def test_json_report():
    data = json.loads(render_json(run_all(demo=True)))
    assert data["overall"] == {
        "status": "warn",
        "label": "ATTENTION",
        "summary": "7 warnings, 0 failures — attention recommended",
        "score": 61,
        "grade": "Fair",
    }
    assert data["plain_summary"]["source"] == "built-in offline rules"
    assert data["fix_plan"][0]["check_id"] == "updates"
    assert [result["status"] for result in data["results"]].count("warn") == 7
