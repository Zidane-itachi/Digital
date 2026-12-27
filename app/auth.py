from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from extensions import db
from app.models import User, Order
from app.forms import RegistrationForm, LoginForm
from werkzeug.security import generate_password_hash, check_password_hash


bp = Blueprint('auth', __name__, url_prefix='/auth')


@bp.route('/login', methods=['GET', 'POST'])
def login():
    """Page de connexion."""
    if 'user_id' in session:
        return redirect(url_for('main.index'))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password_hash, form.password.data):
            session['user_id'] = user.id
            session['user_role'] = user.role
            flash(f'Bienvenue {user.email} !', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('main.index'))
        flash('Identifiants invalides.', 'danger')
    return render_template('login.html', form=form)


@bp.route('/register', methods=['GET', 'POST'])
def register():
    """Page d'inscription."""
    if 'user_id' in session:
        return redirect(url_for('main.index'))

    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(
            email=form.email.data,
            password_hash=generate_password_hash(form.password.data),
            role='client'
        )
        db.session.add(user)
        db.session.commit()
        session['user_id'] = user.id
        session['user_role'] = user.role
        flash('Inscription réussie !', 'success')
        return redirect(url_for('main.index'))
    return render_template('register.html', form=form)


@bp.route('/logout')
def logout():
    """Déconnexion."""
    session.pop('user_id', None)
    session.pop('user_role', None)
    flash('Déconnexion réussie !', 'success')
    return redirect(url_for('main.index'))


@bp.route('/profile')
def profile():
    """Page de profil utilisateur."""
    if 'user_id' not in session:
        flash('Veuillez vous connecter d\'abord.', 'warning')
        return redirect(url_for('auth.login'))

    user = User.query.get(session['user_id'])
    # Récupérer les commandes de l'utilisateur
    orders = Order.query.filter_by(user_id=user.id).order_by(Order.id.desc()).all()

    return render_template('profile.html', user=user, orders=orders)


@bp.route('/admin')
def admin_dashboard():
    """Tableau de bord administrateur."""
    if 'user_id' not in session or session.get('user_role') != 'admin':
        flash('Accès réservé aux administrateurs.', 'danger')
        return redirect(url_for('main.index'))

    from app.models import Product

    total_products = Product.query.count()
    active_products = Product.query.filter_by(is_active=True).count()
    total_orders = Order.query.count()
    total_users = User.query.count()

    recent_orders = Order.query.order_by(Order.id.desc()).limit(5).all()

    return render_template('admin/dashboard.html',
                         total_products=total_products,
                         active_products=active_products,
                         total_orders=total_orders,
                         total_users=total_users,
                         recent_orders=recent_orders)
