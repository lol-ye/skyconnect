"""Database foundation and T5 transaction checks against disposable SQLite files."""
from datetime import datetime

import pytest
from werkzeug.security import check_password_hash

from app import events
from app.compliance import api as compliance
from app.db import get_db, init_db


def reset(app):
    result = app.test_cli_runner().invoke(args=["reset-db"])
    assert result.exit_code == 0, result.exception
    assert "Database reset and seeded." in result.output


def test_two_resets_restore_demo(app):
    snapshots = []
    for run in (1, 2):
        reset(app)
        with app.app_context():
            db = get_db()
            assert db.execute("PRAGMA foreign_key_check").fetchall() == []
            hashes = db.execute("SELECT password_hash FROM users ORDER BY id").fetchall()
            assert len(hashes) == 4
            # Compare the whole dump except random password salts. Verify those separately.
            snapshot = "\n".join(db.iterdump())
            for (password_hash,) in hashes:
                assert check_password_hash(password_hash, "SkyConnect-demo")
                snapshot = snapshot.replace(password_hash, "<verified hash>")
            snapshots.append(snapshot)
            trip = db.execute(
                "SELECT u.display_name, b.id, b.status, f.flight_number, f.origin, f.destination, "
                "f.sched_dep, a.flight_number, a.sched_dep, a.seats_available "
                "FROM users u JOIN bookings b ON u.id = b.user_id JOIN flights f ON b.flight_id = f.id "
                "JOIN flights a ON a.origin = f.origin AND a.destination = f.destination "
                "AND a.sched_dep > f.sched_dep AND a.seats_available > 0 AND a.status = 'scheduled' "
                "WHERE u.email = ?", ("pat.rivera@example.test",),
            ).fetchone()
            assert tuple(trip)[:6] == ("Pat Rivera", 1, "confirmed", "SC101", "MIA", "ATL")
            assert trip[7] == "SC105"
            print(f"reset {run}", *trip)
            flight = db.execute("SELECT sched_dep, sched_arr FROM flights WHERE id = ?", (205,)).fetchone()
            start, end = map(datetime.fromisoformat, flight)
            assert compliance.check(1, start, end).rule == compliance.RULE_REST
            assert compliance.check(2, start, end).passed
            if run == 1:
                with events.transaction():
                    db.execute("UPDATE flights SET status = ? WHERE id = ?", ("delayed", 101))
                    events.publish("FlightDelayed", entity="flight", entity_id=101)
    assert snapshots[0] == snapshots[1]


def test_failed_reset_restores_previous_data(app):
    reset(app)

    def broken_seed(conn):
        assert conn.execute("SELECT count(*) FROM bookings").fetchone()[0] == 0
        raise ValueError("seed failed")

    with app.app_context():
        with pytest.raises(ValueError, match="seed failed"):
            init_db(broken_seed)
        assert get_db().execute("SELECT count(*) FROM bookings").fetchone()[0] == 2


def test_t5_assignment_and_audit_rollback_then_retry(app):
    reset(app)

    def write_assignment(fail):
        with events.transaction() as db:
            assignment = db.execute(
                "INSERT INTO crew_assignments (crew_id, flight_id, assigned_role, assignment_start, "
                "assignment_end, status) SELECT ?, id, ?, sched_dep, sched_arr, ? FROM flights WHERE id = ?",
                (2, "first_officer", "approved", 205),
            )
            if fail:
                raise ValueError("before audit")
            events.publish("CrewAssignmentApproved", entity="assignment", entity_id=assignment.lastrowid)

    with app.app_context():
        with pytest.raises(ValueError, match="before audit"):
            write_assignment(True)
        db = get_db()
        assert db.execute("SELECT count(*) FROM crew_assignments").fetchone()[0] == 0
        assert db.execute("SELECT count(*) FROM event_history").fetchone()[0] == 0
        write_assignment(False)
    # A new connection sees the committed pair.
    with app.app_context():
        assert get_db().execute(
            "SELECT count(*) FROM crew_assignments a JOIN event_history e ON a.id = e.entity_id "
            "WHERE e.type = ?", ("CrewAssignmentApproved",)
        ).fetchone()[0] == 1
