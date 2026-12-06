from flask import render_template, request

from ..events import EVENT_TYPES
from ..identity.api import display_names, require_role
from . import bp
from .api import DEFAULT_LIMIT, event_entities, filtered_events

MAX_ENTITY_ID = 2**63 - 1


def parse_entity_id(value):
    if not (value.isascii() and value.isdecimal()):
        raise ValueError
    entity_id = int(value.lstrip("0") or "0")
    if not 1 <= entity_id <= MAX_ENTITY_ID:
        raise ValueError
    return entity_id


@bp.get("/")
@require_role("scheduler", "dispatcher")
def home():
    entity_names = event_entities()
    selected_type = request.args.get("type", "")
    selected_entity = request.args.get("entity", "")
    selected_entity_id = request.args.get("entity_id", "")
    context = {
        "event_types": sorted(EVENT_TYPES),
        "entity_names": entity_names,
        "selected_type": selected_type,
        "selected_entity": selected_entity,
        "selected_entity_id": selected_entity_id,
        "limit": DEFAULT_LIMIT,
    }

    error = None
    entity_id = None
    if any(len(request.args.getlist(name)) > 1 for name in ("type", "entity", "entity_id")):
        error = "Enter at most one value for each filter."
    elif selected_type and selected_type not in EVENT_TYPES:
        error = "Choose an event type from the list."
    elif selected_entity and selected_entity not in entity_names:
        error = "Choose an entity from the list."
    elif selected_entity_id:
        try:
            entity_id = parse_entity_id(selected_entity_id)
        except ValueError:
            error = f"Enter an entity ID between 1 and {MAX_ENTITY_ID}."

    if error:
        return render_template("audit.html", error=error, **context), 400

    rows, matched_count = filtered_events(
        event_type=selected_type or None, entity=selected_entity or None, entity_id=entity_id
    )
    actor_names = display_names(row["actor_user_id"] for row in rows)
    return render_template(
        "audit.html", events=rows, matched_count=matched_count, actor_names=actor_names, **context
    )
