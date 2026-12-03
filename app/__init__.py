import os

from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

from app.bootstrap import init_database, should_auto_migrate
from app.errors import register_error_handlers
from app.extensions import cors, db, migrate
from config import BASE_DIR, config_by_name, get_env_name


def create_app(env_name=None):
    env_name = env_name or get_env_name()
    if env_name not in config_by_name:
        raise RuntimeError(f"APP_ENV inconnu : {env_name!r} ({', '.join(config_by_name)})")

    config_class = config_by_name[env_name]
    config_class.validate()

    app = Flask(__name__, instance_path=str(BASE_DIR / "instance"))
    app.config.from_object(config_class)
    app.config["ENV_NAME"] = env_name
    os.makedirs(app.instance_path, exist_ok=True)

    # JSON : garde l'ordre des champs et les accents
    app.json.sort_keys = False
    app.json.ensure_ascii = False

    # --- Extensions ---
    db.init_app(app)
    migrate.init_app(app, db, directory=str(BASE_DIR / "migrations"))
    cors.init_app(app, resources={r"/*": {"origins": app.config["CORS_ORIGINS"]}})

    # Derrière Nginx : récupère la vraie IP / le vrai schéma (X-Forwarded-*)
    if app.config["BEHIND_PROXY"]:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    # --- Modèles (pour que Flask-Migrate les détecte) ---
    from app import models  # noqa: F401

    # --- Blueprints ---
    from app.routes import register_blueprints
    register_blueprints(app)

    # --- Erreurs JSON ---
    register_error_handlers(app)

    # --- Base de données prête dès le démarrage ---
    if should_auto_migrate(app):
        init_database(app)

    return app
