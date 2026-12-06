from datetime import datetime

from flask import redirect, render_template, request, url_for

from ..identity.api import current_user_id, require_role
from . import bp
from .api import (
    DelayError,
    record_delay,
    reservation_is_unavailable,
    set_reservation_outage,
    upcoming_flights,
)


def _dashboard(error=None, status=200):
    return render_template(
        "dispatch.html",
        flights=upcoming_flights(),
        reservation_outage=reservation_is_unavailable(),
        error=error,
        format_time=lambda value: datetime.fromisoformat(value).strftime("%b %d, %H:%M"),
    ), status


@bp.get("/flights")
@bp.get("/")
@require_role("dispatcher")
def home():
    return _dashboard()


@bp.post("/flights/<int:flight_id>/delay")
@require_role("dispatcher")
def delay(flight_id):
    try:
        minutes = int(request.form.get("minutes", ""))
        version = int(request.form["version"]) if "version" in request.form else None
    except ValueError:
        return _dashboard("Enter a whole number of minutes and reload the flight list if needed.", 400)
    if minutes < 1:
        return _dashboard("Enter a delay of at least one minute.", 400)

    if flight_id > (1 << 63) - 1:
        return _dashboard("Flight not found.", 404)
    reason = request.form.get("reason", "").strip()
    if not reason:
        return _dashboard("Enter a reason for the delay.", 400)
    try:
        record_delay(flight_id, minutes, reason, current_user_id(), version)
    except DelayError as error:
        return _dashboard(str(error), error.status)
    return redirect(url_for("dispatch.home"))


@bp.post("/reservation-outage")
@require_role("dispatcher")
def reservation_outage():
    state = request.form.get("state")
    if state not in {"on", "off"}:
        return _dashboard("Choose whether the reservation outage is on or off.", 400)
    set_reservation_outage(state == "on")
    return redirect(url_for("dispatch.home"))
