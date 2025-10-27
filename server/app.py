# server/app.py
import os
from flask import Flask, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

from werkzeug.exceptions import HTTPException
from marshmallow import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from extensions import db, jwt, api, scheduler
from datetime import timedelta

load_dotenv()


def create_app():
    app = Flask(__name__)

    app.config.update(
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        JWT_SECRET_KEY=os.getenv("JWT_SECRET_KEY", "dev-jwt"),
        JWT_ACCESS_TOKEN_EXPIRES=timedelta(days=1),  # Token expires after 1 day

        API_TITLE="Secondhand API",
        API_VERSION="v1",
        OPENAPI_VERSION="3.0.3",
        OPENAPI_URL_PREFIX="/",
        OPENAPI_SWAGGER_UI_PATH="/docs",
        OPENAPI_SWAGGER_UI_URL="https://cdn.jsdelivr.net/npm/swagger-ui-dist/",

        # APScheduler
        SCHEDULER_API_ENABLED=False,
        SCHEDULER_TIMEZONE="UTC",

        DEV_MODE=os.getenv("DEV_MODE", "true").lower() in ("1", "true", "yes"),
    )

    # ---- Extensions ----
    CORS(app)
    db.init_app(app)
    jwt.init_app(app)
    api.init_app(app)
    scheduler.init_app(app)

    # ---- Blueprints ----
    from resources.auth import blp as AuthBP
    from resources.negotiations import blp as NegoBP
    from resources.listings import blp as ListingsBP
    from resources.public import blp as PublicBP
    from resources.user import blp as UserBP
    api.register_blueprint(AuthBP)
    api.register_blueprint(NegoBP)
    api.register_blueprint(ListingsBP)
    api.register_blueprint(PublicBP)
    api.register_blueprint(UserBP)

    # ---- Unified error handlers ----
    @app.errorhandler(HTTPException)
    def handle_http_error(e: HTTPException):

        return jsonify({
            "code": e.code or 500,
            "message": e.name or "Internal Server Error",
            "details": e.description,
        }), e.code or 500

    @app.errorhandler(ValidationError)
    def handle_validation_error(e: ValidationError):

        return jsonify({
            "code": 400,
            "message": "Validation Error",
            "details": e.messages,
        }), 400

    @app.errorhandler(SQLAlchemyError)
    def handle_sa_error(e: SQLAlchemyError):

        app.logger.exception("Database error")
        return jsonify({
            "code": 500,
            "message": "Internal Server Error",
            "details": "Database operation failed.",
        }), 500

    @app.errorhandler(Exception)
    def handle_uncaught(e: Exception):

        app.logger.exception("Unhandled error")
        return jsonify({
            "code": 500,
            "message": "Internal Server Error",
            "details": str(e) if app.config.get("DEV_MODE") else "Unexpected error.",
        }), 500

    # ---- Scheduler (only in main process) ----
    is_main = not app.debug or os.environ.get("WERKZEUG_RUN_MAIN") == "true"
    if is_main:
        from jobs.checks import register_jobs
        scheduler.start()
        register_jobs(app, scheduler)
        app.logger.info("[scheduler] started and jobs registered")

    return app


app = create_app()

if __name__ == "__main__":

    app.run(debug=True)
