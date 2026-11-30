import enum
from dataclasses import dataclass, field
from datetime import datetime


class Status(enum.Enum):
    PASS = "pass"
    WARN = "warn"
    FAIL = "fail"
    SKIP = "skip"


SEVERITY = (Status.SKIP, Status.PASS, Status.WARN, Status.FAIL)


def worst(statuses: list[Status]) -> Status:
    return max(statuses, key=SEVERITY.index, default=Status.SKIP)


@dataclass
class CheckResult:
    id: str
    name: str
    status: Status
    summary: str
    suggestion: str
    details: list[str]
    metrics: dict[str, object] = field(default_factory=dict)


@dataclass
class Report:
    generated_at: datetime
    hostname: str
    os_name: str
    os_version: str
    mode: str
    results: list[CheckResult]

    def worst_status(self) -> Status:
        return worst([result.status for result in self.results])

    def counts(self) -> dict[Status, int]:
        counts = dict.fromkeys(Status, 0)
        for result in self.results:
            counts[result.status] += 1
        return counts

    def overall_summary(self) -> str:
        counts = self.counts()
        warnings, failures = counts[Status.WARN], counts[Status.FAIL]
        outcome = {
            Status.FAIL: "action needed",
            Status.WARN: "attention recommended",
            Status.PASS: "checks look healthy",
            Status.SKIP: "no checks completed",
        }[self.worst_status()]
        return (
            f"{warnings} warning{'' if warnings == 1 else 's'}, "
            f"{failures} failure{'' if failures == 1 else 's'} — {outcome}"
        )
