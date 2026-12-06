"""ensure-demo-data keeps the demo playable at any hour without wiping a demo in progress."""
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest

from app import create_app, events
from app.compliance import api as compliance
from app.db import get_db, init_db
from app.dispatch.api import record_delay
from app.seed import demo_anchor

# Late in the UTC day (5:30 pm Eastern): the seeded flights run past UTC midnight.
NOW = datetime(2026, 12, 5, 22, 30, tzinfo=UTC)


@pytest.fixture
def clock(monkeypatch):
    """Fix "now" for the demo check and for dispatch (listing, alternatives, delays)."""
    monkeypatch.setattr("app.demo._now", lambda: NOW)
    with patch("app.dispatch.api.datetime", wraps=datetime) as dispatch_clock:
        dispatch_clock.now.return_value = NOW
        yield NOW


@pytest.fixture
def blank_app(tmp_path):
    """An app whose database file doesn't exist yet."""
    return create_app(
        {"TESTING": True, "SECRET_KEY": "test-only", "DATABASE": str(tmp_path / "demo.sqlite"),
         "DEV_LOGIN": False}
    )


def run_ensure(app):
    result = app.test_cli_runner().invoke(args=["ensure-demo-data"])
    assert result.exit_code == 0, result.output
    return result.output


def departures(app):
    with app.app_context():
        return {
            row[0]: datetime.fromisoformat(row[1])
            for row in get_db().execute("SELECT flight_number, sched_dep FROM flights")
        }


def add_marker_event(app):
    """Record a change, so we can tell whether the database was wiped."""
    with app.app_context():
        with events.transaction():
            events.publish("FlightDelayed", entity="flight", entity_id=101, reason="marker")


def marker_count(app):
    with app.app_context():
        return get_db().execute(
            "SELECT COUNT(*) FROM event_history WHERE reason = 'marker'"
        ).fetchone()[0]


def test_demo_anchor_puts_sc101_one_to_two_hours_ahead():
    for minute in (0, 30, 59):
        now = NOW.replace(minute=minute)
        sc101 = demo_anchor(now) + timedelta(hours=12)
        assert timedelta(hours=1) < sc101 - now <= timedelta(hours=2)


def test_seeds_when_there_is_no_database(blank_app, clock):
    assert "reset and seeded" in run_ensure(blank_app)
    flights = departures(blank_app)
    assert flights["SC101"] == datetime(2026, 12, 6, 0, tzinfo=UTC)
    assert flights["SC105"] - flights["SC101"] == timedelta(hours=2)


def test_untouched_demo_is_reseeded_ahead_of_now(blank_app, clock, monkeypatch):
    monkeypatch.setattr("app.demo._now", lambda: NOW - timedelta(hours=6))
    run_ensure(blank_app)  # seeded six hours earlier, nothing done since
    monkeypatch.setattr("app.demo._now", lambda: NOW)
    assert "reset and seeded" in run_ensure(blank_app)
    assert departures(blank_app)["SC101"] > NOW


def test_keeps_a_demo_in_progress(blank_app, clock):
    run_ensure(blank_app)
    add_marker_event(blank_app)
    before = departures(blank_app)
    assert "nothing was changed" in run_ensure(blank_app)
    assert marker_count(blank_app) == 1
    assert departures(blank_app) == before


def test_reseeds_a_demo_whose_flights_are_no_longer_listed(blank_app, clock):
    run_ensure(blank_app)
    add_marker_event(blank_app)
    with blank_app.app_context():
        with events.transaction() as conn:
            conn.execute(
                "UPDATE flights SET sched_dep = replace(sched_dep, substr(sched_dep, 1, 10), '2026-01-01'),"
                " sched_arr = replace(sched_arr, substr(sched_arr, 1, 10), '2026-01-01'),"
                " est_dep = replace(est_dep, substr(est_dep, 1, 10), '2026-01-01')"
            )

    assert "reset and seeded" in run_ensure(blank_app)
    assert all(departure > NOW for departure in departures(blank_app).values())
    assert marker_count(blank_app) == 0


def test_seeds_an_empty_schema(blank_app, clock):
    with blank_app.app_context():
        init_db()  # tables exist but hold no flights
    assert "reset and seeded" in run_ensure(blank_app)
    with blank_app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM users").fetchone()[0] == 4


def sign_in(client, email):
    page = client.get("/login").get_data(as_text=True)
    token = page.split('name="csrf_token" value="', 1)[1].split('"', 1)[0]
    response = client.post(
        "/login", data={"email": email, "password": "SkyConnect-demo", "csrf_token": token}
    )
    assert response.status_code == 302


def test_demo_plays_after_utc_midnight(blank_app, clock):
    """Demo steps 2, 3 and 6 still work when the seeded flights run past UTC midnight."""
    run_ensure(blank_app)

    client = blank_app.test_client()
    sign_in(client, "dana.ops@example.test")
    dispatch_page = client.get("/dispatch/").get_data(as_text=True)
    assert all(number in dispatch_page for number in ("SC101", "SC105", "SC205"))
    with blank_app.app_context():
        record_delay(101, 180, "Synthetic ATC hold", 9002)
    client = blank_app.test_client()

    sign_in(client, "pat.rivera@example.test")
    alternatives = client.get("/passenger/bookings/1/alternatives")
    assert alternatives.status_code == 200 and b"SC105" in alternatives.data
    client = blank_app.test_client()

    sign_in(client, "sam.sched@example.test")
    crew_page = client.get("/crew/").get_data(as_text=True)
    # Listed by the departure shown: delayed SC101 (03:00) after SC105 (02:00).
    assert crew_page.index("SC105") < crew_page.index("SC101") < crew_page.index("SC205")
    with blank_app.app_context():
        flight = get_db().execute("SELECT sched_dep, sched_arr FROM flights WHERE id = 205").fetchone()
        start, end = map(datetime.fromisoformat, flight)
        assert compliance.check(1, start, end).rule == compliance.RULE_REST  # Jordan: 8 h rest
        assert compliance.check(2, start, end).passed  # Casey: 12 h rest
