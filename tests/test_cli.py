from unittest.mock import Mock

import pytest

from pc_health_check import cli


def test_help(capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--help"])
    assert exc.value.code == 0
    assert "read-only" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("format_args", "extensions"),
    [
        ([], {"html", "md"}),
        (["--format", "html"], {"html"}),
        (["--format", "markdown"], {"md"}),
    ],
)
def test_demo_reports(tmp_path, capsys, format_args, extensions):
    assert cli.main(["--demo", "--output", str(tmp_path), *format_args]) == 1
    assert {path.name for path in tmp_path.iterdir()} == {
        f"pc-health-report-20261130-160000.{extension}" for extension in extensions
    }
    output = capsys.readouterr().out
    assert "Disk space" in output and "WARN" in output and "Saved " in output


def test_non_windows_without_demo(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(cli.platform, "system", lambda: "Linux")
    run = Mock()
    monkeypatch.setattr(cli, "run_all", run)
    assert cli.main(["--output", str(tmp_path)]) == 3
    assert capsys.readouterr().err.strip() == (
        "PC Health Check is designed for Windows. Run with --demo to generate a sample "
        "report on this system."
    )
    assert list(tmp_path.iterdir()) == []
    run.assert_not_called()


def test_usage_error():
    with pytest.raises(SystemExit) as exc:
        cli.main(["--format", "pdf"])
    assert exc.value.code == 3


def test_output_error(tmp_path, capsys):
    file = tmp_path / "existing.txt"
    file.touch()
    assert cli.main(["--demo", "--output", str(file)]) == 3
    assert "PC Health Check:" in capsys.readouterr().err
