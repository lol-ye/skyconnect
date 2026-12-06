"""Passenger language coverage for the notification and rebooking workflows."""
import re
from datetime import UTC, datetime
from unittest.mock import patch

import pytest

from app import events
from app.db import get_db, init_db
from app.dispatch.api import set_reservation_outage
from app.passenger.i18n import TRANSLATIONS, translate
from app.seed import seed_data


INBOX = "/passenger/inbox"
ALTERNATIVES = "/passenger/bookings/1/alternatives"
LANGUAGE = "/passenger/language"
REBOOK = "/passenger/bookings/1/rebook"


def form_fields(page, action):
    form = re.search(rf'<form\b[^>]*action="{re.escape(action)}">(.*?)</form>', page, re.S)
    assert form is not None
    return dict(re.findall(r'<input\b[^>]*name="([^"]+)" value="([^"]*)"', form[1]))


def choose_language(client, lang, *, page=INBOX):
    fields = form_fields(client.get(page).get_data(as_text=True), LANGUAGE)
    return client.post(LANGUAGE, data={**fields, "lang": lang})


@pytest.fixture(autouse=True)
def spanish_offered(app):
    """Spanish is switched off by default (P-49); these tests switch it on to keep its translations tested."""
    app.config["PASSENGER_LANGUAGES"] = ("en", "es")


@pytest.fixture
def delayed_booking(app):
    now = datetime(2026, 12, 5, 13, tzinfo=UTC)
    with patch("app.dispatch.api.datetime", wraps=datetime) as clock:
        clock.now.return_value = now
        with app.app_context():
            init_db(lambda db: seed_data(db, schedule_day=now.date()))
            with events.transaction() as db:
                db.execute(
                    "UPDATE flights SET status = ?, est_dep = replace(sched_dep, 'T12:', 'T15:') "
                    "WHERE id = ?", ("delayed", 101),
                )
                events.publish("FlightDelayed", entity="flight", entity_id=101, actor_user_id=9002,
                               new_value={"flight_number": "SC101", "delay_minutes": 180})
                events.publish("FlightDelayed", entity="flight", entity_id=101, actor_user_id=9002)
                db.execute(
                    "INSERT INTO notifications (user_id, flight_id, message, created_at) VALUES (?, ?, ?, ?)",
                    (9001, 101, "A different notice from the airline.", now.isoformat()),
                )
        yield


@pytest.mark.parametrize(
    ("lang", "notice", "reference_notice", "departure", "rebook_button", "confirmation", "logout"),
    [
        ("en", "Your flight SC101 has been delayed by 180 minutes.",
         "Your flight (reference 101) has been delayed.", "Departure (UTC)", "Rebook",
         "Booking 1 was rebooked onto SC105.", "Log out"),
        ("es", "Tu vuelo SC101 se ha retrasado 180 minutos.",
         "Tu vuelo (referencia 101) se ha retrasado.", "Salida (UTC)", "Cambiar vuelo",
         "La reserva 1 se cambió al vuelo SC105.", "Cerrar sesión"),
    ],
    ids=["en", "es"],
)
def test_t3_localized_notification_and_rebooking(
    app, client, login_as, delayed_booking, lang, notice, reference_notice, departure,
    rebook_button, confirmation, logout,
):
    login_as("passenger", 9001)
    change = choose_language(client, lang)
    assert change.status_code == 302 and change.location == INBOX
    with client.session_transaction() as session:
        assert session["lang"] == lang

    inbox = client.get(change.location).get_data(as_text=True)
    assert f'<html lang="{lang}">' in inbox
    assert f'<option value="{lang}" lang="{lang}" selected>' in inbox
    assert all(name in inbox for name in ("English", "Español"))
    assert f"<p>{notice}</p>" in inbox
    assert f"<p>{reference_notice}</p>" in inbox
    assert "A different notice from the airline." in inbox
    assert f">{logout}</button>" in inbox
    assert f'href="{ALTERNATIVES}"' in inbox
    assert " UTC</time>" in inbox

    alternatives = client.get(ALTERNATIVES).get_data(as_text=True)
    assert f'<html lang="{lang}">' in alternatives
    assert f"<th>{departure}</th>" in alternatives
    assert f">{rebook_button}</button>" in alternatives
    assert "<td>SC105</td>" in alternatives and "<td>40</td>" in alternatives
    assert "14:00</time>" in alternatives
    response = client.post(REBOOK, data=form_fields(alternatives, REBOOK))
    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert f'<html lang="{lang}">' in page
    assert f"<p>{confirmation}</p>" in page
    assert form_fields(page, LANGUAGE)["next"] == "/passenger/"

    with app.app_context():
        stored = get_db().execute(
            "SELECT message FROM notifications WHERE user_id = ?", (9001,),
        ).fetchall()
        assert {row["message"] for row in stored} == {
            "Your flight SC101 has been delayed by 180 minutes.",
            "Your flight (reference 101) has been delayed.",
            "A different notice from the airline.",
        }


@pytest.mark.parametrize(("lang", "message"), [
    ("en", "Reservation system unavailable. Your original booking is unchanged."),
    ("es", "El sistema de reservas no está disponible. Tu reserva original sigue igual."),
], ids=["en", "es"])
def test_t7_localized_reservation_outage(app, client, login_as, delayed_booking, lang, message):
    login_as("passenger", 9001)
    assert choose_language(client, lang, page=ALTERNATIVES).location == ALTERNATIVES
    form = form_fields(client.get(ALTERNATIVES).get_data(as_text=True), REBOOK)
    with app.app_context():
        set_reservation_outage(True)
    response = client.post(REBOOK, data=form)
    assert response.status_code == 503
    page = response.get_data(as_text=True)
    assert f'<html lang="{lang}">' in page
    assert f"<p>{message}</p>" in page
    assert form_fields(page, LANGUAGE)["next"] == "/passenger/"
    with app.app_context():
        booking = get_db().execute("SELECT flight_id, version FROM bookings WHERE id = ?", (1,)).fetchone()
        assert tuple(booking) == (101, 1)


def test_english_default_and_missing_translation_fallback(client, login_as, monkeypatch):
    login_as("passenger", 9001)
    page = client.get(INBOX).get_data(as_text=True)
    assert '<html lang="en">' in page
    assert "<h1>Passenger inbox</h1>" in page
    assert "You have no flight notifications." in page
    monkeypatch.delitem(TRANSLATIONS["es"], "inbox")
    assert translate("es", "inbox") == "Passenger inbox"


@pytest.mark.parametrize("lang", ["pt", "ht"])
def test_t4_removed_languages_are_rejected(client, login_as, lang):
    login_as("passenger", 9001)
    response = choose_language(client, lang)
    assert response.status_code == 400
    with client.session_transaction() as session:
        assert session.get("lang", "en") == "en"
    inbox = client.get(INBOX).get_data(as_text=True)
    assert "Português" not in inbox and "Kreyòl" not in inbox


def test_t4_unknown_language_preserves_choice(client, login_as):
    login_as("passenger", 9001)
    assert choose_language(client, "es").status_code == 302
    response = choose_language(client, "fr")
    assert response.status_code == 400
    page = response.get_data(as_text=True)
    assert '<html lang="es">' in page
    assert "Elige uno de los idiomas disponibles." in page
    with client.session_transaction() as session:
        assert session["lang"] == "es"


def test_t4_language_requires_csrf(client, login_as):
    login_as("passenger", 9001)
    assert choose_language(client, "es").status_code == 302
    response = client.post(LANGUAGE, data={"lang": "en"})
    assert response.status_code == 400
    assert "Este formulario ha caducado" in response.get_data(as_text=True)
    with client.session_transaction() as session:
        assert session["lang"] == "es"


@pytest.mark.parametrize(("role", "user_id", "path", "heading"), [
    ("dispatcher", 9002, "/dispatch/flights", "Today's and upcoming flights"),
    ("scheduler", 9003, "/crew/", "Crew scheduling"),
])
def test_t6_language_is_passenger_only(client, login_as, role, user_id, path, heading):
    login_as(role, user_id)
    english_page = client.get(path).get_data(as_text=True)
    login_as("passenger", 9001)
    assert choose_language(client, "es").status_code == 302
    fields = form_fields(client.get(INBOX).get_data(as_text=True), LANGUAGE)
    login_as(role, user_id)
    page = client.get(path).get_data(as_text=True)
    assert '<html lang="en">' in page
    assert f"<h1>{heading}</h1>" in page
    assert "Prototype · synthetic data only" in page and "Log out" in page
    assert LANGUAGE not in page
    # Flask-WTF signs each request's token. Compare the rest of the rendered page.
    token_value = r'(name="csrf_token" value=")[^"]+'
    assert re.sub(token_value, r"\1TOKEN", page) == re.sub(token_value, r"\1TOKEN", english_page)
    response = client.post(LANGUAGE, data={**fields, "lang": "es"})
    assert response.status_code == 403
    with client.session_transaction() as session:
        assert session["lang"] == "es"


@pytest.mark.parametrize("target", [
    "https://example.test/passenger/inbox",
    "//example.test/passenger/inbox",
    "/passenger//example.test",
    "/passenger/../dispatch/flights",
    "/passenger/%2e%2e/dispatch/flights",
    "/passenger/\\example.test",
    "/dispatch/flights",
    "",
])
def test_t4_language_redirect_stays_in_passenger_pages(client, login_as, target):
    login_as("passenger", 9001)
    fields = form_fields(client.get(INBOX).get_data(as_text=True), LANGUAGE)
    response = client.post(LANGUAGE, data={**fields, "lang": "es", "next": target})
    assert response.status_code == 302
    assert response.location == "/passenger/"
