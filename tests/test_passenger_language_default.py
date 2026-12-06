"""By default passengers get English only: Spanish stays in i18n.py but is not offered (P-49)."""
import re

from app.passenger.i18n import DEFAULT_OFFERED, TRANSLATIONS

INBOX = "/passenger/inbox"
LANGUAGE = "/passenger/language"


def csrf_token(page):
    token = re.search(r'name="csrf_token" value="([^"]+)"', page)
    assert token is not None
    return token[1]


def test_spanish_translations_are_kept_but_not_offered():
    assert DEFAULT_OFFERED == ("en",)
    assert TRANSLATIONS["es"]["inbox"] == "Bandeja de entrada del pasajero"


def test_default_passenger_pages_have_no_language_switcher(client, login_as):
    login_as("passenger", 9001)
    page = client.get(INBOX).get_data(as_text=True)
    assert '<html lang="en">' in page
    assert LANGUAGE not in page
    assert "Español" not in page
    assert "<h1>Passenger inbox</h1>" in page


def test_t4_choosing_spanish_is_rejected_by_default(client, login_as):
    login_as("passenger", 9001)
    token = csrf_token(client.get(INBOX).get_data(as_text=True))
    response = client.post(LANGUAGE, data={"csrf_token": token, "lang": "es"})
    assert response.status_code == 400
    assert '<html lang="en">' in response.get_data(as_text=True)
    with client.session_transaction() as session:
        assert "lang" not in session


def test_a_spanish_session_falls_back_to_english_when_spanish_is_off(client, login_as):
    login_as("passenger", 9001)
    with client.session_transaction() as session:
        session["lang"] = "es"
    page = client.get(INBOX).get_data(as_text=True)
    assert '<html lang="en">' in page and "<h1>Passenger inbox</h1>" in page
