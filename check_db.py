#!/usr/bin/env python3
"""
Script to check the database contents
"""

import sys
import os

# Add the current directory to the path so we can import the app
sys.path.insert(0, os.path.dirname(__file__))

from app import app, db, User, Asset

def check_database():
    """Check the database contents"""

    with app.app_context():
        print("🔍 Checking Database Contents")
        print("=" * 40)

        # Check users
        users = User.query.all()
        print(f"\n👥 Users ({len(users)} found):")
        for user in users:
            print(f"  ID: {user.id}")
            print(f"  Username: {user.username}")
            print(f"  Role: {user.role}")
            print(f"  Department: {user.department}")
            print(f"  Employee ID: {user.employee_id}")
            print(f"  Password Hash: {user.password_hash[:50]}..." if user.password_hash else "No password hash")
            print()

        # Check assets
        assets = Asset.query.all()
        print(f"📦 Assets ({len(assets)} found):")
        for asset in assets[:5]:  # Show first 5
            print(f"  ID: {asset.id}")
            print(f"  Employee ID: {asset.employee_id}")
            print(f"  Username: {asset.username}")
            print(f"  Device: {asset.device_type} - {asset.device_model}")
            print(f"  Serial: {asset.serial_number}")
            print(f"  Status: {asset.status}")
            print()

        if len(assets) > 5:
            print(f"  ... and {len(assets) - 5} more assets")

if __name__ == '__main__':
    check_database()
