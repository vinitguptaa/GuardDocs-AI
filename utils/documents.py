import difflib
import hashlib
import os
import re
import uuid
from datetime import datetime

import pdfplumber
from flask import current_app
from werkzeug.utils import secure_filename

from extensions import db
from models import ActivityLog, Document, Notification, Permission, SecurityLog, Version

ALLOWED_EXTENSIONS = {"pdf", "txt", "md", "rtf"}


def stable_hash(data):
    if isinstance(data, str):
        data = data.encode("utf-8", errors="ignore")
    return hashlib.sha256(data or b"").hexdigest()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def save_upload(file_storage):
    filename = secure_filename(file_storage.filename)
    ext = filename.rsplit(".", 1)[1].lower()
    safe_name = f"{uuid.uuid4().hex}.{ext}"
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], safe_name)
    file_storage.save(path)
    return path, filename


def extract_text(path):
    if path.lower().endswith(".pdf"):
        text = []
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                text.append(page.extract_text() or "")
        return "\n".join(text).strip()
    with open(path, "r", encoding="utf-8", errors="ignore") as handle:
        return handle.read()


def user_document_role(user, document):
    if not user or not document:
        return None
    if user.id == document.creator_id or user.role == "admin":
        return "owner"
    permission = Permission.query.filter_by(document_id=document.id, user_id=user.id).first()
    return permission.role if permission else None


def can_view(user, document):
    role = user_document_role(user, document)
    now = datetime.utcnow()
    if not role or document.is_deleted:
        return False
    if document.unlock_at and now < document.unlock_at:
        return False
    if document.expires_at and now > document.expires_at:
        return False
    permission = Permission.query.filter_by(document_id=document.id, user_id=user.id).first()
    if permission:
        if permission.unlock_at and now < permission.unlock_at:
            return False
        if permission.expires_at and now > permission.expires_at:
            return False
    return True


def can_edit(user, document):
    return can_view(user, document) and user_document_role(user, document) in {"owner", "editor"}


def create_version(document, user_id=None, note="Auto-save"):
    version = Version(
        document_id=document.id,
        editor_id=user_id,
        content=document.content or "",
        content_hash=stable_hash(document.content or ""),
        note=note,
    )
    document.current_hash = version.content_hash
    db.session.add(version)
    return version


def record_activity(action, user_id=None, document_id=None, detail=None):
    db.session.add(ActivityLog(action=action, user_id=user_id, document_id=document_id, detail=detail))


def notify(user_id, message, category="info"):
    db.session.add(Notification(user_id=user_id, message=message, category=category))


def security_event(event_type, document_id=None, user_id=None, ip_address=None, severity="low", detail=None):
    db.session.add(
        SecurityLog(
            event_type=event_type,
            document_id=document_id,
            user_id=user_id,
            ip_address=ip_address,
            severity=severity,
            detail=detail,
        )
    )


def analyze_tampering(document):
    flags = []
    content_hash = stable_hash(document.content or "")
    file_hash = None
    if document.file_path and os.path.exists(document.file_path):
        with open(document.file_path, "rb") as handle:
            file_hash = stable_hash(handle.read())
        if document.file_path.lower().endswith(".pdf"):
            try:
                with pdfplumber.open(document.file_path) as pdf:
                    meta = pdf.metadata or {}
                suspicious_keys = ["ModDate", "Producer", "Creator"]
                if any(meta.get(key) for key in suspicious_keys):
                    flags.append("PDF metadata contains modification markers.")
            except Exception as exc:
                flags.append(f"PDF metadata could not be read: {exc}")
    comparison_hash = file_hash or content_hash
    if document.original_hash and comparison_hash != document.original_hash:
        flags.append("Current document hash differs from original upload hash.")
    if flags:
        document.authenticity_status = "SUSPICIOUS" if len(flags) > 1 else "MODIFIED"
    else:
        document.authenticity_status = "VERIFIED"
    document.current_hash = comparison_hash
    return document.authenticity_status, flags


def diff_versions(old_content, new_content):
    old_lines = (old_content or "").splitlines()
    new_lines = (new_content or "").splitlines()
    return "\n".join(difflib.unified_diff(old_lines, new_lines, fromfile="previous", tofile="current", lineterm=""))


def plain_preview(content, limit=180):
    text = re.sub(r"\s+", " ", content or "").strip()
    return text[:limit] + ("..." if len(text) > limit else "")
