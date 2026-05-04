from flask import Blueprint, request
from flask_login import current_user, login_required

from ai.assistant import answer_question, summarize_document
from extensions import db
from models import AISummary, Document
from utils.documents import can_view, notify, record_activity

ai_bp = Blueprint("ai", __name__, url_prefix="/ai")


@ai_bp.route("/documents/<int:document_id>/summary", methods=["POST"])
@login_required
def summary(document_id):
    doc = Document.query.get_or_404(document_id)
    if not can_view(current_user, doc):
        return {"error": "Forbidden"}, 403
    mode = request.json.get("mode", "key_points") if request.is_json else request.form.get("mode", "key_points")
    text = summarize_document(doc.content, mode)
    db.session.add(AISummary(document_id=doc.id, mode=mode, summary=text))
    notify(current_user.id, f"AI summary completed for {doc.title}", "ai")
    record_activity("ai_summary_created", current_user.id, doc.id, mode)
    db.session.commit()
    return {"summary": text}


@ai_bp.route("/documents/<int:document_id>/assistant", methods=["POST"])
@login_required
def assistant(document_id):
    doc = Document.query.get_or_404(document_id)
    if not can_view(current_user, doc):
        return {"error": "Forbidden"}, 403
    question = request.json.get("question", "")
    answer = answer_question(doc.content, question)
    record_activity("ai_assistant_question", current_user.id, doc.id, question[:120])
    db.session.commit()
    return {"answer": answer}
