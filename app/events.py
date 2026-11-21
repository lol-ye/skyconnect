"""In-process event bus. Platform area, owner: Konner.

This replaces Assignment 3's event broker for the prototype (decision AD-09).

How it works:
    with events.transaction():
        conn.execute("UPDATE flights SET ... WHERE id = ?", (...))
        events.publish("FlightDelayed", entity="flight", entity_id=flight_id,
                       actor_user_id=user_id, new_value={"delay_minutes": 180})

The change and its event_history row commit together or not at all. Only
after the commit are subscribers called. Each subscriber that changes data
opens its own events.transaction(). A failing subscriber is logged and does
not undo the change that published the event.

Subscribe in a module's init_app():
    events.subscribe("FlightDelayed", notify_passengers, app=app)
"""
from __future__ import annotations

import json
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable

from flask import current_app, g

from .db import get_db

# Event names agreed in PROJECT_PLAN.md. Add new ones through a reviewed PR.
EVENT_TYPES = frozenset(
    {
        "FlightDelayed",
        "PassengerNotified",
        "RebookingConfirmed",
        "RebookingRejected",
        "ComplianceViolationDetected",
        "CrewAssignmentApproved",
        "OverrideApplied",
        "OverrideBlocked",
        "LoginFailed",
    }
)


@dataclass(frozen=True)
class Event:
    event_id: str
    type: str
    entity: str
    entity_id: int | None
    actor_user_id: int | None
    old_value: Any
    new_value: Any
    reason: str | None
    outcome: str | None
    occurred_at: str  # UTC, ISO 8601


Handler = Callable[[Event], None]


class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[str, list[Handler]] = {}

    def subscribe(self, event_type: str, handler: Handler) -> None:
        _check_type(event_type)
        self._subscribers.setdefault(event_type, []).append(handler)

    def handlers(self, event_type: str) -> list[Handler]:
        return list(self._subscribers.get(event_type, ()))


def init_app(app) -> None:
    app.extensions["skyconnect_events"] = EventBus()


def subscribe(event_type: str, handler: Handler, app=None) -> None:
    _bus(app).subscribe(event_type, handler)


@contextmanager
def transaction():
    """Run a unit of work in one database transaction.

    Commits on success and rolls back on any exception. A transaction()
    opened inside another one joins the outer one.
    """
    conn = get_db()
    depth = g.get("_tx_depth", 0)
    if depth:
        g._tx_depth = depth + 1
        try:
            yield conn
        finally:
            g._tx_depth = depth
        return

    if conn.in_transaction:
        raise RuntimeError(
            "There are uncommitted changes made outside events.transaction(). "
            "Make every change inside a transaction() block."
        )
    g._tx_depth = 1
    g._pending_events = []
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        g._pending_events = []
        raise
    finally:
        g._tx_depth = 0

    pending, g._pending_events = g._pending_events, []
    for event in pending:
        _dispatch(event)


def publish(
    event_type: str,
    *,
    entity: str,
    entity_id: int | None = None,
    actor_user_id: int | None = None,
    old_value: Any = None,
    new_value: Any = None,
    reason: str | None = None,
    outcome: str | None = None,
) -> Event:
    """Record an event in event_history. Must be called inside transaction()."""
    _check_type(event_type)
    if not g.get("_tx_depth"):
        raise RuntimeError(
            "publish() must be called inside events.transaction(), so the change "
            "and its event_history row commit together."
        )
    event = Event(
        event_id=str(uuid.uuid4()),
        type=event_type,
        entity=entity,
        entity_id=entity_id,
        actor_user_id=actor_user_id,
        old_value=old_value,
        new_value=new_value,
        reason=reason,
        outcome=outcome,
        occurred_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
    get_db().execute(
        "INSERT INTO event_history (event_id, type, entity, entity_id, actor_user_id,"
        " old_value, new_value, reason, outcome, occurred_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            event.event_id,
            event.type,
            event.entity,
            event.entity_id,
            event.actor_user_id,
            _to_json(event.old_value),
            _to_json(event.new_value),
            event.reason,
            event.outcome,
            event.occurred_at,
        ),
    )
    g._pending_events.append(event)
    return event


def _dispatch(event: Event) -> None:
    for handler in _bus().handlers(event.type):
        try:
            handler(event)
        except Exception:
            current_app.logger.exception(
                "Subscriber %s failed for %s %s",
                getattr(handler, "__name__", handler),
                event.type,
                event.event_id,
            )
            conn = get_db()
            if conn.in_transaction:
                conn.rollback()


def _bus(app=None) -> EventBus:
    return (app or current_app).extensions["skyconnect_events"]


def _check_type(event_type: str) -> None:
    if event_type not in EVENT_TYPES:
        raise ValueError(f"Unknown event type {event_type!r}. Agreed types: {sorted(EVENT_TYPES)}")


def _to_json(value: Any) -> str | None:
    return None if value is None else json.dumps(value, default=str)
