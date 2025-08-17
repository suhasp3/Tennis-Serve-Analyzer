#!/usr/bin/env python3
"""
Tennis Serve Analyzer Integration Test
Tests the complete workflow from frontend to backend
"""

import requests
import sys
import os
import json
from pathlib import Path

class TennisServeIntegrationTester:
    def __init__(self):
        self.backend_url = "http://localhost:8001"
        self.frontend_url = "http://localhost:3000"
        self.serve_video_path = "/app/serve.mp4"
        self.tests_run = 0
        self.tests_passed = 0

    def log_test(self, name, success, details=""):
        """Log test results"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED")
        else:
            print(f"❌ {name} - FAILED")
        
        if details:
            print(f"   Details: {details}")
        print()

    def test_frontend_loading(self):
        """Test if frontend HTML loads correctly"""
        try:
            response = requests.get(self.frontend_url, timeout=10)
            success = response.status_code == 200
            
            if success:
                html_content = response.text
                # Check for key elements in the HTML
                required_elements = [
                    "Tennis Serve Analyzer",
                    "Upload Your Serve Video",
                    "root",
                    "bundle.js"
                ]
                
                missing_elements = [elem for elem in required_elements if elem not in html_content]
                success = len(missing_elements) == 0
                
                if success:
                    details = f"HTML loaded with all required elements"
                else:
                    details = f"Missing elements: {missing_elements}"
            else:
                details = f"Status: {response.status_code}"
                
        except Exception as e:
            success = False
            details = f"Exception: {str(e)}"
        
        self.log_test("Frontend HTML Loading", success, details)
        return success

    def test_backend_baseline_api(self):
        """Test backend baseline API that frontend uses on startup"""
        try:
            response = requests.get(f"{self.backend_url}/api/djokovic-baseline", timeout=15)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                baseline = data.get("baseline", {})
                
                # Check for required baseline data that frontend expects
                required_keys = ["player", "metrics", "knee_angles", "elbow_angles"]
                has_keys = all(key in baseline for key in required_keys)
                
                success = has_keys and baseline.get("player") == "Novak Djokovic"
                details = f"Player: {baseline.get('player')}, Keys: {list(baseline.keys())[:4]}"
            else:
                details = f"Status: {response.status_code}, Response: {response.text[:100]}"
                
        except Exception as e:
            success = False
            details = f"Exception: {str(e)}"
        
        self.log_test("Backend Baseline API (Frontend Dependency)", success, details)
        return success

    def test_full_analysis_workflow(self):
        """Test the complete analysis workflow that frontend would use"""
        if not os.path.exists(self.serve_video_path):
            self.log_test("Full Analysis Workflow", False, f"Video file not found: {self.serve_video_path}")
            return False
        
        try:
            # Step 1: Upload and analyze video (what frontend does)
            with open(self.serve_video_path, 'rb') as video_file:
                files = {'file': ('serve.mp4', video_file, 'video/mp4')}
                
                print("   Simulating frontend video upload and analysis...")
                response = requests.post(
                    f"{self.backend_url}/api/analyze-serve", 
                    files=files, 
                    timeout=120
                )
            
            success = response.status_code == 200
            
            if success:
                data = response.json()
                
                # Check for all data that frontend expects to display
                required_keys = ["analysis_id", "metrics", "comparison", "recommendations"]
                has_keys = all(key in data for key in required_keys)
                
                # Check comparison structure (what frontend displays)
                comparison = data.get("comparison", {})
                comparison_keys = ["overall_score", "grade", "knee_analysis", "elbow_analysis", 
                                 "hip_shoulder_analysis", "timing_analysis"]
                has_comparison = all(key in comparison for key in comparison_keys)
                
                # Check recommendations (what frontend shows)
                recommendations = data.get("recommendations", [])
                has_recommendations = isinstance(recommendations, list) and len(recommendations) > 0
                
                success = has_keys and has_comparison and has_recommendations
                
                if success:
                    score = comparison.get("overall_score", 0)
                    grade = comparison.get("grade", "N/A")
                    knee_score = comparison.get("knee_analysis", {}).get("score", 0)
                    elbow_score = comparison.get("elbow_analysis", {}).get("score", 0)
                    
                    details = (f"Overall: {score:.1f} ({grade}), "
                             f"Knee: {knee_score:.1f}, Elbow: {elbow_score:.1f}, "
                             f"Recommendations: {len(recommendations)}")
                else:
                    details = f"Missing required data structure for frontend display"
            else:
                details = f"Status: {response.status_code}, Response: {response.text[:200]}"
                
        except Exception as e:
            success = False
            details = f"Exception: {str(e)}"
        
        self.log_test("Full Analysis Workflow (Frontend-Backend Integration)", success, details)
        return success

    def test_error_handling(self):
        """Test error handling that frontend needs to handle"""
        try:
            # Test invalid file upload (frontend should show error)
            fake_file_content = b"This is not a video file"
            files = {'file': ('fake.txt', fake_file_content, 'text/plain')}
            
            response = requests.post(
                f"{self.backend_url}/api/analyze-serve", 
                files=files, 
                timeout=30
            )
            
            success = response.status_code == 400
            
            if success:
                data = response.json()
                error_message = data.get('detail', '')
                # Frontend should be able to display this error
                success = 'Invalid file format' in error_message
                details = f"Error message for frontend: {error_message}"
            else:
                details = f"Expected 400, got {response.status_code}"
                
        except Exception as e:
            success = False
            details = f"Exception: {str(e)}"
        
        self.log_test("Error Handling (Frontend Error Display)", success, details)
        return success

    def run_all_tests(self):
        """Run all integration tests"""
        print("🎾 Tennis Serve Analyzer Integration Tests")
        print("=" * 60)
        print(f"Frontend URL: {self.frontend_url}")
        print(f"Backend URL: {self.backend_url}")
        print(f"Video file: {self.serve_video_path}")
        print()

        # Run tests in logical order
        tests = [
            self.test_frontend_loading,
            self.test_backend_baseline_api,
            self.test_error_handling,
            self.test_full_analysis_workflow,
        ]

        for test in tests:
            test()

        # Print summary
        print("=" * 60)
        print(f"📊 Integration Test Results: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All integration tests passed!")
            print("\n✅ The Tennis Serve Analyzer application is working correctly!")
            print("✅ Frontend loads properly and can display analysis results")
            print("✅ Backend processes videos and returns proper analysis data")
            print("✅ Error handling works for invalid file uploads")
            print("✅ Complete workflow from video upload to results display is functional")
            return 0
        else:
            print("⚠️  Some integration tests failed. Check the details above.")
            return 1

def main():
    """Main test execution"""
    tester = TennisServeIntegrationTester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())