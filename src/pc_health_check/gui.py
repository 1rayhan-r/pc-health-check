"""Desktop app: a native window on Windows (pywebview), a local browser tab elsewhere."""

import json
import os
import platform
import secrets
import sys
import webbrowser
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from . import demo_data, fixes, windows
from .report import render_html, report_data
from .runner import run_all

STATIC = Path(__file__).parent / "gui"
TYPES = {".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".woff2": "font/woff2"}
TYPES[".svg"] = "image/svg+xml"
POWER_TIPS = [
    "Plug in for heavy work like video calls or games; laptops slow down on battery.",
    "Keep the Balanced plan; High performance mostly drains the battery faster.",
    "Close apps you are not using instead of minimising them.",
]


class Api:
    """Everything the window can ask for. Each call returns the full state for the page."""

    def __init__(self, demo: bool, scenario: str = "typical", undo_file: Path | None = None):
        self.demo, self.undo_file, self.message = demo, undo_file, ""
        self.undo_log: dict[str, Any] = {}
        if undo_file and undo_file.exists():
            self.undo_log = json.loads(undo_file.read_text(encoding="utf-8"))
        self.machine: fixes.Machine = fixes.WindowsMachine()
        self.reset(scenario)

    def reset(self, scenario: str) -> None:
        self.scenario = scenario
        if self.demo:
            self.data = demo_data.snapshot(scenario)
            self.machine = fixes.DemoMachine(self.data)
            self.undo_log = {}

    def state(self, message: str = "") -> dict[str, Any]:
        report = run_all(self.demo, data=self.data if self.demo else None)
        self.report = report
        return {
            "report": report_data(report),
            "fixes": [asdict(fix) for fix in fixes.available(self.machine)],
            "undo": sorted(self.undo_log),
            "scenario": self.scenario if self.demo else None,
            "tips": POWER_TIPS,
            "message": message or self.message,
        }

    def save(self) -> None:
        if self.undo_file:
            self.undo_file.parent.mkdir(parents=True, exist_ok=True)
            self.undo_file.write_text(json.dumps(self.undo_log), encoding="utf-8")

    def scan(self, scenario: str | None = None) -> dict[str, Any]:
        if scenario in demo_data.SCENARIOS and self.demo:
            self.reset(scenario)
        return self.state()

    def apply_fix(self, fix_id: str, confirmed: bool = False) -> dict[str, Any]:
        if confirmed is not True:
            return self.state("Nothing changed: the fix needs your confirmation first.")
        message = fixes.apply(self.machine, fix_id, self.undo_log)
        self.save()
        return self.state(message)

    def undo_fix(self, fix_id: str) -> dict[str, Any]:
        message = fixes.undo(self.machine, fix_id, self.undo_log)
        self.save()
        return self.state(message)

    def restore_point(self, confirmed: bool = False) -> dict[str, Any]:
        if confirmed is not True:
            return self.state("Nothing changed: the restore point needs your confirmation first.")
        return self.state(self.machine.restore_point())

    def save_report(self) -> dict[str, Any]:
        folder = Path.home() / "Documents"
        path = (folder if folder.is_dir() else Path.home()) / "pc-health-report.html"
        path.write_text(render_html(self.report), encoding="utf-8")
        webbrowser.open(path.resolve().as_uri())
        return self.state(f"Saved the report to {path}.")

    def call(self, name: str, args: list[Any]) -> dict[str, Any]:
        if name not in ("scan", "apply_fix", "undo_fix", "restore_point", "save_report"):
            raise ValueError(f"Unknown action: {name}")
        try:
            return getattr(self, name)(*args)
        except (OSError, ValueError, windows.WindowsQueryError) as exc:
            return self.state(f"That did not work: {exc}")


def serve(api: Api) -> None:
    """Browser fallback: a loopback-only server that needs a per-run token for every action."""
    token = secrets.token_urlsafe(24)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args: Any) -> None:
            pass

        def reply(self, status: int, body: bytes, kind: str = "application/json") -> None:
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def local(self) -> bool:  # blocks DNS rebinding: only our own address may call us
            return self.headers.get("Host") == f"127.0.0.1:{server.server_port}"

        def do_GET(self) -> None:
            name = "index.html" if self.path.split("?")[0] == "/" else self.path.split("?")[0]
            target = (STATIC / name.lstrip("/")).resolve()
            if not self.local() or not target.is_relative_to(STATIC) or not target.is_file():
                return self.reply(404, b"{}")
            self.reply(200, target.read_bytes(), TYPES.get(target.suffix, "text/plain"))

        def do_POST(self) -> None:
            if not self.local() or not secrets.compare_digest(
                self.headers.get("X-Token", ""), token
            ):
                return self.reply(403, b"{}")
            try:
                length = int(self.headers.get("Content-Length", 0))
                body = json.loads(self.rfile.read(length) or b"[]")
                result = api.call(self.path.removeprefix("/api/"), list(body))
            except (ValueError, TypeError) as exc:
                return self.reply(400, json.dumps({"error": str(exc)}).encode())
            self.reply(200, json.dumps(result, default=str).encode())

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    url = f"http://127.0.0.1:{server.server_port}/#token={token}"
    print(f"PC Health Check is open at {url}\nPress Ctrl+C to quit.")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


def launch(scenario: str | None) -> int:
    demo = scenario is not None or platform.system() != "Windows"
    undo_file = None
    if not demo:
        root = Path(os.environ.get("LOCALAPPDATA") or Path.home())
        undo_file = root / "PCHealthCheck" / "undo.json"
    api = Api(demo, scenario or "typical", undo_file)
    if scenario is None and demo:
        api.message = "Live checks need Windows, so this is a demo laptop."
    try:
        import webview
    except ImportError:
        serve(api)
        return 0

    class Bridge:  # pywebview exposes public methods only; keep the bridge to one entry point
        def call(self, name: str, args: list[Any]) -> dict[str, Any]:
            return api.call(name, args)

    # pywebview's own local server: WebView2 refuses module scripts from file:// pages
    webview.create_window(
        "PC Health Check",
        str(STATIC / "index.html"),
        js_api=Bridge(),
        width=1200,
        height=860,
        min_size=(420, 640),
        background_color="#dfdedb",
    )
    webview.start(http_server=True)
    return 0


def main() -> int:
    from .cli import main as cli_main

    return cli_main(["--gui", *sys.argv[1:]])
