"""
Initialisation automatique de la base au démarrage (`flask run`).

- dossier migrations/ présent -> `flask db upgrade`
- sinon                       -> db.create_all()
"""
import sys
from pathlib import Path

from sqlalchemy.exc import OperationalError

from app.extensions import db

# Commandes CLI pendant lesquelles on ne touche pas à la base automatiquement
_SKIP_COMMANDS = {"db", "shell", "routes"}


def should_auto_migrate(app):
    if not app.config.get("AUTO_MIGRATE"):
        return False
    if app.config.get("TESTING"):
        return False
    argv = [Path(a).name for a in sys.argv[:2]]
    is_flask_cli = bool(argv) and argv[0] in {"flask", "flask.exe", "__main__.py"}
    if is_flask_cli and len(sys.argv) > 1 and sys.argv[1] in _SKIP_COMMANDS:
        return False
    return True


def init_database(app):
    from flask_migrate import upgrade

    migrations_dir = Path(app.extensions["migrate"].directory)
    with app.app_context():
        try:
            if migrations_dir.is_dir():
                upgrade(directory=str(migrations_dir))
            else:
                db.create_all()
            app.logger.info("Base de données prête (%s)", db.engine.url.render_as_string(hide_password=True))
        except OperationalError as exc:
            # On ne bloque pas le serveur : /health renverra database=error
            app.logger.error(
                "Base injoignable (%s) -> vérifie DATABASE_URL dans .env. Détail : %s",
                db.engine.url.render_as_string(hide_password=True),
                exc.orig,
            )
