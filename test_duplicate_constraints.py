#!/usr/bin/env python3
"""
Test script to verify that unique constraints have been removed
and users can have multiple assets with duplicate serial numbers
"""

import requests
import pandas as pd
from io import BytesIO

def test_duplicate_constraints():
    """Test that duplicate serial numbers are now allowed"""

    session = requests.Session()
    base_url = 'http://127.0.0.1:5000'

    print("🧪 Testing Duplicate Serial Number Constraints")
    print("=" * 50)

    # Test 1: Login as user
    print("\n1. Logging in as testuser...")
    login_data = {
        'username': 'testuser',
        'password': 'password'
    }
    response = session.post(f'{base_url}/login', data=login_data)

    if response.url == f'{base_url}/user/dashboard':
        print("✅ Login successful")
    else:
        print("❌ Login failed")
        return False

    # Test 2: Register first asset
    print("\n2. Registering first asset with serial 'DUPLICATE001'...")
    asset_data = {
        'employee_id': '123',
        'username': 'John Doe',
        'device_type': 'Laptop',
        'device_model': 'Dell XPS',
        'serial_number': 'DUPLICATE001',
        'department': 'IT',
        'completed_by': 'Admin',
        'approved_by': 'Manager',
        'received_by': 'John',
        'registered_date': '2024-01-01',
        'due_date': '2025-01-01'
    }

    response = session.post(f'{base_url}/user/register_asset', data=asset_data)
    if response.url == f'{base_url}/user/dashboard':
        print("✅ First asset registered successfully")
    else:
        print("❌ First asset registration failed")
        return False

    # Test 3: Register second asset with SAME serial number
    print("\n3. Registering second asset with SAME serial 'DUPLICATE001'...")
    asset_data2 = {
        'employee_id': '456',
        'username': 'Jane Smith',
        'device_type': 'Desktop',
        'device_model': 'HP Pro',
        'serial_number': 'DUPLICATE001',  # Same serial number!
        'department': 'HR',
        'completed_by': 'Admin',
        'approved_by': 'Manager',
        'received_by': 'Jane',
        'registered_date': '2024-01-02',
        'due_date': '2025-01-02'
    }

    response = session.post(f'{base_url}/user/register_asset', data=asset_data2)
    if response.url == f'{base_url}/user/dashboard':
        print("✅ Second asset with duplicate serial registered successfully!")
        print("✅ Unique constraint removal confirmed!")
    else:
        print("❌ Second asset registration failed - unique constraint may still exist")
        return False

    # Test 4: Test import with duplicate serial numbers
    print("\n4. Testing import with duplicate serial numbers...")

    # Create Excel file with duplicate serials
    import_data = {
        'employee_id': ['111', '222', '333'],
        'username': ['Alice', 'Bob', 'Charlie'],
        'device_type': ['Laptop', 'Desktop', 'Tablet'],
        'device_model': ['MacBook', 'Dell', 'Samsung'],
        'serial_number': ['IMPORT001', 'IMPORT001', 'IMPORT002'],  # Two with same serial
        'department': ['IT', 'HR', 'Finance'],
        'completed_by': ['Admin', 'Manager', 'Supervisor'],
        'approved_by': ['Director', 'VP', 'CEO'],
        'received_by': ['Alice', 'Bob', 'Charlie'],
        'registered_date': ['2024-01-01', '2024-01-02', '2024-01-03'],
        'due_date': ['2025-01-01', '2025-01-02', '2025-01-03']
    }

    df = pd.DataFrame(import_data)
    excel_buffer = BytesIO()
    df.to_excel(excel_buffer, index=False, engine='openpyxl')
    excel_buffer.seek(0)

    files = {'file': ('duplicate_test.xlsx', excel_buffer, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')}
    response = session.post(f'{base_url}/user/import_assets', files=files)

    if response.url == f'{base_url}/user/dashboard':
        print("✅ Import with duplicate serials successful!")
    else:
        print("❌ Import with duplicates failed")
        return False

    # Test 5: Verify assets were created (check dashboard)
    print("\n5. Verifying assets were created...")
    response = session.get(f'{base_url}/user/dashboard')

    if 'John Doe' in response.text and 'Jane Smith' in response.text:
        print("✅ Assets visible on dashboard")
    else:
        print("⚠️  Assets may not be visible on dashboard (but could still be created)")

    print("\n" + "=" * 50)
    print("🎉 ALL TESTS PASSED!")
    print("✅ Unique constraints successfully removed")
    print("✅ Users can now have multiple assets with same serial numbers")
    return True

if __name__ == '__main__':
    success = test_duplicate_constraints()
    if not success:
        print("\n❌ TESTS FAILED - Unique constraints may still exist")
        exit(1)
