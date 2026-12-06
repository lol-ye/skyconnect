from flask import abort, redirect, render_template, request, url_for

from ..dispatch.api import upcoming_flights
from ..identity.api import current_user_id, require_role
from . import bp
from .assignments import (
    ROLE_LABELS,
    CrewError,
    assignment_flight,
    flight_page,
    override,
    propose,
)
from .recheck import alert_counts

MAX_ID = (1 << 63) - 1  # SQLite's largest integer; larger ids can't exist


def _form_int(name):
    """A positive whole number from the form, or None."""
    try:
        value = int(request.form.get(name, ""))
    except ValueError:
        return None
    return value if 0 < value <= MAX_ID else None


def _show_flight(flight_id, message=None, status=200, failed_check=None):
    page = flight_page(flight_id)
    if page is None:
        abort(404)
    return render_template(
        "crew_flight.html",
        message=message,
        failed_check=failed_check,
        role_labels=ROLE_LABELS,
        **page,
    ), status


@bp.get("/")
@require_role("scheduler")
def home():
    return render_template(
        "crew_home.html", flights=upcoming_flights(), crew_alerts=alert_counts()
    )


@bp.get("/flights/<int:flight_id>")
@require_role("scheduler")
def flight(flight_id):
    if flight_id > MAX_ID:
        abort(404)
    return _show_flight(flight_id)


@bp.post("/flights/<int:flight_id>/assignments")
@require_role("scheduler")
def assign(flight_id):
    if flight_id > MAX_ID:
        abort(404)
    crew_id = _form_int("crew_id")
    if crew_id is None:
        return _show_flight(flight_id, "Choose a pilot from the list.", 400)
    try:
        outcome = propose(flight_id, crew_id, current_user_id())
    except CrewError as error:
        return _show_flight(flight_id, str(error), error.status)
    if outcome.status == 200:
        return redirect(url_for("crew.flight", flight_id=flight_id))
    return _show_flight(flight_id, outcome.message, outcome.status, outcome.check)


@bp.post("/assignments/<int:assignment_id>/override")
@require_role("scheduler")
def override_assignment(assignment_id):
    flight_id = assignment_flight(assignment_id) if assignment_id <= MAX_ID else None
    if flight_id is None:
        abort(404)
    crew_id = _form_int("crew_id")
    version = _form_int("version")
    if crew_id is None:
        return _show_flight(flight_id, "Choose a pilot from the list.", 400)
    if version is None:
        return _show_flight(flight_id, "This form is out of date. Reload the page and try again.", 400)
    try:
        outcome = override(
            assignment_id, crew_id, request.form.get("reason"), version, current_user_id()
        )
    except CrewError as error:
        return _show_flight(flight_id, str(error), error.status)
    if outcome.status == 200:
        return redirect(url_for("crew.flight", flight_id=flight_id))
    return _show_flight(flight_id, outcome.message, outcome.status, outcome.check)
