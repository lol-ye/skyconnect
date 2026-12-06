"""Create one inbox notice per passenger on a delayed flight."""
from datetime import UTC, datetime

from .. import events


def notify_passengers(event):
    if event.entity != "flight" or event.entity_id is None:
        return

    details = event.new_value if isinstance(event.new_value, dict) else {}
    minutes = details.get("delay_minutes")
    # Name the flight by its number (FlightDelayed carries it); fall back to the id.
    number = details.get("flight_number")
    flight = number if isinstance(number, str) and number else f"(reference {event.entity_id})"
    message = f"Your flight {flight} has been delayed."
    if type(minutes) is int and minutes > 0:
        message = f"Your flight {flight} has been delayed by {minutes} minutes."

    with events.transaction() as conn:
        passengers = conn.execute(
            "SELECT DISTINCT user_id FROM bookings WHERE flight_id = ? "
            "AND status IN ('confirmed', 'rebooked')", (event.entity_id,),
        ).fetchall()
        created_at = datetime.now(UTC).isoformat(timespec="seconds")
        for passenger in passengers:
            notice = conn.execute(
                "INSERT INTO notifications (user_id, flight_id, message, created_at) VALUES (?, ?, ?, ?)",
                (passenger["user_id"], event.entity_id, message, created_at),
            )
            events.publish(
                "PassengerNotified", entity="notification", entity_id=notice.lastrowid,
                actor_user_id=event.actor_user_id,
                new_value={"flight_id": event.entity_id, "source_event_id": event.event_id},
            )
