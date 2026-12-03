"""Point d'entrée WSGI : `flask run` (via .flaskenv) et `gunicorn wsgi:app`."""
from app import create_app

app = create_app()
