"""Crew API for other modules. OWNER: Konner.

Planned: a way for the stretch "delay re-checks crew" subscriber to find the
crew assigned to a flight.
"""
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime

from app import db


@dataclass(frozen=True)
class DutyPeriod:
    """A duty interval with timezone-aware UTC endpoints."""

    start: datetime
    end: datetime


def parse_utc(value: str) -> datetime:
    """Parse an ISO 8601 timestamp with an offset and convert it to UTC."""
    timestamp = datetime.fromisoformat(value)
    if timestamp.utcoffset() is None:
        raise ValueError("Duty timestamps must include a UTC offset.")
    return timestamp.astimezone(UTC)


def duty_history(crew_id: int) -> list[DutyPeriod] | None:
    """Load UTC duty periods for the simplified compliance rules.

    Requires a Flask app context. Return None if the crew member or a
    required table is missing.
    """
    try:
        connection = db.get_db()
        crew_member = connection.execute(
            "SELECT id FROM crew_members WHERE id = ?", (crew_id,)
        ).fetchone()
        if crew_member is None:
            return None
        rows = connection.execute(
            "SELECT duty_start, duty_end FROM duty_periods WHERE crew_id = ?",
            (crew_id,),
        ).fetchall()
    except sqlite3.OperationalError as error:
        if "no such table" in str(error):
            return None
        raise

    periods = [DutyPeriod(parse_utc(start), parse_utc(end)) for start, end in rows]
    return sorted(periods, key=lambda period: period.start)
