from flask import Blueprint, render_template
from .auth_routes import auth_required  # Import the auth_required decorator

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/dashboard')
@auth_required
def dashboard():
    return render_template('dashboard.html')
