from datetime import datetime

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required

from extensions import db
from models import Document, Permission, QRCodeRecord, User, Version
from qr.generator import generate_document_qr, qr_is_valid
from utils.documents import (
    allowed_file,
    analyze_tampering,
    can_edit,
    can_view,
    create_version,
    diff_versions,
    extract_text,
    record_activity,
    save_upload,
    security_event,
    stable_hash,
)

documents_bp = Blueprint("documents", __name__, url_prefix="/documents")


@documents_bp.route("/new", methods=["POST"])
@login_required
def create_document():
    doc = Document(title=request.form.get("title") or "Untitled document", creator_id=current_user.id, content="")
    db.session.add(doc)
    db.session.flush()
    create_version(doc, current_user.id, "Document created")
    record_activity("document_created", current_user.id, doc.id, doc.title)
    db.session.commit()
    return redirect(url_for("documents.editor", document_id=doc.id))


@documents_bp.route("/upload", methods=["POST"])
@login_required
def upload_document():
    file = request.files.get("file")
    if not file or not allowed_file(file.filename):
        flash("Upload a PDF, text, markdown, or RTF file.", "error")
        return redirect(url_for("main.dashboard"))
    path, original_name = save_upload(file)
    content = extract_text(path)
    with open(path, "rb") as handle:
        file_hash = stable_hash(handle.read())
    doc = Document(
        title=request.form.get("title") or original_name,
        content=content,
        doc_type="pdf" if path.lower().endswith(".pdf") else "text",
        file_path=path,
        original_hash=file_hash,
        current_hash=file_hash,
        creator_id=current_user.id,
    )
    db.session.add(doc)
    db.session.flush()
    create_version(doc, current_user.id, "Initial upload")
    record_activity("document_uploaded", current_user.id, doc.id, original_name)
    db.session.commit()
    return redirect(url_for("documents.editor", document_id=doc.id))


@documents_bp.route("/<int:document_id>")
@login_required
def editor(document_id):
    doc = Document.query.get_or_404(document_id)
    if not can_view(current_user, doc):
        security_event("unauthorized_view_attempt", doc.id, current_user.id, request.remote_addr, "high")
        db.session.commit()
        abort(403)
    if doc.self_destruct_on_access and current_user.id != doc.creator_id:
        doc.is_deleted = True
        record_activity("self_destruct_triggered", current_user.id, doc.id)
        db.session.commit()
    versions = Version.query.filter_by(document_id=doc.id).order_by(Version.created_at.desc()).limit(20).all()
    return render_template("documents/editor.html", doc=doc, versions=versions, can_edit=can_edit(current_user, doc))


@documents_bp.route("/<int:document_id>/save", methods=["POST"])
@login_required
def save_document(document_id):
    doc = Document.query.get_or_404(document_id)
    if not can_edit(current_user, doc):
        abort(403)
    doc.title = request.form.get("title", doc.title)
    doc.content = request.form.get("content", "")
    create_version(doc, current_user.id)
    record_activity("document_saved", current_user.id, doc.id)
    db.session.commit()
    return {"ok": True, "updated_at": doc.updated_at.isoformat(), "hash": doc.current_hash}


@documents_bp.route("/<int:document_id>/delete", methods=["POST"])
@login_required
def delete_document(document_id):
    doc = Document.query.get_or_404(document_id)
    if current_user.id != doc.creator_id and current_user.role != "admin":
        abort(403)
    doc.is_deleted = True
    record_activity("document_deleted", current_user.id, doc.id)
    db.session.commit()
    return redirect(url_for("main.dashboard"))


@documents_bp.route("/<int:document_id>/restore", methods=["POST"])
@login_required
def restore_document(document_id):
    doc = Document.query.get_or_404(document_id)
    if current_user.id != doc.creator_id:
        abort(403)
    doc.is_deleted = False
    record_activity("document_restored", current_user.id, doc.id)
    db.session.commit()
    return redirect(url_for("documents.editor", document_id=doc.id))


@documents_bp.route("/<int:document_id>/permissions", methods=["POST"])
@login_required
def permissions(document_id):
    doc = Document.query.get_or_404(document_id)
    if current_user.id != doc.creator_id:
        abort(403)
    user = User.query.filter_by(email=request.form.get("email", "").strip().lower()).first()
    if not user:
        flash("That user does not exist yet.", "error")
        return redirect(url_for("documents.editor", document_id=doc.id))
    permission = Permission.query.filter_by(document_id=doc.id, user_id=user.id).first() or Permission(document_id=doc.id, user_id=user.id)
    permission.role = request.form.get("role", "viewer")
    permission.unlock_at = _parse_dt(request.form.get("unlock_at"))
    permission.expires_at = _parse_dt(request.form.get("expires_at"))
    db.session.add(permission)
    record_activity("permission_granted", current_user.id, doc.id, f"{user.email}: {permission.role}")
    db.session.commit()
    return redirect(url_for("documents.editor", document_id=doc.id))


@documents_bp.route("/<int:document_id>/timelock", methods=["POST"])
@login_required
def timelock(document_id):
    doc = Document.query.get_or_404(document_id)
    if current_user.id != doc.creator_id:
        abort(403)
    doc.unlock_at = _parse_dt(request.form.get("unlock_at"))
    doc.expires_at = _parse_dt(request.form.get("expires_at"))
    doc.self_destruct_on_access = bool(request.form.get("self_destruct_on_access"))
    record_activity("time_lock_updated", current_user.id, doc.id)
    db.session.commit()
    return redirect(url_for("documents.editor", document_id=doc.id))


@documents_bp.route("/<int:document_id>/qr", methods=["GET", "POST"])
@login_required
def qr_page(document_id):
    doc = Document.query.get_or_404(document_id)
    if current_user.id != doc.creator_id:
        abort(403)
    if request.method == "POST":
        generate_document_qr(doc, _parse_dt(request.form.get("expires_at")))
        db.session.commit()
    records = QRCodeRecord.query.filter_by(document_id=doc.id).order_by(QRCodeRecord.created_at.desc()).all()
    return render_template("documents/qr.html", doc=doc, records=records)


@documents_bp.route("/qr/<token>")
def qr_open(token):
    record = QRCodeRecord.query.filter_by(token=token).first_or_404()
    if not qr_is_valid(record):
        abort(410)
    return redirect(url_for("documents.editor", document_id=record.document_id))


@documents_bp.route("/qr-image/<int:qr_id>")
@login_required
def qr_image(qr_id):
    record = QRCodeRecord.query.get_or_404(qr_id)
    doc = Document.query.get_or_404(record.document_id)
    if current_user.id != doc.creator_id:
        abort(403)
    return send_file(record.image_path, mimetype="image/png")


@documents_bp.route("/<int:document_id>/versions/<int:version_id>/restore", methods=["POST"])
@login_required
def restore_version(document_id, version_id):
    doc = Document.query.get_or_404(document_id)
    if not can_edit(current_user, doc):
        abort(403)
    version = Version.query.filter_by(id=version_id, document_id=doc.id).first_or_404()
    doc.content = version.content
    create_version(doc, current_user.id, f"Restored version {version.id}")
    db.session.commit()
    return redirect(url_for("documents.editor", document_id=doc.id))


@documents_bp.route("/<int:document_id>/versions/<int:version_id>/diff")
@login_required
def version_diff(document_id, version_id):
    doc = Document.query.get_or_404(document_id)
    if not can_view(current_user, doc):
        abort(403)
    version = Version.query.filter_by(id=version_id, document_id=doc.id).first_or_404()
    return {"diff": diff_versions(version.content, doc.content)}


@documents_bp.route("/<int:document_id>/verify", methods=["POST"])
@login_required
def verify_document(document_id):
    doc = Document.query.get_or_404(document_id)
    if not can_view(current_user, doc):
        abort(403)
    status, flags = analyze_tampering(doc)
    if status != "VERIFIED":
        security_event("tampering_detected", doc.id, current_user.id, request.remote_addr, "high", "; ".join(flags))
    db.session.commit()
    return {"status": status, "flags": flags}


def _parse_dt(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None
