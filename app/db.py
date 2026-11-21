"""Database connection helpers. OWNER: Nicholas (scaffolded by Konner in P-11).

One SQLite file. Each module owns its own tables and never reads another
module's tables. Every query must be parameterized.

To change data, use events.transaction() so the change and its event_history
row commit together.
"""
import sqlite3

from flask import current_app, g


def get_db():
    """Return this request's connection, opening it on first use."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db():
    """Drop and recreate every table from schema.sql."""
    conn = get_db()
    with current_app.open_resource("schema.sql") as f:
        conn.executescript(f.read().decode("utf-8"))


def init_app(app):
    app.teardown_appcontext(close_db)
