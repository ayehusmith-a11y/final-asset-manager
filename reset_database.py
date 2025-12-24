#!/usr/bin/env python3
"""
Script to reset the database and recreate all tables
"""

from app import app, db

with app.app_context():
    print("Dropping all tables...")
    db.drop_all()
    print("Creating all tables...")
    db.create_all()
    print("✅ Database recreated successfully!")
    print("✅ Unique constraints have been removed from the database schema")
