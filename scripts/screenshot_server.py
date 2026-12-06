"""Serve SkyConnect on a throwaway, freshly seeded database for scripts/take_screenshots.mjs.

Usage: python scripts/screenshot_server.py PORT
The real database in instance/ is never touched. Synthetic seed data only.
"""
import sys
import tempfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

from app import create_app  # noqa: E402
from app.db import init_db  # noqa: E402
from app.seed import demo_anchor, seed_data  # noqa: E402


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5098
    db_path = Path(tempfile.mkdtemp(prefix="skyconnect-shots-")) / "screenshots.sqlite"
    app = create_app({"DATABASE": str(db_path)})
    with app.app_context():
        anchor = demo_anchor()
        init_db(lambda conn: seed_data(conn, anchor=anchor))
    app.run(host="127.0.0.1", port=port, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
