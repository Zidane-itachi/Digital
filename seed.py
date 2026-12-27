import os
from werkzeug.security import generate_password_hash
from app import create_app
from extensions import db
from app.models import User, Product


def seed():
    app = create_app('testing')  # Utilise la config de test pour in-memory DB
    with app.app_context():
        # Compte admin
        admin = User(
            email='admin@digi-store.com',
            password_hash=generate_password_hash('admin123'),
            role='admin'
        )
        db.session.add(admin)

        # 3 produits fictifs (prix en centimes, simulés en FCFA)
        products = [
            Product(
                name='Guide Django Débutant',
                description='Apprenez les bases de Django en 7 jours.',
                price_cents=1500,  # 15.00 FCFA (simulé)
                type='ebook',
                cover_image='/covers/django-guide.jpg'
            ),
            Product(
                name='Template Portfolio Moderne',
                description='HTML/CSS moderne pour votre portfolio.',
                price_cents=800,   # 8.00 FCFA (simulé)
                type='template',
                cover_image='/covers/portfolio.jpg'
            ),
            Product(
                name='PDF de Référence Python',
                description='Les concepts essentiels du langage Python.',
                price_cents=1200,  # 12.00 FCFA (simulé)
                type='pdf',
                cover_image='/covers/python-ref.png'
            )
        ]
        for p in products:
            db.session.add(p)

        db.session.commit()
        print('✅ Base de données initialisée avec 1 admin + 3 produits.')


if __name__ == '__main__':
    seed()