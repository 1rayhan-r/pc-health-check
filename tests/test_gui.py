import json
import sys
import threading
import urllib.error
import urllib.request

import pytest

from pc_health_check import gui


def demo_api(**kwargs) -> gui.Api:
    return gui.Api(True, **kwargs)


def test_fix_needs_confirmation():
    api = demo_api()
    before = api.scan()
    state = api.apply_fix("startup-apps")
    assert state["message"].startswith("Nothing changed")
    assert state["fixes"] == before["fixes"] and state["undo"] == []
    assert api.restore_point()["message"].startswith("Nothing changed")


def test_fix_then_undo():
    api = demo_api()
    before = api.scan()["report"]["overall"]["score"]
    state = api.apply_fix("startup-apps", True)
    assert state["undo"] == ["startup-apps"]
    assert state["report"]["overall"]["score"] > before
    assert "startup-apps" not in [fix["id"] for fix in state["fixes"]]
    state = api.undo_fix("startup-apps")
    assert state["undo"] == [] and state["report"]["overall"]["score"] == before


def test_scenarios_reset_demo_state():
    api = demo_api()
    api.apply_fix("power-plan", True)
    state = api.scan("healthy")
    assert state["scenario"] == "healthy" and state["undo"] == []
    assert "power-plan" not in [fix["id"] for fix in state["fixes"]]
    assert api.scan("nope")["scenario"] == "healthy"


def test_call_allows_only_actions():
    api = demo_api()
    with pytest.raises(ValueError):
        api.call("reset", ["critical"])
    assert api.call("undo_fix", ["power-plan"])["message"].startswith("That did not work")


def test_undo_journal_saved(tmp_path):
    journal = tmp_path / "app" / "undo.json"
    api = demo_api(undo_file=journal)
    api.apply_fix("power-plan", True)
    assert "power-plan" in json.loads(journal.read_text())


def test_save_report(tmp_path, monkeypatch):
    opened = []
    monkeypatch.setattr(gui.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(gui.webbrowser, "open", opened.append)
    api = demo_api()
    api.scan()
    state = api.save_report()
    assert (tmp_path / "pc-health-report.html").exists() and opened
    assert str(tmp_path) in state["message"]


def test_launch_without_webview_uses_browser(monkeypatch):
    served = []
    monkeypatch.setattr(gui.platform, "system", lambda: "Linux")
    monkeypatch.setattr(gui, "serve", served.append)
    monkeypatch.setitem(sys.modules, "webview", None)
    assert gui.launch(None) == 0
    assert served[0].demo and "need Windows" in served[0].message


@pytest.fixture
def server(monkeypatch):
    opened = threading.Event()
    urls = []
    monkeypatch.setattr(gui.webbrowser, "open", lambda url: (urls.append(url), opened.set()))
    threading.Thread(target=gui.serve, args=(demo_api(),), daemon=True).start()
    assert opened.wait(5)
    base, token = urls[0].split("/#token=")
    return base, token


def request(url, token=None, host=None, body=b"[]"):
    req = urllib.request.Request(url, data=body if token is not None else None)
    if token is not None:
        req.add_header("X-Token", token)
    if host:
        req.add_header("Host", host)
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


def test_server_checks_token_host_and_paths(server):
    base, token = server
    assert request(f"{base}/")[0] == 200
    assert request(f"{base}/app.js")[0] == 200
    assert request(f"{base}/../gui.py")[0] == 404
    assert request(f"{base}/", host="evil.test")[0] == 404
    assert request(f"{base}/api/scan", token="wrong")[0] == 403
    assert request(f"{base}/api/scan", token=token, host="evil.test")[0] == 403
    status, body = request(f"{base}/api/apply_fix", token=token, body=b'["temp-files"]')
    assert status == 200 and json.loads(body)["message"].startswith("Nothing changed")
    assert request(f"{base}/api/reset", token=token)[0] == 400
    assert request(f"{base}/api/scan", token=token, body=b"{")[0] == 400
