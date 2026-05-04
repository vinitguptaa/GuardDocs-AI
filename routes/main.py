from flask import Blueprint, render_template
from flask_login import current_user, login_required

from models import ActivityLog, Document, Notification, SecurityLog
from utils.documents import plain_preview

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def landing():
    return render_template("landing.html")


@main_bp.route("/dashboard")
@login_required
def dashboard():
    documents = Document.query.filter_by(creator_id=current_user.id, is_deleted=False).order_by(Document.updated_at.desc()).all()
    deleted = Document.query.filter_by(creator_id=current_user.id, is_deleted=True).count()
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).limit(6).all()
    security_events = SecurityLog.query.order_by(SecurityLog.created_at.desc()).limit(5).all()
    return render_template(
        "dashboard.html",
        documents=documents,
        deleted=deleted,
        notifications=notifications,
        security_events=security_events,
        preview=plain_preview,
    )


@main_bp.route("/activity")
@login_required
def activity():
    logs = ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(100).all()
    return render_template("activity.html", logs=logs)


@main_bp.route("/settings")
@login_required
def settings():
    return render_template("settings/index.html")
