import os
import sys
from pathlib import Path

from flask import Flask, send_from_directory
from werkzeug.security import generate_password_hash

ROOT_FOLDER = Path(__file__).resolve().parent.parent
FRONTEND_FOLDER = ROOT_FOLDER / "frontend"
if str(ROOT_FOLDER) not in sys.path:
    sys.path.insert(0, str(ROOT_FOLDER))

from backend.models import User, db


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get(
        "TMA_SECRET_KEY", "change-this-secret-key-before-deployment"
    )
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        "sqlite:///" + str(ROOT_FOLDER / "tma_v2.db").replace("\\", "/")
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)

    from backend.routes import api

    app.register_blueprint(api)

    @app.get("/")
    def index():
        return send_from_directory(FRONTEND_FOLDER, "index.html")

    @app.get("/<path:page>")
    def frontend_page(page):
        if page.startswith("api/") or page.startswith("exports/"):
            return {"error": "Not found"}, 404
        return send_from_directory(FRONTEND_FOLDER, "index.html")

    @app.get("/frontend/<path:filename>")
    def frontend_file(filename):
        return send_from_directory(FRONTEND_FOLDER, filename)

    with app.app_context():
        db.create_all()
        admin = User.query.filter_by(username="admin").first()
        if admin is None:
            admin = User(
                username="admin",
                password_hash=generate_password_hash("admin123"),
                email="admin@tma.local",
                mobile="0000000000",
                role="admin",
                is_approved=True,
                is_active=True,
            )
            db.session.add(admin)
            db.session.commit()

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=os.environ.get("TMA_DEBUG") == "1")
