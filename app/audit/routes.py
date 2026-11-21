from flask import render_template

from ..identity.api import require_role
from . import bp
from .api import recent_events


@bp.get("/")
@require_role("scheduler", "dispatcher")
def home():
    return render_template("audit.html", events=recent_events())
