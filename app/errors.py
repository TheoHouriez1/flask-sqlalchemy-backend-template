from flask import jsonify
from marshmallow import ValidationError
from werkzeug.exceptions import HTTPException


def register_error_handlers(app):
    @app.errorhandler(HTTPException)
    def handle_http_error(e):
        return jsonify({"error": e.name, "message": e.description}), e.code

    @app.errorhandler(ValidationError)
    def handle_validation_error(e):
        return jsonify({"error": "Validation error", "details": e.messages}), 422

    # En debug on laisse remonter l'exception (debugger Werkzeug)
    if not app.debug:
        @app.errorhandler(Exception)
        def handle_unexpected_error(e):
            app.logger.exception("Erreur non gérée")
            return jsonify({"error": "Internal server error"}), 500
