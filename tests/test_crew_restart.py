"""T5 and demo step 7: the crew workflow survives a process restart."""

import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

from app import create_app, events
from app.compliance.api import RULE_REST
from app.db import get_db, init_db
from app.seed import seed_data

FLIGHT_PAGE = "/crew/flights/205"
JORDAN, CASEY = 1, 2
CREW_EVENTS = ("ComplianceViolationDetected", "OverrideBlocked", "OverrideApplied")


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


def sign_in(client):
    form = client.get("/login")
    assert form.status_code == 200
    response = client.post("/login", data={
        "email": "sam.sched@example.test",
        "password": "SkyConnect-demo",
        "csrf_token": csrf_from(form),
    })
    assert response.status_code == 302
    assert response.location == "/crew/"


def snapshot(app):
    with app.app_context():
        db = get_db()
        return {
            "crew_assignments": [dict(row) for row in db.execute("SELECT * FROM crew_assignments ORDER BY id")],
            "duty_periods": [dict(row) for row in db.execute("SELECT * FROM duty_periods ORDER BY id")],
            "compliance_checks": [dict(row) for row in db.execute("SELECT * FROM compliance_checks ORDER BY id")],
            "event_history": [dict(row) for row in db.execute("SELECT * FROM event_history ORDER BY id")],
        }


def exercise(database):
    app = create_app({"DATABASE": database, "DEV_LOGIN": False, "TESTING": True})
    with app.app_context():
        init_db()
        with events.transaction() as conn:
            seed_data(conn)

    scheduler = app.test_client()
    sign_in(scheduler)
    flight = scheduler.get(FLIGHT_PAGE)
    assert flight.status_code == 200
    blocked = scheduler.post(f"{FLIGHT_PAGE}/assignments", data={
        "csrf_token": csrf_from(flight), "crew_id": JORDAN,
    })
    assert blocked.status_code == 409
    assert f"Jordan Lee breaks the simplified Part 117 {RULE_REST}" in blocked.get_data(as_text=True)

    with app.app_context():
        [assignment] = get_db().execute(
            "SELECT id, version FROM crew_assignments WHERE flight_id = ? AND crew_id = ?",
            (205, JORDAN),
        )
    override_url = f"/crew/assignments/{assignment['id']}/override"
    denied = scheduler.post(override_url, data={
        "csrf_token": csrf_from(blocked), "version": assignment["version"],
        "crew_id": JORDAN, "reason": "Crew shortage",
    })
    assert denied.status_code == 409
    assert f"Override blocked: Jordan Lee breaks the simplified Part 117 {RULE_REST}" in denied.get_data(as_text=True)

    approved = scheduler.post(override_url, data={
        "csrf_token": csrf_from(denied), "version": assignment["version"],
        "crew_id": CASEY, "reason": "Replace with rested pilot",
    })
    assert approved.status_code == 302
    assert approved.location == FLIGHT_PAGE
    return snapshot(app)


def after_restart(database):
    app = create_app({"DATABASE": database, "DEV_LOGIN": False, "TESTING": True})
    persisted = snapshot(app)

    scheduler = app.test_client()
    sign_in(scheduler)
    flight = scheduler.get(FLIGHT_PAGE)
    assert flight.status_code == 200
    page = flight.get_data(as_text=True)
    assert "Crew for SC205" in page
    assert re.search(
        r'<th scope="row">Casey Vale</th>\s*<td>First officer</td>\s*<td>\s*Approved\s*</td>', page
    ), "Casey Vale should appear as approved in the assignments table"

    audit = scheduler.get("/audit/")
    assert audit.status_code == 200
    audit_page = audit.get_data(as_text=True)
    for event_type in CREW_EVENTS:
        assert f"<td>{event_type}</td>" in audit_page
    return persisted


def test_t5_demo_step_7_crew_workflow_survives_process_restart(tmp_path):
    database = tmp_path / "crew.sqlite"
    test_file = Path(__file__).resolve()
    # Each phase gets a fresh interpreter and shares only the SQLite file.
    worker = (
        "import json, runpy, sys; "
        "functions = runpy.run_path(sys.argv[1]); "
        "print(json.dumps(functions[sys.argv[2]](sys.argv[3])))"
    )

    def run(phase):
        result = subprocess.run(
            [sys.executable, "-c", worker, str(test_file), phase, str(database)],
            cwd=test_file.parents[1], capture_output=True, text=True, timeout=30,
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    before = run("exercise")
    after = run("after_restart")
    assert after == before

    [assignment] = after["crew_assignments"]
    assert (assignment["flight_id"], assignment["crew_id"], assignment["status"]) == (205, CASEY, "approved")
    duty_source = f"assignment:{assignment['id']}"
    assert [row["crew_id"] for row in after["duty_periods"] if row["source"] == duty_source] == [CASEY]
    assert [(row["crew_id"], row["result"], row["rule"]) for row in after["compliance_checks"]] == [
        (JORDAN, "fail", RULE_REST), (JORDAN, "fail", RULE_REST), (CASEY, "pass", None),
    ]
    assert [row["type"] for row in after["event_history"] if row["entity"] == "crew_assignment"] == list(CREW_EVENTS)
