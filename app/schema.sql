-- OWNER: Nicholas. Only Nicholas edits this file (see AGENTS.md).
--
-- PLACEHOLDER from the scaffold (P-11): it holds only event_history, which the
-- event bus needs. Nicholas replaces or approves it and adds the other tables
-- from the "Shared schema" table in PROJECT_PLAN.md. All times are UTC.

DROP TABLE IF EXISTS event_history;

CREATE TABLE event_history (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id      TEXT    NOT NULL UNIQUE,
    type          TEXT    NOT NULL,
    entity        TEXT    NOT NULL,
    entity_id     INTEGER,
    actor_user_id INTEGER,
    old_value     TEXT,
    new_value     TEXT,
    reason        TEXT,
    outcome       TEXT,
    occurred_at   TEXT    NOT NULL
);

-- event_history is insert-only.
CREATE TRIGGER event_history_no_update BEFORE UPDATE ON event_history
BEGIN
    SELECT RAISE(ABORT, 'event_history is insert-only');
END;

CREATE TRIGGER event_history_no_delete BEFORE DELETE ON event_history
BEGIN
    SELECT RAISE(ABORT, 'event_history is insert-only');
END;
