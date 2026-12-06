"""Run T8 from the repo root with python -m scripts.t8_performance."""
import logging
import sqlite3
from datetime import UTC, datetime, timedelta
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from time import perf_counter

from werkzeug.serving import make_server

from app import create_app, events
from app.db import get_db, init_db
from app.seed import seed_data


def measure_notices(app):
    with app.app_context():
        # Keep SC105 actionable even when the benchmark runs after 14:00 UTC.
        tomorrow = datetime.now(UTC).date() + timedelta(days=1)
        init_db(lambda db: seed_data(db, schedule_day=tomorrow))
        db = get_db()
        flight = db.execute(
            "SELECT id, sched_dep FROM flights WHERE flight_number = ?", ("SC101",)
        ).fetchone()
        estimated = datetime.fromisoformat(flight["sched_dep"]) + timedelta(hours=3)
        start = perf_counter()
        with events.transaction():
            db.execute(
                "UPDATE flights SET status = 'delayed', est_dep = ?, version = version + 1 WHERE id = ?",
                (estimated.isoformat(), flight["id"]),
            )
            events.publish("FlightDelayed", entity="flight", entity_id=flight["id"],
                           actor_user_id=9002, new_value={"delay_minutes": 180})
        with sqlite3.connect(app.config["DATABASE"]) as reader:
            recipients = reader.execute(
                "SELECT user_id FROM notifications WHERE flight_id = ? ORDER BY user_id", (flight["id"],)
            ).fetchall()
            elapsed = perf_counter() - start
    correct = recipients == [(9001,), (9004,)]
    print(f"SC101 notice recipients {recipients}, committed and visible within {elapsed:.6f} s")
    return correct and elapsed <= 90


def measure_requests(app):
    # Prepare Pat's session outside the measured workload.
    client = app.test_client()
    with client.session_transaction() as session:
        session.update(user_id=9001, role="passenger", display_name="Pat Rivera")
    cookie = client.get_cookie(app.config["SESSION_COOKIE_NAME"])
    headers = {"Cookie": f"{cookie.key}={cookie.value}"}
    workload = [
        ("/passenger/inbox", b"180 minutes"),
        ("/passenger/bookings/1/alternatives", b"SC105"),
    ] * 100
    durations = []
    within_target = 0
    successful = 0
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    with make_server("127.0.0.1", 0, app) as server:
        worker = Thread(target=server.serve_forever)
        worker.start()
        try:
            for path, expected in workload:
                conn = HTTPConnection("127.0.0.1", server.server_port, timeout=10)
                start = perf_counter()
                try:
                    conn.request("GET", path, headers=headers)
                    response = conn.getresponse()
                    body = response.read()
                    elapsed = perf_counter() - start
                    valid = response.status == 200 and expected in body
                    successful += valid
                    within_target += valid and elapsed <= 3
                    durations.append(elapsed)
                finally:
                    conn.close()
        finally:
            server.shutdown()
            worker.join()
    print(f"{successful}/200 valid HTTP responses, {within_target}/200 within 3 s, "
          f"nearest-rank p95 {sorted(durations)[189]:.6f} s, max {max(durations):.6f} s")
    return within_target >= 190


def main():
    with TemporaryDirectory(prefix="skyconnect-t8-") as directory:
        app = create_app({"DATABASE": str(Path(directory) / "t8.sqlite"), "DEV_LOGIN": False})
        notice_pass = measure_notices(app)
        request_pass = measure_requests(app)
    print("Notice:", "PASS" if notice_pass else "FAIL", "| Requests:", "PASS" if request_pass else "FAIL")
    return 0 if notice_pass and request_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
