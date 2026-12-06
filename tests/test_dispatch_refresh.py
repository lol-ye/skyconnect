"""The dispatcher dashboard is the polling endpoint for both refresh regions."""

import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path

import pytest

from app import events
from app.dispatch.api import record_delay, set_reservation_outage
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


@pytest.fixture
def seeded(app):
    with app.app_context():
        with events.transaction() as conn:
            seed_data(conn)
    return app


@pytest.fixture
def dispatcher(seeded, client):
    sign_in(client, "dana.ops@example.test")
    return client


class DashboardTags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements_by_id = {}
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        assert not any(name.startswith("on") for name in fields)
        if "id" in fields:
            self.elements_by_id[fields["id"]] = fields
        if tag == "script":
            self.scripts.append(fields)


def dashboard_html(dispatcher):
    response = dispatcher.get("/dispatch/")
    assert response.status_code == 200
    return response.get_data(as_text=True)


def test_t8_dashboard_has_regions_live_status_and_refresh_interval(dispatcher):
    html = dashboard_html(dispatcher)
    tags = DashboardTags()
    tags.feed(html)

    assert {"flights-region", "outage-region"} <= tags.elements_by_id.keys()
    status = tags.elements_by_id["dispatch-refresh-status"]
    assert status["aria-live"] == "polite"
    assert 0 < int(status["data-refresh-ms"]) <= 5000
    assert any(
        script.get("src") == "/static/dispatch-refresh.js" and "defer" in script
        for script in tags.scripts
    )
    assert all(
        not content.strip()
        for content in re.findall(r"<script\b[^>]*>(.*?)</script\s*>", html, re.IGNORECASE | re.DOTALL)
    )


def test_dispatch_refresh_script_is_served_as_javascript(client):
    response = client.get("/static/dispatch-refresh.js")
    assert response.status_code == 200
    assert response.mimetype in {"text/javascript", "application/javascript"}
    script = response.get_data(as_text=True)
    assert "flights-region" in script
    assert "outage-region" in script


def test_t8_fresh_dashboard_shows_estimated_time_in_flights_region(seeded, dispatcher):
    def departure_cells(html):
        region = re.search(r'<div id="flights-region">(.*?)</table>', html, re.DOTALL)
        assert region is not None
        row = re.search(r'<th scope="row">SC101</th>(.*?)</tr>', region[1], re.DOTALL)
        assert row is not None
        return re.findall(r"<td>([^<]*)</td>", row[1])[1:3]

    scheduled, estimated = departure_cells(dashboard_html(dispatcher))
    assert scheduled.endswith("12:00")
    assert estimated == scheduled

    with seeded.app_context():
        record_delay(101, 37, "Synthetic weather delay", 9002)

    assert departure_cells(dashboard_html(dispatcher)) == [scheduled, scheduled[:-5] + "12:37"]


def test_on_time_flights_show_a_green_on_time_badge(seeded, dispatcher):
    def status_cell(html):
        row = re.search(r'<th scope="row">SC101</th>(.*?)</tr>', html, re.DOTALL)
        assert row is not None
        return row[1]

    cell = status_cell(dashboard_html(dispatcher))
    assert '<span class="badge badge-success">On Time</span>' in cell
    assert "Scheduled</span>" not in cell

    with seeded.app_context():
        record_delay(101, 30, "Synthetic weather delay", 9002)

    cell = status_cell(dashboard_html(dispatcher))
    assert '<span class="badge badge-warning">Delayed</span>' in cell
    assert "On Time" not in cell


def test_fresh_dashboard_shows_reservation_state_in_outage_region(seeded, dispatcher):
    with seeded.app_context():
        set_reservation_outage(True)

    html = dashboard_html(dispatcher)
    region = re.search(r'<section id="outage-region"[^>]*>(.*?)</section>', html, re.DOTALL)
    assert region is not None
    assert "<strong>Unavailable</strong>" in region[1]
    assert "Restore service" in region[1]


def test_t6_signed_out_dashboard_request_redirects_to_login(client):
    response = client.get("/dispatch/")
    assert response.status_code == 302
    assert response.location == "/login"


def test_dispatch_refresh_javascript_syntax():
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not on PATH")

    script = Path(__file__).resolve().parents[1] / "app" / "static" / "dispatch-refresh.js"
    result = subprocess.run([node, "--check", str(script)], capture_output=True, text=True)
    # On Windows, nvm can leave a launcher on PATH with no active runtime.
    if result.returncode and "No active Node.js version is configured" in result.stderr:
        pytest.skip("the Node.js launcher has no active runtime")
    assert result.returncode == 0, result.stderr
