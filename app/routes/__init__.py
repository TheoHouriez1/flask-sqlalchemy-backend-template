from app.routes.health import bp as health_bp

# Ajoute ici chaque nouveau Blueprint
BLUEPRINTS = [health_bp]


def register_blueprints(app):
    for bp in BLUEPRINTS:
        app.register_blueprint(bp)
