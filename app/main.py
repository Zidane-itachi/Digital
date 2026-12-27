import os
import os
from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify, session, send_from_directory
from extensions import db
from app.models import User, Product, Order, OrderItem, DownloadToken
from app.forms import RegistrationForm, LoginForm
from werkzeug.security import generate_password_hash, check_password_hash
import stripe
import uuid
from datetime import datetime, timedelta, timezone

# Création du blueprint principal
main_bp = Blueprint('main', __name__)

# Configuration Stripe (au niveau du blueprint)
stripe_keys = {
    'secret_key': None,  # Sera récupéré depuis la config de l'app
    'public_key': None,
}
stripe.api_key = stripe_keys['secret_key']


# --- Helpers ---
def get_cart():
    """Récupère le panier depuis la session (dict {product_id: quantity})."""
    return session.get('cart', {})


def save_cart(cart):
    """Sauvegarde le panier en session."""
    session['cart'] = cart


# --- Routes Auth / Utilisateurs ---

@main_bp.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(
            email=form.email.data,
            password_hash=generate_password_hash(form.password.data),
            role='client'
        )
        db.session.add(user)
        db.session.commit()
        flash('Inscription réussie !', 'success')
        return redirect(url_for('main.index'))
    return render_template('register.html', form=form)


@main_bp.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password_hash, form.password.data):
            session['user_id'] = user.id
            session['user_role'] = user.role
            flash(f'Bienvenue {user.email} !', 'success')
            return redirect(url_for('main.index'))
        flash('Identifiants invalides.', 'danger')
    return render_template('login.html', form=form)


@main_bp.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('user_role', None)
    flash('Déconnexion réussie !', 'success')
    return redirect(url_for('main.index'))


# --- Catalogue public ---

@main_bp.route('/api/products')
def api_products():
    """API endpoint returning active products as JSON."""
    products = Product.query.filter_by(is_active=True).all()
    return jsonify({
        'products': [
            {
                'id': p.id,
                'name': p.name,
                'description': p.description,
                'price_cents': p.price_cents,
                'type': p.type,
                'cover_image': p.cover_image or '/covers/placeholder.jpg',
            }
            for p in products
        ]
    })


@main_bp.route('/')
def index():
    return render_template('index.html')


@main_bp.route('/product/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template('product_detail.html', product=product)


# --- Panier & Paiement ---

@main_bp.route('/cart')
def cart():
    """Affiche le contenu du panier session."""
    cart = get_cart()
    items = []
    total = 0
    for product_id, quantity in cart.items():
        product = Product.query.get(int(product_id))
        if product:
            subtotal = product.price_cents * quantity
            total += subtotal
            items.append({
                'product': product,
                'quantity': quantity,
                'subtotal_cents': subtotal
            })
    return render_template('cart.html', items=items, total=total, publishable_key=stripe_keys['public_key'])


@main_bp.route('/cart/add/<int:product_id>', methods=['POST'])
def cart_add(product_id):
    """Ajoute un produit au panier session."""
    cart = get_cart()
    cart[str(product_id)] = cart.get(str(product_id), 0) + 1
    save_cart(cart)
    product = Product.query.get(product_id)
    if product:
        flash(f'{product.name} ajouté au panier !', 'success')
    return redirect(url_for('main.index'))


@main_bp.route('/cart/remove/<int:product_id>', methods=['POST'])
def cart_remove(product_id):
    """Retire un produit du panier session."""
    cart = get_cart()
    if str(product_id) in cart:
        del cart[str(product_id)]
        save_cart(cart)
    flash('Produit retiré du panier.', 'info')
    return redirect(url_for('cart'))


@main_bp.route('/cart/clear', methods=['POST'])
def cart_clear():
    """Vide complètement le panier session."""
    save_cart({})
    flash('Panier vidé.', 'success')
    return jsonify({'success': True})


@main_bp.route('/checkout', methods=['GET', 'POST'])
def checkout():
    cart = get_cart()
    if not cart:
        flash('Votre panier est vide.', 'warning')
        return redirect(url_for('main.index'))

    # Récupération des produits du panier
    cart_items = []
    total = 0
    for product_id_str, quantity in cart.items():
        product_id = int(product_id_str)
        product = Product.query.get(product_id)
        if not product:
            continue
        subtotal = product.price_cents * quantity
        total += subtotal
        cart_items.append({
            'product': product,
            'quantity': quantity,
            'subtotal_cents': subtotal
        })

    if request.method == 'POST':
        # Création d'un PaymentIntent Stripe
        intent = stripe.PaymentIntent.create(
            amount=total,
            currency='xof',
            automatic_payment_methods={'enabled': True},
            metadata={f'product_{i}': str(item['product'].id) for i, item in enumerate(cart_items)}
        )

        # Création de la commande (utilisateur connecté ou invité)
        user_id = session.get('user_id', 1)  # 1 pour l'invité (fallback)
        order = Order(
            user_id=user_id,
            stripe_payment_intent_id=intent.id,
            status='pending',
            total_cents=total
        )
        db.session.add(order)
        db.session.commit()

        # Création des order_items et tokens de téléchargement
        for item in cart_items:
            product = item['product']
            quantity = item['quantity']
            item_obj = OrderItem(
                order_id=order.id,
                product_id=product.id,
                price_cents=product.price_cents,
                quantity=quantity
            )
            db.session.add(item_obj)

            # Création du token de téléchargement
            token = DownloadToken(
                order_item_id=item_obj.id,
                token=str(uuid.uuid4()),
                expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=30)
            )
            db.session.add(token)

        db.session.commit()

        # Vider le panier
        save_cart({})

        return jsonify({
            'success': True,
            'order_id': order.id,
            'client_secret': intent.client_secret,
            'token': token.token
        })

    return render_template('checkout.html',
                         cart_items=cart_items,
                         total=total,
                         publishable_key=stripe_keys['public_key'])


# --- Téléchargement ---

@main_bp.route('/download/<token>')
def download(token):
    from app.models import DownloadToken
    dt = DownloadToken.query.filter_by(token=token).first_or_404()

    if dt.used:
        flash('Ce token a déjà été utilisé.', 'danger')
        return redirect(url_for('main.index'))

    if dt.expires_at and datetime.now(timezone.utc).replace(tzinfo=None) > dt.expires_at:
        flash('Ce lien de téléchargement a expiré.', 'danger')
        return redirect(url_for('main.index'))

    # Marquer comme utilisé
    dt.used = True
    dt.downloaded_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.session.commit()

    # Récupérer le fichier depuis le stockage privé
    from app.utils import get_private_download_path, file_exists_in_private_storage
    item = dt.order_item
    product = item.product
    filename = product.cover_image.split('/')[-1] if product.cover_image else f'product_{product.id}.bin'

    if file_exists_in_private_storage(filename):
        return redirect(f'/internal/download/{filename}?token={token}')
    else:
        flash('Le fichier n\'est pas disponible pour ce produit.', 'warning')
        return redirect(url_for('main.index'))


@main_bp.route('/internal/download/<filename>')
def internal_download(filename):
    # Vérifier que le token est valide (via query param)
    token = request.args.get('token')
    if not token:
        return jsonify({'error': 'Token manquant'}), 401

    dt = DownloadToken.query.filter_by(token=token).first()
    if not dt:
        return jsonify({'error': 'Token invalide'}), 401

    if dt.used:
        return jsonify({'error': 'Token déjà utilisé'}), 400

    if dt.expires_at and datetime.now(timezone.utc).replace(tzinfo=None) > dt.expires_at:
        return jsonify({'error': 'Token expiré'}), 400

    # Servir le fichier
    file_path = get_private_download_path(filename)
    if not os.path.exists(file_path):
        return jsonify({'error': 'Fichier introuvable'}), 404

    return send_from_directory(
        os.path.dirname(file_path),
        filename,
        as_attachment=True,
        download_name=filename
    )


# --- API ---

@main_bp.route('/api/health')
def health():
    return jsonify({'status': 'ok', 'message': 'Serveur OK'})


@main_bp.route('/create-intent', methods=['POST'])
def create_intent():
    """Crée un PaymentIntent Stripe pour le panier actuel."""
    cart = get_cart()
    if not cart:
        return jsonify({'success': False, 'error': 'Panier vide'})

    # Calculer le total
    total = 0
    for product_id_str, quantity in cart.items():
        product = Product.query.get(int(product_id_str))
        if product:
            total += product.price_cents * quantity

    try:
        intent = stripe.PaymentIntent.create(
            amount=total,
            currency='xof',
            automatic_payment_methods={'enabled': True}
        )
        return jsonify({
            'success': True,
            'client_secret': intent.client_secret
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@main_bp.route('/mark-paid', methods=['POST'])
def mark_paid():
    """Marque une commande comme payée après validation manuelle."""
    data = request.get_json()
    client_secret = data.get('client_secret')

    try:
        # Récupérer la commande par le client secret
        order = Order.query.order_by(Order.id.desc()).filter_by(status='pending').first()
        if order:
            order.status = 'paid'
            db.session.commit()
            return jsonify({'success': True, 'order_id': order.id})
        return jsonify({'success': False, 'error': 'Aucune commande en attente'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


# Filtre Jinja2 pour le formatage devise
@main_bp.app_template_filter('currency_format')
def currency_format(cents):
    """Formate un montant en centimes en FCFA."""
    return f"{(cents or 0) / 100:.0f}"


@main_bp.context_processor
def utility_processor():
    return dict(currency_format=currency_format)


# --- Routes Administration ---

@main_bp.route('/admin/dashboard')
def admin_dashboard():
    """Tableau de bord administrateur."""
    # Statistiques
    total_products = Product.query.count()
    active_products = Product.query.filter_by(is_active=True).count()
    total_orders = Order.query.count()
    total_users = User.query.count()

    # Dernières commandes
    recent_orders = Order.query.order_by(Order.id.desc()).limit(5).all()

    return render_template('admin/dashboard.html',
                         total_products=total_products,
                         active_products=active_products,
                         total_orders=total_orders,
                         total_users=total_users,
                         recent_orders=recent_orders)


@main_bp.route('/admin/products')
def admin_products():
    """Gestion des produits."""
    products = Product.query.all()
    return render_template('admin/products.html', products=products)


@main_bp.route('/admin/orders')
def admin_orders():
    """Gestion des commandes."""
    orders = Order.query.order_by(Order.id.desc()).all()
    return render_template('admin/orders.html', orders=orders)
