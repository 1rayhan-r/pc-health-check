import argparse
import platform
import sys
from collections.abc import Sequence
from datetime import UTC
from pathlib import Path

from .models import Status
from .report import render_html, render_markdown
from .runner import run_all


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        self.print_usage(sys.stderr)
        self.exit(3, f"{self.prog}: error: {message}\n")


def main(argv: Sequence[str] | None = None) -> int:
    parser = Parser(
        prog="pc-health-check",
        description="Run read-only Windows diagnostics and save HTML and Markdown reports.",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="use fictional laptop data without Windows or network access",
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
        choices=("html", "markdown", "both"),
        default="both",
        help="report format (default: both)",
    )
    args = parser.parse_args(argv)
    if not args.demo and platform.system() != "Windows":
        print(
            "PC Health Check is designed for Windows. Run with --demo to generate a sample "
            "report on this system.",
            file=sys.stderr,
        )
        return 3

    try:
        report = run_all(args.demo)
        args.output.mkdir(parents=True, exist_ok=True)
        stamp = report.generated_at.astimezone(UTC).strftime("%Y%m%d-%H%M%S")
        paths = []
        for name, extension, render in (
            ("html", "html", render_html),
            ("markdown", "md", render_markdown),
        ):
            if args.format in (name, "both"):
                path = args.output / f"pc-health-report-{stamp}.{extension}"
                path.write_text(render(report), encoding="utf-8")
                paths.append(path)
    except OSError as exc:
        print(f"PC Health Check: {exc}", file=sys.stderr)
        return 3

    width = max(len("Check"), *(len(result.name) for result in report.results))
    print(f"{'Check':<{width}}  Status  Summary")
    print(f"{'-' * width}  ------  -------")
    for result in report.results:
        print(f"{result.name:<{width}}  {result.status.value.upper():6}  {result.summary}")
    for path in paths:
        print(f"Saved {path}")
    return {Status.PASS: 0, Status.SKIP: 0, Status.WARN: 1, Status.FAIL: 2}[report.worst_status()]
