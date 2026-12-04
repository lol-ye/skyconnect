"""Passenger: delay notifications, alternatives, rebooking. OWNER: Nicholas."""
from flask import Blueprint

from .. import events
from .notifications import notify_passengers

bp = Blueprint("passenger", __name__, url_prefix="/passenger")

from . import routes  # noqa: E402,F401


def init_app(app):
    app.register_blueprint(bp)
    events.subscribe("FlightDelayed", notify_passengers, app=app)
