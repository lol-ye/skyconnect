from flask import redirect, render_template, session, url_for

from . import bp


@bp.get("/login")
def login():
    # Public route. TODO(Amey): real login form (T1, T2).
    return render_template(
        "placeholder.html",
        title="Log in",
        owner="Amey",
        planned=[
            "Email and password form with CSRF protection",
            "Werkzeug password hashing; generic error on failure",
            "Lockout for 15 minutes after 5 failures; LoginFailed event",
            "Redirect to the role's home page",
        ],
    )


@bp.post("/logout")
def logout():
    # Public route: clearing a session is always safe. Protected by CSRF.
    session.clear()
    return redirect(url_for("identity.login"))
