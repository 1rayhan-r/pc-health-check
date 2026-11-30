import pytest

from pc_health_check.demo_data import GENERATED_AT
from pc_health_check.models import CheckResult, Report, Status


@pytest.mark.parametrize(
    ("statuses", "expected"),
    [
        ([], Status.SKIP),
        ([Status.SKIP], Status.SKIP),
        ([Status.PASS, Status.SKIP], Status.PASS),
        ([Status.PASS, Status.SKIP, Status.WARN], Status.WARN),
        ([Status.FAIL, Status.WARN, Status.PASS, Status.SKIP], Status.FAIL),
    ],
)
def test_worst_status(statuses, expected):
    results = [CheckResult("test", "Test", status, "", "", []) for status in statuses]
    assert Report(GENERATED_AT, "PC", "Windows", "11", "demo", results).worst_status() == expected


def test_counts_and_summary():
    results = [CheckResult("test", "Test", Status.WARN, "", "", []) for _ in range(2)]
    report = Report(GENERATED_AT, "PC", "Windows", "11", "demo", results)
    assert report.counts() == {Status.PASS: 0, Status.WARN: 2, Status.FAIL: 0, Status.SKIP: 0}
    assert report.overall_summary() == "2 warnings, 0 failures — attention recommended"
    report.results.append(CheckResult("fail", "Failure", Status.FAIL, "", "", []))
    assert report.overall_summary() == "2 warnings, 1 failure — action needed"
