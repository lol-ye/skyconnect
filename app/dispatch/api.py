"""Dispatch API for other modules. OWNER: Amey.

Planned (see "Module interfaces" in PROJECT_PLAN.md):
    reservation_rebook(booking_id, to_flight_id, request_id) -> "confirmed" | "rejected" | "unavailable"
        The simulated reservation adapter. Returns "unavailable" while the outage switch is on.
"""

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
