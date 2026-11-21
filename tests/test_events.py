"""Event bus tests: a change and its event commit together, subscribers run after commit."""
import sqlite3

import pytest

from app import events
from app.db import get_db


def count_events():
    return get_db().execute("SELECT COUNT(*) FROM event_history").fetchone()[0]


def publish_delay(reason="weather"):
    return events.publish(
        "FlightDelayed", entity="flight", entity_id=101, actor_user_id=2,
        new_value={"delay_minutes": 180}, reason=reason,
    )


def test_publish_outside_transaction_is_refused(app):
    with app.app_context():
        with pytest.raises(RuntimeError, match="inside events.transaction"):
            publish_delay()
        assert count_events() == 0


def test_unknown_event_type_is_refused(app):
    with app.app_context():
        with pytest.raises(ValueError, match="Unknown event type"):
            with events.transaction():
                events.publish("FlightTeleported", entity="flight", entity_id=1)
        with pytest.raises(ValueError):
            events.subscribe("FlightTeleported", lambda e: None)


def test_event_is_stored_and_subscribers_run_only_after_commit(app):
    received = []
    events.subscribe("FlightDelayed", received.append, app=app)
    with app.app_context():
        with events.transaction():
            event = publish_delay()
            assert received == []  # not yet committed
        assert received == [event]
        row = get_db().execute("SELECT * FROM event_history").fetchone()
        assert row["event_id"] == event.event_id
        assert row["type"] == "FlightDelayed"
        assert row["reason"] == "weather"
        assert row["new_value"] == '{"delay_minutes": 180}'
        assert row["occurred_at"].endswith("+00:00")  # UTC


def test_failure_rolls_back_change_and_event_together(app):
    received = []
    events.subscribe("FlightDelayed", received.append, app=app)
    with app.app_context():
        with pytest.raises(RuntimeError, match="injected"):
            with events.transaction():
                publish_delay()
                raise RuntimeError("injected failure after the event write")
        assert count_events() == 0
        assert received == []


def test_nested_transaction_joins_the_outer_one(app):
    with app.app_context():
        with pytest.raises(RuntimeError):
            with events.transaction():
                with events.transaction():
                    publish_delay()
                raise RuntimeError("outer fails after inner finished")
        assert count_events() == 0


def test_failing_subscriber_does_not_undo_the_change(app):
    calls = []

    def broken(event):
        raise RuntimeError("subscriber bug")

    events.subscribe("FlightDelayed", broken, app=app)
    events.subscribe("FlightDelayed", calls.append, app=app)
    with app.app_context():
        with events.transaction():
            publish_delay()
        assert count_events() == 1
        assert len(calls) == 1  # later subscribers still run


def test_subscriber_can_publish_its_own_event(app):
    def notify(event):
        with events.transaction():
            events.publish("PassengerNotified", entity="booking", entity_id=7, new_value={"flight": event.entity_id})

    events.subscribe("FlightDelayed", notify, app=app)
    with app.app_context():
        with events.transaction():
            publish_delay()
        types = [r[0] for r in get_db().execute("SELECT type FROM event_history ORDER BY id")]
        assert types == ["FlightDelayed", "PassengerNotified"]


def test_event_history_is_insert_only(app):
    with app.app_context():
        with events.transaction():
            publish_delay()
        conn = get_db()
        with pytest.raises(sqlite3.DatabaseError, match="insert-only"):
            conn.execute("UPDATE event_history SET reason = 'edited'")
        conn.rollback()
        with pytest.raises(sqlite3.DatabaseError, match="insert-only"):
            conn.execute("DELETE FROM event_history")
        conn.rollback()
        assert count_events() == 1
