import pytest
from app import create_app
from extensions import db
from app.models import User, Product, Order, OrderItem, DownloadToken

@pytest.fixture
def app():
    app = create_app('testing')
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()

def test_create_user(app):
    with app.app_context():
        user = User(email='test@test.com', password_hash='hash', role='client')
        db.session.add(user)
        db.session.commit()
        assert user.id is not None
        assert User.query.count() == 1

def test_create_product(app):
    with app.app_context():
        product = Product(name='Test', price_cents=1500, type='ebook')
        db.session.add(product)
        db.session.commit()
        assert product.price_cents == 1500
        assert Product.query.count() == 1

def test_order_creation(app):
    with app.app_context():
        user = User(email='test@test.com', password_hash='hash', role='client')
        product = Product(name='Test', price_cents=1500, type='ebook')
        order = Order(user_id=user.id, total_cents=1500)
        item = OrderItem(order_id=order.id, product_id=product.id, price_cents=1500, quantity=1)
        db.session.add(order)
        db.session.add(item)
        db.session.commit()
        assert order.id is not None
        assert len(Order.query.all()) == 1