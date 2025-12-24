# Ghana Manganese Company Limited - Asset Management System

## Overview

This is a comprehensive web-based Asset Management System developed for Ghana Manganese Company Limited. The system allows administrators and users to efficiently manage company assets, track asset lifecycles, and maintain detailed records.

## Features

### Administrator Dashboard
- **User Management**: Create, manage, and delete user profiles
- **Asset Registration**: Register new assets with detailed information
- **Asset Management**: Edit, delete, and manage all assets
- **Database Query**: Query specific assets or entire database
- **Excel Export**: Export asset data to Excel files
- **Excel Import**: Import assets from Excel files with validation
- **Asset Notifications**: Track expiring and expired assets

### User Dashboard
- **Asset Registration**: Register new assets
- **Asset Management**: Edit and delete own assets
- **Database Query**: Query assets (limited to user's assets)
- **Excel Export**: Export personal asset data
- **Excel Import**: Import personal assets from Excel files

### Key Features
- **Role-based Access Control**: Separate admin and user dashboards
- **Asset Expiration Tracking**: Automatic status updates based on due dates
- **Dynamic Dropdown Fields**: Device type and department with "Other" options
- **Excel Import/Export**: Seamless data transfer capabilities
- **Responsive Design**: Works on desktop and mobile devices
- **Professional UI**: Clean, modern interface with Ghana Manganese Company branding

## System Requirements

- Python 3.8 or higher
- Flask web framework
- SQLite database
- Modern web browser

## Installation

1. **Clone or download the project files**
2. **Navigate to the project directory**
   ```bash
   cd asset_management_system
   ```

3. **Install required Python packages**
   ```bash
   pip install -r requirements.txt
   ```

4. **Create necessary directories**
   ```bash
   mkdir -p database uploads
   ```

5. **Initialize the database**
   ```bash
   python init_db.py
   ```

6. **Start the application**
   ```bash
   python app.py
   ```

7. **Access the application**
   - Open your web browser
   - Navigate to `http://localhost:5000`
   - Or use the provided deployment URL

## Default Login Credentials

**Administrator Account:**
- Username: `admin`
- Password: `admin123`
- Employee ID: `ADMIN001`

**⚠️ Important:** Change the default admin password after first login for security.

## Asset Field Descriptions

### Required Fields

1. **Employee ID**: Unique employee identification number
2. **Username**: Employee username in the system
3. **Device Type**: Type of device with predefined options:
   - Desktop, Laptop, Phone, Monitor, Printer
   - Access Point, Router, Server, Other (custom)
4. **Device Model**: Specific model of the device
5. **Serial Number**: Unique serial number of the asset
6. **Department**: Department with predefined options:
   - Human Capital, I.T, Finance, Supply Chain
   - SRER (Community Affairs), Mine Planning, Mine Operations
   - Carbonate Plant, Carbonate Workshop, E.M.E - LV, E.M.E - HD
   - Civil, Mechanical Workshop, Assay Lab, Met, Magazine
   - Electricals, Geology, Survey, Hospital, Health & Safety
   - Port Operations, Security, Other (custom)
7. **Completed By**: Name of person who completed the registration
8. **Approved By**: Name of person who approved the registration
9. **Received By**: Name of person who received the asset
10. **Due Date**: Expected retirement/expiration date of the asset

### Automatic Fields

- **Registered Date**: Automatically captured with current date and time
- **Status**: Automatically calculated (Active, Expiring, Expired)
- **Created By**: Automatically assigned to the logged-in user

## Asset Status System

The system automatically tracks asset status based on the due date:

- **🟢 Active**: Asset is within its expected lifecycle
- **🟡 Expiring**: Asset due date is within 30 days
- **🔴 Expired**: Asset has passed its due date

## Excel Import Format

For bulk import, your Excel file must contain these columns in the exact order:

1. `employee_id`
2. `username`
3. `device_type`
4. `device_model`
5. `serial_number`
6. `department`
7. `completed_by`
8. `approved_by`
9. `received_by`
10. `due_date` (format: YYYY-MM-DD)

**Sample Excel Format:**
```
employee_id | username | device_type | device_model        | serial_number   | department | completed_by | approved_by | received_by | due_date
EMP001      | jsmith   | Laptop      | Dell Latitude 7420  | DL7420-2023-001 | I.T        | John Admin   | Jane Mgr    | Bob User    | 2025-12-31
EMP002      | ado      | Desktop     | HP EliteDesk 800    | HPE800-2023-002 | Finance    | John Admin   | Jane Mgr    | Alice User  | 2024-06-30
```

## User Roles and Permissions

### Administrator
- ✅ Create, edit, delete all users
- ✅ Register, edit, delete all assets
- ✅ Query entire asset database
- ✅ Export all asset data
- ✅ Import bulk assets
- ✅ View system statistics and notifications

### Regular User
- ✅ Register new assets
- ✅ Edit own assets only
- ✅ Delete own assets only
- ✅ Query own assets only
- ✅ Export own asset data
- ✅ Import personal assets

## Security Features

- Password hashing for user authentication
- Role-based access control
- Session management
- Input validation and sanitization
- File upload restrictions
- CSRF protection

## Technical Specifications

- **Backend**: Python 3.11 with Flask framework
- **Database**: SQLite with SQLAlchemy ORM
- **Frontend**: HTML5, CSS3, JavaScript
- **File Processing**: Pandas for Excel operations
- **Authentication**: Flask-Login for session management

## File Structure

```
asset_management_system/
├── app.py                 # Main application file
├── init_db.py            # Database initialization script
├── requirements.txt      # Python dependencies
├── README.md            # This documentation file
├── database/            # SQLite database files
├── uploads/             # Temporary file storage
├── static/              # Static assets (CSS, JS, images)
│   ├── css/
│   ├── js/
│   └── images/
└── templates/           # HTML templates
    ├── base.html
    ├── login.html
    ├── admin_dashboard.html
    ├── user_dashboard.html
    ├── register_asset.html
    ├── edit_asset.html
    ├── manage_assets.html
    ├── manage_assets_user.html
    ├── manage_users.html
    ├── create_user.html
    ├── query_assets.html
    └── import_assets.html
```

## Support and Maintenance

For technical support or maintenance:

1. **Regular Backups**: Ensure regular database backups
2. **Password Updates**: Change default passwords regularly
3. **System Updates**: Keep Python packages updated
4. **Log Monitoring**: Monitor application logs for errors
5. **Performance**: Monitor system performance with large datasets

## Deployment Notes

This system can be deployed on:
- Local development environment
- Company intranet
- Cloud platforms (with proper security configurations)
- Docker containers

For production deployment, consider:
- Using a production WSGI server (Gunicorn, uWSGI)
- Implementing HTTPS encryption
- Setting up regular database backups
- Configuring proper logging
- Implementing monitoring and alerting

---

**Developed for:** Ghana Manganese Company Limited  
**Version:** 1.0  
**Last Updated:** December 2024