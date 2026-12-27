import os
from flask import Flask
from extensions import db, migrate
from app.config import config_by_name


def create_app(config_name='development'):
    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])

    # S'assurer que le dossier instance existe
    try:
        os.makedirs(app.instance_path)
    except OSError:
        pass

    db.init_app(app)
    migrate.init_app(app, db)

    # Enregistrement des blueprints
    from app.main import main_bp
    app.register_blueprint(main_bp)

    from app.auth import bp as auth_bp
    app.register_blueprint(auth_bp)  # url_prefix='/auth' défini dans le blueprint

    # Pas de migrations Alembic dans le dépôt : créer les tables manquantes
    from app import models  # noqa: F401
    with app.app_context():
        db.create_all()

    return app
