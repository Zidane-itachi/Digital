import os

basedir = os.path.abspath(os.path.dirname(__file__))
project_root = os.path.dirname(basedir)


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-me'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False
    WTF_CSRF_ENABLED = True

    # Base de données
    _db_url = os.environ.get('DATABASE_URL')
    if _db_url:
        # Vercel Postgres / Neon peuvent fournir une URL commençant par postgres://
        if _db_url.startswith('postgres://'):
            _db_url = _db_url.replace('postgres://', 'postgresql://', 1)
        SQLALCHEMY_DATABASE_URI = _db_url
    else:
        # SQLite par défaut : sur Vercel seul /tmp est inscriptible
        default_db = os.path.join('/tmp', 'digi_store.db') if os.environ.get('VERCEL') else os.path.join(project_root, 'instance', 'app.db')
        SQLALCHEMY_DATABASE_URI = f'sqlite:///{default_db}'

    # Stripe
    STRIPE_PUBLIC_KEY = os.environ.get('STRIPE_PUBLIC_KEY', '')
    STRIPE_SECRET_KEY = os.environ.get('STRIPE_SECRET_KEY', '')
    STRIPE_WEBHOOK_SECRET = os.environ.get('STRIPE_WEBHOOK_SECRET', '')

    # Email SMTP
    SMTP_HOST = os.environ.get('SMTP_HOST', 'smtp.gmail.com')
    SMTP_PORT = int(os.environ.get('SMTP_PORT', 587))
    SMTP_USER = os.environ.get('SMTP_USER', '')
    SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD', '')
    SMTP_USE_TLS = os.environ.get('SMTP_USE_TLS', 'True').lower() in ('true', '1', 'yes')

    # Stockage privé
    PRIVATE_STORAGE_PATH = os.environ.get(
        'PRIVATE_STORAGE_PATH',
        os.path.join('/tmp', 'private_storage', 'downloads') if os.environ.get('VERCEL')
        else os.path.join(project_root, 'private_storage', 'downloads')
    )


class DevelopmentConfig(Config):
    FLASK_ENV = 'development'
    FLASK_DEBUG = 1
    SQLALCHEMY_ECHO = False
    WTF_CSRF_ENABLED = False


class ProductionConfig(Config):
    FLASK_ENV = 'production'
    FLASK_DEBUG = 0
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False


config_by_name = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
}
