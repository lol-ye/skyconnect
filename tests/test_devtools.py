"""The dev sign-in shortcut exists only when explicitly enabled."""
import pytest

from app import create_app
from app.db import init_db


@pytest.fixture
def dev_app(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-only",
            "DATABASE": str(tmp_path / "dev.sqlite"),
            "DEV_LOGIN": True,
            "WTF_CSRF_ENABLED": False,
        }
    )
    with app.app_context():
        init_db()
    return app


def test_dev_login_is_off_by_default(client):
    assert client.get("/dev/login").status_code == 404
    assert client.post("/dev/login", data={"role": "scheduler"}).status_code in (400, 404)
    assert b"Dev sign-in is ON" not in client.get("/login").data


def test_env_var_must_be_exactly_1(monkeypatch, tmp_path):
    monkeypatch.setenv("SKYCONNECT_DEV_LOGIN", "true")
    app = create_app({"TESTING": True, "SECRET_KEY": "t", "DATABASE": str(tmp_path / "x.sqlite")})
    assert app.config["DEV_LOGIN"] is False
    monkeypatch.setenv("SKYCONNECT_DEV_LOGIN", "1")
    app = create_app({"TESTING": True, "SECRET_KEY": "t", "DATABASE": str(tmp_path / "y.sqlite")})
    assert app.config["DEV_LOGIN"] is True


def test_dev_login_page_lists_roles_and_shows_banner(dev_app):
    page = dev_app.test_client().get("/dev/login")
    assert page.status_code == 200
    for role in (b"passenger", b"dispatcher", b"scheduler"):
        assert b"Sign in as " + role in page.data
    assert b"Dev sign-in is ON" in page.data


@pytest.mark.parametrize(
    "role,home,blocked",
    [("scheduler", "/crew/", "/passenger/"), ("dispatcher", "/dispatch/", "/crew/"), ("passenger", "/passenger/", "/crew/")],
)
def test_dev_sign_in_as_role(dev_app, role, home, blocked):
    client = dev_app.test_client()
    response = client.post("/dev/login", data={"role": role})
    assert response.headers["Location"] == "/"
    assert client.get("/").headers["Location"].endswith(home)
    assert client.get(home).status_code == 200
    assert client.get(blocked).status_code == 403  # role checks still apply


def test_dev_sign_in_rejects_unknown_role(dev_app):
    client = dev_app.test_client()
    assert client.post("/dev/login", data={"role": "admin"}).status_code == 400
    assert client.get("/crew/").status_code == 302  # still signed out


def test_dev_sign_in_still_needs_csrf_token(tmp_path):
    app = create_app(
        {"TESTING": True, "SECRET_KEY": "t", "DATABASE": str(tmp_path / "c.sqlite"), "DEV_LOGIN": True}
    )
    assert app.test_client().post("/dev/login", data={"role": "scheduler"}).status_code == 400
