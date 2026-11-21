from flask import render_template

from ..identity.api import require_role
from . import bp


@bp.get("/")
@require_role("scheduler")
def home():
    return render_template(
        "placeholder.html",
        title="Crew scheduling",
        owner="Konner",
        planned=[
            "Assign a pilot to a flight; the Part 117 check runs first",
            "Conflict alert naming the rule that failed",
            "Replace the pilot, or override with a reason (re-checked)",
            "Every attempt recorded in the audit log",
        ],
    )
