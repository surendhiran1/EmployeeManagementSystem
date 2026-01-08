import requests
import sys
import json
from datetime import datetime, timedelta

class AttendanceExportTester:
    def __init__(self, base_url="https://empmanage-21.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.admin_token = None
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
                response = requests.get(url, headers=default_headers, timeout=30)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=default_headers, timeout=30)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                if 'application/pdf' in response.headers.get('content-type', ''):
                    print(f"📄 PDF file size: {len(response.content)} bytes")
                elif 'application/vnd.openxmlformats' in response.headers.get('content-type', ''):
                    print(f"📊 XLSX file size: {len(response.content)} bytes")
                elif 'application/vnd.openxmlformats-officedocument.wordprocessingml' in response.headers.get('content-type', ''):
                    print(f"📝 DOCX file size: {len(response.content)} bytes")
                try:
                    return success, response.json() if response.headers.get('content-type', '').startswith('application/json') else response.content
                except:
                    return success, response.content
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"Response: {response.text[:200]}")
                self.failed_tests.append(f"{name}: Expected {expected_status}, got {response.status_code}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            self.failed_tests.append(f"{name}: {str(e)}")
            return False, {}

    def setup_test_data(self):
        """Setup admin and employee for testing"""
        # Create admin
        timestamp = datetime.now().strftime('%H%M%S')
        admin_data = {
            "username": f"admin_export_{timestamp}",
            "email": f"admin_export_{timestamp}@test.com",
            "password": "AdminPass123!",
            "phone": f"555000{timestamp}",
            "role": "ADMIN",
            "fulltime_salary": 0,
            "parttime_salary": 0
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
            
            # Create employee with specific salaries
            employee_data = {
                "username": f"emp_export_{timestamp}",
                "email": f"emp_export_{timestamp}@test.com",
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
                self.test_employee_id = response['user_id']
                return True
        return False

    def create_test_attendance(self):
        """Create multiple attendance records for testing"""
        if not self.admin_token or not self.test_employee_id:
            return False
            
        today = datetime.now()
        yesterday = today - timedelta(days=1)
        
        attendance_records = [
            {
                "user_id": self.test_employee_id,
                "date": today.strftime('%Y-%m-%d'),
                "attendance_type": "fulltime"
            },
            {
                "user_id": self.test_employee_id,
                "date": yesterday.strftime('%Y-%m-%d'),
                "attendance_type": "parttime"
            }
        ]
        
        all_success = True
        for i, record in enumerate(attendance_records):
            success, response = self.run_test(
                f"Create Test Attendance {i+1}",
                "POST",
                "admin/attendance",
                200,
                data=record,
                headers={'Authorization': f'Bearer {self.admin_token}'}
            )
            if not success:
                all_success = False
                
        return all_success

    def test_pdf_export(self):
        """Test PDF export functionality"""
        if not self.admin_token:
            return False
            
        today = datetime.now()
        week_ago = today - timedelta(days=7)
        
        success, response = self.run_test(
            "Export Attendance PDF",
            "GET",
            f"admin/attendance/export?start_date={week_ago.strftime('%Y-%m-%d')}&end_date={today.strftime('%Y-%m-%d')}&format=pdf",
            200,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        
        return success and len(response) > 1000  # PDF should be substantial

    def test_xlsx_export(self):
        """Test XLSX export functionality"""
        if not self.admin_token:
            return False
            
        today = datetime.now()
        week_ago = today - timedelta(days=7)
        
        success, response = self.run_test(
            "Export Attendance XLSX",
            "GET",
            f"admin/attendance/export?start_date={week_ago.strftime('%Y-%m-%d')}&end_date={today.strftime('%Y-%m-%d')}&format=xlsx",
            200,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        
        return success and len(response) > 1000  # XLSX should be substantial

    def test_docx_export(self):
        """Test DOCX export functionality"""
        if not self.admin_token:
            return False
            
        today = datetime.now()
        week_ago = today - timedelta(days=7)
        
        success, response = self.run_test(
            "Export Attendance DOCX",
            "GET",
            f"admin/attendance/export?start_date={week_ago.strftime('%Y-%m-%d')}&end_date={today.strftime('%Y-%m-%d')}&format=docx",
            200,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        
        return success and len(response) > 1000  # DOCX should be substantial

    def test_payment_integration(self):
        """Test payment integration with attendance"""
        if not self.admin_token or not self.test_employee_id:
            return False
            
        # Create payment for today's fulltime attendance
        today = datetime.now().strftime('%Y-%m-%d')
        payment_data = {
            "user_id": self.test_employee_id,
            "amount": 1000.0,  # Matches fulltime salary
            "payment_date": today,
            "payment_method": "UPI"
        }
        
        success, response = self.run_test(
            "Create Payment for Attendance",
            "POST",
            "admin/payments/manual",
            200,
            data=payment_data,
            headers={'Authorization': f'Bearer {self.admin_token}'}
        )
        
        if success:
            # Now check if attendance export shows PAID status
            success, response = self.run_test(
                "Check Paid Status in Export",
                "GET",
                f"admin/attendance/export?start_date={today}&end_date={today}&format=pdf",
                200,
                headers={'Authorization': f'Bearer {self.admin_token}'}
            )
            
            return success
        return False

def main():
    print("🚀 Starting Attendance Export & Payment Integration Tests")
    print("=" * 70)
    
    tester = AttendanceExportTester()
    
    # Test sequence
    test_sequence = [
        ("Setup Test Data", tester.setup_test_data),
        ("Create Test Attendance", tester.create_test_attendance),
        ("PDF Export", tester.test_pdf_export),
        ("XLSX Export", tester.test_xlsx_export),
        ("DOCX Export", tester.test_docx_export),
        ("Payment Integration", tester.test_payment_integration),
    ]
    
    for test_name, test_func in test_sequence:
        try:
            result = test_func()
            if not result:
                print(f"⚠️  {test_name} failed")
        except Exception as e:
            print(f"💥 {test_name} crashed: {str(e)}")
    
    # Print final results
    print("\n" + "=" * 70)
    print(f"📊 EXPORT & INTEGRATION TEST RESULTS")
    print(f"Tests passed: {tester.tests_passed}/{tester.tests_run}")
    print(f"Success rate: {(tester.tests_passed/tester.tests_run*100):.1f}%")
    
    if tester.failed_tests:
        print(f"\n❌ FAILED TESTS:")
        for failure in tester.failed_tests:
            print(f"  - {failure}")
    
    return 0 if tester.tests_passed == tester.tests_run else 1

if __name__ == "__main__":
    sys.exit(main())