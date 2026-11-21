"""Dispatch API for other modules. OWNER: Amey.

Planned (see "Module interfaces" in PROJECT_PLAN.md):
    reservation_rebook(booking_id, to_flight_id, request_id) -> "confirmed" | "rejected" | "unavailable"
        The simulated reservation adapter. Returns "unavailable" while the outage switch is on.
"""
