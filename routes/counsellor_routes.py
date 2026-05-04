from flask import Blueprint, current_app, flash, render_template, request, session

from database.db import get_db
from utils.security import login_required

counsellor_bp = Blueprint("counsellor", __name__)


@counsellor_bp.route("/counsellor", methods=["GET", "POST"])
@login_required
def counsellor():
    counsellors = current_app.config["COUNSELLORS"]
    if request.method == "POST":
        counsellor_name = request.form.get("counsellor_name", "").strip()
        preferred_date = request.form.get("preferred_date", "").strip()
        message = request.form.get("message", "").strip()

        if not all([counsellor_name, preferred_date, message]):
            flash("Please complete the appointment form.", "danger")
        else:
            db = get_db()
            db.execute(
                "INSERT INTO counsellor_requests (user_id, counsellor_name, preferred_date, message) VALUES (?, ?, ?, ?)",
                (session["user_id"], counsellor_name, preferred_date, message),
            )
            db.commit()
            flash("Counselling request submitted.", "success")

    requests = get_db().execute(
        "SELECT * FROM counsellor_requests WHERE user_id = ? ORDER BY created_at DESC",
        (session["user_id"],),
    ).fetchall()
    return render_template("counsellor.html", counsellors=counsellors, requests=requests)
