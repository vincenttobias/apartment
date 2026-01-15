from flask import Flask, render_template, request, redirect, url_for, flash, session
from functools import wraps
import re

# Import models
from models import (
    init_db, seed_sample_data,
    verify_user, create_user, get_all_users,
    update_user_role, toggle_user_active,
    get_all_apartments, get_available_apartments,
    create_inquiry, get_all_inquiries, update_inquiry_status
)
from config import SECRET_KEY, MIN_PASSWORD_LENGTH

app = Flask(__name__)
app.config['SECRET_KEY'] = SECRET_KEY

# ============================================================================ #
# HELPERS / DECORATORS
# ============================================================================ #

def login_required(f):
    """Protect routes for logged-in users."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Protect routes for admins only."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('user_role') != 'admin':
            flash('Admin access required.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def validate_password(password):
    if len(password) < MIN_PASSWORD_LENGTH:
        return False, f"Password must be at least {MIN_PASSWORD_LENGTH} characters long"
    if not re.search(r'\d', password):
        return False, "Password must contain at least one number"
    if not re.search(r'[a-zA-Z]', password):
        return False, "Password must contain at least one letter"
    return True, "Password is valid"

def validate_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

# ============================================================================ #
# DATABASE INIT
# ============================================================================ #
with app.app_context():
    try:
        init_db()
        seed_sample_data()
        print("✅ Database initialized successfully!")
    except Exception as e:
        print(f"⚠️ Database init warning: {e}")

# ============================================================================ #
# PUBLIC ROUTES
# ============================================================================ #
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/listings')
def listings():
    apartments = get_available_apartments()
    return render_template('listings.html', apartments=apartments)

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    from models import get_db_connection
    selected_apartment = None
    apartment_id = request.args.get('apartment_id') or request.form.get('apartment_id')

    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form.get('phone', '')
        message = request.form['message']
        errors = []

        if not name.strip(): errors.append('Name is required')
        if not email.strip(): errors.append('Email is required')
        elif not validate_email(email): errors.append('Invalid email address')
        if not message.strip(): errors.append('Message is required')

        if errors:
            for e in errors: flash(e, 'error')
            return redirect(url_for('contact'))

        success, msg = create_inquiry(apartment_id, name, email, phone, message)
        flash('Inquiry submitted successfully!' if success else 'Error submitting inquiry', 'success' if success else 'error')
        return redirect(url_for('contact'))

    # GET request - load apartment if id provided
    if apartment_id:
        conn = get_db_connection()
        selected_apartment = conn.execute('SELECT * FROM apartments WHERE id=?', (apartment_id,)).fetchone()
        conn.close()

    return render_template('contact.html', selected_apartment=selected_apartment)

# ============================================================================ #
# USER AUTH
# ============================================================================ #
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('user_dashboard') if session.get('user_role') != 'admin' else url_for('admin_dashboard'))

    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user, msg = verify_user(username, password)

        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['user_role'] = user['role']
            session['logged_in'] = True
            flash(f'Welcome back, {user["username"]}!', 'success')
            return redirect(url_for('admin_dashboard') if user['role']=='admin' else url_for('user_dashboard'))
        else:
            flash(msg, 'error')

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        flash('Already logged in!', 'info')
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        confirm = request.form['confirm_password']
        errors = []

        if not username.strip(): errors.append('Username required')
        if not email.strip(): errors.append('Email required')
        elif not validate_email(email): errors.append('Invalid email')
        if not password: errors.append('Password required')
        if password != confirm: errors.append('Passwords do not match')
        if password:
            is_valid, msg = validate_password(password)
            if not is_valid: errors.append(msg)

        if errors:
            for e in errors: flash(e, 'error')
            return render_template('register.html', username=username, email=email)

        user, msg = create_user(username, email, password)
        flash('Registration successful! Login now.' if user else msg, 'success' if user else 'error')
        return redirect(url_for('login') if user else url_for('register'))

    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'success')
    return redirect(url_for('index'))

# ============================================================================ #
# USER DASHBOARD
# ============================================================================ #
@app.route('/user/dashboard')
@login_required
def user_dashboard():
    from models import get_db_connection
    conn = get_db_connection()
    inquiries = conn.execute('''
        SELECT inquiries.*, apartments.title as apartment_title
        FROM inquiries
        LEFT JOIN apartments ON inquiries.apartment_id = apartments.id
        WHERE inquiries.email = (SELECT email FROM users WHERE id = ?)
        ORDER BY inquiries.submitted_at DESC
    ''', (session['user_id'],)).fetchall()
    conn.close()
    return render_template('user_dashboard.html', username=session['username'], inquiries=inquiries)

# ============================================================================ #
# ADMIN DASHBOARD
# ============================================================================ #
@app.route('/admin')
@admin_required
def admin_dashboard():
    from models import get_db_connection
    inquiries = get_all_inquiries()
    apartments = get_all_apartments()
    users = get_all_users()
    conn = get_db_connection()
    stats = {
        'total_inquiries': conn.execute('SELECT COUNT(*) as count FROM inquiries').fetchone()['count'],
        'new_inquiries': conn.execute('SELECT COUNT(*) as count FROM inquiries WHERE status="new"').fetchone()['count'],
        'total_apartments': conn.execute('SELECT COUNT(*) as count FROM apartments').fetchone()['count'],
        'available_apartments': conn.execute('SELECT COUNT(*) as count FROM apartments WHERE is_available=1').fetchone()['count'],
        'total_users': conn.execute('SELECT COUNT(*) as count FROM users').fetchone()['count'],
        'active_users': conn.execute('SELECT COUNT(*) as count FROM users WHERE is_active=1').fetchone()['count']
    }
    conn.close()
    return render_template('admin_dashboard.html', inquiries=inquiries[:10], apartments=apartments[:5], users=users, stats=stats)

# Admin routes for users, inquiries, apartments
@app.route('/admin/users')
@admin_required
def manage_users():
    users = get_all_users()
    return render_template('manage_users.html', users=users)

@app.route('/admin/users/update-role/<int:user_id>', methods=['POST'])
@admin_required
def update_user_role_route(user_id):
    new_role = request.form.get('role')
    if new_role not in ['admin', 'user']:
        flash('Invalid role', 'error')
        return redirect(url_for('manage_users'))
    if user_id == session['user_id'] and new_role != 'admin':
        flash('Cannot change your own role!', 'error')
        return redirect(url_for('manage_users'))
    update_user_role(user_id, new_role)
    flash(f'User role updated to {new_role}', 'success')
    return redirect(url_for('manage_users'))

@app.route('/admin/users/toggle-active/<int:user_id>')
@admin_required
def toggle_user_active_route(user_id):
    from models import get_user_by_id
    if user_id == session['user_id']:
        flash('Cannot deactivate your own account!', 'error')
        return redirect(url_for('manage_users'))
    toggle_user_active(user_id)
    user = get_user_by_id(user_id)
    flash(f"User {'activated' if user['is_active'] else 'deactivated'} successfully", 'success')
    return redirect(url_for('manage_users'))

@app.route('/admin/inquiries')
@admin_required
def manage_inquiries():
    inquiries = get_all_inquiries()
    return render_template('manage_inquiries.html', inquiries=inquiries)

@app.route('/admin/inquiries/update-status/<int:inquiry_id>', methods=['POST'])
@admin_required
def update_inquiry_status_route(inquiry_id):
    new_status = request.form.get('status')
    if new_status not in ['new', 'contacted', 'closed']:
        flash('Invalid status', 'error')
        return redirect(url_for('manage_inquiries'))
    update_inquiry_status(inquiry_id, new_status)
    flash(f'Inquiry status updated to {new_status}', 'success')
    return redirect(url_for('manage_inquiries'))

@app.route('/admin/apartments')
@admin_required
def manage_apartments():
    apartments = get_all_apartments()
    return render_template('manage_apartments.html', apartments=apartments)

# ============================================================================ #
# ERROR HANDLERS
# ============================================================================ #
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(403)
def forbidden(e):
    return render_template('403.html'), 403

# ============================================================================ #
# RUN APP
# ============================================================================ #
if __name__ == '__main__':
    app.run(debug=True, port=5000)
