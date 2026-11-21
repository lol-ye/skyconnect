"""Identity API used by every other module. OWNER: Amey (starting point scaffolded by Konner in P-11).

Every route must use @require_role(...). The signed-in user's id and role come
from the session only; never trust a user id sent in the request.

TODO(Amey): login with Werkzeug password hashing, lockout after 5 failures,
LoginFailed events (see PROJECT_PLAN.md, T1 and T2).
"""
import functools

from flask import abort, redirect, session, url_for

ROLES = frozenset({"passenger", "dispatcher", "scheduler"})

# Where each role lands after login.
ROLE_HOME = {
    "passenger": "passenger.home",
    "dispatcher": "dispatch.home",
    "scheduler": "crew.home",
}


def require_role(*roles):
    """Allow only signed-in users with one of these roles.

    Not signed in: redirect to the login page. Wrong role: 403.
    """
    unknown = set(roles) - ROLES
    if not roles or unknown:
        raise ValueError(f"require_role needs roles from {sorted(ROLES)}, got {roles!r}")

    def decorator(view):
        @functools.wraps(view)
        def wrapped(*args, **kwargs):
            if current_user_id() is None or current_role() is None:
                return redirect(url_for("identity.login"))
            if current_role() not in roles:
                abort(403)
            return view(*args, **kwargs)

        wrapped.allowed_roles = frozenset(roles)
        return wrapped

    return decorator


def current_user_id():
    return session.get("user_id")


def current_role():
    role = session.get("role")
    return role if role in ROLES else None
