from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from database import get_db

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('cave.dashboard'))
    return render_template('login.html')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        email = request.form['email'].strip()
        password = request.form['password']
        
        if not username or not email or not password:
            flash("Tous les champs sont obligatoires.", "danger")
            return redirect(url_for('auth.register'))
            
        hashed_pw = generate_password_hash(password)
        conn = get_db()
        try:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO utilisateur (username, email, password_hash) VALUES (?, ?, ?)",
                           (username, email, hashed_pw))
            user_id = cursor.lastrowid
            cursor.execute("INSERT INTO cave (utilisateur_id) VALUES (?)", (user_id,))
            conn.commit()
            flash("Compte créé avec succès. Veuillez vous connecter.", "success")
            return redirect(url_for('auth.index'))
        except sqlite3.IntegrityError:
            flash("Nom d'utilisateur ou email déjà existant.", "danger")
        finally:
            conn.close()
    return render_template('register.html')

@auth_bp.route('/login', methods=['POST'])
def login():
    username = request.form['username'].strip()
    password = request.form['password']
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM utilisateur WHERE username = ?", (username,))
    user = cursor.fetchone()
    conn.close()
    
    if user and check_password_hash(user['password_hash'], password):
        session['user_id'] = user['id']
        session['username'] = user['username']
        return redirect(url_for('cave.dashboard'))
    else:
        flash("Identifiants incorrects.", "danger")
        return redirect(url_for('auth.index'))

@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.index'))