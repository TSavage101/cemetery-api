import cloudinary
from flask import Flask, jsonify
from flask_cors import CORS

from config import Config
from app.extensions import db, migrate, ma


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # ── Extensions ──────────────────────────────────────────
    db.init_app(app)
    migrate.init_app(app, db)
    ma.init_app(app)
    CORS(app)

    # ── Cloudinary ──────────────────────────────────────────
    cloudinary.config(
        cloud_name=app.config.get("CLOUDINARY_CLOUD_NAME"),
        api_key=app.config.get("CLOUDINARY_API_KEY"),
        api_secret=app.config.get("CLOUDINARY_API_SECRET"),
        secure=True,
    )

    # ── Import models (so Alembic sees them) ────────────────
    from app import models  # noqa: F401

    # ── Blueprints ──────────────────────────────────────────
    from app.routes.posts import posts_bp
    from app.routes.likes import likes_bp
    from app.routes.tags import tags_bp

    app.register_blueprint(posts_bp)
    app.register_blueprint(likes_bp)
    app.register_blueprint(tags_bp)

    # ── Error Handlers ──────────────────────────────────────
    @app.errorhandler(400)
    def bad_request(e):
        return jsonify(error=e.description or "Bad request", status=400), 400

    @app.errorhandler(403)
    def forbidden(e):
        return jsonify(error=e.description or "Forbidden", status=403), 403

    @app.errorhandler(404)
    def not_found(e):
        return jsonify(error=e.description or "Not found", status=404), 404

    @app.errorhandler(422)
    def unprocessable(e):
        return jsonify(error=e.description or "Unprocessable entity", status=422), 422

    @app.errorhandler(500)
    def internal_error(e):
        return jsonify(error="Internal server error", status=500), 500

    return app
