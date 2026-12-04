from datetime import UTC, datetime, timedelta
import json
import sqlite3
from html.parser import HTMLParser

import pytest

from app import events
from app.db import get_db
from app.dispatch.api import reservation_rebook
from app.seed import seed_data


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


def sign_in(client, email, password="SkyConnect-demo"):
    token = csrf_from(client.get("/login"))
    return client.post("/login", data={"email": email, "password": password, "csrf_token": token})


@pytest.fixture
def seeded(app):
    with app.app_context():
        with events.transaction() as conn:
            seed_data(conn)
    return app


@pytest.mark.parametrize(
    "email,role,home",
    [
        ("pat.rivera@example.test", "passenger", "/passenger/"),
        (" DANA.OPS@example.test ", "dispatcher", "/dispatch/"),
        ("sam.sched@example.test", "scheduler", "/crew/"),
    ],
)
def test_t1_login_and_logout(seeded, client, email, role, home):
    response = sign_in(client, email)
    assert response.status_code == 302
    assert response.location == home
    with client.session_transaction() as session:
        assert session["role"] == role
    token = csrf_from(client.get(home))
    assert client.post("/logout", data={"csrf_token": token}).location == "/login"
    assert client.get(home).location == "/login"


def test_t2_five_failures_lock_the_account_and_expiry_restores_access(seeded, client):
    email = "pat.rivera@example.test"
    unknown = sign_in(client, "unknown@example.test", "wrong")
    assert unknown.status_code == 401
    assert b"Email or password is incorrect." in unknown.data

    for _ in range(5):
        denied = sign_in(client, email, "wrong")
        assert denied.status_code == 401
        assert b"Email or password is incorrect." in denied.data
    assert sign_in(client, email).status_code == 401

    with seeded.app_context():
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        assert user["failed_logins"] == 5
        assert timedelta(minutes=14) < datetime.fromisoformat(user["locked_until"]) - datetime.now(UTC)
        assert user["password_hash"] != "SkyConnect-demo"
        failures = conn.execute("SELECT COUNT(*) FROM event_history WHERE type = ?", ("LoginFailed",))
        assert failures.fetchone()[0] == 7
        with events.transaction():
            conn.execute(
                "UPDATE users SET locked_until = ? WHERE id = ?",
                ((datetime.now(UTC) - timedelta(minutes=1)).isoformat(), user["id"]),
            )

    assert sign_in(client, email).location == "/passenger/"
    with seeded.app_context():
        user = get_db().execute("SELECT failed_logins, locked_until FROM users WHERE email = ?", (email,))
        assert tuple(user.fetchone()) == (0, None)


def test_t6_login_and_dispatch_reject_missing_csrf(seeded, client):
    assert client.post("/login", data={"email": "dana.ops@example.test", "password": "SkyConnect-demo"}).status_code == 400
    assert sign_in(client, "dana.ops@example.test").status_code == 302
    assert client.post("/dispatch/flights/101/delay", data={"minutes": 180, "reason": "Weather"}).status_code == 400


def test_t6_passengers_cannot_post_dispatch_changes(seeded, client):
    assert sign_in(client, "pat.rivera@example.test").status_code == 302
    token = csrf_from(client.get("/passenger/"))
    delay = client.post("/dispatch/flights/101/delay", data={"csrf_token": token, "minutes": 180})
    outage = client.post("/dispatch/reservation-outage", data={"csrf_token": token, "state": "on"})
    assert delay.status_code == outage.status_code == 403
    with seeded.app_context():
        assert get_db().execute("SELECT status FROM flights WHERE id = ?", (101,)).fetchone()[0] == "scheduled"
        assert reservation_rebook(1, 105, "req-1") == "confirmed"


def test_t4_invalid_delays_leave_the_schedule_and_audit_unchanged(seeded, client):
    assert sign_in(client, "dana.ops@example.test").status_code == 302
    token = csrf_from(client.get("/dispatch/flights"))
    for flight_id, minutes, reason, expected in [
        (101, -30, "Weather", 400),
        (101, "3.5", "Weather", 400),
        (101, 10**10, "Weather", 400),
        (101, 180, " ", 400),
        (999, 180, "Weather", 404),
        (1 << 63, 180, "Weather", 404),
    ]:
        response = client.post(
            f"/dispatch/flights/{flight_id}/delay",
            data={"csrf_token": token, "minutes": minutes, "reason": reason},
        )
        assert response.status_code == expected
    with seeded.app_context():
        with events.transaction() as conn:
            conn.execute(
                "UPDATE flights SET sched_dep = ?, sched_arr = ? WHERE id = ?",
                ("2000-01-01T12:00:00+00:00", "2000-01-01T14:00:00+00:00", 101),
            )

    past = client.post(
        "/dispatch/flights/101/delay",
        data={"csrf_token": token, "minutes": 180, "reason": "Weather"},
    )
    assert past.status_code == 400
    with seeded.app_context():
        conn = get_db()
        assert conn.execute("SELECT status FROM flights WHERE id = ?", (101,)).fetchone()[0] == "scheduled"
        assert conn.execute("SELECT COUNT(*) FROM event_history").fetchone()[0] == 0


def test_dispatch_delay_is_persisted_and_published_once(seeded, client):
    assert sign_in(client, "dana.ops@example.test").status_code == 302
    received = []
    events.subscribe("FlightDelayed", received.append, app=seeded)
    token = csrf_from(client.get("/dispatch/flights"))
    data = {"csrf_token": token, "minutes": 180, "reason": "Weather", "version": 1, "actor_user_id": 9001}
    assert client.post("/dispatch/flights/101/delay", data=data).status_code == 302
    assert client.post("/dispatch/flights/101/delay", data=data).status_code == 409
    assert b"At risk" in client.get("/dispatch/flights").data

    assert len(received) == 1
    event = received[0]
    assert (event.entity_id, event.actor_user_id, event.reason) == (101, 9002, "Weather")
    assert event.new_value["delay_minutes"] == 180
    with seeded.app_context():
        conn = get_db()
        flight = conn.execute("SELECT * FROM flights WHERE id = ?", (101,)).fetchone()
        assert flight["status"] == "delayed"
        assert datetime.fromisoformat(flight["est_dep"]) - datetime.fromisoformat(flight["sched_dep"]) == timedelta(hours=3)
        row = conn.execute("SELECT event_id FROM event_history WHERE type = ?", ("FlightDelayed",)).fetchone()
        assert row["event_id"] == event.event_id


def test_t7_provider_outage_and_recovery(seeded, client):
    assert sign_in(client, "dana.ops@example.test").status_code == 302
    token = csrf_from(client.get("/dispatch/flights"))
    with seeded.app_context():
        conn = get_db()
        before_bookings = [tuple(row) for row in conn.execute("SELECT * FROM bookings ORDER BY id")]
        before_seats = [tuple(row) for row in conn.execute("SELECT id, seats_available, version FROM flights ORDER BY id")]
    for state, expected in [("on", "unavailable"), ("off", "confirmed")]:
        response = client.post("/dispatch/reservation-outage", data={"csrf_token": token, "state": state})
        assert response.status_code == 302
        with seeded.app_context():
            assert reservation_rebook(1, 105, "req-1") == expected
            booking = get_db().execute("SELECT flight_id FROM bookings WHERE id = ?", (1,)).fetchone()
            assert booking["flight_id"] == 101
            assert [tuple(row) for row in get_db().execute("SELECT * FROM bookings ORDER BY id")] == before_bookings
            assert [tuple(row) for row in get_db().execute("SELECT id, seats_available, version FROM flights ORDER BY id")] == before_seats


def test_t3_delay_contract_survives_new_app_connection(seeded, client):
    """Verify the real dispatcher path and durable payload for Nicholas's subscriber."""
    from app import create_app

    assert sign_in(client, "dana.ops@example.test").location == "/dispatch/"
    token = csrf_from(client.get("/dispatch/flights"))
    assert client.post(
        "/dispatch/flights/101/delay",
        data={"csrf_token": token, "minutes": 180, "reason": "Synthetic weather", "version": 1},
    ).status_code == 302

    restarted = create_app({
        "TESTING": True, "SECRET_KEY": "restart-test-only",
        "DATABASE": seeded.config["DATABASE"], "DEV_LOGIN": False,
    })
    with restarted.app_context():
        flight = get_db().execute("SELECT * FROM flights WHERE id = ?", (101,)).fetchone()
        rows = get_db().execute("SELECT * FROM event_history WHERE type = ?", ("FlightDelayed",)).fetchall()
        assert len(rows) == 1
        event = rows[0]
        assert (event["entity"], event["entity_id"], event["actor_user_id"]) == ("flight", 101, 9002)
        assert event["reason"] == "Synthetic weather"
        assert datetime.fromisoformat(event["occurred_at"]).utcoffset() == timedelta(0)
        assert flight["status"] == "delayed" and flight["version"] == 2
        assert json.loads(event["new_value"]) == {
            "flight_number": "SC101", "est_dep": flight["est_dep"],
            "status": "delayed", "delay_minutes": 180,
        }
        old = json.loads(event["old_value"])
        assert old == {"est_dep": flight["sched_dep"], "status": "scheduled"}
        assert datetime.fromisoformat(flight["est_dep"]) - datetime.fromisoformat(flight["sched_dep"]) == timedelta(hours=3)


def test_t5_delay_and_audit_roll_back_together(seeded, client, monkeypatch):
    from app.dispatch import api

    assert sign_in(client, "dana.ops@example.test").status_code == 302
    token = csrf_from(client.get("/dispatch/flights"))
    received = []
    events.subscribe("FlightDelayed", received.append, app=seeded)
    publish = events.publish

    def fail_audit(*args, **kwargs):
        raise sqlite3.OperationalError("injected audit insert failure")

    data = {"csrf_token": token, "minutes": 180, "reason": "Synthetic weather", "version": 1}
    with monkeypatch.context() as patch:
        patch.setattr(api.events, "publish", fail_audit)
        with pytest.raises(sqlite3.OperationalError, match="injected audit"):
            client.post("/dispatch/flights/101/delay", data=data)
    assert events.publish is publish
    with seeded.app_context():
        conn = get_db()
        row = conn.execute("SELECT status, est_dep, sched_dep, version FROM flights WHERE id = ?", (101,)).fetchone()
        assert row["status"] == "scheduled" and row["est_dep"] == row["sched_dep"] and row["version"] == 1
        assert conn.execute("SELECT COUNT(*) FROM event_history").fetchone()[0] == 0
    assert received == []
    assert client.post("/dispatch/flights/101/delay", data=data).status_code == 302
    assert len(received) == 1
