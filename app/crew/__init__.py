"""Crew: pilot assignment, conflict alerts, replacement and override. OWNER: Konner."""
from flask import Blueprint

bp = Blueprint("crew", __name__, url_prefix="/crew")

from . import routes  # noqa: E402,F401


def init_app(app):
    app.register_blueprint(bp)
