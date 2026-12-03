from flask import Blueprint, current_app
from sqlalchemy import text

from app.extensions import db

bp = Blueprint("health", __name__)


@bp.get("/health")
def health_check():
    try:
        db.session.execute(text("SELECT 1"))
        database = "ok"
    except Exception:  # noqa: BLE001
        db.session.rollback()
        database = "error"

    status = "ok" if database == "ok" else "degraded"
    return {
        "status": status,
        "database": database,
        "env": current_app.config["ENV_NAME"],
    }, (200 if status == "ok" else 503)
