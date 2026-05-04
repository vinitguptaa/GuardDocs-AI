from flask import Blueprint, render_template, request, session

from chatbot.bot import get_bot_response
from database.db import get_db
from utils.security import login_required

chatbot_bp = Blueprint("chatbot", __name__)


@chatbot_bp.route("/chatbot", methods=["GET", "POST"])
@login_required
def chatbot():
    if request.method == "POST":
        message = request.form.get("message", "").strip()
        if message:
            db = get_db()
            history = db.execute(
                "SELECT user_message, bot_response FROM chat_history WHERE user_id = ? ORDER BY created_at DESC LIMIT 6",
                (session["user_id"],),
            ).fetchall()
            response, emotion = get_bot_response(message, list(reversed(history)))
            db.execute(
                "INSERT INTO chat_history (user_id, user_message, bot_response, emotion) VALUES (?, ?, ?, ?)",
                (session["user_id"], message, response, emotion),
            )
            db.commit()

    chats = get_db().execute(
        "SELECT * FROM chat_history WHERE user_id = ? ORDER BY created_at DESC LIMIT 12",
        (session["user_id"],),
    ).fetchall()
    return render_template("chatbot.html", chats=reversed(chats))
