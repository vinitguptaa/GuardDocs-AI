from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from database.db import get_db
from utils.email_alert import send_emergency_alert
from utils.ml_utils import FEATURE_NAMES, parse_prediction_form, predict_risk
from utils.security import login_required

prediction_bp = Blueprint("prediction", __name__)


@prediction_bp.route("/prediction", methods=["GET", "POST"])
@login_required
def prediction():
    result = None
    if request.method == "POST":
        try:
            features = parse_prediction_form(request.form)
            risk, confidence = predict_risk(features)
        except (ValueError, FileNotFoundError) as error:
            flash(str(error), "danger")
            return render_template("prediction.html", feature_names=FEATURE_NAMES)

        db = get_db()
        db.execute(
            """
            INSERT INTO predictions (
                user_id, stress_level, anxiety_level, depression_level, sleep_hours,
                social_interaction, mood_level, appetite_change, concentration_level,
                fatigue_level, result, confidence
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session["user_id"],
                features["stress_level"],
                features["anxiety_level"],
                features["depression_level"],
                features["sleep_hours"],
                features["social_interaction"],
                features["mood_level"],
                features["appetite_change"],
                features["concentration_level"],
                features["fatigue_level"],
                risk,
                confidence,
            ),
        )
        db.commit()
        result = {"risk": risk, "confidence": confidence}

        if risk == "High Risk":
            user = db.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
            contact = db.execute(
                "SELECT * FROM emergency_contacts WHERE user_id = ? AND alert_enabled = 1",
                (session["user_id"],),
            ).fetchone()
            if contact:
                _sent, message = send_emergency_alert(user, contact, risk, confidence)
                flash(message, "warning")

    return render_template("prediction.html", feature_names=FEATURE_NAMES, result=result)


@prediction_bp.route("/history")
@login_required
def history():
    predictions = get_db().execute(
        "SELECT * FROM predictions WHERE user_id = ? ORDER BY created_at DESC",
        (session["user_id"],),
    ).fetchall()
    return render_template("history.html", predictions=predictions)
