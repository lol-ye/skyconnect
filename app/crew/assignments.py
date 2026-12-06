"""Crew assignment, replacement and override. OWNER: Konner.

Workflow B in PROJECT_PLAN.md: the scheduler assigns a pilot, the simplified
Part 117 check runs, a conflict blocks approval and alerts the scheduler, and
the scheduler can replace the pilot or override with a reason, which runs the
check again. Every outcome is written with its event_history row in one
transaction. An "unknown" check result is never treated as a pass.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from flask import current_app

from .. import events
from ..compliance import api as compliance
from ..db import get_db
from ..dispatch import api as dispatch_api
from . import api as crew_api

ROLE_LABELS = {"captain": "captain", "first_officer": "first officer"}


class CrewError(Exception):
    """A request that changes nothing. status is the HTTP code to answer with."""

    def __init__(self, message, status):
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class Outcome:
    """What happened to an assignment or override that was recorded."""

    status: int  # 200 approved, 409 blocked by a rule, 503 check could not run
    message: str
    check: compliance.CheckResult


def duty_window(flight):
    """The duty a flight adds: its scheduled block time, shifted by any recorded delay.

    Simplification: duty covers departure to arrival only, without report or
    release time. All values are UTC.
    """
    sched_dep = crew_api.parse_utc(flight["sched_dep"])
    sched_arr = crew_api.parse_utc(flight["sched_arr"])
    est_dep = crew_api.parse_utc(flight["est_dep"])
    return est_dep, sched_arr + (est_dep - sched_dep)


def _now():
    return datetime.now(UTC).isoformat(timespec="seconds")


def _role_label(role):
    return ROLE_LABELS.get(role, role)


def _load_flight(flight_id):
    flight = dispatch_api.get_flight(flight_id)
    if flight is None:
        raise CrewError("Flight not found.", 404)
    if flight["status"] == "cancelled":
        raise CrewError("This flight is cancelled, so it can't be crewed.", 409)
    return flight


def _load_crew_member(conn, crew_id):
    member = conn.execute(
        "SELECT id, name, role FROM crew_members WHERE id = ?", (crew_id,)
    ).fetchone()
    if member is None:
        raise CrewError("Unknown crew member. Choose a pilot from the list.", 400)
    return member


def _run_check(crew_id, start, end, **kwargs):
    """compliance.check, but any error inside it becomes "unknown", never a pass or a 500."""
    try:
        return compliance.check(crew_id, start, end, **kwargs)
    except Exception:
        current_app.logger.exception("Compliance check failed for crew member %s", crew_id)
        return compliance.CheckResult(
            "unknown", None, "The compliance check could not run; try again later."
        )


def _record_check(conn, assignment_id, crew_id, result):
    conn.execute(
        "INSERT INTO compliance_checks (assignment_id, crew_id, result, rule, details, checked_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (assignment_id, crew_id, result.result, result.rule, result.details, _now()),
    )


def _add_duty(conn, assignment_id, crew_id, start, end):
    conn.execute(
        "INSERT INTO duty_periods (crew_id, duty_start, duty_end, source) VALUES (?, ?, ?, ?)",
        (crew_id, start.isoformat(), end.isoformat(), crew_api.duty_source(assignment_id)),
    )


def propose(flight_id, crew_id, actor_user_id):
    """Assign a pilot to a flight and run the Part 117 check first.

    Pass: the assignment is approved and adds its duty period.
    Fail: it is saved as blocked, with the rule that failed.
    Unknown (duty history missing or the check errored): it is saved as
    pending, not approved, with a retry message (503). Approved crew is untouched.
    Re-proposing a blocked or pending pilot re-checks the same assignment row.
    """
    with events.transaction() as conn:
        flight = _load_flight(flight_id)
        member = _load_crew_member(conn, crew_id)
        rows = conn.execute(
            "SELECT id, crew_id, assigned_role, status FROM crew_assignments WHERE flight_id = ?",
            (flight_id,),
        ).fetchall()
        approved = [row for row in rows if row["status"] == "approved"]
        if any(row["crew_id"] == crew_id for row in approved):
            raise CrewError(f"{member['name']} is already assigned to this flight.", 409)
        if any(row["assigned_role"] == member["role"] for row in approved):
            raise CrewError(
                f"This flight already has an approved {_role_label(member['role'])}. "
                "Use Replace or override on that assignment instead.",
                409,
            )

        start, end = duty_window(flight)
        result = _run_check(crew_id, start, end)
        status = {"pass": "approved", "fail": "blocked"}.get(result.result, "pending")
        approved_by, approved_at = (actor_user_id, _now()) if result.passed else (None, None)
        existing = next((row for row in rows if row["crew_id"] == crew_id), None)
        if existing is not None:
            assignment_id = existing["id"]
            conn.execute(
                "UPDATE crew_assignments SET status = ?, assignment_start = ?, assignment_end = ?,"
                " approved_by = ?, approved_at = ?, version = version + 1 WHERE id = ?",
                (status, start.isoformat(), end.isoformat(), approved_by, approved_at, assignment_id),
            )
        else:
            assignment_id = conn.execute(
                "INSERT INTO crew_assignments (crew_id, flight_id, assigned_role, assignment_start,"
                " assignment_end, status, approved_by, approved_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (crew_id, flight_id, member["role"], start.isoformat(), end.isoformat(),
                 status, approved_by, approved_at),
            ).lastrowid
        _record_check(conn, assignment_id, crew_id, result)

        details = {
            "crew_id": crew_id,
            "flight_id": flight_id,
            "assigned_role": member["role"],
            "duty_start": start.isoformat(),
            "duty_end": end.isoformat(),
            "check": result.result,
            "rule": result.rule,
            "details": result.details,
        }
        if result.passed:
            _add_duty(conn, assignment_id, crew_id, start, end)
            events.publish(
                "CrewAssignmentApproved",
                entity="crew_assignment",
                entity_id=assignment_id,
                actor_user_id=actor_user_id,
                new_value=details,
                outcome="approved",
            )
            return Outcome(200, f"{member['name']} is assigned to {flight['flight_number']}.", result)

        if status == "pending":
            # No "pending" event is agreed in PROJECT_PLAN.md, so this uses the
            # closest agreed type; the outcome and check say the check could not run.
            events.publish(
                "ComplianceViolationDetected",
                entity="crew_assignment",
                entity_id=assignment_id,
                actor_user_id=actor_user_id,
                new_value=details,
                outcome="pending: check could not run",
            )
            return Outcome(
                503,
                f"{result.details} {member['name']} is saved as pending and was not approved. "
                "Use Retry check when duty history is available.",
                result,
            )

        events.publish(
            "ComplianceViolationDetected",
            entity="crew_assignment",
            entity_id=assignment_id,
            actor_user_id=actor_user_id,
            new_value=details,
            outcome=f"blocked: {result.rule}",
        )
        return Outcome(
            409,
            f"Not approved: {member['name']} breaks the simplified Part 117 {result.rule} "
            f"({result.details}). Choose a replacement, or override with a reason.",
            result,
        )


def override(assignment_id, crew_id, reason, version, actor_user_id):
    """Replace the pilot on an assignment (crew_id may be the same pilot) with a reason.

    The check always runs again and the override is applied only on a pass.
    A fail or unknown result leaves the assignment as it was and is logged as
    OverrideBlocked. A form loaded before the assignment last changed gets 409.
    """
    reason = (reason or "").strip()
    with events.transaction() as conn:
        assignment = conn.execute(
            "SELECT id, crew_id, flight_id, assigned_role, status, version"
            " FROM crew_assignments WHERE id = ?",
            (assignment_id,),
        ).fetchone()
        if assignment is None:
            raise CrewError("Assignment not found.", 404)
        if not reason:
            raise CrewError("Enter a reason for the override.", 400)
        if version != assignment["version"]:
            raise CrewError(
                "This assignment changed after you opened the page. Review it and try again.", 409
            )
        member = _load_crew_member(conn, crew_id)
        if member["role"] != assignment["assigned_role"]:
            raise CrewError(
                f"Choose a {_role_label(assignment['assigned_role'])} for this assignment.", 400
            )
        flight = _load_flight(assignment["flight_id"])
        others = conn.execute(
            "SELECT crew_id, assigned_role FROM crew_assignments"
            " WHERE flight_id = ? AND id <> ? AND status = 'approved'",
            (assignment["flight_id"], assignment_id),
        ).fetchall()
        if any(row["crew_id"] == crew_id for row in others):
            raise CrewError(f"{member['name']} is already assigned to this flight.", 409)
        if any(row["assigned_role"] == assignment["assigned_role"] for row in others):
            raise CrewError(
                f"This flight already has an approved {_role_label(assignment['assigned_role'])}.", 409
            )

        start, end = duty_window(flight)
        result = _run_check(crew_id, start, end, exclude_assignment_id=assignment_id)
        _record_check(conn, assignment_id, crew_id, result)

        old_value = {"crew_id": assignment["crew_id"], "status": assignment["status"]}
        requested = {
            "crew_id": crew_id,
            "duty_start": start.isoformat(),
            "duty_end": end.isoformat(),
            "check": result.result,
            "rule": result.rule,
            "details": result.details,
        }
        if result.passed:
            conn.execute(
                "DELETE FROM duty_periods WHERE source = ?", (crew_api.duty_source(assignment_id),)
            )
            _add_duty(conn, assignment_id, crew_id, start, end)
            conn.execute(
                "UPDATE crew_assignments SET crew_id = ?, status = 'approved', assignment_start = ?,"
                " assignment_end = ?, approved_by = ?, approved_at = ?, version = version + 1"
                " WHERE id = ?",
                (crew_id, start.isoformat(), end.isoformat(), actor_user_id, _now(), assignment_id),
            )
            events.publish(
                "OverrideApplied",
                entity="crew_assignment",
                entity_id=assignment_id,
                actor_user_id=actor_user_id,
                old_value=old_value,
                new_value={**requested, "status": "approved"},
                reason=reason,
                outcome="approved",
            )
            return Outcome(200, f"Override applied: {member['name']} is approved.", result)

        if result.result == "unknown":
            outcome, status = "blocked: check could not run", 503
            message = f"Override not applied. {result.details} The assignment is unchanged."
        else:
            outcome, status = f"blocked: {result.rule}", 409
            message = (
                f"Override blocked: {member['name']} breaks the simplified Part 117 {result.rule} "
                f"({result.details}). A reason can't override a legal limit."
            )
        events.publish(
            "OverrideBlocked",
            entity="crew_assignment",
            entity_id=assignment_id,
            actor_user_id=actor_user_id,
            old_value=old_value,
            new_value=requested,
            reason=reason,
            outcome=outcome,
        )
        return Outcome(status, message, result)


def assignment_flight(assignment_id):
    """The flight id an assignment belongs to, or None."""
    row = get_db().execute(
        "SELECT flight_id FROM crew_assignments WHERE id = ?", (assignment_id,)
    ).fetchone()
    return None if row is None else row["flight_id"]


def flight_page(flight_id):
    """Everything the scheduler's flight page shows, or None if there is no such flight."""
    flight = dispatch_api.get_flight(flight_id)
    if flight is None:
        return None
    conn = get_db()
    assignments = conn.execute(
        "SELECT a.id, a.crew_id, m.name, a.assigned_role, a.status, a.version, a.approved_at"
        " FROM crew_assignments AS a JOIN crew_members AS m ON m.id = a.crew_id"
        " WHERE a.flight_id = ? ORDER BY a.id",
        (flight_id,),
    ).fetchall()
    latest_check = {}
    for row in conn.execute(
        "SELECT c.assignment_id, c.result, c.rule, c.details, c.checked_at, m.name"
        " FROM compliance_checks AS c JOIN crew_assignments AS a ON a.id = c.assignment_id"
        " JOIN crew_members AS m ON m.id = c.crew_id WHERE a.flight_id = ? ORDER BY c.id",
        (flight_id,),
    ):
        latest_check[row["assignment_id"]] = row
    crew = conn.execute("SELECT id, name, role FROM crew_members ORDER BY role, name").fetchall()
    start, end = duty_window(flight)
    suggestions = {}
    if flight["status"] != "cancelled":
        for assignment in assignments:
            if assignment["status"] == "blocked":
                suggestions[assignment["id"]] = suggest_replacements(
                    crew, assignments, assignment, start, end
                )
    return {
        "flight": flight,
        "duty_start": start,
        "duty_end": end,
        "assignments": assignments,
        "latest_check": latest_check,
        "crew": crew,
        "suggestions": suggestions,
    }


def suggest_replacements(crew, assignments, blocked, start, end):
    """Pilots who could replace a blocked assignment and pass the check right now.

    Same role, not already approved on this flight, and only while no other
    pilot holds that role on the flight. Only a "pass" is suggested: "fail" and
    "unknown" never are. The checks read data only; the replacement itself still
    goes through override(), which checks again before approving.
    """
    approved = [a for a in assignments if a["status"] == "approved"]
    if any(a["assigned_role"] == blocked["assigned_role"] for a in approved):
        return []
    taken = {a["crew_id"] for a in approved} | {blocked["crew_id"]}
    return [
        member
        for member in crew
        if member["role"] == blocked["assigned_role"]
        and member["id"] not in taken
        and _run_check(member["id"], start, end).passed
    ]
