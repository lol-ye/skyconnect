"""Audit filters, invalid input (T4) and authorization (T6)."""
import re
from html.parser import HTMLParser

import pytest

from app import events
from app.audit.api import recent_events
from app.seed import seed_data


class CsrfInput(HTMLParser):
    token = None

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "input" and fields.get("name") == "csrf_token":
            self.token = fields["value"]


def csrf_from(response):
    parser = CsrfInput()
    parser.feed(response.get_data(as_text=True))
    assert parser.token is not None
    return parser.token


def sign_in(client, email):
    token = csrf_from(client.get("/login"))
    response = client.post(
        "/login", data={"email": email, "password": "SkyConnect-demo", "csrf_token": token}
    )
    assert response.status_code == 302
    return response


AUDIT_EVENTS = (
    ("OverrideApplied", "crew_assignment", 7, "first approval"),
    ("OverrideBlocked", "crew_assignment", 7, "blocked attempt"),
    ("OverrideApplied", "synthetic_override", 7, "other entity approval"),
    ("OverrideApplied", "crew_assignment", 8, "later approval"),
    ("LoginFailed", "user", None, "anonymous attempt"),
)


@pytest.fixture
def seeded(app):
    with app.app_context(), events.transaction() as conn:
        seed_data(conn)
        for event_type, entity, entity_id, reason in AUDIT_EVENTS:
            events.publish(event_type, entity=entity, entity_id=entity_id, reason=reason)
    return app


@pytest.fixture
def scheduler(seeded, client):
    sign_in(client, "sam.sched@example.test")
    return client


def assert_results(response, reasons):
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    count = len(reasons)
    assert f"{count} {'event' if count == 1 else 'events'} matched." in html
    actual = re.findall(r"<td>([^<]*)</td>\s*<td>[^<]*</td>\s*</tr>", html)
    assert actual == reasons
    return html


@pytest.mark.parametrize(
    ("query", "reasons"),
    [
        ({"type": "OverrideApplied"}, ["later approval", "other entity approval", "first approval"]),
        ({"entity": "crew_assignment"}, ["later approval", "blocked attempt", "first approval"]),
        ({"entity": "synthetic_override"}, ["other entity approval"]),
        ({"entity_id": "7"}, ["other entity approval", "blocked attempt", "first approval"]),
    ],
)
def test_audit_filters_individually(scheduler, query, reasons):
    assert_results(scheduler.get("/audit/", query_string=query), reasons)


def test_audit_combines_filters_and_keeps_form_values(scheduler):
    query = {"type": "OverrideApplied", "entity": "crew_assignment", "entity_id": "7"}
    html = assert_results(scheduler.get("/audit/", query_string=query), ["first approval"])
    form = html.split('<form method="get" action="/audit/">')[1].split("</form>")[0]
    assert '<option value="OverrideApplied" selected>' in form
    assert '<option value="crew_assignment" selected>' in form
    assert 'type="number" name="entity_id" min="1" step="1" value="7"' in form
    assert '<a href="/audit/">Clear filters</a>' in form
    assert "csrf_token" not in form
    options = re.findall(r'<option value="([^\"]+)"', form)
    assert options == sorted(events.EVENT_TYPES) + ["crew_assignment", "synthetic_override", "user"]


@pytest.mark.parametrize("query", [{}, {"type": "", "entity": "", "entity_id": ""}])
def test_audit_without_filters_lists_newest_first(scheduler, query):
    html = assert_results(scheduler.get("/audit/", query_string=query), [
        event[3] for event in reversed(AUDIT_EVENTS)
    ])
    assert "Rows are never changed or deleted." in html
    assert "Showing only the newest" not in html


def test_recent_events_still_works_without_arguments(seeded):
    with seeded.app_context():
        assert [row["reason"] for row in recent_events()] == [
            event[3] for event in reversed(AUDIT_EVENTS)
        ]


def test_audit_accepts_maximum_entity_id_with_no_matches(scheduler):
    response = scheduler.get("/audit/", query_string={"entity_id": str(2**63 - 1)})
    assert_results(response, [])


def test_audit_counts_all_matches_and_limits_display_to_newest_50(seeded, scheduler):
    with seeded.app_context(), events.transaction():
        for index in range(51):
            events.publish("LoginFailed", entity="user", entity_id=9001, reason=f"attempt {index:02}")

    response = scheduler.get("/audit/", query_string={"entity_id": "9001"})
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "51 events matched." in html
    assert "Showing only the newest 50 matching events." in html
    assert re.findall(r"<td>attempt (\d+)</td>", html) == [f"{index:02}" for index in range(50, 0, -1)]
    assert "anonymous attempt" not in html


@pytest.mark.parametrize(
    ("query", "message"),
    [
        ({"type": "UnknownEvent"}, "Choose an event type from the list."),
        ({"entity": "flight"}, "Choose an entity from the list."),
        ({"entity_id": "0"}, "Enter an entity ID"),
        ({"entity_id": "-1"}, "Enter an entity ID"),
        ({"entity_id": "1.5"}, "Enter an entity ID"),
        ({"entity_id": "2e1"}, "Enter an entity ID"),
        ({"entity_id": str(2**63)}, "Enter an entity ID"),
        ({"entity_id": "9" * 100}, "Enter an entity ID"),
        ({"type": ["OverrideApplied", "UnknownEvent"]}, "Enter at most one value"),
    ],
)
def test_t4_audit_invalid_filter_shows_friendly_error_and_no_results(scheduler, query, message):
    response = scheduler.get("/audit/", query_string=query)
    assert response.status_code == 400
    html = response.get_data(as_text=True)
    assert f'<p class="form-error" role="alert">{message}' in html
    assert "<table>" not in html
    assert "events matched" not in html


def test_t6_audit_allows_dispatcher(seeded, client):
    sign_in(client, "dana.ops@example.test")
    assert client.get("/audit/").status_code == 200


def test_t6_audit_forbids_passenger(seeded, client):
    sign_in(client, "pat.rivera@example.test")
    assert client.get("/audit/").status_code == 403


def test_t6_audit_redirects_signed_out_user_to_login(client):
    response = client.get("/audit/")
    assert response.status_code == 302
    assert response.location == "/login"


def test_audit_rejects_post(scheduler):
    assert scheduler.post("/audit/").status_code == 405


def test_audit_log_names_the_actor(seeded, scheduler):
    with seeded.app_context(), events.transaction():
        events.publish("OverrideApplied", entity="crew_assignment", entity_id=9,
                       actor_user_id=9003, reason="named actor")
        events.publish("OverrideApplied", entity="crew_assignment", entity_id=10,
                       actor_user_id=4242, reason="unknown actor")
    html = scheduler.get("/audit/").get_data(as_text=True)
    assert 'Sam Sched <span class="muted">(9003)</span>' in html
    assert re.search(r"<td>\s*4242\s*</td>", html)  # an id with no user still shows the id
