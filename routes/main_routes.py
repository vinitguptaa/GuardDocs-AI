from flask import Blueprint, render_template, session

from database.db import get_db

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def home():
    return render_template("home.html")


@main_bp.route("/contact")
def contact():
    return render_template("contact.html")


@main_bp.route("/dashboard")
def dashboard():
    if not session.get("user_id"):
        return render_template("dashboard_public.html")

    db = get_db()
    user_id = session["user_id"]
    predictions = db.execute(
        "SELECT * FROM predictions WHERE user_id = ? ORDER BY created_at DESC LIMIT 8",
        (user_id,),
    ).fetchall()
    chats = db.execute(
        "SELECT * FROM chat_history WHERE user_id = ? ORDER BY created_at DESC LIMIT 6",
        (user_id,),
    ).fetchall()
    appointments = db.execute(
        "SELECT * FROM counsellor_requests WHERE user_id = ? ORDER BY created_at DESC",
        (user_id,),
    ).fetchall()
    return render_template(
        "dashboard.html",
        predictions=predictions,
        chats=chats,
        appointments=appointments,
    )
