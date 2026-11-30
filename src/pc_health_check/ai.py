"""Optional AI summary from a local Ollama model. Off by default.

Only check names, statuses, summaries and suggestions are sent, and only to a
loopback address, so the report never leaves the computer. Any failure falls
back to the offline summary.
"""

import ipaddress
import json
import urllib.error
import urllib.parse
import urllib.request

from .insights import SOURCE, Summary, health_score, offline_summary
from .models import Report

DEFAULT_URL = "http://127.0.0.1:11434"
DEFAULT_MODEL = "llama3.2"
MAX_CHARS = 1200
PROMPT = (
    "You are a friendly IT helpdesk assistant. Explain these read-only PC health check "
    "results to a non-technical person in at most 5 short sentences of plain English. "
    "Say what matters most and what to do first. Do not invent problems, numbers or "
    "commands that are not in the results.\n\nHealth score: {score}/100\n\n{results}"
)


def is_loopback(url: str) -> bool:
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return False
    if parts.hostname == "localhost":
        return True
    try:
        return ipaddress.ip_address(parts.hostname).is_loopback
    except ValueError:
        return False


def build_prompt(report: Report) -> str:
    results = "\n".join(
        f"- {check.name}: {check.status.value.upper()}. {check.summary}"
        + (f" Suggested fix: {check.suggestion}" if check.suggestion else "")
        for check in report.results
    )
    return PROMPT.format(score=health_score(report), results=results)


def ollama_summary(
    report: Report, model: str = DEFAULT_MODEL, url: str = DEFAULT_URL, timeout: float = 60
) -> Summary:
    if not is_loopback(url):
        raise ValueError("AI summaries only use a local model on localhost.")
    body = json.dumps({"model": model, "prompt": build_prompt(report), "stream": False})
    request = urllib.request.Request(
        url.rstrip("/") + "/api/generate",
        data=body.encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            text = str(json.loads(response.read()).get("response", "")).strip()
    except (OSError, ValueError, AttributeError) as exc:
        fallback = offline_summary(report)
        reason = " ".join(str(exc).split())[:120] or type(exc).__name__
        return Summary(fallback.text, f"{SOURCE} (local AI unavailable: {reason})")
    if not text:
        return Summary(offline_summary(report).text, f"{SOURCE} (local AI returned no text)")
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS].rsplit(" ", 1)[0] + "…"
    return Summary(" ".join(text.split()), f"local AI ({model} via Ollama)")
