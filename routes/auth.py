import secrets

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from extensions import db
from models import User
from utils.documents import record_activity

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        if User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "error")
            return redirect(url_for("auth.signup"))
        user = User(name=request.form.get("name", "Guardian User"), email=email, verification_token=secrets.token_urlsafe(24))
        user.set_password(request.form.get("password", ""))
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash("Account created. Email verification token generated for mail integration.", "success")
        return redirect(url_for("main.dashboard"))
    return render_template("auth/signup.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(email=request.form.get("email", "").strip().lower()).first()
        if user and user.check_password(request.form.get("password", "")):
            login_user(user)
            record_activity("login", user_id=user.id, detail="User signed in")
            db.session.commit()
            return redirect(url_for("main.dashboard"))
        flash("Invalid email or password.", "error")
    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("main.landing"))


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    token = None
    if request.method == "POST":
        user = User.query.filter_by(email=request.form.get("email", "").strip().lower()).first()
        if user:
            user.reset_token = secrets.token_urlsafe(24)
            token = user.reset_token
            db.session.commit()
        flash("If the account exists, a reset token has been generated.", "success")
    return render_template("auth/forgot_password.html", token=token)


@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    user = User.query.filter_by(reset_token=token).first_or_404()
    if request.method == "POST":
        user.set_password(request.form.get("password", ""))
        user.reset_token = None
        db.session.commit()
        flash("Password updated. You can log in now.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/reset_password.html")


@auth_bp.route("/verify/<token>")
@login_required
def verify_email(token):
    if current_user.verification_token == token:
        current_user.email_verified = True
        current_user.verification_token = None
        db.session.commit()
        flash("Email verified.", "success")
    return redirect(url_for("main.dashboard"))
