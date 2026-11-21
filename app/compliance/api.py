"""Part 117 compliance API. OWNER: Konner.

The three SIMPLIFIED rules from PROJECT_PLAN.md:
    1. A pilot cannot have two duty periods that overlap.
    2. At least 10 consecutive hours of rest before a duty period (14 CFR 117.25(e)).
    3. A flight duty period is capped at 13 hours.

A result of "unknown" (missing duty history, or the check failed) is never a pass.
"""
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class CheckResult:
    result: str  # "pass", "fail" or "unknown"
    rule: str | None
    details: str

    @property
    def passed(self) -> bool:
        return self.result == "pass"


def check(crew_id: int, duty_start: datetime, duty_end: datetime) -> CheckResult:
    """TODO(Konner): implement the three rules with the T9 boundary tests.

    Until then it returns "unknown", so nothing can be approved by accident.
    """
    return CheckResult("unknown", None, "The Part 117 check is not implemented yet.")
