"""Acceptance and restart checks on the combined dispatcher/passenger app."""
import json
import subprocess
import sys
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch

from app import create_app, events
from app.db import get_db, init_db
from app.seed import seed_data


class Page(HTMLParser):
    def __init__(self, response):
        super().__init__()
        assert response.status_code == 200
        self.forms = {}
        self.links = []
        self.action = None
        self.text = response.get_data(as_text=True)
        self.feed(self.text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "form":
            self.action = attrs["action"]
            self.forms[self.action] = {}
        elif tag == "input" and self.action and "name" in attrs:
            self.forms[self.action][attrs["name"]] = attrs.get("value", "")
        elif tag == "a":
            self.links.append(attrs["href"])

    def handle_endtag(self, tag):
        if tag == "form":
            self.action = None

    def submit(self, client, action, **values):
        fields = self.forms[action].copy()
        assert values.keys() <= fields.keys()
        fields.update(values)
        return Page(client.post(action, data=fields, follow_redirects=True))


def login(client, name):
    form = Page(client.get("/login"))
    return form.submit(client, "/login", email=name + "@example.test", password="SkyConnect-demo")


@patch("app.dispatch.api.datetime", wraps=datetime)
def exercise(database, flight_clock):
    start = datetime(2026, 12, 5, 13, tzinfo=UTC)
    flight_clock.now.return_value = start
    app = create_app({"DATABASE": database, "DEV_LOGIN": False})
    with app.app_context():
        init_db(lambda db: seed_data(db, schedule_day=start.date()))
        # T5 writes the real assignment table and bus directly; tests/test_crew_restart.py covers the scheduler routes.
        with events.transaction() as db:
            assignment = db.execute(
                "INSERT INTO crew_assignments (crew_id, flight_id, assigned_role, assignment_start, "
                "assignment_end, status) SELECT ?, id, ?, sched_dep, sched_arr, ? FROM flights WHERE id = ?",
                (2, "first_officer", "approved", 205),
            )
            events.publish("CrewAssignmentApproved", entity="assignment", entity_id=assignment.lastrowid,
                           actor_user_id=9003)

    dispatcher = app.test_client()
    dashboard = login(dispatcher, "dana.ops")
    assert "SC101" in dashboard.text
    updated = dashboard.submit(dispatcher, "/dispatch/flights/101/delay", minutes="180", reason="Demo weather")
    assert "At risk" in updated.text
    for name, booking in (("ari.vale", 2), ("pat.rivera", 1)):
        client = app.test_client()
        inbox = login(client, name)
        assert "180 minutes" in inbox.text
        path = f"/passenger/bookings/{booking}/alternatives"
        assert path in inbox.links
        if booking == 1:
            choices = Page(client.get(path))
            assert "SC105" in choices.text
            receipt = choices.submit(client, "/passenger/bookings/1/rebook")
            assert "Booking 1 was rebooked onto SC105." in receipt.text
    return snapshot(database)


def snapshot(database):
    app = create_app({"DATABASE": database, "DEV_LOGIN": False})
    with app.app_context():
        db = get_db()
        def rows(sql):
            return [list(row) for row in db.execute(sql)]
        result = {
            "assignments": rows("SELECT id, crew_id, flight_id, status FROM crew_assignments ORDER BY id"),
            "bookings": rows("SELECT id, flight_id, status, version FROM bookings ORDER BY id"),
            "seats": rows("SELECT seats_available FROM flights WHERE id IN (101,105) ORDER BY id"),
            "notices": rows("SELECT user_id, flight_id FROM notifications ORDER BY user_id"),
            "requests": rows("SELECT booking_id, from_flight_id, to_flight_id, status FROM rebooking_requests"),
            "audit": rows("SELECT * FROM event_history ORDER BY id"),
        }
        assert rows("SELECT type, entity_id, actor_user_id FROM event_history WHERE type IN "
                    "('CrewAssignmentApproved','FlightDelayed','RebookingConfirmed') ORDER BY id") == [
            ["CrewAssignmentApproved", 1, 9003], ["FlightDelayed", 101, 9002], ["RebookingConfirmed", 1, 9001]]
        assert rows("SELECT count(*) FROM event_history WHERE type = 'PassengerNotified'") == [[2]]
        return result


def test_t3_forms_and_t5_process_restart(tmp_path):
    database = str(tmp_path / "handoff.sqlite")

    def run(phase):
        # Each child starts a fresh interpreter. Only the first child seeds the file.
        worker = (
            "import json, runpy, sys; "
            "functions = runpy.run_path(sys.argv[1]); "
            "print(json.dumps(functions[sys.argv[2]](sys.argv[3])))"
        )
        command = [sys.executable, "-c", worker, str(Path(__file__).resolve()), phase, database]
        return json.loads(subprocess.check_output(command, text=True))

    before = run("exercise")
    after = run("snapshot")
    assert before == after
    assert after["assignments"] == [[1, 2, 205, "approved"]]
    assert after["bookings"] == [[1, 105, "rebooked", 2], [2, 101, "confirmed", 1]]
    assert after["seats"] == [[39], [39]]
    assert after["notices"] == [[9001, 101], [9004, 101]]
    assert after["requests"] == [[1, 101, 105, "confirmed"]]
