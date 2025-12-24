
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import pandas as pd
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
import os
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'database', 'asset_management.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(basedir, 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# User Model
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='user')  # 'super_admin', 'admin', 'manager', 'user', 'viewer'
    department = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    employee_id = db.Column(db.String(50), nullable=False)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

# Notification Model
class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    username = db.Column(db.String(80), nullable=False)
    action = db.Column(db.String(200), nullable=False)  # e.g., "Registered asset", "Edited asset", "Deleted asset"
    details = db.Column(db.Text, nullable=True)  # Additional details about the action
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    asset_id = db.Column(db.Integer, db.ForeignKey('asset.id'), nullable=True)  # Link to asset if applicable

# Asset Model
class Asset(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.String(50), nullable=False)
    username = db.Column(db.String(80), nullable=False)
    device_type = db.Column(db.String(50), nullable=False)
    device_model = db.Column(db.String(100), nullable=False)
    serial_number = db.Column(db.String(100), nullable=False)
    department = db.Column(db.String(100), nullable=False)
    completed_by = db.Column(db.String(80), nullable=False)
    approved_by = db.Column(db.String(80), nullable=False)
    received_by = db.Column(db.String(80), nullable=False)
    registered_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    due_date = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default='active')  # 'active', 'expiring', 'expired'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# Helper functions for role-based permissions
def has_permission(user, permission):
    """Check if user has specific permission based on role"""
    if permission == 'admin':
        return user.role in ['admin', 'super_admin']
    elif permission == 'manage_users':
        return user.role in ['admin', 'super_admin']
    elif permission == 'create_assets':
        return user.role in ['admin', 'super_admin', 'manager', 'user']
    return False

def can_create_role(current_user, target_role):
    """Check if current user can create users with target role"""
    role_hierarchy = {
        'super_admin': 5,
        'admin': 4,
        'manager': 3,
        'user': 2,
        'viewer': 1
    }

    current_level = role_hierarchy.get(current_user.role, 0)
    target_level = role_hierarchy.get(target_role, 0)

    # Super admin can create any role
    if current_user.role == 'super_admin':
        return True

    # Admin can create roles below admin level
    if current_user.role == 'admin':
        return target_level < current_level

    # Others cannot create users
    return False

def can_manage_user(current_user, target_user):
    """Check if current user can manage (delete/reset password) target user"""
    role_hierarchy = {
        'super_admin': 5,
        'admin': 4,
        'manager': 3,
        'user': 2,
        'viewer': 1
    }

    current_level = role_hierarchy.get(current_user.role, 0)
    target_level = role_hierarchy.get(target_user.role, 0)

    # Cannot manage self
    if current_user.id == target_user.id:
        return False

    # Super admin can manage anyone
    if current_user.role == 'super_admin':
        return True

    # Admin can manage users below admin level
    if current_user.role == 'admin':
        return target_level < current_level

    # Others cannot manage users
    return False

# Routes
@app.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.role == 'admin':
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('user_dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            login_user(user)
            # Redirect based on role hierarchy
            if has_permission(user, 'admin'):
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('user_dashboard'))
        else:
            flash('Invalid username or password')

    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        flash('Access denied. Admin privileges required.')
        return redirect(url_for('user_dashboard'))

    # Get filter parameter from URL
    asset_filter = request.args.get('filter', 'total')

    # Get asset statistics
    total_assets = Asset.query.count()
    active_assets = Asset.query.filter_by(status='active').count()
    expiring_assets = Asset.query.filter_by(status='expiring').count()
    expired_assets = Asset.query.filter_by(status='expired').count()

    # Filter assets based on role and filter parameter
    if has_permission(current_user, 'admin'):
        base_query = Asset.query
    else:
        # Non-admin users can see assets in their department
        base_query = Asset.query.filter_by(department=current_user.department)

    if asset_filter == 'active':
        assets = base_query.filter_by(status='active').order_by(Asset.created_at.desc()).all()
    elif asset_filter == 'expiring':
        assets = base_query.filter_by(status='expiring').order_by(Asset.created_at.desc()).all()
    elif asset_filter == 'expired':
        assets = base_query.filter_by(status='expired').order_by(Asset.created_at.desc()).all()
    else:  # 'total' or default
        assets = base_query.order_by(Asset.created_at.desc()).all()

    return render_template('admin_dashboard.html',
                         total_assets=total_assets,
                         active_assets=active_assets,
                         expiring_assets=expiring_assets,
                         expired_assets=expired_assets,
                         assets=assets,
                         current_filter=asset_filter)

@app.route('/admin/lookup_department/<employee_id>')
@login_required
def lookup_department(employee_id):
    if current_user.role != 'admin':
        return jsonify({'success': False, 'error': 'Access denied'})

    user = User.query.filter_by(employee_id=employee_id).first()
    if user:
        return jsonify({'success': True, 'department': user.department})
    else:
        return jsonify({'success': False, 'error': 'Employee ID not found'})

@app.route('/admin/manage_assets')
@login_required
def manage_assets():
    if current_user.role != 'admin':
        flash('Access denied. Admin privileges required.')
        return redirect(url_for('user_dashboard'))

    # Admins can manage all assets
    assets = Asset.query.order_by(Asset.created_at.desc()).all()
    return render_template('manage_assets.html', assets=assets)

@app.route('/user/dashboard')
@login_required
def user_dashboard():
    # Get assets based on role permissions
    if has_permission(current_user, 'admin'):
        # Admins can see all assets in their department
        user_assets = Asset.query.filter_by(department=current_user.department).order_by(Asset.created_at.desc()).limit(5).all()
    elif current_user.role == 'manager':
        # Managers can see all assets in their department
        user_assets = Asset.query.filter_by(department=current_user.department).order_by(Asset.created_at.desc()).limit(5).all()
    elif current_user.role == 'viewer':
        # Viewers can see all assets in their department (read-only)
        user_assets = Asset.query.filter_by(department=current_user.department).order_by(Asset.created_at.desc()).limit(5).all()
    else:
        # Regular users can only see their own assets
        user_assets = Asset.query.filter_by(created_by=current_user.id, department=current_user.department).order_by(Asset.created_at.desc()).limit(5).all()

    return render_template('user_dashboard.html', user_assets=user_assets)

# Asset Registration Routes
@app.route('/admin/register_asset', methods=['GET', 'POST'])
@login_required
def register_asset():
    if current_user.role != 'admin':
        flash('Access denied. Admin privileges required.')
        return redirect(url_for('user_dashboard'))

    if request.method == 'POST':
        # Get form data
        employee_id = request.form.get('employee_id')
        username = request.form.get('username')
        device_type_select = request.form.get('device_type_select')
        device_type = request.form.get('device_type')
        device_type_other = request.form.get('device_type_other')
        device_model = request.form.get('device_model')
        serial_number = request.form.get('serial_number')
        department_select = request.form.get('department_select')
        department = request.form.get('department')
        completed_by = request.form.get('completed_by')
        approved_by = request.form.get('approved_by')
        received_by = request.form.get('received_by')
        registered_date_str = request.form.get('registered_date')
        due_date_str = request.form.get('due_date')

        # Server-side validation
        errors = []

        # Handle department selection - admins can choose any department
        if department_select == 'Other' and department:
            department = department  # Use the custom department entered
        elif department_select and department_select != 'Other':
            department = department_select  # Use the selected department
        else:
            department = 'General'  # Default if nothing selected

        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('register_asset.html')

        try:
            # Set registered_date to current timestamp
            registered_date = datetime.utcnow()

            # Calculate due date based on device type (server-side validation/calculation)
            if device_type == 'Desktop':
                due_date = registered_date.replace(year=registered_date.year + 5)
            elif device_type == 'Laptop':
                due_date = registered_date.replace(year=registered_date.year + 3)
            else:
                # For other device types, use the provided due date or default to 1 year
                if due_date_str:
                    due_date = datetime.strptime(due_date_str, '%Y-%m-%d')
                else:
                    due_date = registered_date.replace(year=registered_date.year + 1)

            # Handle "Other" options
            if device_type == 'Other':
                device_type = device_type_other

            # Create new asset
            asset = Asset(
                employee_id=employee_id.strip(),
                username=username.strip(),
                device_type=device_type,
                device_model=device_model.strip(),
                serial_number=serial_number.strip(),
                department=department,
                completed_by=completed_by.strip(),
                approved_by=approved_by.strip(),
                received_by=received_by.strip(),
                registered_date=registered_date,
                due_date=due_date,
                created_by=current_user.id
            )

            # Set asset status based on due date
            if due_date < datetime.utcnow():
                asset.status = 'expired'
            elif due_date <= datetime.utcnow() + timedelta(days=30):
                asset.status = 'expiring'
            else:
                asset.status = 'active'

            db.session.add(asset)
            db.session.commit()

            # Log notification
            notification = Notification(
                user_id=current_user.id,
                username=current_user.username,
                action='Registered asset',
                details=f'Registered asset {asset.device_type} ({asset.serial_number}) for employee {asset.employee_id}',
                asset_id=asset.id
            )
            db.session.add(notification)
            db.session.commit()

            flash('Asset registered successfully!', 'success')
            return redirect(url_for('admin_dashboard'))

        except ValueError:
            flash('Invalid date format. Please use YYYY-MM-DD format.', 'error')
        except Exception as e:
            flash(f'An unexpected error occurred: {str(e)}', 'error')

    return render_template('register_asset.html')

@app.route('/user/register_asset', methods=['GET', 'POST'])
@login_required
def register_asset_user():
    if request.method == 'POST':
        # Get form data
        employee_id = request.form.get('employee_id')
        username = request.form.get('username')
        device_type = request.form.get('device_type')
        device_type_other = request.form.get('device_type_other')
        device_model = request.form.get('device_model')
        serial_number = request.form.get('serial_number')
        completed_by = request.form.get('completed_by')
        approved_by = request.form.get('approved_by')
        received_by = request.form.get('received_by')
        due_date_str = request.form.get('due_date')

        # Server-side validation
        errors = []

        # Validate required fields
        if not employee_id or not employee_id.strip():
            errors.append('Employee ID is required.')
        elif not employee_id.strip().isdigit() or int(employee_id.strip()) <= 0:
            errors.append('Employee ID must be a positive number.')

        if not username or not username.strip():
            errors.append('Username is required.')
        elif not all(c.isalpha() or c.isspace() or c == '-' for c in username):
            errors.append('Username must contain only letters, spaces, and hyphens.')

        if not device_type:
            errors.append('Device Type is required.')
        elif device_type == 'Other' and (not device_type_other or not device_type_other.strip()):
            errors.append('Please specify the device type when "Other" is selected.')

        if not device_model or not device_model.strip():
            errors.append('Device Model is required.')

        if not serial_number or not serial_number.strip():
            errors.append('Serial Number is required.')

        if not completed_by or not completed_by.strip():
            errors.append('Completed By is required.')

        if not approved_by or not approved_by.strip():
            errors.append('Approved By is required.')

        if not received_by or not received_by.strip():
            errors.append('Received By is required.')

        if not due_date_str:
            errors.append('Due Date is required.')

        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('register_asset.html')

        try:
            # Set registered_date to current timestamp
            registered_date = datetime.utcnow()

            # Calculate due date based on device type (server-side validation/calculation)
            if device_type == 'Desktop':
                due_date = registered_date.replace(year=registered_date.year + 5)
            elif device_type == 'Laptop':
                due_date = registered_date.replace(year=registered_date.year + 3)
            else:
                # For other device types, use the provided due date or default to 1 year
                if due_date_str:
                    due_date = datetime.strptime(due_date_str, '%Y-%m-%d')
                else:
                    due_date = registered_date.replace(year=registered_date.year + 1)

            # Handle "Other" options
            if device_type == 'Other':
                device_type = device_type_other

            # Create new asset with user's department
            asset = Asset(
                employee_id=employee_id.strip(),
                username=username.strip(),
                device_type=device_type,
                device_model=device_model.strip(),
                serial_number=serial_number.strip(),
                department=current_user.department,  # Automatically set to user's department
                completed_by=completed_by.strip(),
                approved_by=approved_by.strip(),
                registered_date=registered_date,
                received_by=received_by.strip(),
                due_date=due_date,
                created_by=current_user.id
            )

            # Set asset status based on due date
            if due_date < datetime.utcnow():
                asset.status = 'expired'
            elif due_date <= datetime.utcnow() + timedelta(days=30):
                asset.status = 'expiring'
            else:
                asset.status = 'active'

            db.session.add(asset)
            db.session.commit()

            # Log notification
            notification = Notification(
                user_id=current_user.id,
                username=current_user.username,
                action='Registered asset (User)',
                details=f'Registered asset {asset.device_type} ({asset.serial_number}) for employee {asset.employee_id}',
                asset_id=asset.id
            )
            db.session.add(notification)
            db.session.commit()

            flash('Asset registered successfully!', 'success')
            return redirect(url_for('user_dashboard'))

        except ValueError:
            flash('Invalid date format. Please use YYYY-MM-DD format.', 'error')
        except Exception as e:
            flash(f'An unexpected error occurred: {str(e)}', 'error')

    return render_template('register_asset.html', user_department=current_user.department)

# User Management Routes (Admin Only)
@app.route('/admin/manage_users')
@login_required
def manage_users():
    if current_user.role != 'admin':
        flash('Access denied. Admin privileges required.')
        return redirect(url_for('user_dashboard'))
    
    users = User.query.all()
    return render_template('manage_users.html', users=users)

@app.route('/admin/create_user', methods=['GET', 'POST'])
@login_required
def create_user():
    if not has_permission(current_user, 'admin'):
        flash('Access denied. Admin privileges required.')
        return redirect(url_for('user_dashboard'))

    if request.method == 'POST':
        try:
            username = request.form.get('username')
            password = request.form.get('password')
            role = request.form.get('role')
            department = request.form.get('department')
            department_other = request.form.get('department_other')
            employee_id = request.form.get('employee_id')

            # Validate role permissions
            if not can_create_role(current_user, role):
                flash(f'You cannot create users with role "{role}".', 'error')
                return render_template('create_user.html')

            # Server-side validation
            errors = []

            # Validate required fields
            if not employee_id or not employee_id.strip():
                errors.append('Employee ID is required.')

            if not username or not username.strip():
                errors.append('Username is required.')

            if not role:
                errors.append('Role is required.')

            if not department:
                errors.append('Department is required.')
            elif department == 'Other' and (not department_other or not department_other.strip()):
                errors.append('Please specify the department when "Other" is selected.')

            if errors:
                for error in errors:
                    flash(error, 'error')
                return render_template('create_user.html')

            # Handle "Other" options
            if department == 'Other':
                department = department_other

            # Note: Multiple users can share the same username and employee_id
            # since a single employee can have multiple accounts/assets

            # Create new user
            user = User(
                username=username.strip(),
                role=role,
                department=department,
                employee_id=employee_id.strip()
            )
            user.set_password(password)

            db.session.add(user)
            db.session.commit()

            flash('User created successfully!', 'success')
            return redirect(url_for('manage_users'))

        except Exception as e:
            flash(f'Error creating user: {str(e)}', 'error')

    return render_template('create_user.html')

@app.route('/admin/delete_user/<int:user_id>')
@login_required
def delete_user(user_id):
    if not has_permission(current_user, 'admin'):
        flash('Access denied. Admin privileges required.')
        return redirect(url_for('user_dashboard'))

    user = User.query.get_or_404(user_id)

    if user.id == current_user.id:
        flash('You cannot delete your own account!', 'error')
        return redirect(url_for('manage_users'))

    # Check if user can delete this role
    if not can_manage_user(current_user, user):
        flash('You cannot delete users with higher or equal privileges.', 'error')
        return redirect(url_for('manage_users'))


    db.session.delete(user)
    db.session.commit()
    flash('User deleted successfully!', 'success')
    return redirect(url_for('manage_users'))

@app.route('/admin/reset_password/<int:user_id>', methods=['GET', 'POST'])
@login_required
def reset_password(user_id):
    if current_user.role != 'admin':
        flash('Access denied. Admin privileges required.')
        return redirect(url_for('user_dashboard'))

    user = User.query.get_or_404(user_id)

    # Allow admin to reset their own password
    # if user.id == current_user.id:
    #     flash('You cannot reset your own password!', 'error')
    #     return redirect(url_for('manage_users'))

    if request.method == 'POST':
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')

        if not new_password or not confirm_password:
            flash('Both password fields are required.', 'error')
        elif new_password != confirm_password:
            flash('Passwords do not match.', 'error')
        elif len(new_password) < 6:
            flash('Password must be at least 6 characters long.', 'error')
        else:
            user.set_password(new_password)
            db.session.commit()
            flash(f'Password for user "{user.username}" has been reset successfully!', 'success')
            return redirect(url_for('manage_users'))

    return render_template('reset_password.html', user=user)



@app.route('/user/manage_assets')
@login_required
def manage_assets_user():
    assets = Asset.query.filter_by(created_by=current_user.id, department=current_user.department).order_by(Asset.created_at.desc()).all()
    return render_template('manage_assets_user.html', assets=assets)

@app.route('/admin/edit_asset/<int:asset_id>', methods=['GET', 'POST'])
@login_required
def edit_asset(asset_id):
    if current_user.role != 'admin':
        flash('Access denied. Admin privileges required.')
        return redirect(url_for('user_dashboard'))

    asset = Asset.query.get_or_404(asset_id)

    if request.method == 'POST':
        # Get form data
        employee_id = request.form.get('employee_id', '').strip()
        username = request.form.get('username', '').strip()
        device_type_select = request.form.get('device_type_select', '')
        device_type = request.form.get('device_type', '').strip()
        device_model = request.form.get('device_model', '').strip()
        serial_number = request.form.get('serial_number', '').strip()
        department_select = request.form.get('department_select', '')
        department = request.form.get('department', '').strip()
        completed_by = request.form.get('completed_by', '').strip()
        approved_by = request.form.get('approved_by', '').strip()
        received_by = request.form.get('received_by', '').strip()
        due_date_str = request.form.get('due_date', '').strip()

        # No validation - allow free editing
        try:
            # Update fields with provided values or keep existing if empty
            if employee_id:
                asset.employee_id = employee_id
            if username:
                asset.username = username
            if device_model:
                asset.device_model = device_model
            if serial_number:
                asset.serial_number = serial_number
            if completed_by:
                asset.completed_by = completed_by
            if approved_by:
                asset.approved_by = approved_by
            if received_by:
                asset.received_by = received_by

            # Handle device type
            if device_type_select == 'Other' and device_type:
                asset.device_type = device_type
            elif device_type_select and device_type_select != 'Other':
                asset.device_type = device_type_select

            # Handle department
            if department_select == 'Other' and department:
                asset.department = department
            elif department_select and department_select != 'Other':
                asset.department = department_select

            # Handle due date
            if due_date_str:
                try:
                    asset.due_date = datetime.strptime(due_date_str, '%Y-%m-%d')
                except ValueError:
                    pass  # Keep existing date if invalid

            # Update asset status based on due date
            if asset.due_date < datetime.utcnow():
                asset.status = 'expired'
            elif asset.due_date <= datetime.utcnow() + timedelta(days=30):
                asset.status = 'expiring'
            else:
                asset.status = 'active'

            db.session.commit()

            # Log notification
            notification = Notification(
                user_id=current_user.id,
                username=current_user.username,
                action='Edited asset',
                details=f'Edited asset ID {asset.id} ({asset.device_type} - {asset.serial_number})',
                asset_id=asset.id
            )
            db.session.add(notification)
            db.session.commit()

            flash('Asset updated successfully!', 'success')
            return redirect(url_for('manage_assets'))

        except Exception as e:
            flash(f'An unexpected error occurred: {str(e)}', 'error')

    return render_template('edit_asset.html', asset=asset)

@app.route('/user/edit_asset/<int:asset_id>', methods=['GET', 'POST'])
@login_required
def edit_asset_user(asset_id):
    asset = Asset.query.get_or_404(asset_id)

    # Check if user owns this asset
    if asset.created_by != current_user.id:
        flash('Access denied. You can only edit your own assets.', 'error')
        return redirect(url_for('manage_assets_user'))

    if request.method == 'POST':
        # Get form data
        employee_id = request.form.get('employee_id', '').strip()
        username = request.form.get('username', '').strip()
        device_type_select = request.form.get('device_type_select', '')
        device_type = request.form.get('device_type', '').strip()
        device_model = request.form.get('device_model', '').strip()
        serial_number = request.form.get('serial_number', '').strip()
        department_select = request.form.get('department_select', '')
        department = request.form.get('department', '').strip()
        completed_by = request.form.get('completed_by', '').strip()
        approved_by = request.form.get('approved_by', '').strip()
        received_by = request.form.get('received_by', '').strip()
        registered_date_str = request.form.get('registered_date', '').strip()
        due_date_str = request.form.get('due_date', '').strip()

        # No validation - allow free editing
        try:
            # Update fields with provided values or keep existing if empty
            if employee_id:
                asset.employee_id = employee_id
            if username:
                asset.username = username
            if device_model:
                asset.device_model = device_model
            if serial_number:
                asset.serial_number = serial_number
            if completed_by:
                asset.completed_by = completed_by
            if approved_by:
                asset.approved_by = approved_by
            if received_by:
                asset.received_by = received_by

            # Handle device type
            if device_type_select == 'Other' and device_type:
                asset.device_type = device_type
            elif device_type_select and device_type_select != 'Other':
                asset.device_type = device_type_select

            # Handle department
            if department_select == 'Other' and department:
                asset.department = department
            elif department_select and department_select != 'Other':
                asset.department = department_select

            # Handle registered date
            if registered_date_str:
                try:
                    asset.registered_date = datetime.strptime(registered_date_str, '%Y-%m-%d')
                except ValueError:
                    pass  # Keep existing date if invalid

            # Handle due date
            if due_date_str:
                try:
                    asset.due_date = datetime.strptime(due_date_str, '%Y-%m-%d')
                except ValueError:
                    pass  # Keep existing date if invalid

            # Update asset status based on due date
            if asset.due_date < datetime.utcnow():
                asset.status = 'expired'
            elif asset.due_date <= datetime.utcnow() + timedelta(days=30):
                asset.status = 'expiring'
            else:
                asset.status = 'active'

            db.session.commit()

            # Log notification
            notification = Notification(
                user_id=current_user.id,
                username=current_user.username,
                action='Edited asset (User)',
                details=f'Edited asset ID {asset.id} ({asset.device_type} - {asset.serial_number})',
                asset_id=asset.id
            )
            db.session.add(notification)
            db.session.commit()

            flash('Asset updated successfully!', 'success')
            return redirect(url_for('manage_assets_user'))

        except Exception as e:
            flash(f'An unexpected error occurred: {str(e)}', 'error')

    return render_template('edit_asset.html', asset=asset)

@app.route('/admin/delete_asset/<int:asset_id>')
@login_required
def delete_asset(asset_id):
    if current_user.role != 'admin':
        flash('Access denied. Admin privileges required.')
        return redirect(url_for('user_dashboard'))

    asset = Asset.query.get_or_404(asset_id)

    # Log notification before deleting
    notification = Notification(
        user_id=current_user.id,
        username=current_user.username,
        action='Deleted asset',
        details=f'Deleted asset ID {asset_id} ({asset.device_type} - {asset.serial_number})',
        asset_id=asset_id
    )
    db.session.add(notification)

    db.session.delete(asset)
    db.session.commit()

    flash('Asset deleted successfully!', 'success')
    return redirect(url_for('manage_assets'))

@app.route('/user/delete_asset/<int:asset_id>')
@login_required
def delete_asset_user(asset_id):
    asset = Asset.query.get_or_404(asset_id)

    # Check if user owns this asset and it's in their department
    if asset.created_by != current_user.id or asset.department != current_user.department:
        flash('Access denied. You can only delete your own assets in your department.', 'error')
        return redirect(url_for('manage_assets_user'))

    # Log notification before deleting
    notification = Notification(
        user_id=current_user.id,
        username=current_user.username,
        action='Deleted asset (User)',
        details=f'Deleted asset ID {asset_id} ({asset.device_type} - {asset.serial_number})',
        asset_id=asset_id
    )
    db.session.add(notification)

    db.session.delete(asset)
    db.session.commit()
    flash('Asset deleted successfully!', 'success')
    return redirect(url_for('manage_assets_user'))

# Query and Export Routes
@app.route('/admin/query_assets', methods=['GET', 'POST'])
@login_required
def query_assets():
    if current_user.role != 'admin':
        flash('Access denied. Admin privileges required.')
        return redirect(url_for('user_dashboard'))

    assets = []

    if request.method == 'POST':
        query_type = request.form.get('query_type')

        if query_type == 'all' or not query_type:
            assets = Asset.query.order_by(Asset.created_at.desc()).all()
        else:
            field = request.form.get('field')
            value = request.form.get('value')

            if field == 'employee_id':
                assets = Asset.query.filter_by(employee_id=value).order_by(Asset.created_at.desc()).all()
            elif field == 'username':
                assets = Asset.query.filter_by(username=value).order_by(Asset.created_at.desc()).all()
            elif field == 'serial_number':
                assets = Asset.query.filter_by(serial_number=value).order_by(Asset.created_at.desc()).all()
            elif field == 'device_type':
                assets = Asset.query.filter_by(device_type=value).order_by(Asset.created_at.desc()).all()
            elif field == 'device_model':
                assets = Asset.query.filter_by(device_model=value).order_by(Asset.created_at.desc()).all()
            elif field == 'department':
                assets = Asset.query.filter_by(department=value).order_by(Asset.created_at.desc()).all()
            elif field == 'completed_by':
                assets = Asset.query.filter_by(completed_by=value).order_by(Asset.created_at.desc()).all()
            elif field == 'approved_by':
                assets = Asset.query.filter_by(approved_by=value).order_by(Asset.created_at.desc()).all()
            elif field == 'received_by':
                assets = Asset.query.filter_by(received_by=value).order_by(Asset.created_at.desc()).all()
            elif field == 'registered_date':
                try:
                    date_value = datetime.strptime(value, '%Y-%m-%d')
                    assets = Asset.query.filter(Asset.registered_date >= date_value, Asset.registered_date < date_value + timedelta(days=1)).order_by(Asset.created_at.desc()).all()
                except ValueError:
                    assets = []
            elif field == 'status':
                assets = Asset.query.filter_by(status=value).order_by(Asset.created_at.desc()).all()

        # Export to Excel if requested
        if request.form.get('export') == 'excel':
            return export_assets_to_excel(assets)

    return render_template('query_assets.html', assets=assets)

@app.route('/user/query_assets', methods=['GET', 'POST'])
@login_required
def query_assets_user():
    assets = []

    if request.method == 'POST':
        query_type = request.form.get('query_type')

        # Base query depends on role
        if has_permission(current_user, 'admin') or current_user.role == 'manager':
            # Admins and managers can query all assets in their department
            base_filter = Asset.query.filter_by(department=current_user.department)
        elif current_user.role == 'viewer':
            # Viewers can query all assets in their department (read-only)
            base_filter = Asset.query.filter_by(department=current_user.department)
        else:
            # Regular users can only query their own assets
            base_filter = Asset.query.filter_by(created_by=current_user.id, department=current_user.department)

        if query_type == 'all' or not query_type:
            assets = base_filter.order_by(Asset.created_at.desc()).all()
        else:
            field = request.form.get('field')
            value = request.form.get('value')

            if field == 'employee_id':
                assets = base_filter.filter_by(employee_id=value).order_by(Asset.created_at.desc()).all()
            elif field == 'username':
                assets = base_filter.filter_by(username=value).order_by(Asset.created_at.desc()).all()
            elif field == 'serial_number':
                assets = base_filter.filter_by(serial_number=value).order_by(Asset.created_at.desc()).all()
            elif field == 'device_type':
                assets = base_filter.filter_by(device_type=value).order_by(Asset.created_at.desc()).all()
            elif field == 'device_model':
                assets = base_filter.filter_by(device_model=value).order_by(Asset.created_at.desc()).all()
            elif field == 'department':
                # For department queries, only allow querying within user's department
                if value == current_user.department:
                    if has_permission(current_user, 'admin') or current_user.role == 'manager':
                        assets = Asset.query.filter_by(department=value).order_by(Asset.created_at.desc()).all()
                    elif current_user.role == 'viewer':
                        assets = Asset.query.filter_by(department=value).order_by(Asset.created_at.desc()).all()
                    else:
                        assets = Asset.query.filter_by(department=value, created_by=current_user.id).order_by(Asset.created_at.desc()).all()
                else:
                    assets = []  # No assets if querying different department
            elif field == 'completed_by':
                assets = base_filter.filter_by(completed_by=value).order_by(Asset.created_at.desc()).all()
            elif field == 'approved_by':
                assets = base_filter.filter_by(approved_by=value).order_by(Asset.created_at.desc()).all()
            elif field == 'received_by':
                assets = base_filter.filter_by(received_by=value).order_by(Asset.created_at.desc()).all()
            elif field == 'registered_date':
                try:
                    date_value = datetime.strptime(value, '%Y-%m-%d')
                    assets = base_filter.filter(Asset.registered_date >= date_value, Asset.registered_date < date_value + timedelta(days=1)).order_by(Asset.created_at.desc()).all()
                except ValueError:
                    assets = []
            elif field == 'status':
                assets = base_filter.filter_by(status=value).order_by(Asset.created_at.desc()).all()

        # Export to Excel if requested
        if request.form.get('export') == 'excel':
            return export_assets_to_excel(assets)

    return render_template('query_assets.html', assets=assets)

def export_assets_to_excel(assets):
    try:
        data = []
        for asset in assets:
            data.append({
                'employee_id': asset.employee_id,
                'username': asset.username,
                'device_type': asset.device_type,
                'device_model': asset.device_model,
                'serial_number': asset.serial_number,
                'department': asset.department,
                'completed_by': asset.completed_by,
                'approved_by': asset.approved_by,
                'received_by': asset.received_by,
                'registered_date': asset.registered_date.strftime('%Y-%m-%d %H:%M:%S') if asset.registered_date else '',
                'due_date': asset.due_date.strftime('%Y-%m-%d') if asset.due_date else '',
                'status': asset.status
            })

        df = pd.DataFrame(data)

        # Ensure uploads directory exists
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        filename = f'assets_export_{timestamp}.xlsx'
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)

        # Save Excel file
        df.to_excel(filepath, index=False, engine='openpyxl')

        # Verify file was created
        if not os.path.exists(filepath):
            raise Exception("Failed to create Excel file")

        return send_file(filepath, as_attachment=True, download_name=filename)

    except Exception as e:
        # Log error and return error response
        print(f"Export error: {str(e)}")
        flash('Error generating Excel file. Please try again.', 'error')
        # Return to query page instead of crashing
        return redirect(request.referrer or url_for('query_assets'))

# Import Routes
@app.route('/admin/import_assets', methods=['GET', 'POST'])
@login_required
def import_assets():
    if current_user.role != 'admin':
        flash('Access denied. Admin privileges required.')
        return redirect(url_for('user_dashboard'))

    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file selected!', 'error')
            return render_template('import_assets.html')

        file = request.files['file']

        if file.filename == '':
            flash('No file selected!', 'error')
            return render_template('import_assets.html')

        if file and file.filename.endswith('.xlsx'):
            try:
                df = pd.read_excel(file)

                # Always require exact column names - no position-based auto-mapping
                df.columns = df.columns.str.lower().str.strip()

                # Map common variations to standard column names (case-insensitive)
                column_mapping = {
                    'employee id': 'employee_id',
                    'employee_id': 'employee_id',
                    'user name': 'username',
                    'username': 'username',
                    'user': 'username',
                    'device type': 'device_type',
                    'device_type': 'device_type',
                    'device model': 'device_model',
                    'device_model': 'device_model',
                    'model': 'device_model',
                    'serial number': 'serial_number',
                    'serial_number': 'serial_number',
                    'serial': 'serial_number',
                    'department': 'department',
                    'dept': 'department',
                    'completed by': 'completed_by',
                    'completed_by': 'completed_by',
                    'approved by': 'approved_by',
                    'approved_by': 'approved_by',
                    'received by': 'received_by',
                    'received_by': 'received_by',
                    'recieved by': 'received_by',  # Handle typo in task description
                    'registered date': 'registered_date',
                    'registered_date': 'registered_date',
                    'registration date': 'registered_date',
                    'due date': 'due_date',
                    'due_date': 'due_date',
                    'expiry date': 'due_date',
                    'expiration date': 'due_date'
                }

                # Rename columns based on mapping
                df = df.rename(columns=column_mapping)

                # Validate required columns - must have exact column names
                required_columns = ['employee_id', 'username', 'device_type', 'device_model', 'serial_number',
                                 'department', 'completed_by', 'approved_by', 'received_by', 'registered_date', 'due_date']

                missing_columns = []
                for col in required_columns:
                    if col not in df.columns:
                        missing_columns.append(col)

                if missing_columns:
                    flash(f'Missing required columns: {", ".join(missing_columns)}. Please ensure your Excel file has the exact column names: employee_id, username, device_type, device_model, serial_number, department, completed_by, approved_by, received_by, registered_date, due_date.', 'error')
                    return render_template('import_assets.html')

                # Import assets
                imported_count = 0
                import_errors = []

                for index, row in df.iterrows():
                    try:
                        # Validate and convert data, handling NaN values and allowing empty fields
                        def safe_str(value):
                            if pd.isna(value):
                                return ''
                            return str(value).strip()

                        def safe_date(value):
                            if pd.isna(value) or str(value).strip() == '':
                                return datetime.utcnow()
                            try:
                                return pd.to_datetime(value)
                            except (ValueError, TypeError):
                                return datetime.utcnow()

                        employee_id = safe_str(row['employee_id'])
                        username = safe_str(row['username'])
                        device_type = safe_str(row['device_type'])
                        device_model = safe_str(row['device_model'])
                        serial_number = safe_str(row['serial_number'])
                        department = safe_str(row['department'])
                        completed_by = safe_str(row['completed_by'])
                        approved_by = safe_str(row['approved_by'])
                        received_by = safe_str(row['received_by'])

                        # Provide defaults for empty required fields
                        if not employee_id:
                            employee_id = f'EMP{index + 1:04d}'  # Auto-generate employee ID
                        if not username:
                            username = f'User{index + 1}'  # Default username
                        if not device_type:
                            device_type = 'Unknown'  # Default device type
                        if not device_model:
                            device_model = 'Unknown'  # Default device model
                        if not serial_number:
                            # Generate unique serial number
                            counter = 1
                            while True:
                                candidate_serial = f'AUTO{counter:06d}'
                                if not Asset.query.filter_by(serial_number=candidate_serial).first():
                                    serial_number = candidate_serial
                                    break
                                counter += 1
                        if not department:
                            department = 'General'  # Default department
                        if not completed_by:
                            completed_by = 'System Import'  # Default completed by
                        if not approved_by:
                            approved_by = 'System Import'  # Default approved by
                        if not received_by:
                            received_by = 'System Import'  # Default received by

                        # Auto-correct employee ID if invalid
                        if employee_id:
                            # Try to extract numbers from the employee ID
                            import re
                            numbers = re.findall(r'\d+', employee_id)
                            if numbers:
                                # Use the first number found, ensure it's positive
                                corrected_id = str(max(1, int(numbers[0])))
                                if corrected_id != employee_id:
                                    import_errors.append(f'Row {index + 2}: Employee ID "{employee_id}" corrected to "{corrected_id}"')
                                employee_id = corrected_id
                            else:
                                # If no numbers found, generate a new ID
                                corrected_id = f'{index + 1:05d}'
                                import_errors.append(f'Row {index + 2}: Employee ID "{employee_id}" corrected to "{corrected_id}" (no numbers found)')
                                employee_id = corrected_id
                        else:
                            # Empty employee ID - generate new one
                            employee_id = f'{index + 1:05d}'
                            import_errors.append(f'Row {index + 2}: Empty Employee ID corrected to "{employee_id}"')
                        if username and not all(c.isalpha() or c.isspace() or c == '-' for c in username):
                            import_errors.append(f'Row {index + 2}: Username must contain only letters, spaces, and hyphens')
                            continue

                        # Check for duplicate serial number (skip if auto-generated)
                        if serial_number and not serial_number.startswith('AUTO') and Asset.query.filter_by(serial_number=serial_number).first():
                            import_errors.append(f'Row {index + 2}: Serial Number "{serial_number}" already exists')
                            continue

                        # Parse dates with defaults
                        registered_date = safe_date(row['registered_date'])
                        due_date = safe_date(row['due_date'])

                        asset = Asset(
                            employee_id=employee_id,
                            username=username,
                            device_type=device_type,
                            device_model=device_model,
                            serial_number=serial_number,
                            department=department,
                            completed_by=completed_by,
                            approved_by=approved_by,
                            received_by=received_by,
                            registered_date=registered_date,
                            due_date=due_date,
                            created_by=current_user.id
                        )

                        # Set asset status based on due date
                        if due_date < datetime.utcnow():
                            asset.status = 'expired'
                        elif due_date <= datetime.utcnow() + timedelta(days=30):
                            asset.status = 'expiring'
                        else:
                            asset.status = 'active'

                        db.session.add(asset)
                        imported_count += 1

                    except Exception as e:
                        import_errors.append(f'Row {index + 2}: Unexpected error - {str(e)}')
                        continue

                # Commit all valid assets
                try:
                    db.session.commit()
                    if imported_count > 0:
                        flash(f'Successfully imported {imported_count} assets!', 'success')
                    if import_errors:
                        flash(f'Import completed with {len(import_errors)} errors. Check the data and try again.', 'warning')
                        for error in import_errors[:5]:  # Show first 5 errors
                            flash(error, 'error')
                        if len(import_errors) > 5:
                            flash(f'... and {len(import_errors) - 5} more errors', 'error')
                    return redirect(url_for('admin_dashboard'))

                except Exception as e:
                    db.session.rollback()
                    flash(f'Database error occurred during import: {str(e)}. Please check your data and try again.', 'error')

            except Exception as e:
                flash('Error reading Excel file. Please ensure it\'s a valid .xlsx file with correct column names.', 'error')
        else:
            flash('Please upload an Excel file (.xlsx)', 'error')
    
    return render_template('import_assets.html')

@app.route('/user/import_assets', methods=['GET', 'POST'])
@login_required
def import_assets_user():
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file selected!', 'error')
            return render_template('import_assets.html')

        file = request.files['file']

        if file.filename == '':
            flash('No file selected!', 'error')
            return render_template('import_assets.html')

        if file and file.filename.endswith('.xlsx'):
            try:
                df = pd.read_excel(file)

                # Always require exact column names - no position-based auto-mapping
                df.columns = df.columns.str.lower().str.strip()

                # Map common variations to standard column names (case-insensitive)
                column_mapping = {
                    'employee id': 'employee_id',
                    'employee_id': 'employee_id',
                    'user name': 'username',
                    'username': 'username',
                    'user': 'username',
                    'device type': 'device_type',
                    'device_type': 'device_type',
                    'device model': 'device_model',
                    'device_model': 'device_model',
                    'model': 'device_model',
                    'serial number': 'serial_number',
                    'serial_number': 'serial_number',
                    'serial': 'serial_number',
                    'department': 'department',
                    'dept': 'department',
                    'completed by': 'completed_by',
                    'completed_by': 'completed_by',
                    'approved by': 'approved_by',
                    'approved_by': 'approved_by',
                    'received by': 'received_by',
                    'received_by': 'received_by',
                    'recieved by': 'received_by',  # Handle typo in task description
                    'registered date': 'registered_date',
                    'registered_date': 'registered_date',
                    'registration date': 'registered_date',
                    'due date': 'due_date',
                    'due_date': 'due_date',
                    'expiry date': 'due_date',
                    'expiration date': 'due_date'
                }

                # Rename columns based on mapping
                df = df.rename(columns=column_mapping)

                # Validate required columns - must have exact column names
                required_columns = ['employee_id', 'username', 'device_type', 'device_model', 'serial_number',
                                 'department', 'completed_by', 'approved_by', 'received_by', 'registered_date', 'due_date']

                missing_columns = []
                for col in required_columns:
                    if col not in df.columns:
                        missing_columns.append(col)

                if missing_columns:
                    flash(f'Missing required columns: {", ".join(missing_columns)}. Please ensure your Excel file has the exact column names: employee_id, username, device_type, device_model, serial_number, department, completed_by, approved_by, received_by, registered_date, due_date.', 'error')
                    return render_template('import_assets.html')

                # Import assets - accept everything, no validation
                imported_count = 0
                skipped_count = 0

                for index, row in df.iterrows():
                    try:
                        # Convert data with minimal processing - accept any values
                        def safe_str(value):
                            if pd.isna(value):
                                return ''
                            return str(value).strip()

                        def safe_date(value):
                            if pd.isna(value) or str(value).strip() == '':
                                return datetime.utcnow()
                            try:
                                return pd.to_datetime(value)
                            except (ValueError, TypeError):
                                return datetime.utcnow()

                        # Extract values from any available columns, use defaults if missing
                        employee_id = safe_str(row.get('employee_id', ''))
                        username = safe_str(row.get('username', ''))
                        device_type = safe_str(row.get('device_type', ''))
                        device_model = safe_str(row.get('device_model', ''))
                        serial_number = safe_str(row.get('serial_number', ''))
                        department = safe_str(row.get('department', ''))
                        completed_by = safe_str(row.get('completed_by', ''))
                        approved_by = safe_str(row.get('approved_by', ''))
                        received_by = safe_str(row.get('received_by', ''))

                        # Provide defaults for empty required fields - but accept any data
                        if not employee_id:
                            employee_id = f'EMP{index + 1:04d}'
                        if not username:
                            username = f'User{index + 1}'
                        if not device_type:
                            device_type = 'Unknown'
                        if not device_model:
                            device_model = 'Unknown'
                        if not serial_number:
                            # Generate unique serial number
                            counter = 1
                            while True:
                                candidate_serial = f'AUTO{counter:06d}'
                                if not Asset.query.filter_by(serial_number=candidate_serial).first():
                                    serial_number = candidate_serial
                                    break
                                counter += 1
                        if not department:
                            department = 'General'
                        if not completed_by:
                            completed_by = 'System Import'
                        if not approved_by:
                            approved_by = 'System Import'
                        if not received_by:
                            received_by = 'System Import'

                        # Parse dates with defaults - accept any format
                        registered_date = safe_date(row.get('registered_date'))
                        due_date = safe_date(row.get('due_date'))

                        # Create asset with any data - no validation
                        asset = Asset(
                            employee_id=employee_id,
                            username=username,
                            device_type=device_type,
                            device_model=device_model,
                            serial_number=serial_number,
                            department=current_user.department,  # Automatically set to user's department
                            completed_by=completed_by,
                            approved_by=approved_by,
                            received_by=received_by,
                            registered_date=registered_date,
                            due_date=due_date,
                            created_by=current_user.id
                        )

                        # Set asset status based on due date
                        if due_date < datetime.utcnow():
                            asset.status = 'expired'
                        elif due_date <= datetime.utcnow() + timedelta(days=30):
                            asset.status = 'expiring'
                        else:
                            asset.status = 'active'

                        db.session.add(asset)
                        imported_count += 1

                    except Exception as e:
                        # Skip problematic rows but continue importing others
                        skipped_count += 1
                        continue

                # Commit all assets - even if some failed
                try:
                    db.session.commit()
                    flash(f'Successfully imported {imported_count} assets!', 'success')
                    if skipped_count > 0:
                        flash(f'Skipped {skipped_count} rows due to errors, but import completed.', 'warning')
                    return redirect(url_for('user_dashboard'))

                except Exception as e:
                    db.session.rollback()
                    flash(f'Database error occurred during import: {str(e)}. Some assets may have been imported.', 'error')

            except Exception as e:
                flash('Error reading Excel file. Please ensure it\'s a valid .xlsx file.', 'error')
        else:
            flash('Please upload an Excel file (.xlsx)', 'error')

    return render_template('import_assets.html')

@app.route('/admin/notifications')
@login_required
def notifications():
    if current_user.role != 'admin':
        flash('Access denied. Admin privileges required.')
        return redirect(url_for('user_dashboard'))

    notifications = Notification.query.order_by(Notification.timestamp.desc()).all()
    return render_template('notifications.html', notifications=notifications)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)
