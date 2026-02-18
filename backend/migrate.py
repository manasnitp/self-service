"""
Database Migration Script
Run this to initialize Flask-Migrate for database migrations
"""

from flask import Flask
from flask_migrate import Migrate, init, migrate as create_migration, upgrade
from models import db
import os

# Initialize Flask app
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv(
    'DATABASE_URL',
    'postgresql://postgres:postgres@localhost:5432/software_portal'
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize extensions
db.init_app(app)
migrate_obj = Migrate(app, db)

def initialize_migrations():
    """Initialize migration repository"""
    with app.app_context():
        try:
            # Initialize migrations folder
            init()
            print("✅ Migrations initialized successfully!")
            print("Run 'flask db migrate -m \"Initial migration\"' to create first migration")
        except Exception as e:
            print(f"Migration folder may already exist: {e}")

def create_initial_migration():
    """Create initial migration"""
    with app.app_context():
        try:
            create_migration(message="Initial migration")
            print("✅ Initial migration created!")
        except Exception as e:
            print(f"Error creating migration: {e}")

def apply_migrations():
    """Apply all pending migrations"""
    with app.app_context():
        try:
            upgrade()
            print("✅ Migrations applied successfully!")
        except Exception as e:
            print(f"Error applying migrations: {e}")

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python migrate.py [init|create|upgrade]")
        print("  init    - Initialize migration repository")
        print("  create  - Create a new migration")
        print("  upgrade - Apply pending migrations")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == 'init':
        initialize_migrations()
    elif command == 'create':
        create_initial_migration()
    elif command == 'upgrade':
        apply_migrations()
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)
