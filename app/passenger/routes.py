from flask import abort, render_template

from ..db import get_db
from ..dispatch import api as dispatch
from ..identity.api import current_user_id, require_role
from . import bp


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
        "SELECT flight_id FROM bookings WHERE id = ? AND user_id = ? "
        "AND status IN ('confirmed', 'rebooked')",
        (booking_id, current_user_id()),
    ).fetchone()
    if booking is None:
        abort(404)

    flights = dispatch.list_alternatives(booking["flight_id"])
    return render_template("passenger_alternatives.html", flights=flights, booking_id=booking_id)
