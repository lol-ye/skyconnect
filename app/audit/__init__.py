"""Override and audit: read-only view of event_history. OWNER: Konner."""
from flask import Blueprint

bp = Blueprint("audit", __name__, url_prefix="/audit")

from . import routes  # noqa: E402,F401


def init_app(app):
    app.register_blueprint(bp)
