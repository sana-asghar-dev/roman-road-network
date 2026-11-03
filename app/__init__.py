"""
app/__init__.py
===============
Flask application factory for the Roman Road Network Analysis Dashboard.
"""
from __future__ import annotations

import logging
from flask import Flask

logger = logging.getLogger(__name__)


def create_app(config_object: str = "app.config.DevelopmentConfig") -> Flask:
    """
    Create and configure the Flask application instance.

    Parameters
    ----------
    config_object : str
        Dotted-path to a configuration class. Defaults to DevelopmentConfig.

    Returns
    -------
    Flask
        Configured Flask application.
    """
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(config_object)

    # Initialize data loader (loads processed pipeline outputs once at startup)
    from app.services.data_loader import DataLoader
    DataLoader.init_app(app)

    # Register blueprints
    from app.routes.main import main_bp
    from app.routes.map import map_bp
    from app.routes.analysis import analysis_bp
    from app.routes.clustering import clustering_bp
    from app.routes.cities import cities_bp
    from app.routes.methodology import methodology_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(map_bp)
    app.register_blueprint(analysis_bp)
    app.register_blueprint(clustering_bp)
    app.register_blueprint(cities_bp)
    app.register_blueprint(methodology_bp)

    logger.info("Flask app created: %s", app.name)
    return app
