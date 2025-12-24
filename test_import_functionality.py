import requests
import pandas as pd
import os
from io import BytesIO

def test_import_functionality():
    """Test the import functionality for user dashboard"""

    # Start a session
    session = requests.Session()

    # Login as a user (using testuser from the database)
    login_url = 'http://127.0.0.1:5000/login'
    login_data = {
        'username': 'testuser',
        'password': 'password'  # Assuming default password
    }

    print("Logging in as testuser...")
    response = session.post(login_url, data=login_data)

    if response.url == 'http://127.0.0.1:5000/user/dashboard':
        print("✓ Login successful")
    else:
        print("✗ Login failed")
        return False

    # Create a test Excel file
    test_data = {
        'employee_id': ['123', '456', '789'],
        'username': ['John Doe', 'Jane Smith', 'Bob Johnson'],
        'device_type': ['Laptop', 'Desktop', 'Tablet'],
        'device_model': ['Dell XPS', 'HP Pro', 'iPad Pro'],
        'serial_number': ['SN001', 'SN002', 'SN003'],
        'department': ['IT', 'HR', 'Finance'],
        'completed_by': ['Admin', 'Manager', 'Supervisor'],
        'approved_by': ['Director', 'VP', 'CEO'],
        'received_by': ['John', 'Jane', 'Bob'],
        'registered_date': ['2024-01-01', '2024-01-02', '2024-01-03'],
        'due_date': ['2025-01-01', '2025-01-02', '2025-01-03']
    }

    df = pd.DataFrame(test_data)

    # Save to BytesIO for upload
    excel_buffer = BytesIO()
    df.to_excel(excel_buffer, index=False, engine='openpyxl')
    excel_buffer.seek(0)

    # Test import
    import_url = 'http://127.0.0.1:5000/user/import_assets'
    files = {'file': ('test_import.xlsx', excel_buffer, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')}

    print("Testing import functionality...")
    response = session.post(import_url, files=files)

    if response.url == 'http://127.0.0.1:5000/user/dashboard':
        print("✓ Import successful - redirected to dashboard")
        return True
    else:
        print("✗ Import failed")
        print(f"Response URL: {response.url}")
        print(f"Response content: {response.text[:500]}...")
        return False

if __name__ == '__main__':
    success = test_import_functionality()
    if success:
        print("\n✓ All tests passed!")
    else:
        print("\n✗ Tests failed!")
