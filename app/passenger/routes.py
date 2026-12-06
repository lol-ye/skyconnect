import re
from functools import partial
from uuid import uuid4

from flask import abort, current_app, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFError

from ..db import get_db
from ..dispatch import api as dispatch
from ..identity.api import current_user_id, require_role
from . import bp, i18n, rebooking


def offered_languages():
    """The languages passengers may choose: English, plus any enabled in PASSENGER_LANGUAGES."""
    codes = current_app.config.get("PASSENGER_LANGUAGES", i18n.DEFAULT_OFFERED)
    return {code: i18n.LANGUAGES[code] for code in i18n.LANGUAGES if code == "en" or code in codes}


def passenger_language():
    lang = session.get("lang", "en")
    return lang if lang in offered_languages() else "en"


@bp.context_processor
def language_context():
    if session.get("role") != "passenger" or current_user_id() is None:
        return {}

    lang = passenger_language()
    return {
        "passenger_lang": lang,
        "passenger_languages": offered_languages(),
        "passenger_t": partial(i18n.translate, lang),
        "passenger_notice": partial(i18n.translate_notice, lang),
        "language_return_to": request.path if request.method == "GET" else url_for("passenger.home"),
    }


def passenger_error(title_key, message_key, status):
    if session.get("role") != "passenger" or current_user_id() is None:
        return render_template(
            "error.html", code=status, title=i18n.translate("en", title_key),
            message=i18n.translate("en", message_key),
        ), status

    lang = passenger_language()
    return render_template(
        "passenger_confirmation.html",
        error_title=i18n.translate(lang, title_key),
        error_message=i18n.translate(lang, message_key),
        language_return_to=url_for("passenger.home"),
    ), status


@bp.errorhandler(CSRFError)
def expired_form(error):
    return passenger_error("expired_form", "reload_page", error.code)


@bp.errorhandler(400)
@bp.errorhandler(404)
@bp.errorhandler(500)
def request_error(error):
    title_key, message_key = {
        400: ("bad_request", "check_form"),
        404: ("not_found", "page_unavailable"),
        500: ("unexpected_error", "try_again"),
    }[error.code]
    return passenger_error(title_key, message_key, error.code)


@bp.post("/language")
@require_role("passenger")
def set_language():
    lang = request.form.get("lang")
    if lang not in offered_languages():
        return passenger_error("bad_request", "invalid_language", 400)

    session["lang"] = lang
    target = request.form.get("next", "")
    # Passenger page paths use plain segments. Exclude empty segments, traversal and escapes.
    if not re.fullmatch(r"/passenger/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]*", target):
        target = url_for("passenger.home")
    return redirect(target)


@bp.get("/inbox")
@bp.get("/")
@require_role("passenger")
def home():
    notices = get_db().execute(
        "SELECT n.id, n.message, n.created_at, b.id AS booking_id FROM notifications n "
        "LEFT JOIN bookings b ON b.user_id = n.user_id AND b.flight_id = n.flight_id "
        "AND b.status IN ('confirmed', 'rebooked') WHERE n.user_id = ? "
        "ORDER BY n.created_at DESC, n.id DESC, b.id", (current_user_id(),),
    ).fetchall()
    inbox = {}
    for row in notices:
        notice = inbox.setdefault(row["id"], {
            "message": row["message"], "created_at": row["created_at"], "booking_ids": [],
        })
        if row["booking_id"] is not None:
            notice["booking_ids"].append(row["booking_id"])
    return render_template("passenger_inbox.html", notices=inbox.values())


@bp.get("/bookings/<int:booking_id>/alternatives")
@require_role("passenger")
def alternatives(booking_id):
    booking = get_db().execute(
        "SELECT flight_id, version FROM bookings WHERE id = ? AND user_id = ? "
        "AND status IN ('confirmed', 'rebooked')",
        (booking_id, current_user_id()),
    ).fetchone()
    if booking is None:
        abort(404)

    flights = dispatch.list_alternatives(booking["flight_id"])
    return render_template("passenger_alternatives.html", flights=flights, booking_id=booking_id,
                           version=booking["version"], request_id=str(uuid4()))


@bp.post("/bookings/<int:booking_id>/rebook")
@require_role("passenger")
def rebook(booking_id):
    target = request.form.get("to_flight_id", type=int)
    version = request.form.get("version", type=int)
    request_id = request.form.get("request_id", "").strip()
    if not target or not version or min(target, version) < 1 or not 1 <= len(request_id) <= 128:
        abort(400)
    if booking_id > 2**63 - 1:
        abort(404)
    try:
        number = rebooking.rebook(booking_id, current_user_id(), target, version, request_id)
    except rebooking.RebookingError as exc:
        return passenger_error("rebooking_failed", exc.message_key, exc.status)
    except dispatch.SeatTransferConflict:
        return passenger_error("rebooking_failed", "seats_changed", 409)
    return render_template("passenger_confirmation.html", booking_id=booking_id, flight_number=number)
