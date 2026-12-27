# DigiStore - Plateforme de Vente de Produits Numériques

## Description

DigiStore est une plateforme complète permettant de vendre, gérer et livrer des produits numériques (ebooks, PDFs, modèles, documents) via une interface web moderne.

## Stack Technique

- **Backend** : Python 3.11 + Flask 3.0.3 + SQLAlchemy 2.0
- **Base de données** : PostgreSQL (recommandé) ou SQLite (développement)
- **Paiement** : Stripe (Sandbox pour le développement)
- **Interface** : HTML5 + Tailwind CSS 3.4
- **Tests** : pytest + pytest-flask
- **Déploiement** : Gunicorn + Docker (optionnel)

## Installation

```bash
# 1. Cloner le dépôt
git clone <votre-repo>
cd digi-store

# 2. Créer l'environnement virtuel
python -m venv venv
source venv/bin/activate    # Windows: venv\Scripts\activate

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Configurer les variables d'environnement
cp .env.example .env
# Éditer .env avec vos clés Stripe, SMTP, etc.

# 5. Initialiser la base de données
flask db init
flask db migrate -m "Initial migration"
flask db upgrade

# 6. Charger les données de test
python seed.py

# 7. Lancer le serveur
flask run    # ou: python run.py

# Accéder à : http://localhost:5000
```

## Structure du Projet

```
digi-store/
├── .env.example          # Variables d'environnement
├── .gitignore            # Ignorants Python/OS/sensibles
├── requirements.txt      # Dépendances Python
├── run.py                # Point d'entrée Flask
├── Procfile              # Configuration Heroku/Railway
├── gunicorn.conf.py      # Configuration Gunicorn
├── README.md             # Cette documentation
├── tests/                # Tests unitaires
│   ├── __init__.py
│   ├── test_models.py
│   ├── test_routes.py
│   ├── test_auth.py
│   └── test_checkout.py
├── app/
│   ├── __init__.py       # Factory Flask
│   ├── auth.py           # Blueprint authentification
│   ├── config.py         # Configuration Dev/Prod
│   ├── models.py         # Modèles SQLAlchemy
│   ├── routes.py         # Toutes les routes
│   ├── forms.py          # WTForms
│   ├── utils.py          # Helpers (tokens, chemins)
│   └── templates/
│       ├── index.html                # Accueil
│       ├── product_detail.html       # Fiche produit
│       ├── register.html             # Inscription
│       ├── login.html                # Connexion
│       ├── cart.html                 # Panier
│       ├── checkout.html             # Paiement Stripe
│       ├── profile.html              # Profil utilisateur
│       └── admin/
│           ├── dashboard.html        # Tableau de bord admin
│           ├── products.html         # Gestion produits
│           └── orders.html           # Gestion commandes
├── public/               # Fichiers publics accessibles
│   └── assets/
├── private_storage/      # Stockage privé hors accès web
│   └── downloads/
├── instance/             # Instance Flask + base de données SQLite
└── seed.py               # Seed : 1 admin + 3 produits
```

## Features

### Catalogue Produits
- Affichage dynamique des produits via API `/api/products`
- Fiches produits détaillées avec description et prix
- Catégorisation (ebook, pdf, template)

### Authentification
- Inscription/login avec mots de passe hashés
- Sessions Flask avec rôles (client/admin)
- Espace client protégé
- Déconnexion sécurisée

### Panier & Paiement
- Panier session (produits ajoutés/retirés)
- Intégration Stripe complète (PaymentIntent)
- Paiement en FCFA (devise alternative Stripe)
- Confirmation de commande

### Téléchargements Privés
- Tokens uniques par achat
- Expiration 30 jours
- Usage unique (token invalide après téléchargement)
- Fichiers stockés dans `private_storage/` (hors portée web)
- Route `/internal/download/<filename>` pour servir les fichiers

### Espace Administrateur
- Tableau de bord avec statistiques
- Gestion CRUD des produits
- Liste et filtres des commandes
- Vue d'ensemble des utilisateurs

### API Publique
- `GET /api/products` - Liste des produits actifs
- `GET /api/health` - Statut serveur
- `POST /create-intent` - PaymentIntent Stripe

## Identifiants Par Défaut (après seed)

### Admin
- Email : `admin@digi-store.com`
- Mot de passe : `admin123`
- Rôle : admin

### Clients
- Email : `client@test.com` / `user@test.com`
- Mot de passe : `test123`
- Rôle : client

### Produits Inclus (après `python seed.py`)
1. **Guide Django Débutant** - Ebook - 1500 centimes (15.00 FCFA simulés)
2. **Template Portfolio Moderne** - Template - 800 centimes (8.00 FCFA simulés)
3. **PDF de Référence Python** - PDF - 1200 centimes (12.00 FCFA simulés)

## Workflow Utilisateur

```
Accueil → Cliquer produit → Panier → Checkout → Paiement Stripe → Téléchargement
                                    ↳ Modifier quantités
                                    ↳ Vider le panier
```

## Flux Admin

```
Connexion admin → Dashboard → Voir stats → Gérer produits → Voir commandes
```

## Déploiement en Production

### Prérequis
- Base de données PostgreSQL
- Certificat SSL (HTTPS)
- Clés Stripe en mode production

### Étapes
```bash
# Configuration production
export FLASK_ENV=production
export SESSION_COOKIE_SECURE=True
export STRIPE_SECRET_KEY=sk_live_...
export STRIPE_PUBLIC_KEY=pk_live_...
export STRIPE_WEBHOOK_SECRET=whsec_live_...

# Lancer avec Gunicorn
gunicorn -c gunicorn.conf.py run:app

# ou via Docker
docker build -t digi-store .
docker run -p 5000:5000 -e DATABASE_URL=postgresql://... digi-store
```

### Webhooks Stripe
Configurer l'URL du webhook sur le Dashboard Stripe pour écouter :
- `payment_intent.succeeded` - Marquer la commande comme payée
- `payment_intent.payment_failed` - Gérer l'échec paiement

## Tests

```bash
# Installer les tests
pip install pytest pytest-flask

# Lancer les tests
python -m pytest tests/ -v
```

## Sécurité

- `FLASK_DEBUG=0` en production
- `SESSION_COOKIE_SECURE=True` (HTTPS requis)
- `SESSION_COOKIE_HTTPONLY=True`
- `WTF_CSRF_ENABLED=True`
- Base de données avec migrations SQLAlchemy
- Stockage privé hors accès web (chmod 750 sur private_storage/downloads/)
- Tokens à usage unique + expiration 30 jours

## Support & Maintenance

- Mises à jour régulières des dépendances (`pip install -U -r requirements.txt`)
- Sauvegardes fréquentes de la base de données
- Surveillance des logs d'erreurs
- Nettoyage du panier expiré (tokens de plus de 30 jours)