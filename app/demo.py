"""Keep the demo database playable. Platform area, owner: Konner.

The demo is seeded relative to the current time (seed.demo_anchor): SC101
departs 1 to 2 hours after the reset and SC105, Pat's rebooking choice, 2 hours
after that. Alternatives that have already departed are never offered, so a
schedule seeded hours earlier can leave Pat with nothing to rebook onto.

`flask --app app ensure-demo-data` reseeds when:
  * there is no database, or no flight today or in the next 24 hours, or
  * nothing has happened yet (event_history is empty), so reseeding loses
    nothing and moves the schedule ahead of the current time.
Once the demo has started (any event recorded) and flights are still listed,
it changes nothing, so restarting during a demo keeps the work (demo step 7).
run.ps1 and run.sh call it on every start. To start over, use -Reset / --reset.
"""
import sqlite3

import click
from flask.cli import with_appcontext

from .db import get_db, init_db
from .dispatch.api import upcoming_flights
from .seed import demo_anchor, seed_data


def _now():
    return None  # tests patch this; None means "the current UTC time"


def demo_in_progress():
    """True if the demo has listed flights and something has already happened."""
    try:
        if not upcoming_flights(_now()):
            return False
        return get_db().execute("SELECT 1 FROM event_history LIMIT 1").fetchone() is not None
    except sqlite3.OperationalError:  # no tables yet
        return False


def ensure_demo_data():
    """Reseed unless a demo is in progress. Return True if it reseeded."""
    if demo_in_progress():
        return False
    anchor = demo_anchor(_now())
    init_db(lambda conn: seed_data(conn, anchor=anchor))
    return True


@click.command("ensure-demo-data")
@with_appcontext
def ensure_demo_data_command():
    """Reseed the demo database unless a demo is already in progress."""
    if ensure_demo_data():
        click.echo("The demo database was reset and seeded; SC101 departs in 1 to 2 hours (UTC).")
    else:
        click.echo("A demo is in progress and its flights are still listed; nothing was changed.")


def init_app(app):
    app.cli.add_command(ensure_demo_data_command)
