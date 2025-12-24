#!/usr/bin/env python3
"""
Test script to verify Employee ID validation logic
"""

def validate_employee_id(employee_id):
    """Test the employee ID validation logic used in the app"""
    if not employee_id or not employee_id.strip():
        return 'Employee ID is required.'
    elif not employee_id.strip().isdigit() or int(employee_id.strip()) <= 0:
        return 'Employee ID must be a positive number.'
    return 'Valid'

def main():
    """Run validation tests"""
    print("Testing Employee ID Validation Logic")
    print("=" * 40)

    # Test cases
    test_cases = [
        # (input, expected_result)
        ('123', 'Valid'),
        ('0', 'Employee ID must be a positive number.'),
        ('-1', 'Employee ID must be a positive number.'),
        ('abc', 'Employee ID must be a positive number.'),
        ('', 'Employee ID is required.'),
        ('  456  ', 'Valid'),  # Test with spaces
        ('00123', 'Valid'),    # Test with leading zeros
        ('999999', 'Valid'),   # Large number
        ('1', 'Valid'),        # Minimum valid
    ]

    all_passed = True

    for test_input, expected in test_cases:
        result = validate_employee_id(test_input)
        status = "PASS" if result == expected else "FAIL"
        if result != expected:
            all_passed = False

        print(f'Input: "{test_input}" -> {result} [{status}]')
        if result != expected:
            print(f'  Expected: {expected}')

    print("=" * 40)
    if all_passed:
        print("✅ All validation tests PASSED!")
        return True
    else:
        print("❌ Some validation tests FAILED!")
        return False

if __name__ == "__main__":
    main()
