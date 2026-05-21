"""
BlockGuard Application Factory.

Uses the Flask Application Factory pattern for scalability and testability.
All components (blueprints, DB, config) are registered here.
"""
from flask import Flask
from config import get_config
from blockguard.database import init_db


def create_app() -> Flask:
    """Create and configure the Flask application instance.

    This factory function initialises the app with the correct config,
    registers all Blueprints, and sets up the database.

    Returns:
        A fully configured Flask application instance.
    """
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )

    # --- Load Configuration ---
    cfg = get_config()
    app.config.from_object(cfg)

    # --- Initialize Database ---
    with app.app_context():
        init_db(app.config["DATABASE"])

    # --- Register Blueprints ---
    from blockguard.routes.main import main_bp
    from blockguard.routes.api import api_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp, url_prefix="/api")

    return app
