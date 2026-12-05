from flask import redirect, render_template, request, session, url_for

from . import bp
from .api import ROLE_HOME, ROLES, authenticate, current_role, current_user_id, require_role


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        if current_user_id() is not None and current_role() is not None:
            return redirect(url_for(ROLE_HOME[current_role()]))
        return render_template("login.html")

    email = request.form.get("email", "")
    password = request.form.get("password", "")
    if not email.strip() or not password or len(email) > 254 or len(password) > 1024:
        return render_template("login.html", error="Enter a valid email and password."), 400

    account = authenticate(email, password)
    if account is None:
        return render_template("login.html", error="Email or password is incorrect.", email=email), 401

    user_id, role, display_name = account
    session.clear()
    session.update(user_id=user_id, role=role, display_name=display_name)
    return redirect(url_for(ROLE_HOME[role]))


@bp.post("/logout")
@require_role(*ROLES)
def logout():
    session.clear()
    return redirect(url_for("identity.login"))
