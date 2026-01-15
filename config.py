import os

# Base directory of the project
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Database configuration
DATABASE = os.path.join(BASE_DIR, 'apartments.db')

# Secret key for session management
# In production, use: os.environ.get('SECRET_KEY') or a strong random string
SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')

# Upload folder for images
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'images')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

# Session configuration
SESSION_PERMANENT = False
SESSION_TYPE = 'filesystem'  # In production, use 'redis' or other secure storage

# Password requirements (for validation)
MIN_PASSWORD_LENGTH = 8