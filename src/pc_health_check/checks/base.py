from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from functools import wraps
from typing import Any

from ..models import CheckResult, Status


@dataclass
class Context:
    demo: bool
    generated_at: datetime
    data: dict[str, Any] = field(default_factory=dict)


def incomplete(check_id: str, name: str, exc: Exception) -> CheckResult:
    reason = " ".join(str(exc).split())[:160] or type(exc).__name__
    return CheckResult(
        check_id,
        name,
        Status.WARN,
        f"Could not complete this check: {reason}",
        "Run the check again. If it still fails, review Windows access policies.",
        [],
    )


def guarded(
    check_id: str, name: str
) -> Callable[[Callable[[Context], CheckResult]], Callable[[Context], CheckResult]]:
    def decorate(check: Callable[[Context], CheckResult]) -> Callable[[Context], CheckResult]:
        @wraps(check)
        def run(ctx: Context) -> CheckResult:
            try:
                return check(ctx)
            except Exception as exc:
                return incomplete(check_id, name, exc)

        return run

    return decorate


def high(value: float, warn: float, fail: float) -> Status:
    if value >= fail:
        return Status.FAIL
    if value >= warn:
        return Status.WARN
    return Status.PASS
