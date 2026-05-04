from flask import Blueprint, render_template
from flask_login import login_required

from models import SecurityLog

security_bp = Blueprint("security", __name__, url_prefix="/security")


@security_bp.route("/logs")
@login_required
def logs():
    entries = SecurityLog.query.order_by(SecurityLog.created_at.desc()).limit(200).all()
    return render_template("security/logs.html", entries=entries)
