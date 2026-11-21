from flask import render_template

from ..identity.api import require_role
from . import bp


@bp.get("/")
@require_role("passenger")
def home():
    return render_template(
        "placeholder.html",
        title="My trips",
        owner="Nicholas",
        planned=[
            "Inbox with delay notices",
            "Alternative flights for a delayed booking",
            "Rebook in one transaction, with a confirmation",
            "Friendly message when the reservation system is down",
        ],
    )
