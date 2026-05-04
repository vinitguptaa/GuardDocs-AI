import os
import uuid
from datetime import datetime

import qrcode
from flask import current_app, url_for

from extensions import db
from models import QRCodeRecord


def generate_document_qr(document, expires_at=None):
    token = uuid.uuid4().hex
    live_url = url_for("documents.qr_open", token=token, _external=True)
    image_name = f"doc-{document.id}-{token}.png"
    image_path = os.path.join(current_app.config["QR_FOLDER"], image_name)
    img = qrcode.make(live_url)
    img.save(image_path)
    record = QRCodeRecord(document_id=document.id, token=token, image_path=image_path, expires_at=expires_at)
    db.session.add(record)
    return record


def qr_is_valid(record):
    return record and (not record.expires_at or datetime.utcnow() <= record.expires_at)
