import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from config import DATABASE

def get_db_connection():
    """Create and return a database connection."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize the database with all tables."""
    conn = get_db_connection()
    
    # Create apartments table
    conn.execute('''
    CREATE TABLE IF NOT EXISTS apartments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        description TEXT NOT NULL,
        price INTEGER NOT NULL,
        bedrooms INTEGER NOT NULL,
        bathrooms INTEGER NOT NULL,
        area_sqft INTEGER,
        is_available BOOLEAN DEFAULT TRUE,
        image_url TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Create inquiries table
    conn.execute('''
    CREATE TABLE IF NOT EXISTS inquiries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        apartment_id INTEGER,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        phone TEXT,
        message TEXT NOT NULL,
        status TEXT DEFAULT 'new',
        submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (apartment_id) REFERENCES apartments (id)
    )
    ''')
    
    # Create users table (NEW!)
    conn.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT DEFAULT 'user',  -- 'admin' or 'user'
        is_active BOOLEAN DEFAULT TRUE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        last_login TIMESTAMP
    )
    ''')
    
    conn.commit()
    conn.close()
    print("Database initialized with users table!")

def seed_sample_data():
    """Add sample data including a default admin user."""
    conn = get_db_connection()
    
    # Check if apartments already exist
    existing = conn.execute('SELECT COUNT(*) as count FROM apartments').fetchone()
    if existing['count'] == 0:
        sample_apartments = [
            ('Modern Studio in Downtown', 'A beautiful studio apartment with modern amenities, perfect for professionals. Features hardwood floors, granite countertops, and a walk-in closet.', 10000, 1, 1, 550, True, 'studio.jpg'),
            ('Spacious 2-Bedroom Apartment', 'Large two-bedroom apartment with ample natural light. Includes in-unit laundry, dishwasher, and balcony with city view.', 20000, 2, 2, 950, True, 'two-bedroom.jpg'),
            ('Luxury Penthouse Suite', 'Top-floor penthouse with panoramic views. Features high-end appliances, marble bathrooms, and private rooftop access.', 35000, 3, 3, 1800, False, 'penthouse.jpg'),
            ('Cozy 1-Bedroom Rooftop Unit', 'Ground-floor apartment with private garden access. Perfect for pet owners or those who enjoy outdoor space.', 15000, 1, 1, 700, True, 'garden.jpg')
        ]
        
        for apartment in sample_apartments:
            conn.execute('''
            INSERT INTO apartments (title, description, price, bedrooms, bathrooms, area_sqft, is_available, image_url)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', apartment)
        
        print("Sample apartments added!")
    
    # Check if admin user already exists
    existing_admin = conn.execute('SELECT COUNT(*) as count FROM users WHERE username = "admin"').fetchone()
    if existing_admin['count'] == 0:
        # Create default admin user (password: admin123)
        password_hash = generate_password_hash('admin123')
        conn.execute('''
        INSERT INTO users (username, email, password_hash, role)
        VALUES (?, ?, ?, ?)
        ''', ('admin', 'admin@apartmentmanagement.com', password_hash, 'admin'))
        
        # Create a regular user for testing (password: user123)
        user_hash = generate_password_hash('user123')
        conn.execute('''
        INSERT INTO users (username, email, password_hash, role)
        VALUES (?, ?, ?, ?)
        ''', ('john_doe', 'john@example.com', user_hash, 'user'))
        
        print("Default users created!")
        print("  Admin: username='admin', password='admin123'")
        print("  User: username='john_doe', password='user123'")
    
    conn.commit()
    conn.close()

# ============================================================================
# USER MANAGEMENT FUNCTIONS
# ============================================================================

def create_user(username, email, password, role='user'):
    """Create a new user with hashed password."""
    conn = get_db_connection()
    
    try:
        # Check if username or email already exists
        existing = conn.execute(
            'SELECT id FROM users WHERE username = ? OR email = ?',
            (username, email)
        ).fetchone()
        
        if existing:
            return None, "Username or email already exists"
        
        # Hash the password
        password_hash = generate_password_hash(password)
        
        # Insert new user
        conn.execute('''
            INSERT INTO users (username, email, password_hash, role)
            VALUES (?, ?, ?, ?)
        ''', (username, email, password_hash, role))
        
        conn.commit()
        user_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
        
        # Get the created user
        new_user = conn.execute(
            'SELECT id, username, email, role FROM users WHERE id = ?',
            (user_id,)
        ).fetchone()
        
        return new_user, "User created successfully"
        
    except sqlite3.Error as e:
        return None, f"Database error: {e}"
    finally:
        conn.close()

def get_user_by_username(username):
    """Get user by username."""
    conn = get_db_connection()
    user = conn.execute(
        'SELECT * FROM users WHERE username = ?',
        (username,)
    ).fetchone()
    conn.close()
    return user

def get_user_by_id(user_id):
    """Get user by ID."""
    conn = get_db_connection()
    user = conn.execute(
        'SELECT * FROM users WHERE id = ?',
        (user_id,)
    ).fetchone()
    conn.close()
    return user

def verify_user(username, password):
    """Verify user credentials."""
    user = get_user_by_username(username)
    
    if not user:
        return None, "User not found"
    
    if not check_password_hash(user['password_hash'], password):
        return None, "Invalid password"
    
    if not user['is_active']:
        return None, "Account is disabled"
    
    # Update last login time
    conn = get_db_connection()
    conn.execute(
        'UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?',
        (user['id'],)
    )
    conn.commit()
    conn.close()
    
    return user, "Login successful"

def get_all_users():
    """Get all users (admin only)."""
    conn = get_db_connection()
    users = conn.execute(
        'SELECT id, username, email, role, is_active, created_at FROM users ORDER BY created_at DESC'
    ).fetchall()
    conn.close()
    return users

def update_user_role(user_id, role):
    """Update user role (admin only)."""
    conn = get_db_connection()
    conn.execute(
        'UPDATE users SET role = ? WHERE id = ?',
        (role, user_id)
    )
    conn.commit()
    conn.close()

def toggle_user_active(user_id):
    """Toggle user active status (admin only)."""
    conn = get_db_connection()
    user = get_user_by_id(user_id)
    if user:
        new_status = not user['is_active']
        conn.execute(
            'UPDATE users SET is_active = ? WHERE id = ?',
            (new_status, user_id)
        )
        conn.commit()
    conn.close()

# ============================================================================
# APARTMENT AND INQUIRY FUNCTIONS
# ============================================================================

def get_all_apartments():
    """Get all apartments."""
    conn = get_db_connection()
    apartments = conn.execute('SELECT * FROM apartments ORDER BY created_at DESC').fetchall()
    conn.close()
    return apartments

def get_available_apartments():
    """Get available apartments only."""
    conn = get_db_connection()
    apartments = conn.execute(
        'SELECT * FROM apartments WHERE is_available = TRUE ORDER BY price ASC'
    ).fetchall()
    conn.close()
    return apartments

def create_inquiry(apartment_id, name, email, phone, message):
    """Create a new inquiry."""
    conn = get_db_connection()
    try:
        conn.execute('''
            INSERT INTO inquiries (apartment_id, name, email, phone, message)
            VALUES (?, ?, ?, ?, ?)
        ''', (apartment_id, name, email, phone, message))
        conn.commit()
        return True, "Inquiry submitted successfully"
    except sqlite3.Error as e:
        return False, f"Database error: {e}"
    finally:
        conn.close()

def get_all_inquiries():
    """Get all inquiries with apartment details."""
    conn = get_db_connection()
    inquiries = conn.execute('''
        SELECT inquiries.*, apartments.title as apartment_title
        FROM inquiries
        LEFT JOIN apartments ON inquiries.apartment_id = apartments.id
        ORDER BY inquiries.submitted_at DESC
    ''').fetchall()
    conn.close()
    return inquiries

def update_inquiry_status(inquiry_id, status):
    """Update inquiry status."""
    conn = get_db_connection()
    conn.execute(
        'UPDATE inquiries SET status = ? WHERE id = ?',
        (status, inquiry_id)
    )
    conn.commit()
    conn.close()