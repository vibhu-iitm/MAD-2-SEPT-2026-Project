from pathlib import Path

from flask import Flask, abort, jsonify, send_from_directory
from flask_login import LoginManager
from sqlalchemy import inspect, text

from backend.models import SYSTEM_ADMIN_USER_ID, User, db
from backend.routes.admin import admin
from backend.routes.auth import auth
from backend.routes.staff import staff
from backend.routes.trekker import trekker

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"
login_manager = LoginManager()


@login_manager.user_loader
def load_user(user_id):
    return User.query.filter_by(id=int(user_id), is_deleted=False).first()


@login_manager.unauthorized_handler
def unauthorized():
    return jsonify(error="Authentication required"), 401


def create_app(config_overrides=None):
    app = Flask(
        __name__,
        instance_path=str(PROJECT_ROOT / "instance"),
        static_folder=None,
    )
    app.config.from_object("backend.config")
    if config_overrides:
        app.config.update(config_overrides)
    db.init_app(app)
    login_manager.init_app(app)

    app.register_blueprint(auth, url_prefix="/api/auth")
    app.register_blueprint(admin, url_prefix="/api/admin")
    app.register_blueprint(staff, url_prefix="/api/staff")
    app.register_blueprint(trekker, url_prefix="/api/trekker")

    @app.get("/", defaults={"path": ""})
    @app.get("/<path:path>")
    def serve_frontend(path):
        if path == "favicon.ico":
            abort(404)
        if not FRONTEND_DIST.is_dir():
            return jsonify(
                error="Build the Vue frontend with `npm run build` in the frontend folder."
            ), 503
        requested_file = FRONTEND_DIST / path
        if path and requested_file.is_file():
            return send_from_directory(FRONTEND_DIST, path)
        return send_from_directory(FRONTEND_DIST, "index.html")

    with app.app_context():
        db.create_all()
        user_columns = {
            column["name"] for column in inspect(db.engine).get_columns("user")
        }
        if "contact_number" not in user_columns:
            db.session.execute(
                text("ALTER TABLE user ADD COLUMN contact_number VARCHAR(30)")
            )
        profile_columns = {
            column["name"] for column in inspect(db.engine).get_columns("trekker_profile")
        }
        for column_name, column_type in (
            ("profile_photo_url", "VARCHAR(500)"),
            ("gender", "VARCHAR(30)"),
            ("blood_group", "VARCHAR(10)"),
        ):
            if column_name not in profile_columns:
                db.session.execute(
                    text(
                        "ALTER TABLE trekker_profile ADD COLUMN "
                        + column_name
                        + " "
                        + column_type
                    )
                )
        if db.engine.dialect.name == "sqlite":
            db.session.execute(
                text(
                    f"""
                    CREATE TRIGGER IF NOT EXISTS protect_system_admin_delete
                    BEFORE DELETE ON user
                    WHEN OLD.user_id = '{SYSTEM_ADMIN_USER_ID}'
                    BEGIN
                        SELECT RAISE(ABORT, 'The system admin account cannot be deleted');
                    END
                    """
                )
            )
            db.session.execute(
                text(
                    f"""
                    CREATE TRIGGER IF NOT EXISTS protect_system_admin_identity
                    BEFORE UPDATE OF user_id, role, is_deleted ON user
                    WHEN OLD.user_id = '{SYSTEM_ADMIN_USER_ID}'
                    AND (
                        NEW.user_id IS NOT '{SYSTEM_ADMIN_USER_ID}'
                        OR NEW.role IS NOT 'admin'
                        OR NEW.is_deleted IS NOT 0
                    )
                    BEGIN
                        SELECT RAISE(ABORT, 'The system admin identity cannot be changed or disabled');
                    END
                    """
                )
            )
        db.session.commit()

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
