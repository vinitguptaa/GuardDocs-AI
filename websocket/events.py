from flask import request
from flask_login import current_user
from flask_socketio import emit, join_room, leave_room

from extensions import db
from models import Document
from utils.documents import can_edit, can_view, create_version, record_activity


def register_socket_events(socketio):
    @socketio.on("join_document")
    def join_document(payload):
        doc = Document.query.get(payload.get("document_id"))
        if not doc or not current_user.is_authenticated or not can_view(current_user, doc):
            emit("access_denied", {"message": "You do not have access to this document."})
            return
        room = f"document:{doc.id}"
        join_room(room)
        emit("presence", {"user": current_user.name, "status": "joined"}, to=room, include_self=False)
        emit("document_state", {"content": doc.content, "title": doc.title})

    @socketio.on("leave_document")
    def leave_document_event(payload):
        room = f"document:{payload.get('document_id')}"
        leave_room(room)

    @socketio.on("typing")
    def typing(payload):
        room = f"document:{payload.get('document_id')}"
        emit("typing", {"user": current_user.name}, to=room, include_self=False)

    @socketio.on("document_change")
    def document_change(payload):
        doc = Document.query.get(payload.get("document_id"))
        if not doc or not current_user.is_authenticated or not can_edit(current_user, doc):
            emit("access_denied", {"message": "Only owners and editors can edit."})
            return
        doc.content = payload.get("content", "")
        doc.title = payload.get("title", doc.title)
        create_version(doc, current_user.id)
        record_activity("live_document_change", current_user.id, doc.id, request.sid)
        db.session.commit()
        emit(
            "document_patch",
            {"content": doc.content, "title": doc.title, "updated_by": current_user.name, "hash": doc.current_hash},
            to=f"document:{doc.id}",
            include_self=False,
        )
