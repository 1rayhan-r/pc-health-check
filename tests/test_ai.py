import json
from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from pc_health_check import ai
from pc_health_check.runner import run_all


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("http://127.0.0.1:11434", True),
        ("http://localhost:11434", True),
        ("http://[::1]:11434", True),
        ("https://127.0.0.2", True),
        ("http://192.168.1.10:11434", False),
        ("https://api.example.com", False),
        ("file:///etc/passwd", False),
        ("not a url", False),
    ],
)
def test_loopback_only(url, expected):
    assert ai.is_loopback(url) is expected


def test_prompt_leaves_out_personal_details():
    prompt = ai.build_prompt(run_all(demo=True))
    assert "Health score: 61/100" in prompt
    assert "Windows Update: WARN" in prompt
    for private in ("RAYHAN-LAPTOP", "192.168", "Msedge.exe", "OneDrive", "PID"):
        assert private not in prompt


def test_ollama_summary(monkeypatch):
    payload = json.dumps({"response": "  Your PC is mostly fine.\n Install updates first. "})
    response = SimpleNamespace(read=lambda: payload.encode())
    urlopen = Mock(return_value=nullcontext(response))
    monkeypatch.setattr(ai.urllib.request, "urlopen", urlopen)
    summary = ai.ollama_summary(run_all(demo=True), "tiny", "http://localhost:11434/")
    assert summary.text == "Your PC is mostly fine. Install updates first."
    assert summary.source == "local AI (tiny via Ollama)"
    request = urlopen.call_args.args[0]
    assert request.full_url == "http://localhost:11434/api/generate"
    body = json.loads(request.data)
    assert body["model"] == "tiny" and body["stream"] is False


@pytest.mark.parametrize(
    ("outcome", "source"),
    [
        (Mock(side_effect=ConnectionRefusedError("refused")), "local AI unavailable: refused"),
        (Mock(return_value=nullcontext(SimpleNamespace(read=lambda: b"{}"))), "no text"),
        (Mock(return_value=nullcontext(SimpleNamespace(read=lambda: b"oops"))), "unavailable"),
    ],
)
def test_ollama_falls_back_offline(monkeypatch, outcome, source):
    monkeypatch.setattr(ai.urllib.request, "urlopen", outcome)
    summary = ai.ollama_summary(run_all(demo=True))
    assert summary.text.startswith("This computer scores 61/100")
    assert summary.source.startswith("built-in offline rules") and source in summary.source


def test_ollama_rejects_remote_url(monkeypatch):
    urlopen = Mock()
    monkeypatch.setattr(ai.urllib.request, "urlopen", urlopen)
    with pytest.raises(ValueError, match="localhost"):
        ai.ollama_summary(run_all(demo=True), url="https://api.example.com")
    urlopen.assert_not_called()


def test_long_reply_is_trimmed(monkeypatch):
    payload = json.dumps({"response": "word " * 1000}).encode()
    response = SimpleNamespace(read=lambda: payload)
    monkeypatch.setattr(ai.urllib.request, "urlopen", Mock(return_value=nullcontext(response)))
    text = ai.ollama_summary(run_all(demo=True)).text
    assert len(text) <= ai.MAX_CHARS + 1 and text.endswith("…")
