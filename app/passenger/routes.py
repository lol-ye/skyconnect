from flask import render_template

from ..db import get_db
from ..identity.api import current_user_id, require_role
from . import bp


@bp.get("/inbox")
@bp.get("/")
@require_role("passenger")
def home():
    notices = get_db().execute(
        "SELECT message, created_at FROM notifications WHERE user_id = ? "
        "ORDER BY created_at DESC, id DESC", (current_user_id(),),
    ).fetchall()
    return render_template("passenger_inbox.html", notices=notices)
