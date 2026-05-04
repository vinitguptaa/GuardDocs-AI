import os
from datetime import timedelta

from flask import Flask, render_template

from extensions import csrf, db, login_manager, socketio


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-guardian-docs-change-me")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL", "sqlite:///" + os.path.join(app.root_path, "database", "guardiandocs.db")
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["UPLOAD_FOLDER"] = os.path.join(app.root_path, "uploads")
    app.config["QR_FOLDER"] = os.path.join(app.root_path, "qr")
    app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=8)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["QR_FOLDER"], exist_ok=True)
    os.makedirs(os.path.join(app.root_path, "database"), exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    csrf.init_app(app)
    socketio.init_app(app, manage_session=False)

    from models import User
    from routes.auth import auth_bp
    from routes.documents import documents_bp
    from routes.main import main_bp
    from routes.security_routes import security_bp
    from routes.ai_routes import ai_bp
    from websocket.events import register_socket_events

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(documents_bp)
    app.register_blueprint(security_bp)
    app.register_blueprint(ai_bp)
    register_socket_events(socketio)

    with app.app_context():
        db.create_all()

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("404.html"), 404

    return app


if __name__ == "__main__":
    socketio.run(create_app(), host="127.0.0.1", port=5000, debug=True, use_reloader=False)
