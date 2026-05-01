# -*- coding: utf-8 -*-
import os
from datetime import datetime
from functools import wraps

from flask import (Flask, render_template, redirect, url_for,
                   request, session)
from flask_sqlalchemy import SQLAlchemy

from werkzeug.utils import secure_filename

# ─────────────────────────────────────────
#  CONFIG
# ─────────────────────────────────────────
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)
app.config['SECRET_KEY'] = 'changez-moi-en-production-svp'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'blog.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'static', 'images')
app.config['ALLOWED_EXTENSIONS'] = {'jpg', 'jpeg', 'png', 'webp', 'gif'}

db = SQLAlchemy(app)

# ─────────────────────────────────────────
#  MODELS
# ─────────────────────────────────────────
class Post(db.Model):
    id        = db.Column(db.Integer, primary_key=True)
    titre     = db.Column(db.String(200), nullable=False)
    categorie = db.Column(db.String(80),  nullable=False)
    date      = db.Column(db.String(80),  nullable=False)
    image     = db.Column(db.String(200), nullable=True)
    youtube   = db.Column(db.String(20),  nullable=True)
    contenu   = db.Column(db.Text,        nullable=False, default='')

# ─────────────────────────────────────────
#  ADMIN CREDENTIALS
# ─────────────────────────────────────────
ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = 'CHANGE_ME'  # Şifrenizi buraya yazın
# ⚠️  Şifreyi değiştirmek için: 'kerim..1999' yerine yeni şifrenizi yazın

# ─────────────────────────────────────────
#  AUTH HELPER
# ─────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated

def allowed_file(filename):
    return ('.' in filename and
            filename.rsplit('.', 1)[1].lower()
            in app.config['ALLOWED_EXTENSIONS'])

# ─────────────────────────────────────────
#  PUBLIC ROUTES
# ─────────────────────────────────────────
@app.route('/')
def index():
    posts = Post.query.order_by(Post.id.desc()).limit(3).all()
    return render_template('index.html', posts=posts)

@app.route('/articles')
def articles():
    posts = Post.query.order_by(Post.id.desc()).all()
    return render_template('articles.html', posts=posts)

@app.route('/article/<int:post_id>')
def article(post_id):
    post = Post.query.get_or_404(post_id)
    return render_template('article.html', post=post)

@app.route('/about')
def about():
    return render_template('about.html')

# ─────────────────────────────────────────
#  ADMIN — LOGIN / LOGOUT
# ─────────────────────────────────────────
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if session.get('admin_logged_in'):
        return redirect(url_for('admin_dashboard'))
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        if (username == ADMIN_USERNAME and
                password == ADMIN_PASSWORD):
            session['admin_logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        error = 'Identifiants incorrects.'
    return render_template('admin/login.html', error=error)

@app.route('/admin/logout')
@login_required
def admin_logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('index'))

# ─────────────────────────────────────────
#  ADMIN — DASHBOARD  (strict_slashes=False résout le /admin/ 404)
# ─────────────────────────────────────────
@app.route('/admin', strict_slashes=False)
@login_required
def admin_dashboard():
    posts = Post.query.order_by(Post.id.desc()).all()
    return render_template('admin/dashboard.html', posts=posts)

# ─────────────────────────────────────────
#  ADMIN — CREATE POST
# ─────────────────────────────────────────
@app.route('/admin/nouveau', methods=['GET', 'POST'])
@login_required
def admin_nouveau():
    if request.method == 'POST':
        titre     = request.form.get('titre', '').strip()
        categorie = request.form.get('categorie', '').strip()
        contenu   = request.form.get('contenu', '').strip()
        youtube   = request.form.get('youtube', '').strip() or None
        date_str  = datetime.now().strftime('%d %B %Y')

        image_filename = None
        file = request.files.get('image')
        if file and file.filename and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            image_filename = filename

        if titre and categorie:
            post = Post(
                titre=titre, categorie=categorie,
                date=date_str, contenu=contenu,
                youtube=youtube, image=image_filename
            )
            db.session.add(post)
            db.session.commit()
            return redirect(url_for('admin_dashboard'))

    return render_template('admin/nouveau.html')

# ─────────────────────────────────────────
#  ADMIN — DELETE POST
# ─────────────────────────────────────────
@app.route('/admin/supprimer/<int:post_id>', methods=['POST'])
@login_required
def admin_supprimer(post_id):
    post = Post.query.get_or_404(post_id)
    db.session.delete(post)
    db.session.commit()
    return redirect(url_for('admin_dashboard'))

# ─────────────────────────────────────────
#  DB INIT — her zaman çalışır (run.py dahil)
# ─────────────────────────────────────────
with app.app_context():
    db.create_all()

if __name__ == '__main__':
    print("Base de donnees prete.")
    app.run(debug=True)
