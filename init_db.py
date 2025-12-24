from app import app, db, User
import os

def init_database():
    with app.app_context():
        # Create database tables
        db.create_all()
        
        # Check if admin user already exists
        admin_user = User.query.filter_by(username='admin').first()
        
        if not admin_user:
            # Create default admin user
            admin = User(
                username='admin',
                employee_id='ADMIN001',
                role='super_admin',
                department='IT'
            )
            admin.set_password('admin123')
            
            db.session.add(admin)
            db.session.commit()
            
            print("Default admin user created:")
            print("Username: admin")
            print("Password: admin123")
            print("Please change this password after first login!")
        else:
            print("Admin user already exists.")
        
        print("Database initialized successfully!")

if __name__ == '__main__':
    init_database()