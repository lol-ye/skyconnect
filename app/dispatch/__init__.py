"""Dispatch: flights, delays, at-risk flags, simulated reservation adapter. OWNER: Amey."""
from flask import Blueprint

bp = Blueprint("dispatch", __name__, url_prefix="/dispatch")

from . import routes  # noqa: E402,F401


def init_app(app):
    app.register_blueprint(bp)
