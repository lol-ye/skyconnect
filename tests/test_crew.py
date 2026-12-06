"""Crew workflow (Workflow B): assignment, conflict alert, replacement and override.

Seed facts used here (app/seed.py, all UTC on the reset day):
    SC205 departs 16:00, arrives 18:00.
    Jordan Lee (first officer, crew 1) ends duty at 08:00, so 8 h rest: fails rule 2.
    Casey Vale (first officer, crew 2) ends duty at 04:00, so 12 h rest: passes.
    Morgan Lane (captain, crew 3) ends duty at 03:00, so 13 h rest: passes.
"""
import json
from html.parser import HTMLParser

import pytest

from app import events
from app.compliance import api as compliance
from app.db import get_db
from app.dispatch.api import record_delay
from app.seed import seed_data

JORDAN, CASEY, MORGAN = 1, 2, 3
SC205 = 205
SCHEDULER = 9003


class CsrfInput(HTMLParser):
    token = None

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "input" and fields.get("name") == "csrf_token":
            self.token = fields["value"]


def csrf_from(response):
    parser = CsrfInput()
    parser.feed(response.get_data(as_text=True))
    assert parser.token is not None
    return parser.token


def sign_in(client, email):
    token = csrf_from(client.get("/login"))
    response = client.post(
        "/login", data={"email": email, "password": "SkyConnect-demo", "csrf_token": token}
    )
    assert response.status_code == 302
    return response


@pytest.fixture
def seeded(app):
    with app.app_context():
        with events.transaction() as conn:
            seed_data(conn)
    return app


@pytest.fixture
def scheduler(seeded, client):
    sign_in(client, "sam.sched@example.test")
    return client


def token(client, flight_id=SC205):
    return csrf_from(client.get(f"/crew/flights/{flight_id}"))


def assign(client, crew_id, flight_id=SC205):
    return client.post(
        f"/crew/flights/{flight_id}/assignments",
        data={"csrf_token": token(client, flight_id), "crew_id": crew_id},
    )


def override(client, assignment_id, crew_id, reason, version, flight_id=SC205):
    return client.post(
        f"/crew/assignments/{assignment_id}/override",
        data={"csrf_token": token(client, flight_id), "crew_id": crew_id,
              "reason": reason, "version": version},
    )


def snapshot(app):
    """Every crew-related row and every audit row, for before/after comparisons."""
    with app.app_context():
        conn = get_db()
        return {
            table: [tuple(row) for row in conn.execute(f"SELECT * FROM {table} ORDER BY id")]
            for table in ("crew_assignments", "duty_periods", "compliance_checks", "event_history")
        }


def assignments(app):
    with app.app_context():
        return [dict(row) for row in get_db().execute(
            "SELECT id, crew_id, flight_id, status, version, approved_by FROM crew_assignments ORDER BY id"
        )]


def audit(app, event_type):
    with app.app_context():
        return [dict(row) for row in get_db().execute(
            "SELECT * FROM event_history WHERE type = ? ORDER BY id", (event_type,)
        )]


# --- Workflow B happy path -------------------------------------------------


def test_scheduler_home_lists_todays_flights(scheduler):
    page = scheduler.get("/crew/")
    assert page.status_code == 200
    assert b"SC205" in page.data and b"simplified" in page.data


def test_crew_pages_show_on_time_flights_as_a_green_on_time_badge(seeded, scheduler):
    on_time = '<span class="badge badge-success">On Time</span>'
    home = scheduler.get("/crew/").get_data(as_text=True)
    assert home.count(on_time) == 3 and "Scheduled</span>" not in home
    assert on_time in scheduler.get(f"/crew/flights/{SC205}").get_data(as_text=True)

    with seeded.app_context():
        record_delay(SC205, 30, "Synthetic weather delay", 9002)

    page = scheduler.get(f"/crew/flights/{SC205}").get_data(as_text=True)
    assert '<span class="badge badge-warning">Delayed</span>' in page and "On Time" not in page


def test_compliant_assignment_is_approved_with_duty_check_and_audit(seeded, scheduler):
    response = assign(scheduler, CASEY)
    assert response.status_code == 302
    assert response.location == f"/crew/flights/{SC205}"

    [row] = assignments(seeded)
    assert (row["crew_id"], row["status"], row["approved_by"]) == (CASEY, "approved", SCHEDULER)
    with seeded.app_context():
        conn = get_db()
        duty = conn.execute(
            "SELECT duty_start, duty_end FROM duty_periods WHERE source = ?", (f"assignment:{row['id']}",)
        ).fetchone()
        flight = conn.execute("SELECT sched_dep, sched_arr FROM flights WHERE id = ?", (SC205,)).fetchone()
        assert tuple(duty) == (flight["sched_dep"], flight["sched_arr"])
        check = conn.execute("SELECT result, rule FROM compliance_checks").fetchone()
        assert tuple(check) == ("pass", None)
    [event] = audit(seeded, "CrewAssignmentApproved")
    assert (event["entity_id"], event["actor_user_id"], event["outcome"]) == (row["id"], SCHEDULER, "approved")
    assert b"Approved" in scheduler.get(f"/crew/flights/{SC205}").data


# --- T9: a violation blocks approval and alerts the scheduler --------------


def test_t9_rest_violation_blocks_approval_and_alerts_the_scheduler(seeded, scheduler):
    response = assign(scheduler, JORDAN)
    assert response.status_code == 409
    page = response.get_data(as_text=True)
    assert "Not approved" in page and compliance.RULE_REST in page and "8 h 00 min" in page

    [row] = assignments(seeded)
    assert (row["crew_id"], row["status"], row["approved_by"]) == (JORDAN, "blocked", None)
    with seeded.app_context():
        conn = get_db()
        assert conn.execute("SELECT COUNT(*) FROM duty_periods WHERE source LIKE 'assignment:%'").fetchone()[0] == 0
        assert tuple(conn.execute("SELECT result, rule FROM compliance_checks").fetchone()) == (
            "fail", compliance.RULE_REST)
    [event] = audit(seeded, "ComplianceViolationDetected")
    assert event["outcome"] == f"blocked: {compliance.RULE_REST}"
    assert json.loads(event["new_value"])["crew_id"] == JORDAN


def test_t9_reproposing_a_blocked_pilot_rechecks_the_same_row(seeded, scheduler):
    assert assign(scheduler, JORDAN).status_code == 409
    assert assign(scheduler, JORDAN).status_code == 409
    [row] = assignments(seeded)
    assert row["version"] == 2
    assert len(audit(seeded, "ComplianceViolationDetected")) == 2


def test_an_approved_slot_is_not_silently_replaced(seeded, scheduler):
    assert assign(scheduler, CASEY).status_code == 302
    before = snapshot(seeded)
    response = assign(scheduler, JORDAN)
    assert response.status_code == 409
    assert b"already has an approved first officer" in response.data
    assert assign(scheduler, CASEY).status_code == 409
    assert snapshot(seeded) == before


def test_captain_and_first_officer_fill_separate_slots(seeded, scheduler):
    assert assign(scheduler, CASEY).status_code == 302
    assert assign(scheduler, MORGAN).status_code == 302
    assert [(r["crew_id"], r["status"]) for r in assignments(seeded)] == [
        (CASEY, "approved"), (MORGAN, "approved")]


# --- T10: override ----------------------------------------------------------


def blocked_jordan(app, client):
    assert assign(client, JORDAN).status_code == 409
    [row] = assignments(app)
    return row


def test_t10_override_without_a_reason_is_refused(seeded, scheduler):
    row = blocked_jordan(seeded, scheduler)
    before = snapshot(seeded)
    response = override(scheduler, row["id"], JORDAN, "   ", row["version"])
    assert response.status_code == 400
    assert b"Enter a reason" in response.data
    assert snapshot(seeded) == before


def test_t10_illegal_override_is_blocked_and_logged(seeded, scheduler):
    row = blocked_jordan(seeded, scheduler)
    response = override(scheduler, row["id"], JORDAN, "Crew shortage", row["version"])
    assert response.status_code == 409
    assert b"Override blocked" in response.data

    assert assignments(seeded) == [row]  # unchanged, still blocked
    [event] = audit(seeded, "OverrideBlocked")
    assert event["actor_user_id"] == SCHEDULER
    assert event["reason"] == "Crew shortage"
    assert event["outcome"] == f"blocked: {compliance.RULE_REST}"
    assert event["occurred_at"].endswith("+00:00")
    assert audit(seeded, "OverrideApplied") == []


def test_t10_legal_override_after_a_delay_is_approved_and_logged(seeded, scheduler):
    row = blocked_jordan(seeded, scheduler)
    with seeded.app_context():
        record_delay(SC205, 120, "Synthetic ATC hold", 9002)  # now exactly 10 h rest
    response = override(scheduler, row["id"], JORDAN, "Rest is legal after the delay", row["version"])
    assert response.status_code == 302

    [after] = assignments(seeded)
    assert (after["crew_id"], after["status"], after["approved_by"]) == (JORDAN, "approved", SCHEDULER)
    assert after["version"] == row["version"] + 1
    [event] = audit(seeded, "OverrideApplied")
    assert (event["actor_user_id"], event["reason"], event["outcome"]) == (
        SCHEDULER, "Rest is legal after the delay", "approved")
    assert json.loads(event["old_value"]) == {"crew_id": JORDAN, "status": "blocked"}


def test_t10_replacement_is_rechecked_and_approved(seeded, scheduler):
    row = blocked_jordan(seeded, scheduler)
    assert override(scheduler, row["id"], CASEY, "Replace with rested pilot", row["version"]).status_code == 302
    [after] = assignments(seeded)
    assert (after["crew_id"], after["status"]) == (CASEY, "approved")
    with seeded.app_context():
        sources = [r[0] for r in get_db().execute(
            "SELECT crew_id FROM duty_periods WHERE source = ?", (f"assignment:{row['id']}",))]
    assert sources == [CASEY]


def test_t10_reapproving_the_same_pilot_does_not_conflict_with_its_own_duty(seeded, scheduler):
    assert assign(scheduler, CASEY).status_code == 302
    [row] = assignments(seeded)
    assert override(scheduler, row["id"], CASEY, "Confirm after review", row["version"]).status_code == 302
    with seeded.app_context():
        count = get_db().execute(
            "SELECT COUNT(*) FROM duty_periods WHERE source = ?", (f"assignment:{row['id']}",)
        ).fetchone()[0]
    assert count == 1


def test_t10_stale_form_gets_409_and_changes_nothing(seeded, scheduler):
    row = blocked_jordan(seeded, scheduler)
    assert override(scheduler, row["id"], CASEY, "Replace", row["version"]).status_code == 302
    before = snapshot(seeded)
    response = override(scheduler, row["id"], JORDAN, "Old form", row["version"])
    assert response.status_code == 409
    assert b"changed after you opened the page" in response.data
    assert snapshot(seeded) == before


# --- T7: the check can't run -----------------------------------------------


def test_t7_missing_history_leaves_the_assignment_pending_and_keeps_approved_crew(
        seeded, scheduler, monkeypatch):
    assert assign(scheduler, MORGAN).status_code == 302
    [morgan] = assignments(seeded)
    before = snapshot(seeded)
    monkeypatch.setattr("app.crew.api.duty_history", lambda crew_id, **kwargs: None)

    response = assign(scheduler, JORDAN)
    assert response.status_code == 503
    page = response.get_data(as_text=True)
    assert "try again" in page and "pending" in page and "not approved" in page
    assert "Retry check for Jordan Lee" in page

    morgan_after, jordan = assignments(seeded)
    assert morgan_after == morgan  # approved crew untouched
    assert (jordan["crew_id"], jordan["status"], jordan["approved_by"]) == (JORDAN, "pending", None)
    after = snapshot(seeded)
    assert after["duty_periods"] == before["duty_periods"]  # no duty added for an unchecked pilot
    with seeded.app_context():
        check = get_db().execute(
            "SELECT result, rule FROM compliance_checks WHERE assignment_id = ?", (jordan["id"],)
        ).fetchone()
    assert tuple(check) == ("unknown", None)
    [event] = audit(seeded, "ComplianceViolationDetected")
    assert (event["entity_id"], event["outcome"]) == (jordan["id"], "pending: check could not run")
    assert json.loads(event["new_value"])["check"] == "unknown"


def test_t7_retry_after_recovery_rechecks_the_pending_row(seeded, scheduler, monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr("app.crew.api.duty_history", lambda crew_id, **kwargs: None)
        assert assign(scheduler, CASEY).status_code == 503
    [pending] = assignments(seeded)
    assert pending["status"] == "pending"

    assert assign(scheduler, CASEY).status_code == 302  # the Retry check button posts this
    [after] = assignments(seeded)
    assert (after["id"], after["status"], after["approved_by"]) == (pending["id"], "approved", SCHEDULER)
    assert after["version"] == pending["version"] + 1


def test_t7_error_inside_the_check_is_unknown_not_a_500(seeded, scheduler, monkeypatch):
    assert assign(scheduler, MORGAN).status_code == 302

    def boom(*args, **kwargs):
        raise RuntimeError("Synthetic compliance check failure")

    monkeypatch.setattr("app.compliance.api.check", boom)
    response = assign(scheduler, JORDAN)
    assert response.status_code == 503
    assert b"Traceback" not in response.data and b"Synthetic" not in response.data
    assert [(r["crew_id"], r["status"]) for r in assignments(seeded)] == [
        (MORGAN, "approved"), (JORDAN, "pending")]


def test_t7_check_error_blocks_override_and_logs_it(seeded, scheduler, monkeypatch):
    assert assign(scheduler, CASEY).status_code == 302
    [row] = assignments(seeded)

    def boom(crew_id, **kwargs):
        raise RuntimeError("Synthetic duty history failure")

    monkeypatch.setattr("app.crew.api.duty_history", boom)
    response = override(scheduler, row["id"], CASEY, "Recheck", row["version"])
    assert response.status_code == 503
    assert b"unchanged" in response.data
    assert b"Traceback" not in response.data
    assert assignments(seeded) == [row]
    [event] = audit(seeded, "OverrideBlocked")
    assert event["outcome"] == "blocked: check could not run"


# --- T4: invalid input ------------------------------------------------------


@pytest.mark.parametrize("crew_id", [999, "abc", "", -1, 1 << 64])
def test_t4_unknown_or_invalid_crew_id_is_rejected(seeded, scheduler, crew_id):
    before = snapshot(seeded)
    response = assign(scheduler, crew_id)
    assert response.status_code == 400
    assert b"Choose a pilot" in response.data
    assert snapshot(seeded) == before


def test_t4_unknown_flight_and_assignment_get_404(seeded, scheduler):
    tok = token(scheduler)
    assert scheduler.get("/crew/flights/999").status_code == 404
    assert scheduler.post("/crew/flights/999/assignments",
                          data={"csrf_token": tok, "crew_id": CASEY}).status_code == 404
    assert scheduler.post("/crew/assignments/999/override",
                          data={"csrf_token": tok, "crew_id": CASEY, "reason": "x", "version": 1}).status_code == 404


def test_t4_wrong_role_replacement_is_rejected(seeded, scheduler):
    row = blocked_jordan(seeded, scheduler)
    before = snapshot(seeded)
    response = override(scheduler, row["id"], MORGAN, "Use the captain", row["version"])
    assert response.status_code == 400
    assert b"Choose a first officer" in response.data
    assert snapshot(seeded) == before


# --- T6: authorization -------------------------------------------------------


def test_t6_dispatcher_cannot_override_and_nothing_changes(seeded, client):
    sign_in(client, "sam.sched@example.test")
    row = blocked_jordan(seeded, client)
    client.post("/logout", data={"csrf_token": token(client)})

    sign_in(client, "dana.ops@example.test")
    tok = csrf_from(client.get("/dispatch/flights"))
    before = snapshot(seeded)
    response = client.post(
        f"/crew/assignments/{row['id']}/override",
        data={"csrf_token": tok, "crew_id": CASEY, "reason": "Dispatcher attempt", "version": row["version"]},
    )
    assert response.status_code == 403
    assert snapshot(seeded) == before


def test_t6_passenger_gets_403_on_scheduler_pages(seeded, client):
    sign_in(client, "pat.rivera@example.test")
    tok = csrf_from(client.get("/passenger/"))
    assert client.get("/crew/").status_code == 403
    assert client.get(f"/crew/flights/{SC205}").status_code == 403
    assert client.post(f"/crew/flights/{SC205}/assignments",
                       data={"csrf_token": tok, "crew_id": CASEY}).status_code == 403


def test_crew_forms_require_csrf(seeded, scheduler):
    assert scheduler.post(f"/crew/flights/{SC205}/assignments", data={"crew_id": CASEY}).status_code == 400
    assert assignments(seeded) == []


# --- Suggested compliant replacement (REQ-CM-001, demo step 6) --------------


def suggestion_names(response):
    page = response.get_data(as_text=True)
    return [name for name in ("Jordan Lee", "Casey Vale", "Morgan Lane") if f"Replace with {name}" in page]


def test_blocked_assignment_suggests_only_compliant_pilots_of_the_same_role(seeded, scheduler):
    blocked_jordan(seeded, scheduler)
    before = snapshot(seeded)
    page = scheduler.get(f"/crew/flights/{SC205}")
    assert b"Suggested compliant first officer" in page.data
    assert suggestion_names(page) == ["Casey Vale"]
    assert snapshot(seeded) == before  # suggesting writes nothing


def test_a_pilot_who_fails_the_check_is_not_suggested(seeded, scheduler):
    blocked_jordan(seeded, scheduler)
    with seeded.app_context():
        with events.transaction() as conn:
            flight = conn.execute("SELECT sched_dep, sched_arr FROM flights WHERE id = ?", (SC205,)).fetchone()
            conn.execute(
                "INSERT INTO duty_periods (crew_id, duty_start, duty_end, source) VALUES (?, ?, ?, ?)",
                (CASEY, flight["sched_dep"], flight["sched_arr"], "test"),
            )
    page = scheduler.get(f"/crew/flights/{SC205}")
    assert suggestion_names(page) == []
    assert b"No other first officer passes the check right now" in page.data


def test_unknown_check_is_never_suggested(seeded, scheduler, monkeypatch):
    blocked_jordan(seeded, scheduler)
    monkeypatch.setattr("app.crew.api.duty_history", lambda crew_id, **kwargs: None)
    page = scheduler.get(f"/crew/flights/{SC205}")
    assert page.status_code == 200
    assert suggestion_names(page) == []


def test_no_suggestion_once_the_role_is_filled(seeded, scheduler):
    blocked_jordan(seeded, scheduler)
    assert assign(scheduler, CASEY).status_code == 302
    assert suggestion_names(scheduler.get(f"/crew/flights/{SC205}")) == []


def test_demo_step_6_end_to_end(seeded, scheduler):
    """Assign Jordan (blocked), override without and with a reason, then pick the suggestion."""
    response = assign(scheduler, JORDAN)
    assert response.status_code == 409 and compliance.RULE_REST.encode() in response.data
    [row] = assignments(seeded)

    assert override(scheduler, row["id"], JORDAN, "", row["version"]).status_code == 400
    assert override(scheduler, row["id"], JORDAN, "Crew shortage", row["version"]).status_code == 409

    page = scheduler.get(f"/crew/flights/{SC205}")
    assert suggestion_names(page) == ["Casey Vale"]
    picked = override(scheduler, row["id"], CASEY, "Use the suggested rested pilot", row["version"])
    assert picked.status_code == 302

    [after] = assignments(seeded)
    assert (after["crew_id"], after["status"]) == (CASEY, "approved")
    with seeded.app_context():
        steps = [tuple(r) for r in get_db().execute(
            "SELECT type, outcome FROM event_history WHERE entity = 'crew_assignment' ORDER BY id")]
    assert steps == [
        ("ComplianceViolationDetected", f"blocked: {compliance.RULE_REST}"),
        ("OverrideBlocked", f"blocked: {compliance.RULE_REST}"),
        ("OverrideApplied", "approved"),
    ]
    audit_page = scheduler.get("/audit/").get_data(as_text=True)
    for event_type in ("ComplianceViolationDetected", "OverrideBlocked", "OverrideApplied"):
        assert event_type in audit_page
