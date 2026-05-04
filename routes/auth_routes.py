import sqlite3

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from database.db import get_db
from utils.security import generate_reset_token, hash_password, login_required, verify_password

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        phone = request.form.get("phone", "").strip()
        age = request.form.get("age", "").strip()
        gender = request.form.get("gender", "").strip()
        nominee_name = request.form.get("nominee_name", "").strip()
        nominee_email = request.form.get("nominee_email", "").strip().lower()
        nominee_phone = request.form.get("nominee_phone", "").strip()

        if not all([name, email, password, nominee_name, nominee_email, nominee_phone]):
            flash("Please fill all required fields.", "danger")
            return render_template("signup.html")
        if len(password) < 8:
            flash("Password must be at least 8 characters.", "danger")
            return render_template("signup.html")
        if phone and (not phone.isdigit() or len(phone) != 10):
            flash("Phone number must be exactly 10 digits.", "danger")
            return render_template("signup.html")
        if not nominee_phone.isdigit() or len(nominee_phone) != 10:
            flash("Nominee phone number must be exactly 10 digits.", "danger")
            return render_template("signup.html")

        db = get_db()
        try:
            cursor = db.execute(
                "INSERT INTO users (name, email, password_hash, phone, age, gender) VALUES (?, ?, ?, ?, ?, ?)",
                (name, email, hash_password(password), phone, age or None, gender),
            )
            db.execute(
                "INSERT INTO emergency_contacts (user_id, nominee_name, nominee_email, nominee_phone) VALUES (?, ?, ?, ?)",
                (cursor.lastrowid, nominee_name, nominee_email, nominee_phone),
            )
            db.commit()
        except sqlite3.IntegrityError:
            flash("An account with this email already exists.", "danger")
            return render_template("signup.html")

        flash("Signup successful. Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("signup.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

        if user is None or not verify_password(user["password_hash"], password):
            flash("Invalid email or password.", "danger")
            return render_template("login.html")

        session.clear()
        session["user_id"] = user["id"]
        session["user_name"] = user["name"]
        flash("Welcome back.", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.home"))


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    token = None
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user:
            token = generate_reset_token()
            db = get_db()
            db.execute("UPDATE users SET reset_token = ? WHERE id = ?", (token, user["id"]))
            db.commit()
        flash("If the email exists, a reset token has been generated for this demo.", "info")
    return render_template("forgot_password.html", token=token)


@auth_bp.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    if request.method == "POST":
        token = request.form.get("token", "").strip()
        password = request.form.get("password", "")
        if len(password) < 8:
            flash("Password must be at least 8 characters.", "danger")
            return render_template("reset_password.html")
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE reset_token = ?", (token,)).fetchone()
        if not user:
            flash("Invalid reset token.", "danger")
            return render_template("reset_password.html")
        db.execute(
            "UPDATE users SET password_hash = ?, reset_token = NULL WHERE id = ?",
            (hash_password(password), user["id"]),
        )
        db.commit()
        flash("Password updated. Please log in.", "success")
        return redirect(url_for("auth.login"))
    return render_template("reset_password.html")


@auth_bp.route("/profile")
@login_required
def profile():
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    contact = db.execute(
        "SELECT * FROM emergency_contacts WHERE user_id = ?",
        (session["user_id"],),
    ).fetchone()
    return render_template("profile.html", user=user, contact=contact)
