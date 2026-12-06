"""Part 117 compliance API. OWNER: Konner.

The three simplified rules implemented for P-12:
    1. A pilot cannot have two duty periods that overlap.
    2. At least 10 consecutive hours of rest between neighboring duties.
    3. A flight duty period is capped at 13 hours.

A result of "unknown" (missing duty history, or the check failed) is never a pass.
"""
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from flask import current_app

from app.crew import api as crew_api

RULE_OVERLAP = "rule 1: no overlapping duty"
RULE_REST = "rule 2: at least 10 hours rest"
RULE_FDP = "rule 3: duty period at most 13 hours"
MIN_REST = timedelta(hours=10)
MAX_FDP = timedelta(hours=13)


@dataclass(frozen=True)
class CheckResult:
    result: str  # "pass", "fail" or "unknown"
    rule: str | None
    details: str

    @property
    def passed(self) -> bool:
        return self.result == "pass"


def _validate_interval(start: datetime, end: datetime) -> tuple[datetime, datetime]:
    if start.utcoffset() is None or end.utcoffset() is None:
        raise ValueError("Duty start and end must be timezone-aware.")
    start = start.astimezone(UTC)
    end = end.astimezone(UTC)
    if end <= start:
        raise ValueError("Duty end must be after duty start.")
    return start, end


def _format_duration(duration: timedelta) -> str:
    hours, minutes = divmod(duration // timedelta(minutes=1), 60)
    return f"{hours} h {minutes:02d} min"


def rule_no_overlap(start, end, history) -> str | None:
    """Return a violation of the simplified overlap rule, if any."""
    for period in history:
        if period.start < end and start < period.end:
            overlap = min(end, period.end) - max(start, period.start)
            return f"overlaps existing duty by {_format_duration(overlap)}"
    return None


def rule_min_rest(start, end, history) -> str | None:
    """Check the simplified 10-hour rest rule before and after this duty."""
    previous_end = None
    next_start = None
    for period in history:
        if period.end <= start and (previous_end is None or period.end > previous_end):
            previous_end = period.end
        if period.start >= end and (next_start is None or period.start < next_start):
            next_start = period.start

    violations = []
    if previous_end is not None and (rest := start - previous_end) < MIN_REST:
        violations.append(f"only {_format_duration(rest)} rest before this duty (needs 10 h)")
    if next_start is not None and (rest := next_start - end) < MIN_REST:
        violations.append(f"only {_format_duration(rest)} rest after this duty (needs 10 h)")
    return "; ".join(violations) or None


def rule_max_fdp(start, end) -> str | None:
    """Return a violation of the simplified 13-hour duty limit, if any."""
    duration = end - start
    if duration > MAX_FDP:
        return f"duty period lasts {_format_duration(duration)} (maximum 13 h)"
    return None


def evaluate(
    start: datetime, end: datetime, history: Iterable[crew_api.DutyPeriod]
) -> CheckResult:
    """Apply all three simplified Part 117 rules and report violations in order."""
    start, end = _validate_interval(start, end)
    periods = tuple(history)
    results = (
        (RULE_OVERLAP, rule_no_overlap(start, end, periods)),
        (RULE_REST, rule_min_rest(start, end, periods)),
        (RULE_FDP, rule_max_fdp(start, end)),
    )
    violations = [(rule, message) for rule, message in results if message is not None]
    if not violations:
        return CheckResult("pass", None, "Duty meets all three simplified Part 117 rules.")
    return CheckResult("fail", violations[0][0], "; ".join(message for _, message in violations))


def check(
    crew_id: int,
    duty_start: datetime,
    duty_end: datetime,
    exclude_assignment_id: int | None = None,
) -> CheckResult:
    """Check a crew member's duty against the simplified Part 117 rules.

    exclude_assignment_id: re-checking an existing assignment ignores the duty
    that assignment itself added.
    """
    start, end = _validate_interval(duty_start, duty_end)
    try:
        if exclude_assignment_id is None:
            history = crew_api.duty_history(crew_id)
        else:
            history = crew_api.duty_history(crew_id, exclude_assignment_id=exclude_assignment_id)
    except Exception:
        current_app.logger.exception("Could not load duty history for crew member %s", crew_id)
        return CheckResult("unknown", None, "The compliance check could not run; try again later.")
    if history is None:
        return CheckResult(
            "unknown", None, "Duty history is unavailable for this crew member; try again later."
        )
    return evaluate(start, end, history)
