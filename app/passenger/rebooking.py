"""Passenger-owned rebooking transaction and idempotent confirmation."""
from datetime import UTC, datetime

from flask import abort

from .. import events
from ..dispatch import api as dispatch


class RebookingError(Exception):
    def __init__(self, message, status):
        super().__init__(message)
        self.status = status


def rebook(booking_id, passenger_id, target, version, request_id):
    with events.transaction() as db:
        booking = db.execute(
            "SELECT flight_id, version, status FROM bookings WHERE id = ? AND user_id = ?",
            (booking_id, passenger_id),
        ).fetchone()
        if booking is None:
            abort(404)

        previous = db.execute(
            "SELECT booking_id, to_flight_id, status FROM rebooking_requests WHERE request_id = ?",
            (request_id,),
        ).fetchone()
        if previous is not None:
            if (previous["booking_id"], previous["to_flight_id"], previous["status"]) == (
                booking_id, target, "confirmed"
            ):
                return dispatch.flight_number(target)
            raise RebookingError("This request has already been used. Reload your alternatives.", 409)

        if booking["version"] != version or booking["status"] not in ("confirmed", "rebooked"):
            raise RebookingError("Your booking changed. Reload your alternatives.", 409)

        original = booking["flight_id"]
        choices = dispatch.list_alternatives(original)
        flight = next((choice for choice in choices if choice["id"] == target), None)
        if flight is None:
            raise RebookingError("This flight is no longer an available alternative.", 409)

        outcome = dispatch.reservation_rebook(booking_id, target, request_id)
        if outcome != "confirmed":
            events.publish("RebookingRejected", entity="booking", entity_id=booking_id,
                           actor_user_id=passenger_id, outcome=outcome, new_value={"to_flight_id": target})
            # Commit the failure audit without consuming the key for an outage retry.
            if outcome == "unavailable":
                error = RebookingError("Reservation system unavailable. Your original booking is unchanged.", 503)
            else:
                error = RebookingError("The reservation system declined this request.", 409)
        else:
            dispatch.transfer_seat(original, target)
            db.execute(
                "UPDATE bookings SET flight_id = ?, version = version + 1, status = 'rebooked' WHERE id = ?",
                (target, booking_id),
            )
            db.execute(
                "INSERT INTO rebooking_requests (request_id, booking_id, from_flight_id, to_flight_id, "
                "status, created_at) VALUES (?, ?, ?, ?, 'confirmed', ?)",
                (request_id, booking_id, original, target, datetime.now(UTC).isoformat(timespec="seconds")),
            )
            events.publish("RebookingConfirmed", entity="booking", entity_id=booking_id,
                           actor_user_id=passenger_id, old_value={"flight_id": original},
                           new_value={"flight_id": target}, outcome="confirmed")
            return flight["flight_number"]
    raise error
