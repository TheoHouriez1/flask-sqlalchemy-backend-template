import os
import shutil
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"
ENV_EXAMPLE = BASE_DIR / ".env.example"

# Premier lancement en local : on crée le .env à partir de l'exemple.
# (jamais en production : là-bas les variables viennent de l'environnement)
if (
    not ENV_FILE.exists()
    and ENV_EXAMPLE.exists()
    and os.environ.get("APP_ENV") != "production"
):
    shutil.copy(ENV_EXAMPLE, ENV_FILE)

load_dotenv(ENV_FILE)

PLACEHOLDER_SECRETS = {"", "change-me", "change-me-in-production", "dev-secret-change-me"}

DATABASE_URL_HELP = (
    "DATABASE_URL n'est pas définie. Renseigne-la dans .env :\n"
    "  PostgreSQL : postgresql://user:password@localhost:5432/nom_db\n"
    "  SQL Server : mssql+pymssql://user:password@localhost:1433/nom_db"
)


def get_env_name():
    # FLASK_ENV gardé en fallback pour les anciens .env
    return os.environ.get("APP_ENV") or os.environ.get("FLASK_ENV") or "development"


def _bool(name, default):
    value = os.environ.get(name)
    if value is None or value == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _database_url(var="DATABASE_URL"):
    url = os.environ.get(var)
    # Certains hébergeurs donnent "postgres://", SQLAlchemy 2 veut "postgresql://"
    if url and url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    return url


class BaseConfig:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_DATABASE_URI = _database_url()
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    CORS_ORIGINS = [o.strip() for o in os.environ.get("CORS_ORIGINS", "*").split(",")]
    AUTO_MIGRATE = _bool("AUTO_MIGRATE", True)
    BEHIND_PROXY = _bool("BEHIND_PROXY", False)

    @classmethod
    def validate(cls):
        # Fail fast : pas de base par défaut, on veut savoir où on écrit.
        if not cls.SQLALCHEMY_DATABASE_URI:
            raise RuntimeError(DATABASE_URL_HELP)


class DevelopmentConfig(BaseConfig):
    DEBUG = True


class TestingConfig(BaseConfig):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = _database_url("TEST_DATABASE_URL") or BaseConfig.SQLALCHEMY_DATABASE_URI


class ProductionConfig(BaseConfig):
    DEBUG = False
    # En prod les migrations sont lancées une seule fois (docker-entrypoint.sh),
    # pas par chaque worker Gunicorn.
    AUTO_MIGRATE = _bool("AUTO_MIGRATE", False)

    @classmethod
    def validate(cls):
        super().validate()
        if cls.SECRET_KEY in PLACEHOLDER_SECRETS:
            raise RuntimeError(
                "SECRET_KEY doit être changée en production : "
                'python -c "import secrets; print(secrets.token_hex(32))"'
            )


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
