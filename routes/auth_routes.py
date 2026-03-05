from flask import Blueprint, render_template, redirect, request, session, url_for, make_response
from functools import wraps
import firebase_admin
from firebase_admin import auth

auth_bp = Blueprint('auth', __name__)

# Decorator for routes that require authentication
def auth_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

@auth_bp.route('/authorize', methods=['POST'])
def authorize():
    token = request.headers.get('Authorization')
    if not token or not token.startswith('Bearer '):
        return "Unauthorized", 401

    token = token[7:]  # Strip off 'Bearer ' to get the actual token

    try:
        decoded_token = auth.verify_id_token(token)
        session['user'] = decoded_token
        session['user_id'] = decoded_token['uid']
        return redirect(url_for('dashboard.dashboard'))
    except:
        return "Unauthorized", 401

@auth_bp.route('/login')
def login():
    if 'user' in session:
        return redirect(url_for('dashboard.dashboard'))
    return render_template('login.html')

@auth_bp.route('/signup')
def signup():
    if 'user' in session:
        return redirect(url_for('dashboard.dashboard'))
    return render_template('signup.html')

@auth_bp.route('/reset-password')
def reset_password():
    if 'user' in session:
        return redirect(url_for('dashboard.dashboard'))
    return render_template('forgot_password.html')

@auth_bp.route('/terms')
def terms():
    return render_template('terms.html')

@auth_bp.route('/privacy')
def privacy():
    return render_template('privacy.html')

@auth_bp.route('/logout')
def logout():
    session.pop('user', None)  # Remove the user from session
    response = make_response(redirect(url_for('auth.login')))
    response.set_cookie('session', '', expires=0)  # Optionally clear the session cookie
    return response
