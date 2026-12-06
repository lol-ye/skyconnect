"""Crew: pilot assignment, conflict alerts, replacement and override. OWNER: Konner."""
from flask import Blueprint

from .. import events

bp = Blueprint("crew", __name__, url_prefix="/crew")

from . import routes  # noqa: E402,F401
from .recheck import recheck_delayed_flight  # noqa: E402


def init_app(app):
    app.register_blueprint(bp)
    events.subscribe("FlightDelayed", recheck_delayed_flight, app=app)
