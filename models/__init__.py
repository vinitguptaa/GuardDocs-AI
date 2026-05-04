from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), default="owner")
    email_verified = db.Column(db.Boolean, default=False)
    verification_token = db.Column(db.String(120))
    reset_token = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    documents = db.relationship("Document", backref="creator", lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Document(db.Model):
    __tablename__ = "documents"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    content = db.Column(db.Text, default="")
    doc_type = db.Column(db.String(40), default="rich_text")
    file_path = db.Column(db.String(500))
    original_hash = db.Column(db.String(128))
    current_hash = db.Column(db.String(128))
    authenticity_status = db.Column(db.String(30), default="VERIFIED")
    is_deleted = db.Column(db.Boolean, default=False)
    unlock_at = db.Column(db.DateTime)
    expires_at = db.Column(db.DateTime)
    self_destruct_on_access = db.Column(db.Boolean, default=False)
    creator_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    versions = db.relationship("Version", backref="document", lazy=True, cascade="all, delete-orphan")
    permissions = db.relationship("Permission", backref="document", lazy=True, cascade="all, delete-orphan")


class Version(db.Model):
    __tablename__ = "versions"

    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey("documents.id"), nullable=False)
    editor_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    content = db.Column(db.Text, default="")
    content_hash = db.Column(db.String(128))
    note = db.Column(db.String(255), default="Auto-save")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Permission(db.Model):
    __tablename__ = "permissions"

    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey("documents.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    role = db.Column(db.String(30), default="viewer")
    unlock_at = db.Column(db.DateTime)
    expires_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    message = db.Column(db.String(500), nullable=False)
    category = db.Column(db.String(50), default="info")
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class QRCodeRecord(db.Model):
    __tablename__ = "qr_codes"

    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey("documents.id"), nullable=False)
    token = db.Column(db.String(120), unique=True, nullable=False, index=True)
    image_path = db.Column(db.String(500), nullable=False)
    expires_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class AISummary(db.Model):
    __tablename__ = "ai_summaries"

    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey("documents.id"), nullable=False)
    mode = db.Column(db.String(40), default="key_points")
    summary = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class ActivityLog(db.Model):
    __tablename__ = "activity_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    document_id = db.Column(db.Integer, db.ForeignKey("documents.id"))
    action = db.Column(db.String(120), nullable=False)
    detail = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class SecurityLog(db.Model):
    __tablename__ = "security_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    document_id = db.Column(db.Integer, db.ForeignKey("documents.id"))
    event_type = db.Column(db.String(120), nullable=False)
    ip_address = db.Column(db.String(80))
    severity = db.Column(db.String(30), default="low")
    detail = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
