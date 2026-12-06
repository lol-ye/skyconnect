"""Keep the demo database on today's date. Platform area, owner: Konner.

The seed dates every flight to the UTC day of the last reset, and the
dispatcher and crew pages list only today's UTC flights. So after the UTC date
changes (7 pm Eastern in winter), a database seeded earlier shows no flights.

`flask --app app ensure-demo-data` reseeds only when there are no flights
today (UTC), or no database yet. If today's flights exist it changes nothing,
so restarting the app during a demo keeps everything done so far (demo step 7).
run.ps1 and run.sh call it on every start.
"""
import sqlite3

import click
from flask.cli import with_appcontext

from .db import init_db
from .dispatch.api import todays_flights
from .seed import seed_data


def has_todays_flights():
    """True if the database already has flights departing today (UTC)."""
    try:
        return bool(todays_flights())
    except sqlite3.OperationalError:  # no tables yet
        return False


def ensure_demo_data():
    """Reseed if there are no flights today (UTC). Return True if it reseeded."""
    if has_todays_flights():
        return False
    init_db(seed_data)
    return True


@click.command("ensure-demo-data")
@with_appcontext
def ensure_demo_data_command():
    """Reseed the demo database only if it has no flights today (UTC)."""
    if ensure_demo_data():
        click.echo("No flights today (UTC), so the demo database was reset and seeded for today.")
    else:
        click.echo("Demo data is already dated today (UTC); nothing was changed.")


def init_app(app):
    app.cli.add_command(ensure_demo_data_command)
