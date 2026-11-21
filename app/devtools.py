"""Development-only sign-in shortcut. Platform area, owner: Konner.

Lets you sign in as any role with one click, so pages can be viewed before the
real login (Amey) exists. It is registered ONLY when SKYCONNECT_DEV_LOGIN=1
(`.\\run.ps1 -DevLogin`); otherwise /dev/login doesn't exist and returns 404.

TODO: remove this module once the real login works (before code freeze).
"""
from flask import Blueprint, abort, redirect, render_template, request, session, url_for

from .identity.api import ROLES

bp = Blueprint("devtools", __name__, url_prefix="/dev")

# Synthetic accounts used only by this shortcut.
DEV_USERS = {
    "passenger": (9001, "Pat Rivera (dev)"),
    "dispatcher": (9002, "Dana Ops (dev)"),
    "scheduler": (9003, "Sam Sched (dev)"),
}


@bp.get("/login")
def login():
    # Public route, but only exists when the dev shortcut is enabled.
    return render_template("devlogin.html", users=DEV_USERS)


@bp.post("/login")
def login_submit():
    role = request.form.get("role", "")
    if role not in ROLES:
        abort(400)
    user_id, name = DEV_USERS[role]
    session.clear()
    session["user_id"] = user_id
    session["role"] = role
    session["display_name"] = name
    return redirect(url_for("index"))


def init_app(app):
    if app.config.get("DEV_LOGIN"):
        app.register_blueprint(bp)
        app.logger.warning("DEV SIGN-IN IS ENABLED: anyone can sign in as any role at /dev/login.")
