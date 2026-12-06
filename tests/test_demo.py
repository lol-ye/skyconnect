"""ensure-demo-data keeps the demo on today's UTC date without wiping today's work."""
from datetime import UTC, datetime

import pytest

from app import create_app, events
from app.db import get_db, init_db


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


def flight_dates(app):
    with app.app_context():
        return {
            datetime.fromisoformat(row[0]).astimezone(UTC).date()
            for row in get_db().execute("SELECT sched_dep FROM flights")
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


def test_seeds_when_there_is_no_database(blank_app):
    assert "reset and seeded" in run_ensure(blank_app)
    assert flight_dates(blank_app) == {datetime.now(UTC).date()}


def test_keeps_todays_data_untouched(blank_app):
    run_ensure(blank_app)
    add_marker_event(blank_app)
    assert "nothing was changed" in run_ensure(blank_app)
    assert marker_count(blank_app) == 1


def test_reseeds_a_database_from_an_earlier_day(blank_app):
    run_ensure(blank_app)
    add_marker_event(blank_app)
    with blank_app.app_context():
        with events.transaction() as conn:
            conn.execute(
                "UPDATE flights SET sched_dep = replace(sched_dep, substr(sched_dep, 1, 10), '2026-01-01'),"
                " sched_arr = replace(sched_arr, substr(sched_arr, 1, 10), '2026-01-01'),"
                " est_dep = replace(est_dep, substr(est_dep, 1, 10), '2026-01-01')"
            )
    assert flight_dates(blank_app) == {datetime(2026, 1, 1).date()}

    assert "reset and seeded" in run_ensure(blank_app)
    assert flight_dates(blank_app) == {datetime.now(UTC).date()}
    assert marker_count(blank_app) == 0


def test_seeds_an_empty_schema(blank_app):
    with blank_app.app_context():
        init_db()  # tables exist but hold no flights
    assert "reset and seeded" in run_ensure(blank_app)
    with blank_app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM users").fetchone()[0] == 4
