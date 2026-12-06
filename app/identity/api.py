"""Identity API used by every other module. OWNER: Amey (starting point scaffolded by Konner in P-11).

Every route must use @require_role(...). The signed-in user's id and role come
from the session only; never trust a user id sent in the request.
"""
import functools
import json
import secrets
from datetime import UTC, datetime, timedelta

from flask import abort, redirect, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from .. import events
from ..db import get_db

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


def display_names(user_ids):
    """Read-only: {user id: display name} for the given ids. Unknown ids are left out.

    Added by Konner (P-44) so the audit log can show who acted without reading
    the users table itself.
    """
    ids = sorted({user_id for user_id in user_ids if isinstance(user_id, int)})
    if not ids:
        return {}
    rows = get_db().execute(
        "SELECT id, display_name FROM users WHERE id IN (SELECT value FROM json_each(?))",
        (json.dumps(ids),),
    ).fetchall()
    return {row["id"]: row["display_name"] for row in rows}


MAX_FAILURES = 5
LOCKOUT_DURATION = timedelta(minutes=15)
_DUMMY_PASSWORD_HASH = generate_password_hash(secrets.token_hex(32))


def authenticate(email, password):
    """Verify credentials and atomically record any failure and lockout."""
    with events.transaction() as conn:
        user = conn.execute(
            "SELECT id, display_name, role, password_hash, failed_logins, locked_until "
            "FROM users WHERE email = ? COLLATE NOCASE",
            (email.strip(),),
        ).fetchone()
        password_hash = user["password_hash"] if user else _DUMMY_PASSWORD_HASH
        password_matches = check_password_hash(password_hash, password)
        now = datetime.now(UTC)
        locked_until = user["locked_until"] if user else None
        locked = bool(locked_until and datetime.fromisoformat(locked_until) > now)

        if user and password_matches and not locked:
            if user["failed_logins"] or locked_until:
                conn.execute(
                    "UPDATE users SET failed_logins = 0, locked_until = NULL WHERE id = ?",
                    (user["id"],),
                )
            return user["id"], user["role"], user["display_name"]

        if user and not locked:
            failures = 1 if locked_until else user["failed_logins"] + 1
            lock_expiry = (now + LOCKOUT_DURATION).isoformat() if failures >= MAX_FAILURES else None
            conn.execute(
                "UPDATE users SET failed_logins = ?, locked_until = ? WHERE id = ?",
                (failures, lock_expiry, user["id"]),
            )
        events.publish(
            "LoginFailed",
            entity="user",
            entity_id=user["id"] if user else None,
            outcome="rejected",
        )
        return None
