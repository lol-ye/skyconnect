import pytest

from app import create_app
from app.db import init_db


@pytest.fixture
def app(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-only",
            "DATABASE": str(tmp_path / "test.sqlite"),
            "DEV_LOGIN": False,  # never depend on the shell's environment
        }
    )
    with app.app_context():
        init_db()
    return app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def login_as(client):
    """Put a signed-in user in the session without going through the login form."""

    def _login(role, user_id=1):
        with client.session_transaction() as s:
            s["user_id"] = user_id
            s["role"] = role

    return _login
