"""Reset the database and load seed data. OWNER: Nicholas (scaffolded by Konner in P-11).

Run:  flask --app app reset-db

SYNTHETIC DATA ONLY: fictional names and @example.test emails. The demo
accounts and flights are listed in the "Demo script" section of PROJECT_PLAN.md.
"""
import click

from .db import get_db, init_db


def seed_data(conn):
    """TODO(Nicholas): insert synthetic users, flights, bookings, crew and duty periods."""


@click.command("reset-db")
def reset_db_command():
    """Drop all tables, recreate them and load the seed data."""
    init_db()
    conn = get_db()
    seed_data(conn)
    conn.commit()
    click.echo("Database reset and seeded.")


def init_app(app):
    app.cli.add_command(reset_db_command)
