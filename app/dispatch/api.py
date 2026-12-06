"""Dispatch owns the flight schedule and the simulated reservation provider."""
from datetime import UTC, datetime, timedelta

from flask import current_app

from .. import events
from ..db import get_db


def todays_flights():
    start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)
    return get_db().execute(
        "SELECT id, flight_number, origin, destination, sched_dep, est_dep, status, version "
        "FROM flights WHERE datetime(sched_dep) >= datetime(?) AND datetime(sched_dep) < datetime(?) "
        "ORDER BY sched_dep, flight_number",
        (start.isoformat(), end.isoformat()),
    ).fetchall()


def upcoming_flights(now=None):
    """Today's UTC flights plus any flight departing in the next 24 hours.

    The pages use this so a demo seeded late in the UTC day (whose flights run
    past midnight) still lists every flight. A delayed flight counts, and is
    ordered, by its estimated departure. All comparisons are in UTC.
    """
    now = (now or datetime.now(UTC)).astimezone(UTC)
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return get_db().execute(
        "SELECT id, flight_number, origin, destination, sched_dep, est_dep, status, version "
        "FROM flights WHERE (julianday(sched_dep) >= julianday(?) AND julianday(sched_dep) < julianday(?)) "
        "OR (julianday(est_dep) >= julianday(?) AND julianday(est_dep) < julianday(?)) "
        "ORDER BY julianday(est_dep), flight_number",
        (start.isoformat(), (start + timedelta(days=1)).isoformat(),
         now.isoformat(), (now + timedelta(days=1)).isoformat()),
    ).fetchall()


class DelayError(ValueError):
    def __init__(self, message, status):
        super().__init__(message)
        self.status = status


def record_delay(flight_id, minutes, reason, actor_user_id, version=None):
    """Apply total delay from scheduled departure and publish it after commit."""
    with events.transaction() as conn:
        flight = conn.execute(
            "SELECT flight_number, sched_dep, est_dep, status, version FROM flights WHERE id = ?",
            (flight_id,),
        ).fetchone()
        if flight is None:
            raise DelayError("Flight not found.", 404)

        scheduled = datetime.fromisoformat(flight["sched_dep"]).astimezone(UTC)
        if scheduled.date() < datetime.now(UTC).date():
            raise DelayError("Delays cannot be recorded for past flight dates.", 400)
        if flight["status"] == "cancelled":
            raise DelayError("This flight is cancelled.", 409)
        if version is not None and version != flight["version"]:
            raise DelayError("This flight changed. Review its current status and try again.", 409)

        try:
            estimated = (scheduled + timedelta(minutes=minutes)).isoformat()
        except OverflowError as error:
            raise DelayError("Enter a delay that produces a valid departure date.", 400) from error
        if flight["status"] == "delayed" and estimated == flight["est_dep"]:
            return

        conn.execute(
            "UPDATE flights SET est_dep = ?, status = ?, version = version + 1 WHERE id = ?",
            (estimated, "delayed", flight_id),
        )
        events.publish(
            "FlightDelayed",
            entity="flight",
            entity_id=flight_id,
            actor_user_id=actor_user_id,
            old_value={"est_dep": flight["est_dep"], "status": flight["status"]},
            new_value={
                "flight_number": flight["flight_number"],
                "est_dep": estimated,
                "status": "delayed",
                "delay_minutes": minutes,
            },
            reason=reason,
        )


def reservation_is_unavailable():
    return current_app.config.get("RESERVATION_OUTAGE", False)


def set_reservation_outage(enabled):
    current_app.config["RESERVATION_OUTAGE"] = enabled


def reservation_rebook(booking_id, to_flight_id, request_id):
    """Simulate the provider response. Passenger owns booking and seat writes."""
    if reservation_is_unavailable():
        return "unavailable"
    if booking_id <= 0 or to_flight_id <= 0 or not request_id.strip():
        return "rejected"
    return "confirmed"


def list_alternatives(flight_id):
    """Return later scheduled flights with seats whose estimated departure is still ahead."""
    return get_db().execute(
        """
        SELECT candidate.id, candidate.flight_number, candidate.est_dep, candidate.seats_available
        FROM flights AS original
        JOIN flights AS candidate ON candidate.origin = original.origin
                                AND candidate.destination = original.destination
        WHERE original.id = ? AND candidate.id <> original.id
          AND candidate.status = 'scheduled' AND candidate.seats_available > 0
          AND datetime(candidate.sched_dep) > datetime(original.sched_dep)
          AND julianday(candidate.est_dep) > julianday(?)
        ORDER BY datetime(candidate.est_dep), candidate.flight_number, candidate.id
        """,
        (flight_id, datetime.now(UTC).isoformat()),
    ).fetchall()


def transfer_seat(from_flight_id, to_flight_id):
    """Move one occupied seat inside the caller's rebooking transaction."""
    conn = get_db()
    if not conn.in_transaction:
        raise RuntimeError("Seat transfers require a transaction")
    result = conn.execute(
        "UPDATE flights SET seats_available = seats_available + "
        "CASE WHEN id = ? THEN 1 ELSE -1 END, version = version + 1 "
        "WHERE (id = ? AND seats_available < seats_total) "
        "OR (id = ? AND seats_available > 0)",
        (from_flight_id, from_flight_id, to_flight_id),
    )
    if result.rowcount != 2:
        raise SeatTransferConflict("Seat availability changed. Please refresh your alternatives.")


class SeatTransferConflict(Exception):
    """The caller must roll back the seat transfer."""


def get_flight(flight_id):
    """Read one flight's schedule, or None. Added for the crew module (P-33, Konner)."""
    return get_db().execute(
        "SELECT id, flight_number, origin, destination, sched_dep, sched_arr, est_dep, status "
        "FROM flights WHERE id = ?",
        (flight_id,),
    ).fetchone()


def flight_number(flight_id):
    return get_db().execute("SELECT flight_number FROM flights WHERE id = ?", (flight_id,)).fetchone()[0]
