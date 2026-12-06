"""Audit API. OWNER: Konner. Reads event_history, which is insert-only."""
from ..db import get_db

DEFAULT_LIMIT = 50


def recent_events(limit: int = DEFAULT_LIMIT):
    """The most recent events, newest first."""
    return get_db().execute(
        "SELECT event_id, type, entity, entity_id, actor_user_id, reason, outcome, occurred_at"
        " FROM event_history ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()


def event_entities():
    """Entity names already recorded in the audit log, in selection order."""
    rows = get_db().execute("SELECT DISTINCT entity FROM event_history ORDER BY entity")
    return [row["entity"] for row in rows]


def filtered_events(*, event_type=None, entity=None, entity_id=None, limit=DEFAULT_LIMIT):
    """Return the newest matching rows and the total before applying the limit."""
    rows = get_db().execute(
        """
        SELECT event_id, type, entity, entity_id, actor_user_id, reason, outcome, occurred_at,
               COUNT(*) OVER () AS matched_count
        FROM event_history
        WHERE (? IS NULL OR type = ?)
          AND (? IS NULL OR entity = ?)
          AND (? IS NULL OR entity_id = ?)
        ORDER BY id DESC LIMIT ?
        """,
        (event_type, event_type, entity, entity, entity_id, entity_id, limit),
    ).fetchall()
    return rows, rows[0]["matched_count"] if rows else 0
