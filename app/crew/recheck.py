"""Re-check approved crew after a committed flight delay."""
from .. import events
from ..db import get_db
from ..dispatch import api as dispatch_api
from . import api as crew_api
from . import assignments


def alert_counts():
    """Count blocked and pending assignments by flight for the scheduler."""
    counts = {}
    for row in get_db().execute(
        "SELECT flight_id, status, COUNT(*) AS total FROM crew_assignments"
        " WHERE status IN (?, ?) GROUP BY flight_id, status",
        ("blocked", "pending"),
    ):
        counts.setdefault(row["flight_id"], {})[row["status"]] = row["total"]
    return counts


def recheck_delayed_flight(event):
    if event.entity != "flight":
        return

    with events.transaction() as conn:
        flight = dispatch_api.get_flight(event.entity_id)
        if flight is None or flight["status"] == "cancelled":
            return

        approved = conn.execute(
            "SELECT id, crew_id, status, assignment_start, assignment_end"
            " FROM crew_assignments WHERE flight_id = ? AND status = ? ORDER BY id",
            (event.entity_id, "approved"),
        ).fetchall()
        if not approved:
            return
        start, end = assignments.duty_window(flight)
        for assignment in approved:
            _recheck_assignment(conn, assignment, start, end, event.event_id)


def _recheck_assignment(conn, assignment, start, end, source_event_id):
    assignment_id = assignment["id"]
    crew_id = assignment["crew_id"]
    result = assignments._run_check(crew_id, start, end, exclude_assignment_id=assignment_id)
    start_utc, end_utc = start.isoformat(), end.isoformat()

    conn.execute("DELETE FROM duty_periods WHERE source = ?", (crew_api.duty_source(assignment_id),))
    if result.passed:
        status = "approved"
        conn.execute(
            "UPDATE crew_assignments SET assignment_start = ?, assignment_end = ?,"
            " version = version + 1 WHERE id = ?",
            (start_utc, end_utc, assignment_id),
        )
        assignments._add_duty(conn, assignment_id, crew_id, start, end)
        event_type = "CrewAssignmentApproved"
        outcome = "approved: re-checked after delay"
    else:
        if result.result == "fail":
            status, outcome = "blocked", f"blocked after delay: {result.rule}"
        else:
            status, outcome = "pending", "pending after delay: check could not run"
        conn.execute(
            "UPDATE crew_assignments SET status = ?, assignment_start = ?, assignment_end = ?,"
            " approved_by = NULL, approved_at = NULL, version = version + 1 WHERE id = ?",
            (status, start_utc, end_utc, assignment_id),
        )
        event_type = "ComplianceViolationDetected"

    assignments._record_check(conn, assignment_id, crew_id, result)
    events.publish(
        event_type,
        entity="crew_assignment",
        entity_id=assignment_id,
        actor_user_id=None,
        reason="Automatic re-check after a flight delay",
        outcome=outcome,
        old_value={
            "crew_id": crew_id,
            "status": assignment["status"],
            "duty_start": assignment["assignment_start"],
            "duty_end": assignment["assignment_end"],
        },
        new_value={
            "crew_id": crew_id,
            "status": status,
            "duty_start": start_utc,
            "duty_end": end_utc,
            "check": result.result,
            "rule": result.rule,
            "details": result.details,
            "source_event_id": source_event_id,
        },
    )
