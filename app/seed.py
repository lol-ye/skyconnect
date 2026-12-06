"""Reset the local database and load the synthetic demo. OWNER: Nicholas."""
from datetime import UTC, datetime, time, timedelta

import click
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash

from .db import init_db


# SC101, the first flight, is seeded at anchor + 12 h. A live demo puts it 1 to
# 2 hours ahead (2 h after the start of the current hour), so SC105, the
# rebooking choice 2 h later, is still ahead throughout the demo.
FIRST_FLIGHT_HOUR = 12
DEMO_LEAD = timedelta(hours=2)


def demo_anchor(now=None):
    """The anchor for a live demo: SC101 departs 1 to 2 hours after `now` (UTC).

    Every flight and duty moves by the same amount, so the crew rest results
    (Jordan 8 h, Casey 12 h, Morgan 13 h before SC205) don't change.
    """
    now = (now or datetime.now(UTC)).astimezone(UTC)
    hour = now.replace(minute=0, second=0, microsecond=0)
    return hour + DEMO_LEAD - timedelta(hours=FIRST_FLIGHT_HOUR)


def seed_data(conn, *, schedule_day=None, anchor=None):
    """Build the demo schedule.

    anchor: the UTC time every seeded hour counts from (see demo_anchor).
    Otherwise midnight of schedule_day, defaulting to today (UTC); tests use
    this fixed layout.
    """
    if anchor is not None:
        midnight = anchor.astimezone(UTC)
    else:
        midnight = datetime.combine(schedule_day or datetime.now(UTC).date(), time.min, tzinfo=UTC)

    def at(hour):
        return (midnight + timedelta(hours=hour)).isoformat()

    accounts = [
        (9001, "pat.rivera@example.test", "Pat Rivera", "passenger"),
        (9002, "dana.ops@example.test", "Dana Ops", "dispatcher"),
        (9003, "sam.sched@example.test", "Sam Sched", "scheduler"),
        (9004, "ari.vale@example.test", "Ari Vale", "passenger"),
    ]
    conn.executemany(
        "INSERT INTO users (id, email, display_name, role, password_hash) VALUES (?, ?, ?, ?, ?)",
        [(*user, generate_password_hash("SkyConnect-demo")) for user in accounts],
    )
    conn.executemany(
        "INSERT INTO flights (id, flight_number, origin, destination, sched_dep, sched_arr, "
        "est_dep, seats_total, seats_available) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (101, "SC101", "MIA", "ATL", at(12), at(14), at(12), 40, 38),
            (105, "SC105", "MIA", "ATL", at(14), at(16), at(14), 40, 40),
            (205, "SC205", "ATL", "MIA", at(16), at(18), at(16), 40, 40),
        ],
    )
    conn.executemany(
        "INSERT INTO bookings (id, user_id, flight_id) VALUES (?, ?, ?)",
        [(1, 9001, 101), (2, 9004, 101)],
    )
    conn.executemany(
        "INSERT INTO crew_members (id, employee_no, name, role, home_base) VALUES (?, ?, ?, ?, ?)",
        [(1, "SIM-01", "Jordan Lee", "first_officer", "ATL"),
         (2, "SIM-02", "Casey Vale", "first_officer", "ATL"),
         (3, "SIM-03", "Morgan Lane", "captain", "ATL")],
    )
    conn.executemany(
        "INSERT INTO duty_periods (crew_id, duty_start, duty_end, source) VALUES (?, ?, ?, ?)",
        [(1, at(2), at(8), "seed"), (2, at(-2), at(4), "seed"), (3, at(-3), at(3), "seed")],
    )


@click.command("reset-db")
@with_appcontext
def reset_db_command():
    """Drop all tables, recreate them and load the seed data, timed for a live demo."""
    anchor = demo_anchor()
    init_db(lambda conn: seed_data(conn, anchor=anchor))
    click.echo("Database reset and seeded.")


def init_app(app):
    app.cli.add_command(reset_db_command)
