import requests
import sys
import json
from datetime import datetime, timedelta

class EmployeeManagementAPITester:
    def __init__(self, base_url="https://empmanage-21.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.admin_token = None
        self.employee_token = None
        self.test_user_id = None
        self.test_employee_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.failed_tests = []

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        default_headers = {'Content-Type': 'application/json'}
        if headers:
            default_headers.update(headers)

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=default_headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=default_headers, timeout=10)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=default_headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=default_headers, timeout=10)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    return success, response.json()
                except:
                    return success, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"Response: {response.text[:200]}")
                self.failed_tests.append(f"{name}: Expected {expected_status}, got {response.status_code}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            self.failed_tests.append(f"{name}: {str(e)}")
            return False, {}

    def test_signup_admin(self):
        """Test admin signup"""
        timestamp = datetime.now().strftime('%H%M%S')
        admin_data = {
            "username": f"admin_{timestamp}",
            "email": f"admin_{timestamp}@test.com",
            "password": "AdminPass123!",
            "phone": f"555000{timestamp}",
            "role": "ADMIN",
            "fulltime_salary": 0,
            "parttime_salary": 0
        }
        
        success, response = self.run_test(
            "Admin Signup",
            "POST",
            "auth/signup",
            200,
            data=admin_data
        )
        
        if success and 'token' in response:
            self.admin_token = response['token']
            self.test_user_id = response['user']['user_id']
            print(f"Admin token obtained: {self.admin_token[:20]}...")
            return True
        return False

    def test_login_admin(self):
        """Test admin login"""
        if not self.admin_token:
            return False
            
        # Get admin username from previous signup
        timestamp = datetime.now().strftime('%H%M%S')
        login_data = {
            "username": f"admin_{timestamp}",
            "password": "AdminPass123!",
            "remember_me": True
        }
        
        success, response = self.run_test(
            "Admin Login",
            "POST",
            "auth/login",
            200,
            data=login_data
        )
        
        return success and 'token' in response

    def test_auth_me(self):
        """Test /auth/me endpoint"""
        if not self.admin_token:
            return False
            
        success, response = self.run_test(
            "Get Current User",
            "GET",
            "auth/me",
            200,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        
        return success and 'user_id' in response

    def test_create_employee(self):
        """Test creating an employee user"""
        if not self.admin_token:
            return False
            
        timestamp = datetime.now().strftime('%H%M%S')
        self.employee_timestamp = timestamp  # Store for later use
        employee_data = {
            "username": f"employee_{timestamp}",
            "email": f"employee_{timestamp}@test.com",
            "password": "EmpPass123!",
            "phone": f"555111{timestamp}",
            "role": "EMPLOYEE",
            "fulltime_salary": 500.0,
            "parttime_salary": 250.0
        }
        
        success, response = self.run_test(
            "Create Employee",
            "POST",
            "admin/users",
            200,
            data=employee_data,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        
        if success and 'user_id' in response:
            self.test_employee_id = response['user_id']
            print(f"Employee created with ID: {self.test_employee_id}")
            return True
        return False

    def test_get_users(self):
        """Test getting all users"""
        if not self.admin_token:
            return False
            
        success, response = self.run_test(
            "Get All Users",
            "GET",
            "admin/users",
            200,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        
        return success and isinstance(response, list)

    def test_search_users(self):
        """Test user search functionality"""
        if not self.admin_token:
            return False
            
        success, response = self.run_test(
            "Search Users",
            "GET",
            "admin/users?search=employee",
            200,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        
        return success and isinstance(response, list)

    def test_create_attendance(self):
        """Test creating attendance record"""
        if not self.admin_token or not self.test_employee_id:
            return False
            
        attendance_data = {
            "user_id": self.test_employee_id,
            "date": datetime.now().strftime('%Y-%m-%d'),
            "attendance_type": "fulltime"
        }
        
        success, response = self.run_test(
            "Create Attendance",
            "POST",
            "admin/attendance",
            200,
            data=attendance_data,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        
        return success and 'attendance_id' in response

    def test_get_attendance(self):
        """Test getting attendance records"""
        if not self.admin_token:
            return False
            
        success, response = self.run_test(
            "Get Attendance",
            "GET",
            "admin/attendance",
            200,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        
        return success and isinstance(response, list)

    def test_get_user_earnings(self):
        """Test getting user earnings"""
        if not self.admin_token or not self.test_employee_id:
            return False
            
        success, response = self.run_test(
            "Get User Earnings",
            "GET",
            f"admin/attendance/earnings/{self.test_employee_id}?days=7",
            200,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        
        return success and 'total_earnings' in response

    def test_manual_payment(self):
        """Test creating manual payment"""
        if not self.admin_token or not self.test_employee_id:
            return False
            
        payment_data = {
            "user_id": self.test_employee_id,
            "amount": 500.0,
            "payment_date": datetime.now().strftime('%Y-%m-%d'),
            "payment_method": "UPI"
        }
        
        success, response = self.run_test(
            "Create Manual Payment",
            "POST",
            "admin/payments/manual",
            200,
            data=payment_data,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        
        return success and 'payment_id' in response

    def test_get_payments(self):
        """Test getting payment history"""
        if not self.admin_token:
            return False
            
        success, response = self.run_test(
            "Get Payments",
            "GET",
            "admin/payments",
            200,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        
        return success and isinstance(response, list)

    def test_reports_summary(self):
        """Test reports summary"""
        if not self.admin_token:
            return False
            
        success, response = self.run_test(
            "Get Reports Summary",
            "GET",
            "admin/reports/summary",
            200,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        
        return success and 'total_paid' in response

    def test_export_reports(self):
        """Test CSV export"""
        if not self.admin_token:
            return False
            
        success, response = self.run_test(
            "Export Reports CSV",
            "GET",
            "admin/reports/export",
            200,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        
        return success

    def test_employee_login(self):
        """Test employee login"""
        if not self.test_employee_id:
            return False
            
        # Use the same timestamp from employee creation
        timestamp = self.test_employee_id.split('_')[-1][:6] if hasattr(self, 'employee_timestamp') else datetime.now().strftime('%H%M%S')
        login_data = {
            "username": f"employee_{timestamp}",
            "password": "EmpPass123!",
            "remember_me": False
        }
        
        success, response = self.run_test(
            "Employee Login",
            "POST",
            "auth/login",
            200,
            data=login_data
        )
        
        if success and 'token' in response:
            self.employee_token = response['token']
            return True
        return False

    def test_employee_attendance(self):
        """Test employee viewing their attendance"""
        if not self.employee_token:
            return False
            
        success, response = self.run_test(
            "Employee Get Attendance",
            "GET",
            "employee/attendance",
            200,
            headers={'Authorization': f'Bearer {self.employee_token}'}
        )
        
        return success and isinstance(response, list)

    def test_unauthorized_access(self):
        """Test that employee cannot access admin endpoints"""
        if not self.employee_token:
            return False
            
        success, response = self.run_test(
            "Employee Access Admin (Should Fail)",
            "GET",
            "admin/users",
            403,  # Should be forbidden
            headers={'Authorization': f'Bearer {self.employee_token}'}
        )
        
        return success  # Success means it properly returned 403

def main():
    print("🚀 Starting Employee Management System API Tests")
    print("=" * 60)
    
    tester = EmployeeManagementAPITester()
    
    # Test sequence
    test_sequence = [
        ("Admin Signup", tester.test_signup_admin),
        ("Auth Me", tester.test_auth_me),
        ("Create Employee", tester.test_create_employee),
        ("Get Users", tester.test_get_users),
        ("Search Users", tester.test_search_users),
        ("Create Attendance", tester.test_create_attendance),
        ("Get Attendance", tester.test_get_attendance),
        ("Get User Earnings", tester.test_get_user_earnings),
        ("Manual Payment", tester.test_manual_payment),
        ("Get Payments", tester.test_get_payments),
        ("Reports Summary", tester.test_reports_summary),
        ("Export Reports", tester.test_export_reports),
        ("Employee Login", tester.test_employee_login),
        ("Employee Attendance", tester.test_employee_attendance),
        ("Unauthorized Access", tester.test_unauthorized_access),
    ]
    
    for test_name, test_func in test_sequence:
        try:
            result = test_func()
            if not result:
                print(f"⚠️  {test_name} failed - stopping dependent tests")
                # Continue with other tests that don't depend on this one
        except Exception as e:
            print(f"💥 {test_name} crashed: {str(e)}")
    
    # Print final results
    print("\n" + "=" * 60)
    print(f"📊 FINAL RESULTS")
    print(f"Tests passed: {tester.tests_passed}/{tester.tests_run}")
    print(f"Success rate: {(tester.tests_passed/tester.tests_run*100):.1f}%")
    
    if tester.failed_tests:
        print(f"\n❌ FAILED TESTS:")
        for failure in tester.failed_tests:
            print(f"  - {failure}")
    
    return 0 if tester.tests_passed == tester.tests_run else 1

if __name__ == "__main__":
    sys.exit(main())