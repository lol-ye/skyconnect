"""Scaffold tests: the app starts, pages load for the right role, errors are friendly."""
import pytest

PAGES = [
    ("/dispatch/", "dispatcher"),
    ("/passenger/", "passenger"),
    ("/crew/", "scheduler"),
    ("/audit/", "scheduler"),
    ("/audit/", "dispatcher"),
]

WRONG_ROLE = [
    ("/dispatch/", "passenger"),
    ("/passenger/", "scheduler"),
    ("/crew/", "passenger"),
    ("/crew/", "dispatcher"),
    ("/audit/", "passenger"),
]

PUBLIC_ENDPOINTS = {"static", "index", "identity.login", "identity.logout", "devtools.login", "devtools.login_submit"}


def test_login_page_loads(client):
    assert client.get("/login").status_code == 200


def test_index_sends_signed_out_users_to_login(client):
    response = client.get("/")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


@pytest.mark.parametrize("role,home", [("passenger", "/passenger/"), ("dispatcher", "/dispatch/"), ("scheduler", "/crew/")])
def test_index_sends_each_role_home(client, login_as, role, home):
    login_as(role)
    assert client.get("/").headers["Location"].endswith(home)


@pytest.mark.parametrize("path,role", PAGES)
def test_pages_redirect_when_signed_out(client, path, role):
    response = client.get(path)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


@pytest.mark.parametrize("path,role", PAGES)
def test_pages_load_for_allowed_role(client, login_as, path, role):
    login_as(role)
    assert client.get(path).status_code == 200


@pytest.mark.parametrize("path,role", WRONG_ROLE)
def test_wrong_role_gets_friendly_403(client, login_as, path, role):
    login_as(role)
    response = client.get(path)
    assert response.status_code == 403
    assert b"have access to this page" in response.data  # "don't" is HTML-escaped


def test_unknown_role_in_session_is_treated_as_signed_out(client, login_as):
    login_as("admin")
    assert client.get("/crew/").status_code == 302


def test_every_route_declares_its_roles(app):
    """AGENTS.md rule: every non-public route uses @require_role."""
    for rule in app.url_map.iter_rules():
        if rule.endpoint in PUBLIC_ENDPOINTS:
            continue
        view = app.view_functions[rule.endpoint]
        assert getattr(view, "allowed_roles", None), f"{rule.rule} has no @require_role"


def test_unknown_page_is_friendly_404(client):
    response = client.get("/no-such-page")
    assert response.status_code == 404
    assert b"Page not found" in response.data


def test_logout_without_csrf_token_is_rejected(client, login_as):
    login_as("passenger")
    response = client.post("/logout")
    assert response.status_code == 400
    assert b"This form has expired" in response.data


def test_server_error_shows_friendly_page_not_stack_trace(app):
    app.config["PROPAGATE_EXCEPTIONS"] = False

    @app.get("/boom")
    def boom():
        raise RuntimeError("internal detail that users must not see")

    response = app.test_client().get("/boom")
    assert response.status_code == 500
    assert b"Something went wrong" in response.data
    assert b"internal detail" not in response.data
    assert b"Traceback" not in response.data
