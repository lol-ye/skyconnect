"""A committed flight delay re-checks approved crew and alerts the scheduler."""
import json
import re
from datetime import timedelta
from html.parser import HTMLParser

import pytest

from app import events
from app.compliance import api as compliance
from app.crew import api as crew_api
from app.crew.assignments import propose
from app.db import get_db
from app.dispatch.api import get_flight, record_delay
from app.seed import seed_data

JORDAN, CASEY, MORGAN = 1, 2, 3
SC205 = 205
DISPATCHER, SCHEDULER = 9002, 9003


class CsrfInput(HTMLParser):
    token = None

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "input" and fields.get("name") == "csrf_token":
            self.token = fields["value"]


@pytest.fixture
def seeded(app):
    with app.app_context(), events.transaction() as conn:
        seed_data(conn)
    return app


@pytest.fixture
def scheduler(seeded, client):
    parser = CsrfInput()
    parser.feed(client.get("/login").get_data(as_text=True))
    assert parser.token is not None
    response = client.post(
        "/login",
        data={
            "email": "sam.sched@example.test",
            "password": "SkyConnect-demo",
            "csrf_token": parser.token,
        },
    )
    assert response.status_code == 302
    return client


def assignment_for(crew_id):
    return dict(get_db().execute(
        "SELECT * FROM crew_assignments WHERE flight_id = ? AND crew_id = ?", (SC205, crew_id)
    ).fetchone())


def crew_snapshot():
    conn = get_db()
    return (
        conn.execute("SELECT * FROM crew_assignments ORDER BY id").fetchall(),
        conn.execute("SELECT * FROM duty_periods ORDER BY id").fetchall(),
        conn.execute("SELECT * FROM compliance_checks ORDER BY id").fetchall(),
        conn.execute(
            "SELECT * FROM event_history WHERE entity = ? ORDER BY id", ("crew_assignment",)
        ).fetchall(),
    )


def assignment_duties(assignment_id):
    return [tuple(row) for row in get_db().execute(
        "SELECT duty_start, duty_end FROM duty_periods WHERE source = ?",
        (crew_api.duty_source(assignment_id),),
    )]


def recorded_checks(assignment_id):
    return get_db().execute(
        "SELECT result, rule, details FROM compliance_checks WHERE assignment_id = ? ORDER BY id",
        (assignment_id,),
    ).fetchall()


def assert_recheck_audit(before, event_type, outcome, check):
    conn = get_db()
    event = conn.execute(
        "SELECT * FROM event_history WHERE entity = ? AND entity_id = ? ORDER BY id DESC LIMIT 1",
        ("crew_assignment", before["id"]),
    ).fetchone()
    delay = conn.execute(
        "SELECT event_id FROM event_history WHERE type = ? AND entity_id = ? ORDER BY id DESC LIMIT 1",
        ("FlightDelayed", SC205),
    ).fetchone()
    assert event["type"] == event_type
    assert event["actor_user_id"] is None
    assert event["reason"] == "Automatic re-check after a flight delay"
    assert event["outcome"] == outcome
    assert json.loads(event["old_value"]) == {
        "crew_id": before["crew_id"],
        "status": before["status"],
        "duty_start": before["assignment_start"],
        "duty_end": before["assignment_end"],
    }
    assert json.loads(event["new_value"]) == {
        "crew_id": before["crew_id"],
        "status": assignment_for(before["crew_id"])["status"],
        "duty_start": shifted(before["assignment_start"]),
        "duty_end": shifted(before["assignment_end"]),
        "check": check["result"],
        "rule": check["rule"],
        "details": check["details"],
        "source_event_id": delay["event_id"],
    }


def shifted(timestamp):
    return (crew_api.parse_utc(timestamp) + timedelta(minutes=60)).isoformat()


def assert_scheduler_alert(scheduler, marker):
    page = scheduler.get("/crew/")
    assert page.status_code == 200
    flight_row = re.search(r"<tr>\s*<th scope=\"row\">SC205</th>.*?</tr>",
                           page.get_data(as_text=True), re.DOTALL)
    assert flight_row is not None
    assert marker in flight_row.group()


def test_delay_keeps_compliant_crew_approved_and_moves_duty(seeded):
    with seeded.app_context():
        assert propose(SC205, CASEY, SCHEDULER).status == 200
        before = assignment_for(CASEY)
        record_delay(SC205, 60, "Weather", DISPATCHER)
        after = assignment_for(CASEY)

        window = shifted(before["assignment_start"]), shifted(before["assignment_end"])
        assert after["status"] == "approved"
        assert after["approved_by"] == before["approved_by"]
        assert after["approved_at"] == before["approved_at"]
        assert after["version"] == before["version"] + 1
        assert (after["assignment_start"], after["assignment_end"]) == window
        assert assignment_duties(after["id"]) == [window]
        first_check, latest = recorded_checks(after["id"])
        assert first_check["result"] == latest["result"] == "pass"
        assert_recheck_audit(before, "CrewAssignmentApproved", "approved: re-checked after delay", latest)


def test_t9_delay_blocks_pilot_with_insufficient_rest_and_alerts_scheduler(seeded, scheduler):
    with seeded.app_context():
        flight_end = crew_api.parse_utc(get_flight(SC205)["sched_arr"])
        # Ten hours of rest before the delay, then nine hours after it.
        next_start = flight_end + timedelta(hours=10)
        with events.transaction() as conn:
            conn.execute(
                "INSERT INTO duty_periods (crew_id, duty_start, duty_end, source) VALUES (?, ?, ?, ?)",
                (MORGAN, next_start.isoformat(), (next_start + timedelta(hours=2)).isoformat(), "test"),
            )
        assert propose(SC205, MORGAN, SCHEDULER).status == 200
        before = assignment_for(MORGAN)
        record_delay(SC205, 60, "Weather", DISPATCHER)
        after = assignment_for(MORGAN)

        assert after["status"] == "blocked"
        assert after["approved_by"] is after["approved_at"] is None
        assert after["version"] == before["version"] + 1
        assert assignment_duties(after["id"]) == []
        assert (after["assignment_start"], after["assignment_end"]) == (
            shifted(before["assignment_start"]), shifted(before["assignment_end"]))
        first_check, latest = recorded_checks(after["id"])
        assert first_check["result"] == "pass"
        assert (latest["result"], latest["rule"]) == ("fail", compliance.RULE_REST)
        assert "9 h 00 min" in latest["details"]
        assert_recheck_audit(
            before, "ComplianceViolationDetected", f"blocked after delay: {compliance.RULE_REST}", latest
        )

    assert_scheduler_alert(scheduler, "Conflict")


def test_t7_delay_with_unknown_check_saves_pending_and_alerts_scheduler(seeded, scheduler, monkeypatch):
    with seeded.app_context():
        assert propose(SC205, CASEY, SCHEDULER).status == 200
        before = assignment_for(CASEY)
        monkeypatch.setattr(crew_api, "duty_history", lambda *args, **kwargs: None)
        record_delay(SC205, 60, "Weather", DISPATCHER)
        after = assignment_for(CASEY)

        assert after["status"] == "pending"
        assert after["approved_by"] is after["approved_at"] is None
        assert after["version"] == before["version"] + 1
        assert assignment_duties(after["id"]) == []
        assert (after["assignment_start"], after["assignment_end"]) == (
            shifted(before["assignment_start"]), shifted(before["assignment_end"]))
        first_check, latest = recorded_checks(after["id"])
        assert first_check["result"] == "pass"
        assert (latest["result"], latest["rule"]) == ("unknown", None)
        assert_recheck_audit(
            before, "ComplianceViolationDetected", "pending after delay: check could not run", latest
        )

    assert_scheduler_alert(scheduler, "Needs re-check")


def test_delay_leaves_existing_blocked_and_pending_assignments_alone(seeded, monkeypatch):
    with seeded.app_context():
        assert propose(SC205, JORDAN, SCHEDULER).status == 409
        with monkeypatch.context() as patch:
            patch.setattr(crew_api, "duty_history", lambda *args, **kwargs: None)
            assert propose(SC205, MORGAN, SCHEDULER).status == 503
        before = crew_snapshot()
        record_delay(SC205, 180, "Weather", DISPATCHER)
        assert crew_snapshot() == before


def test_delay_without_crew_leaves_other_flights_crew_alone(seeded):
    with seeded.app_context():
        assert propose(SC205, CASEY, SCHEDULER).status == 200
        before = crew_snapshot()
        record_delay(105, 60, "Weather", DISPATCHER)
        assert crew_snapshot() == before


def test_t5_failed_recheck_rolls_back_all_crew_changes_but_keeps_delay(seeded, monkeypatch, caplog):
    publish = events.publish
    rechecked = []

    def fail_on_second_recheck(event_type, **kwargs):
        event = publish(event_type, **kwargs)
        if event.type == "CrewAssignmentApproved":
            rechecked.append(event.entity_id)
            if len(rechecked) == 2:
                raise RuntimeError("Synthetic re-check failure")
        return event

    with seeded.app_context():
        assert propose(SC205, CASEY, SCHEDULER).status == 200
        assert propose(SC205, MORGAN, SCHEDULER).status == 200
        assignment_ids = [assignment_for(crew_id)["id"] for crew_id in (CASEY, MORGAN)]
        before = crew_snapshot()
        expected_departure = shifted(get_flight(SC205)["est_dep"])
        monkeypatch.setattr(events, "publish", fail_on_second_recheck)
        record_delay(SC205, 60, "Weather", DISPATCHER)

    assert rechecked == assignment_ids
    assert "Synthetic re-check failure" in caplog.text
    with seeded.app_context():
        flight = get_flight(SC205)
        assert (flight["status"], flight["est_dep"]) == ("delayed", expected_departure)
        delay = get_db().execute(
            "SELECT event_id FROM event_history WHERE type = ? AND entity_id = ?",
            ("FlightDelayed", SC205),
        ).fetchone()
        assert delay is not None
        assert crew_snapshot() == before
