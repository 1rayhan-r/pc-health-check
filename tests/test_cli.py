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


@pytest.mark.parametrize(("scenario", "code"), [("healthy", 0), ("typical", 1), ("critical", 2)])
def test_demo_scenarios(tmp_path, capsys, scenario, code):
    assert cli.main(["--demo", scenario, "--output", str(tmp_path)]) == code
    assert "Health score:" in capsys.readouterr().out


def test_unknown_scenario():
    with pytest.raises(SystemExit) as exc:
        cli.main(["--demo", "broken"])
    assert exc.value.code == 3


def test_all_formats(tmp_path, capsys):
    assert cli.main(["--demo", "--output", str(tmp_path), "--format", "all"]) == 1
    assert {path.suffix for path in tmp_path.iterdir()} == {".html", ".md", ".json"}
    output = capsys.readouterr().out
    assert "Health score: 61/100 (Fair)" in output
    assert "In plain English (built-in offline rules):" in output


def test_ai_url_must_be_local(tmp_path, capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--demo", "--ai", "ollama", "--ai-url", "https://api.example.com"])
    assert exc.value.code == 3
    assert "localhost" in capsys.readouterr().err


def test_ai_ollama_is_used_and_saved(tmp_path, capsys, monkeypatch):
    summary = cli.ai.Summary("Local model says hi.", "local AI (tiny via Ollama)")
    ollama = Mock(return_value=summary)
    monkeypatch.setattr(cli.ai, "ollama_summary", ollama)
    args = ["--demo", "--ai", "ollama", "--ai-model", "tiny", "--output", str(tmp_path)]
    assert cli.main([*args, "--format", "html"]) == 1
    ollama.assert_called_once()
    assert ollama.call_args.args[1:] == ("tiny", cli.ai.DEFAULT_URL)
    html = next(tmp_path.iterdir()).read_text(encoding="utf-8")
    assert "Local model says hi." in html and "local AI (tiny via Ollama)" in html


def test_default_summary_makes_no_network_calls(tmp_path, monkeypatch):
    monkeypatch.setattr(cli.ai.urllib.request, "urlopen", Mock(side_effect=AssertionError))
    assert cli.main(["--demo", "--output", str(tmp_path)]) == 1


def test_open_launches_html(tmp_path, monkeypatch):
    opened = Mock()
    monkeypatch.setattr(cli.webbrowser, "open", opened)
    assert cli.main(["--demo", "--output", str(tmp_path), "--open"]) == 1
    assert opened.call_args.args[0].endswith("pc-health-report-20261130-160000.html")
