import pytest

from pc_health_check import runner
from pc_health_check.checks import startup
from pc_health_check.models import Status


def test_runner_isolates_unexpected_failure(monkeypatch):
    def broken(ctx):
        raise RuntimeError("unexpected test error")

    monkeypatch.setattr(startup, "run", broken)
    report = runner.run_all(demo=True)
    assert [result.id for result in report.results] == [
        "disk",
        "memory_cpu",
        "uptime",
        "startup",
        "network",
        "updates",
        "services",
        "battery",
        "defender",
    ]
    assert report.results[3].status is Status.WARN
    assert "unexpected test error" in report.results[3].summary
    assert report.results[-1].status is Status.PASS


def test_live_runner_rejects_linux(monkeypatch):
    monkeypatch.setattr(runner.platform, "system", lambda: "Linux")
    with pytest.raises(OSError, match="require Windows"):
        runner.run_all(demo=False)
