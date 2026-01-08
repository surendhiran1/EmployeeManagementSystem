import requests
import sys
import json
from datetime import datetime, timedelta

class AttendanceDetailedTester:
    def __init__(self, base_url="https://empmanage-21.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.admin_token = None
        self.employee_id = None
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

    def setup_admin_and_employee(self):
        """Setup admin and employee for testing"""
        timestamp = datetime.now().strftime('%H%M%S')
        
        # Create admin
        admin_data = {
            "username": f"admin_att_{timestamp}",
            "email": f"admin_att_{timestamp}@test.com",
            "password": "AdminPass123!",
            "phone": f"555000{timestamp}",
            "role": "ADMIN"
        }
        
        success, response = self.run_test(
            "Setup Admin",
            "POST",
            "auth/signup",
            200,
            data=admin_data
        )
        
        if success and 'token' in response:
            self.admin_token = response['token']
        else:
            return False
            
        # Create employee with salary
        employee_data = {
            "username": f"emp_att_{timestamp}",
            "email": f"emp_att_{timestamp}@test.com",
            "password": "EmpPass123!",
            "phone": f"555111{timestamp}",
            "role": "EMPLOYEE",
            "fulltime_salary": 1000.0,
            "parttime_salary": 500.0
        }
        
        success, response = self.run_test(
            "Setup Employee",
            "POST",
            "admin/users",
            200,
            data=employee_data,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        
        if success and 'user_id' in response:
            self.employee_id = response['user_id']
            return True
        return False

    def test_attendance_types(self):
        """Test all attendance types"""
        if not self.admin_token or not self.employee_id:
            return False
            
        attendance_types = ['fulltime', 'parttime', 'present', 'absent']
        base_date = datetime.now()
        
        for i, att_type in enumerate(attendance_types):
            test_date = (base_date - timedelta(days=i)).strftime('%Y-%m-%d')
            attendance_data = {
                "user_id": self.employee_id,
                "date": test_date,
                "attendance_type": att_type
            }
            
            success, response = self.run_test(
                f"Create {att_type.title()} Attendance",
                "POST",
                "admin/attendance",
                200,
                data=attendance_data,
                headers={'Authorization': f'Bearer {self.admin_token}'}
            )
            
            if not success:
                return False
                
        return True

    def test_attendance_filtering(self):
        """Test attendance filtering by user"""
        if not self.admin_token or not self.employee_id:
            return False
            
        success, response = self.run_test(
            "Filter Attendance by User",
            "GET",
            f"admin/attendance?user_id={self.employee_id}",
            200,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        
        if success and isinstance(response, list):
            print(f"Found {len(response)} attendance records for user")
            return len(response) > 0
        return False

    def test_earnings_calculation(self):
        """Test earnings calculation with different attendance types"""
        if not self.admin_token or not self.employee_id:
            return False
            
        success, response = self.run_test(
            "Calculate Earnings (7 days)",
            "GET",
            f"admin/attendance/earnings/{self.employee_id}?days=7",
            200,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        
        if success:
            print(f"Earnings data: {json.dumps(response, indent=2)}")
            # Should have earnings from fulltime (1000) + parttime (500) = 1500
            expected_earnings = 1500.0
            actual_earnings = response.get('total_earnings', 0)
            
            if actual_earnings == expected_earnings:
                print(f"✅ Earnings calculation correct: {actual_earnings}")
                return True
            else:
                print(f"❌ Earnings mismatch: expected {expected_earnings}, got {actual_earnings}")
                self.failed_tests.append(f"Earnings calculation: expected {expected_earnings}, got {actual_earnings}")
                return False
        return False

    def test_date_range_filtering(self):
        """Test attendance filtering by date range"""
        if not self.admin_token:
            return False
            
        today = datetime.now().strftime('%Y-%m-%d')
        yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        
        success, response = self.run_test(
            "Filter Attendance by Date Range",
            "GET",
            f"admin/attendance?start_date={yesterday}&end_date={today}",
            200,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        
        return success and isinstance(response, list)

def main():
    print("🎯 Starting Detailed Attendance Management Tests")
    print("=" * 60)
    
    tester = AttendanceDetailedTester()
    
    # Setup
    if not tester.setup_admin_and_employee():
        print("❌ Failed to setup test environment")
        return 1
    
    # Test sequence
    test_sequence = [
        ("All Attendance Types", tester.test_attendance_types),
        ("Attendance Filtering", tester.test_attendance_filtering),
        ("Earnings Calculation", tester.test_earnings_calculation),
        ("Date Range Filtering", tester.test_date_range_filtering),
    ]
    
    for test_name, test_func in test_sequence:
        try:
            result = test_func()
            if not result:
                print(f"⚠️  {test_name} failed")
        except Exception as e:
            print(f"💥 {test_name} crashed: {str(e)}")
    
    # Print final results
    print("\n" + "=" * 60)
    print(f"📊 ATTENDANCE TEST RESULTS")
    print(f"Tests passed: {tester.tests_passed}/{tester.tests_run}")
    print(f"Success rate: {(tester.tests_passed/tester.tests_run*100):.1f}%")
    
    if tester.failed_tests:
        print(f"\n❌ FAILED TESTS:")
        for failure in tester.failed_tests:
            print(f"  - {failure}")
    
    return 0 if tester.tests_passed == tester.tests_run else 1

if __name__ == "__main__":
    sys.exit(main())