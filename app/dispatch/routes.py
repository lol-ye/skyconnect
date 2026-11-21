from flask import render_template

from ..identity.api import require_role
from . import bp


@bp.get("/")
@require_role("dispatcher")
def home():
    return render_template(
        "placeholder.html",
        title="Dispatcher dashboard",
        owner="Amey",
        planned=[
            "Today's flights and their status",
            "Record a delay (publishes FlightDelayed)",
            "At-risk flag on affected flights",
            "Reservation-system outage switch for the failure test",
        ],
    )
