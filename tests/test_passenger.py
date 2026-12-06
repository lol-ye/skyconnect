"""T3 passenger workflows and T6 access control with a simulated dispatcher."""
import re
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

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
                new_value={"flight_number": "SC101", "delay_minutes": 180},
            )
            assert conn.execute("SELECT count(*) FROM notifications").fetchone()[0] == 0

        notices = get_db().execute("SELECT user_id, flight_id FROM notifications").fetchall()
        assert [tuple(row) for row in notices] == [(9001, 101)]
        assert conn.execute("SELECT count(*) FROM event_history WHERE type = ?", ("PassengerNotified",)).fetchone()[0] == 1

    login_as("passenger", 9001)
    for path in ["/passenger/", "/passenger/inbox"]:
        response = client.get(path)
        assert response.status_code == 200
        assert b"Your flight SC101 has been delayed by 180 minutes." in response.data
        assert b"reference" not in response.data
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
        # Without a flight number in the event, the notice falls back to the id.
        assert db.execute("SELECT message FROM notifications LIMIT 1").fetchone()[0] == (
            "Your flight (reference 101) has been delayed.")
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


@pytest.fixture
def flight_clock():
    # Match the seed and dispatch clocks without freezing session or audit timestamps.
    with patch("app.dispatch.api.datetime", wraps=datetime) as clock:
        clock.now.return_value = datetime(2026, 12, 5, 13, tzinfo=UTC)
        yield clock


@pytest.fixture
def sc101_delay(app, flight_clock):
    with app.app_context():
        init_db(lambda db: seed_data(db, schedule_day=flight_clock.now(UTC).date()))
        with events.transaction() as conn:
            conn.execute(
                "UPDATE flights SET status = 'delayed', est_dep = replace(sched_dep, 'T12:', 'T15:') "
                "WHERE id = ?", (101,),
            )
            events.publish("FlightDelayed", entity="flight", entity_id=101, actor_user_id=9002,
                           new_value={"delay_minutes": 180})


def test_t3_view_alternatives_from_notice_is_read_only(app, client, login_as, sc101_delay):
    def state():
        with app.app_context():
            return list(get_db().iterdump())

    before = state()
    login_as("passenger", 9001)
    inbox = client.get("/passenger/inbox").get_data(as_text=True)
    [url] = re.findall(r'href="(/passenger/bookings/\d+/alternatives)"', inbox)
    assert url == "/passenger/bookings/1/alternatives"
    response = client.get(url)
    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "<td>SC105</td>" in page and "<td>40</td>" in page
    assert "14:00</time>" in page and "Departure (UTC)" in page
    assert "<td>SC101</td>" not in page and "<td>SC205</td>" not in page
    assert before == state()
    with app.app_context():
        row = get_db().execute(
            "SELECT b.status, f.flight_number, f.seats_available FROM bookings b "
            "JOIN flights f ON f.id = b.flight_id WHERE b.id = ? AND b.user_id = ?", (1, 9001),
        ).fetchone()
        assert tuple(row) == ("confirmed", "SC101", 38)


@pytest.mark.parametrize("change", [
    {"seats_available": 0}, {"status": "cancelled"}, {"status": "delayed"},
    {"hour": "11"}, {"origin": "ATL"}, {"destination": "MIA"},
])
def test_t3_no_eligible_alternatives(app, client, login_as, sc101_delay, change):
    with app.app_context(), events.transaction() as conn:
        conn.execute(
            "UPDATE flights SET seats_available = ?, status = ?, origin = ?, destination = ?, "
            "sched_dep = replace(sched_dep, 'T14:', ?) WHERE id = ?",
            (change.get("seats_available", 40), change.get("status", "scheduled"),
             change.get("origin", "MIA"), change.get("destination", "ATL"),
             "T" + change.get("hour", "14") + ":", 105),
        )
    login_as("passenger", 9001)
    result = client.get("/passenger/bookings/1/alternatives")
    assert result.status_code == 200
    assert b"No alternative flights are available" in result.data
    assert b"SC105" not in result.data


def test_t6_alternatives_requires_own_active_booking(app, client, login_as, sc101_delay):
    url = "/passenger/bookings/1/alternatives"
    assert client.get(url).status_code == 302
    login_as("dispatcher", 9002)
    assert client.get(url).status_code == 403
    login_as("passenger", 9004)
    assert client.get(url + "?user_id=9001").status_code == 404
    assert client.get("/passenger/bookings/999/alternatives").status_code == 404
    with app.app_context(), events.transaction() as conn:
        conn.execute("UPDATE bookings SET status = ? WHERE id = ?", ("cancelled", 1))
    login_as("passenger", 9001)
    assert client.get(url).status_code == 404
    assert url.encode() not in client.get("/passenger/inbox").data


@pytest.fixture
def rebook_form(client, login_as, sc101_delay):
    login_as("passenger", 9001)
    page = client.get("/passenger/bookings/1/alternatives").get_data(as_text=True)
    form = re.search(r'<form method="post" action="(/passenger/bookings/1/rebook)">(.*?)</form>', page, re.S)
    assert "Rebook</button>" in form[2]
    return form[1], dict(re.findall(r'name="([^"]+)" value="([^"]*)"', form[2]))


def booking_state(app):
    with app.app_context():
        db = get_db()
        booking = db.execute(
            "SELECT flight_id, version, status FROM bookings WHERE id = ? AND user_id = ?", (1, 9001)
        ).fetchone()
        seats = db.execute(
            "SELECT seats_available FROM flights WHERE id IN (?, ?) ORDER BY id", (101, 105)
        ).fetchall()
        return tuple(booking), tuple(row[0] for row in seats)


def test_t3_t5_rebook_confirmed_once(app, client, rebook_form):
    from app.dispatch import api as dispatch

    url, fields = rebook_form
    assert booking_state(app) == ((101, 1, "confirmed"), (38, 40))
    first = client.post(url, data=fields)
    assert first.status_code == 200
    assert b"Rebooking confirmed" in first.data and b"rebooked onto SC105" in first.data
    assert booking_state(app) == ((105, 2, "rebooked"), (39, 39))

    # A saved confirmation still works even if the provider subsequently goes down.
    with app.app_context():
        dispatch.set_reservation_outage(True)
    replay = client.post(url, data=fields)
    assert replay.status_code == 200 and b"rebooked onto SC105" in replay.data
    assert booking_state(app) == ((105, 2, "rebooked"), (39, 39))
    with app.app_context():
        db = get_db()
        assert db.execute("SELECT count(*) FROM rebooking_requests").fetchone()[0] == 1
        assert db.execute("SELECT count(*) FROM event_history WHERE type = 'RebookingConfirmed'").fetchone()[0] == 1


def test_t7_provider_outage_then_retry(app, client, rebook_form):
    from app.dispatch import api as dispatch

    url, fields = rebook_form
    with app.app_context():
        dispatch.set_reservation_outage(True)
    response = client.post(url, data=fields)
    assert response.status_code == 503 and b"Reservation system unavailable" in response.data
    assert booking_state(app) == ((101, 1, "confirmed"), (38, 40))
    with app.app_context():
        db = get_db()
        assert db.execute("SELECT outcome FROM event_history WHERE type = 'RebookingRejected'").fetchone()[0] == "unavailable"
        assert db.execute("SELECT count(*) FROM rebooking_requests").fetchone()[0] == 0
        dispatch.set_reservation_outage(False)
    assert client.post(url, data=fields).status_code == 200
    assert booking_state(app) == ((105, 2, "rebooked"), (39, 39))


def test_t5_booking_write_failure_rolls_back_seats(app, client, rebook_form):
    url, fields = rebook_form
    with app.app_context():
        db = get_db()
        db.execute("CREATE TRIGGER injected_failure BEFORE UPDATE ON bookings "
                   "BEGIN SELECT RAISE(ABORT, 'injected booking write failure'); END")
    app.config["PROPAGATE_EXCEPTIONS"] = False
    assert client.post(url, data=fields).status_code == 500
    assert booking_state(app) == ((101, 1, "confirmed"), (38, 40))
    with app.app_context():
        db = get_db()
        assert db.execute("SELECT count(*) FROM rebooking_requests").fetchone()[0] == 0
        db.execute("DROP TRIGGER injected_failure")
    assert client.post(url, data=fields).status_code == 200


def test_t5_t6_rebook_validates_booking_and_target(app, client, rebook_form):
    url, fields = rebook_form
    assert client.post("/passenger/bookings/2/rebook", data=fields).status_code == 404
    assert client.post(url, data={**fields, "version": "2"}).status_code == 409
    assert client.post(url, data={**fields, "to_flight_id": "205"}).status_code == 409
    with app.app_context(), events.transaction() as db:
        db.execute("UPDATE flights SET seats_available = 0 WHERE id = ?", (105,))
    assert client.post(url, data=fields).status_code == 409
    assert booking_state(app) == ((101, 1, "confirmed"), (38, 0))


@pytest.mark.parametrize(("time_until_departure", "expected"), [
    (-timedelta(days=1), False),
    (timedelta(0), False),
    (timedelta(hours=1), True),
], ids=["departed-yesterday", "at-departure", "later-estimate"])
def test_t3_estimated_departure_controls_listing(app, client, login_as, sc101_delay,
                                                flight_clock, time_until_departure, expected):
    # SC105 was scheduled for 14:00, after SC101 at 12:00. Keep all other eligibility rules satisfied.
    now = datetime(2026, 12, 6, 13, tzinfo=UTC)
    flight_clock.now.return_value = now
    with app.app_context(), events.transaction() as db:
        db.execute("UPDATE flights SET est_dep = ? WHERE id = ?", ((now + time_until_departure).isoformat(), 105))
    login_as("passenger", 9001)
    response = client.get("/passenger/bookings/1/alternatives")
    assert response.status_code == 200
    assert (b"SC105" in response.data) == expected


def test_t5_estimated_departure_rechecked_on_submit(app, client, rebook_form, flight_clock):
    url, fields = rebook_form  # Rendered at 13:00 UTC, with SC105 departing at 14:00.
    before = booking_state(app)
    flight_clock.now.return_value = datetime(2026, 12, 5, 14, 1, tzinfo=UTC)
    response = client.post(url, data=fields)
    assert response.status_code == 409
    assert b"no longer an available alternative" in response.data
    assert booking_state(app) == before == ((101, 1, "confirmed"), (38, 40))
