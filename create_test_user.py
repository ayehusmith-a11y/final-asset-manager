#!/usr/bin/env python3
"""
Script to create a test user for testing purposes
"""

import sys
import os

# Add the current directory to the path so we can import the app
sys.path.insert(0, os.path.dirname(__file__))

from app import app, db, User

def create_test_user():
    """Create an admin user for testing"""

    with app.app_context():
        # Delete existing admin user if it exists
        existing_user = User.query.filter_by(username='admin').first()
        if existing_user:
            print("🗑️  Deleting existing admin user...")
            db.session.delete(existing_user)
            db.session.commit()

        # Create admin user
        admin_user = User(
            username='admin',
            role='admin',
            department='IT',
            employee_id='12345'
        )
        admin_user.set_password('password')

        try:
            db.session.add(admin_user)
            db.session.commit()
            print("✅ Admin user 'admin' created successfully")
            print("   Username: admin")
            print("   Password: password")
            print("   Role: admin")
        except Exception as e:
            print(f"❌ Error creating admin user: {e}")
            db.session.rollback()

if __name__ == '__main__':
    create_test_user()
