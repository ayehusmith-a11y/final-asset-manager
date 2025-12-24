#!/usr/bin/env python3
"""
Test script for admin password reset functionality
"""

from app import app, db, User
import os

def test_password_reset():
    """Test the password reset functionality"""

    # Set up test environment
    os.environ['FLASK_ENV'] = 'testing'
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'

    with app.app_context():
        db.create_all()

        # Create test users
        admin = User(username='admin', role='admin', employee_id='12345')
        admin.set_password('admin123')
        user = User(username='testuser', role='user', employee_id='67890')
        user.set_password('user123')

        db.session.add(admin)
        db.session.add(user)
        db.session.commit()

        print("=== Password Reset Functionality Tests ===\n")

        # Test 1: Check initial passwords
        print("Test 1 - Initial passwords set correctly:")
        admin_valid = admin.check_password('admin123')
        user_valid = user.check_password('user123')
        print(f"Admin password valid: {admin_valid}")
        print(f"User password valid: {user_valid}")

        if not (admin_valid and user_valid):
            print("❌ FAILED: Initial passwords not set correctly")
            return False

        # Test 2: Reset user password
        print("\nTest 2 - Password reset works:")
        old_password_works = user.check_password('user123')
        user.set_password('newpassword123')
        db.session.commit()
        new_password_works = user.check_password('newpassword123')
        old_password_still_works = user.check_password('user123')

        print(f"User old password still works: {old_password_still_works}")
        print(f"User new password works: {new_password_works}")

        if old_password_still_works or not new_password_works:
            print("❌ FAILED: Password reset did not work correctly")
            return False

        # Test 3: Password hashing security
        print("\nTest 3 - Password hashing security:")
        hashed_password = user.password_hash
        password_not_plaintext = hashed_password != 'newpassword123'
        print(f"Password is hashed (not plaintext): {password_not_plaintext}")

        if not password_not_plaintext:
            print("❌ FAILED: Password is not properly hashed")
            return False

        print("\n✅ All backend tests passed!")
        return True

if __name__ == '__main__':
    success = test_password_reset()
    exit(0 if success else 1)
