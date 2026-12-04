"""T3 notification delivery and T6 inbox isolation with a simulated dispatcher."""
import pytest

from app import events
from app.db import get_db, init_db
from app.seed import seed_data


def test_sc101_delay_reaches_only_booked_passengers(app, client, login_as):
    with app.app_context():
        init_db(seed_data)
        with events.transaction() as conn:
            # Move Ari to SC105 so this seeded passenger has no booking on SC101.
            conn.execute("UPDATE bookings SET flight_id = ? WHERE user_id = ?", (105, 9004))
            # Two active booking rows for Pat still produce a single inbox notice.
            conn.execute("INSERT INTO bookings (user_id, flight_id) VALUES (?, ?)", (9001, 101))
            events.publish(
                "FlightDelayed", entity="flight", entity_id=101, actor_user_id=9002,
                new_value={"delay_minutes": 180},
            )
            assert conn.execute("SELECT count(*) FROM notifications").fetchone()[0] == 0

        notices = get_db().execute("SELECT user_id, flight_id FROM notifications").fetchall()
        assert [tuple(row) for row in notices] == [(9001, 101)]
        assert conn.execute("SELECT count(*) FROM event_history WHERE type = ?", ("PassengerNotified",)).fetchone()[0] == 1

    login_as("passenger", 9001)
    for path in ["/passenger/", "/passenger/inbox"]:
        response = client.get(path)
        assert response.status_code == 200
        assert b"reference 101" in response.data and b"180 minutes" in response.data
    login_as("passenger", 9004)
    response = client.get("/passenger/inbox?user_id=9001")
    assert b"You have no flight notifications." in response.data
    assert b"180 minutes" not in response.data


def test_delay_fanout_and_rollback(app):
    with app.app_context():
        init_db(seed_data)
        with pytest.raises(ValueError):
            with events.transaction():
                events.publish("FlightDelayed", entity="flight", entity_id=101)
                raise ValueError("rolled back")
        db = get_db()
        assert db.execute("SELECT count(*) FROM notifications").fetchone()[0] == 0
        with events.transaction():
            events.publish("FlightDelayed", entity="flight", entity_id=101)
        rows = db.execute("SELECT user_id FROM notifications ORDER BY user_id").fetchall()
        assert [row[0] for row in rows] == [9001, 9004]
        with events.transaction():
            db.execute("UPDATE bookings SET status = ? WHERE user_id = ?", ("cancelled", 9004))
            events.publish("FlightDelayed", entity="flight", entity_id=101)
        rows = db.execute("SELECT user_id FROM notifications ORDER BY id").fetchall()
        assert [row[0] for row in rows].count(9004) == 1
        assert [row[0] for row in rows].count(9001) == 2


def test_inbox_requires_signed_in_passenger(client, login_as):
    response = client.get("/passenger/inbox")
    assert response.status_code == 302 and response.location.endswith("/login")
    login_as("dispatcher", 9002)
    assert client.get("/passenger/inbox").status_code == 403
