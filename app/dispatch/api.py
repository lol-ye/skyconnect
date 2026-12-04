"""Dispatch owns the flight schedule and the simulated reservation provider."""
from flask import current_app

from ..db import get_db


def list_alternatives(flight_id):
    """Return available scheduled flights after the original scheduled departure."""
    return get_db().execute(
        """
        SELECT candidate.id, candidate.flight_number, candidate.est_dep, candidate.seats_available
        FROM flights AS original
        JOIN flights AS candidate ON candidate.origin = original.origin
                                AND candidate.destination = original.destination
        WHERE original.id = ? AND candidate.id <> original.id
          AND candidate.status = 'scheduled' AND candidate.seats_available > 0
          AND datetime(candidate.sched_dep) > datetime(original.sched_dep)
        ORDER BY datetime(candidate.est_dep), candidate.flight_number, candidate.id
        """,
        (flight_id,),
    ).fetchall()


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


def flight_number(flight_id):
    return get_db().execute("SELECT flight_number FROM flights WHERE id = ?", (flight_id,)).fetchone()[0]
