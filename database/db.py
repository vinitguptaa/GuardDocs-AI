import sqlite3

from flask import current_app, g


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    with current_app.open_resource("database/schema.sql") as schema:
        db.executescript(schema.read().decode("utf8"))
    seed_counsellors()
    db.commit()


def seed_counsellors():
    # Counsellors are static for a beginner project, so the page can render without an admin panel.
    current_app.config["COUNSELLORS"] = [
        {
            "name": "Dr. Asha Mehra",
            "specialization": "Stress and anxiety management",
            "email": "asha.mehra@example.com",
            "availability": "Mon, Wed, Fri - 5:00 PM to 8:00 PM",
        },
        {
            "name": "Mr. Rohan Sen",
            "specialization": "Depression support and CBT",
            "email": "rohan.sen@example.com",
            "availability": "Tue, Thu - 4:00 PM to 7:00 PM",
        },
        {
            "name": "Ms. Kavya Nair",
            "specialization": "Sleep, lifestyle, and student wellbeing",
            "email": "kavya.nair@example.com",
            "availability": "Sat, Sun - 10:00 AM to 1:00 PM",
        },
    ]
