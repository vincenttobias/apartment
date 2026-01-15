import sqlite3
from config import DATABASE

def get_db_connection():
    """Create and return a database connection.
    We're using sqlite3 because it's simple and file-based - perfect for learning."""
    conn = sqlite3.connect(DATABASE)
    # This makes rows behave like dictionaries: row['column_name']
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize the database with tables.
    Run this once when setting up the project."""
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
    
    conn.commit()
    conn.close()
    print("Database initialized successfully!")

def seed_sample_data():
    """Add some sample data to make the app usable immediately."""
    conn = get_db_connection()
    
    # Check if data already exists
    existing = conn.execute('SELECT COUNT(*) as count FROM apartments').fetchone()
    if existing['count'] == 0:
        sample_apartments = [
            ('Modern Studio in Downtown', 'A beautiful studio apartment with modern amenities, perfect for professionals. Features hardwood floors, granite countertops, and a walk-in closet.', 1200, 1, 1, 550, True, 'studio.jpg'),
            ('Spacious 2-Bedroom Apartment', 'Large two-bedroom apartment with ample natural light. Includes in-unit laundry, dishwasher, and balcony with city view.', 1800, 2, 2, 950, True, 'two-bedroom.jpg'),
            ('Luxury Penthouse Suite', 'Top-floor penthouse with panoramic views. Features high-end appliances, marble bathrooms, and private rooftop access.', 3500, 3, 3, 1800, False, 'penthouse.jpg'),
            ('Cozy 1-Bedroom Garden Unit', 'Ground-floor apartment with private garden access. Perfect for pet owners or those who enjoy outdoor space.', 1400, 1, 1, 700, True, 'garden.jpg')
        ]
        
        for apartment in sample_apartments:
            conn.execute('''
            INSERT INTO apartments (title, description, price, bedrooms, bathrooms, area_sqft, is_available, image_url)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', apartment)
        
        print("Sample apartments added!")
    
    conn.commit()
    conn.close()