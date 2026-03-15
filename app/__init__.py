from flask import Flask
from app.config import Config

def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)

    from app.routes_api import api_bp
    from app.routes_admin import admin_bp

    app.register_blueprint(api_bp)
    app.register_blueprint(admin_bp)

    return app
