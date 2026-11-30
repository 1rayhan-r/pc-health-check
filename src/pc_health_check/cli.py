import argparse
import platform
import sys
import webbrowser
from collections.abc import Sequence
from datetime import UTC
from pathlib import Path
from typing import NoReturn

from . import ai
from .demo_data import SCENARIOS
from .insights import grade, health_score, offline_summary
from .models import Status
from .report import render_html, render_json, render_markdown
from .runner import run_all


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        self.print_usage(sys.stderr)
        self.exit(3, f"{self.prog}: error: {message}\n")


def main(argv: Sequence[str] | None = None) -> int:
    parser = Parser(
        prog="pc-health-check",
        description="Run read-only Windows diagnostics and save reports, or open the desktop app.",
    )
    parser.add_argument(
        "--demo",
        nargs="?",
        const="typical",
        choices=tuple(SCENARIOS),
        metavar="SCENARIO",
        help=(
            "use fictional laptop data without Windows or network access; "
            f"SCENARIO is one of {', '.join(SCENARIOS)} (default: typical)"
        ),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("."),
        metavar="DIR",
        help="report directory (default: current directory)",
    )
    parser.add_argument(
        "--format",
        choices=("html", "markdown", "json", "both", "all"),
        default="both",
        help="report format; both = HTML and Markdown, all adds JSON (default: both)",
    )
    parser.add_argument(
        "--ai",
        choices=("off", "ollama"),
        default="off",
        help=(
            "plain-English summary engine: off uses built-in offline rules; ollama asks a "
            "local Ollama model and falls back to offline rules (default: off)"
        ),
    )
    parser.add_argument(
        "--ai-model", default=ai.DEFAULT_MODEL, help=f"Ollama model (default: {ai.DEFAULT_MODEL})"
    )
    parser.add_argument(
        "--ai-url",
        default=ai.DEFAULT_URL,
        help=f"local Ollama URL, loopback only (default: {ai.DEFAULT_URL})",
    )
    parser.add_argument(
        "--open", action="store_true", help="open the HTML report in your browser when done"
    )
    parser.add_argument(
        "--gui", action="store_true", help="open the desktop app instead of writing reports"
    )
    args = parser.parse_args(argv)
    if args.gui:
        from .gui import launch

        return launch(args.demo)
    if args.ai == "ollama" and not ai.is_loopback(args.ai_url):
        parser.error("--ai-url must point to localhost so report data stays on this computer")
    if not args.demo and platform.system() != "Windows":
        print(
            "PC Health Check is designed for Windows. Run with --demo to generate a sample "
            "report on this system.",
            file=sys.stderr,
        )
        return 3

    try:
        report = run_all(args.demo is not None, args.demo or "typical")
        summary = (
            ai.ollama_summary(report, args.ai_model, args.ai_url)
            if args.ai == "ollama"
            else offline_summary(report)
        )
        args.output.mkdir(parents=True, exist_ok=True)
        stamp = report.generated_at.astimezone(UTC).strftime("%Y%m%d-%H%M%S")
        paths = []
        for name, extension, render in (
            ("html", "html", render_html),
            ("markdown", "md", render_markdown),
            ("json", "json", render_json),
        ):
            wanted = {"both": ("html", "markdown"), "all": ("html", "markdown", "json")}
            if name in wanted.get(args.format, (args.format,)):
                path = args.output / f"pc-health-report-{stamp}.{extension}"
                path.write_text(render(report, summary), encoding="utf-8")
                paths.append(path)
    except OSError as exc:
        print(f"PC Health Check: {exc}", file=sys.stderr)
        return 3

    width = max(len("Check"), *(len(result.name) for result in report.results))
    print(f"{'Check':<{width}}  Status  Summary")
    print(f"{'-' * width}  ------  -------")
    for result in report.results:
        print(f"{result.name:<{width}}  {result.status.value.upper():6}  {result.summary}")
    score = health_score(report)
    print()
    print(f"Health score: {score}/100 ({grade(score)})")
    print(f"In plain English ({summary.source}): {summary.text}")
    for path in paths:
        print(f"Saved {path}")
    html = next((path for path in paths if path.suffix == ".html"), None)
    if args.open and html:
        webbrowser.open(html.resolve().as_uri())
    return {Status.PASS: 0, Status.SKIP: 0, Status.WARN: 1, Status.FAIL: 2}[report.worst_status()]
