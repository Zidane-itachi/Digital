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

def test_empty_cart_redirect(app):
    """Le panier vide doit rediriger vers l'accueil avec un message."""
    with app.test_client() as client:
        response = client.get('/checkout')
        assert response.status_code == 302
        assert '/' in response.headers['Location']

def test_cart_add_and_view(app):
    """Ajouter un produit au panier doit l'afficher dans la page panier."""
    with app.app_context():
        product = Product(name='Test Ebook', price_cents=1500, type='ebook')
        db.session.add(product)
        db.session.commit()
        product_id = product.id

    with app.test_client() as client:
        # Ajouter au panier
        response = client.post(f'/cart/add/{product_id}', follow_redirects=True)
        assert response.status_code == 200

        # Voir le panier
        response = client.get('/cart')
        assert response.status_code == 200
        assert b'Test Ebook' in response.data

def test_cart_remove(app):
    """Retirer un produit du panier."""
    with app.app_context():
        product = Product(name='Test Ebook', price_cents=1500, type='ebook')
        db.session.add(product)
        db.session.commit()
        product_id = product.id

    with app.test_client() as client:
        client.post(f'/cart/add/{product_id}')
        response = client.post(f'/cart/remove/{product_id}', follow_redirects=True)
        assert response.status_code == 200

def test_cart_clear(app):
    """Vider le panier via l'endpoint JSON."""
    with app.app_context():
        product = Product(name='Test Ebook', price_cents=1500, type='ebook')
        db.session.add(product)
        db.session.commit()
        product_id = product.id

    with app.test_client() as client:
        client.post(f'/cart/add/{product_id}')
        response = client.post('/cart/clear')
        assert response.status_code == 200
        assert response.get_json()['success'] is True

def test_download_token_expiry(app):
    """Un token expiré doit être rejeté."""
    from datetime import datetime, timedelta, timezone
    from werkzeug.security import generate_password_hash

    with app.app_context():
        user = User(email='test@test.com', password_hash=generate_password_hash('pass'), role='client')
        product = Product(name='Test', price_cents=1500, type='ebook')
        order = Order(user_id=user.id, total_cents=1500)
        db.session.add(order)
        db.session.commit()
        item = OrderItem(order_id=order.id, product_id=product.id, price_cents=1500, quantity=1)
        db.session.add(item)
        db.session.commit()

        # Token expiré (hier)
        expired_token = DownloadToken(
            order_item_id=item.id,
            token='expired-token-123',
            expires_at=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=1)
        )
        db.session.add(expired_token)
        db.session.commit()

    with app.test_client() as client:
        response = client.get('/download/expired-token-123', follow_redirects=True)
        assert response.status_code == 200
        # Le message d'expiration doit apparaître dans la page
        assert b'expir' in response.data

def test_download_token_reuse(app):
    """Un token déjà utilisé doit être rejeté."""
    from datetime import datetime, timedelta, timezone
    from werkzeug.security import generate_password_hash

    with app.app_context():
        user = User(email='test@test.com', password_hash=generate_password_hash('pass'), role='client')
        product = Product(name='Test', price_cents=1500, type='ebook')
        order = Order(user_id=user.id, total_cents=1500)
        db.session.add(order)
        db.session.commit()
        item = OrderItem(order_id=order.id, product_id=product.id, price_cents=1500, quantity=1)
        db.session.add(item)
        db.session.commit()

        used_token = DownloadToken(
            order_item_id=item.id,
            token='used-token-123',
            used=True
        )
        db.session.add(used_token)
        db.session.commit()

    with app.test_client() as client:
        response = client.get('/download/used-token-123', follow_redirects=True)
        assert response.status_code == 200
        assert b'déjà utilisé' in response.data