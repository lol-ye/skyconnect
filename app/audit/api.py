"""Audit API. OWNER: Konner. Reads event_history, which is insert-only."""
from ..db import get_db


def recent_events(limit: int = 50):
    """The most recent events, newest first."""
    return get_db().execute(
        "SELECT event_id, type, entity, entity_id, actor_user_id, reason, outcome, occurred_at"
        " FROM event_history ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
