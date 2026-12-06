"""SkyConnect app factory. Platform area, owner: Konner.

One Flask app with one module per Assignment 3 service (decision AD-09).
Modules talk to each other only through events or each other's api.py.
"""
import os
import secrets

from flask import Flask, redirect, render_template, session, url_for
from flask_wtf.csrf import CSRFError, CSRFProtect

csrf = CSRFProtect()


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SKYCONNECT_SECRET_KEY"),
        DATABASE=os.path.join(app.instance_path, "skyconnect.sqlite"),
        # Development-only sign-in shortcut (app/devtools.py). Off unless explicitly enabled.
        DEV_LOGIN=os.environ.get("SKYCONNECT_DEV_LOGIN") == "1",
    )
    if test_config:
        app.config.update(test_config)
    if not app.config["SECRET_KEY"]:
        # Never hard-code the key. Without the env var, sessions just end on restart.
        app.config["SECRET_KEY"] = secrets.token_hex(32)
        app.logger.warning(
            "SKYCONNECT_SECRET_KEY is not set; using a random key, so sessions end when the app restarts."
        )
    os.makedirs(app.instance_path, exist_ok=True)

    csrf.init_app(app)

    from . import db, events, seed

    db.init_app(app)
    events.init_app(app)
    seed.init_app(app)

    from . import audit, compliance, crew, demo, devtools, dispatch, identity, passenger

    for module in (identity, dispatch, passenger, crew, compliance, audit, demo, devtools):
        module.init_app(app)

    from .identity.api import ROLE_HOME

    @app.get("/")
    def index():
        role = session.get("role")
        if session.get("user_id") is not None and role in ROLE_HOME:
            return redirect(url_for(ROLE_HOME[role]))
        return redirect(url_for("identity.login"))

    _register_error_pages(app)
    return app


def _register_error_pages(app):
    """Users see a friendly page for every error, never a stack trace."""

    def page(code, title, message):
        return render_template("error.html", code=code, title=title, message=message), code

    app.register_error_handler(
        400, lambda e: page(400, "Something in that request wasn't valid", "Check the form and try again.")
    )
    app.register_error_handler(
        CSRFError, lambda e: page(400, "This form has expired", "Reload the page and try again.")
    )
    app.register_error_handler(
        403, lambda e: page(403, "You don't have access to this page", "Your account's role can't use this page.")
    )
    app.register_error_handler(
        404, lambda e: page(404, "Page not found", "That page doesn't exist, or you don't have access to it.")
    )
    app.register_error_handler(
        405, lambda e: page(405, "That action isn't allowed here", "Go back and try again.")
    )
    app.register_error_handler(
        500, lambda e: page(500, "Something went wrong", "Please try again. If it keeps happening, tell the team.")
    )
