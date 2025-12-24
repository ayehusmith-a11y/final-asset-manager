#!/usr/bin/env python3
"""
Test script to verify login functionality
"""

import requests
import sys
import os

def test_login():
    """Test the login functionality"""

    session = requests.Session()
    base_url = 'http://127.0.0.1:5000'

    print("🧪 Testing Login Functionality")
    print("=" * 50)

    # Test 1: Check if server is running
    print("\n1. Checking if server is running...")
    try:
        response = session.get(f'{base_url}/', allow_redirects=True)
        if response.url.endswith('/login') or '/login' in response.url:
            print("✅ Server is running and redirecting to login")
        else:
            print(f"❌ Server not redirecting to login (final URL: {response.url})")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to server. Is the app running?")
        return False

    # Test 2: Try to access login page
    print("\n2. Accessing login page...")
    response = session.get(f'{base_url}/login')
    if response.status_code == 200:
        print("✅ Login page accessible")
    else:
        print(f"❌ Login page not accessible (status {response.status_code})")
        return False

    # Test 3: Try invalid login
    print("\n3. Testing invalid login...")
    login_data = {
        'username': 'invaliduser',
        'password': 'invalidpass'
    }
    response = session.post(f'{base_url}/login', data=login_data)
    if response.url == f'{base_url}/login':  # Should stay on login page
        print("✅ Invalid login correctly rejected")
    else:
        print(f"❌ Invalid login not rejected (redirected to {response.url})")
        return False

    # Test 4: Try valid login (assuming test user exists)
    print("\n4. Testing valid login...")
    login_data = {
        'username': 'testuser',
        'password': 'password'
    }
    response = session.post(f'{base_url}/login', data=login_data)

    if response.url in [f'{base_url}/user/dashboard', f'{base_url}/admin/dashboard']:
        print("✅ Valid login successful")
        return True
    else:
        print(f"❌ Valid login failed (redirected to {response.url})")
        return False

if __name__ == '__main__':
    success = test_login()
    if success:
        print("\n" + "=" * 50)
        print("🎉 LOGIN TESTS PASSED!")
        print("✅ Login functionality is working correctly")
    else:
        print("\n" + "=" * 50)
        print("❌ LOGIN TESTS FAILED!")
        print("❌ Login functionality needs fixing")
        sys.exit(1)
