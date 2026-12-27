import pytest
from app import create_app
from extensions import db
from app.models import User
from app.forms import RegistrationForm, LoginForm

@pytest.fixture
def app():
    app = create_app('testing')
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()

def test_register_and_login(app):
    with app.app_context():
        # Tester l'inscription
        with app.test_client() as client:
            form_data = {
                'email': 'test@example.com',
                'password': 'password123'
            }
            response = client.post('/auth/register', data=form_data, follow_redirects=True)
            assert response.status_code == 200
            assert b'Inscription réussie !' in response.data

            # Vérifier que l'utilisateur existe
            user = User.query.filter_by(email='test@example.com').first()
            assert user is not None
            assert user.role == 'client'

            # Tester la connexion
            login_data = {
                'email': 'test@example.com',
                'password': 'password123'
            }
            response = client.post('/auth/login', data=login_data, follow_redirects=True)
            assert response.status_code == 200
            assert b'Bienvenue' in response.data