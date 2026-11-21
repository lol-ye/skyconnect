"""Identity and security: login, sessions, roles. OWNER: Amey."""
from flask import Blueprint

bp = Blueprint("identity", __name__)

from . import routes  # noqa: E402,F401  (registers the routes on bp)


def init_app(app):
    app.register_blueprint(bp)
