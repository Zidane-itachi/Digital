import pytest
from app import create_app
from extensions import db
from app.models import User, Product

@pytest.fixture
def app():
    app = create_app('testing')
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()

def test_home_page(app):
    with app.test_client() as client:
        response = client.get('/')
        assert response.status_code == 200
        assert b'DigiStore' in response.data

def test_api_products(app):
    with app.app_context():
        product = Product(name='Test Product', price_cents=1500, type='ebook')
        db.session.add(product)
        db.session.commit()

    with app.test_client() as client:
        response = client.get('/api/products')
        assert response.status_code == 200
        data = response.get_json()
        assert 'products' in data
        assert len(data['products']) == 1

def test_product_detail(app):
    with app.app_context():
        product = Product(name='Test Product', price_cents=1500, type='ebook')
        db.session.add(product)
        db.session.commit()
        product_id = product.id

    with app.test_client() as client:
        response = client.get(f'/product/{product_id}')
        assert response.status_code == 200

def test_health_endpoint(app):
    with app.test_client() as client:
        response = client.get('/api/health')
        assert response.status_code == 200
        assert response.get_json()['status'] == 'ok'