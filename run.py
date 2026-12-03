"""Alternative à `flask run` : python run.py"""
import os

from wsgi import app

if __name__ == "__main__":
    app.run(
        host=os.environ.get("FLASK_RUN_HOST", "127.0.0.1"),
        port=int(os.environ.get("FLASK_RUN_PORT", 5001)),
        debug=app.config.get("DEBUG", False),
    )
