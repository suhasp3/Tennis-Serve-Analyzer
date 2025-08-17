#!/usr/bin/env python3
"""
Tennis Serve Analyzer Backend API Tests
Tests all backend endpoints and functionality
"""

import requests
import sys
import os
import json
from pathlib import Path
from datetime import datetime

class TennisServeAPITester:
    def __init__(self, base_url="https://cautious-cod-w9vgv49vr492p6xg-8001.app.github.dev"):
        self.base_url = base_url
        self.tests_run = 0
        self.tests_passed = 0
        self.serve_video_path = "/app/serve.mp4"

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

    def test_health_endpoint(self):
        """Test the health check endpoint"""
        try:
            response = requests.get(f"{self.base_url}/api/health", timeout=10)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                expected_keys = ["status", "service"]
                has_keys = all(key in data for key in expected_keys)
                success = has_keys and data.get("status") == "healthy"
                details = f"Response: {data}"
            else:
                details = f"Status: {response.status_code}, Response: {response.text}"
                
        except Exception as e:
            success = False
            details = f"Exception: {str(e)}"
        
        self.log_test("Health Endpoint", success, details)
        return success

    def test_djokovic_baseline_endpoint(self):
        """Test the Djokovic baseline endpoint"""
        try:
            response = requests.get(f"{self.base_url}/api/djokovic-baseline", timeout=15)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                baseline = data.get("baseline", {})
                
                # Check for required baseline data
                required_keys = ["player", "metrics", "knee_angles", "elbow_angles", "hip_shoulder_sep"]
                has_keys = all(key in baseline for key in required_keys)
                
                # Check if metrics contain expected values
                metrics = baseline.get("metrics", {})
                has_metrics = any(key in metrics for key in ["min_knee_angle", "max_elbow_angle", "max_hip_shoulder_sep"])
                
                success = has_keys and has_metrics and baseline.get("player") == "Novak Djokovic"
                details = f"Player: {baseline.get('player')}, Metrics keys: {list(metrics.keys())[:5]}"
            else:
                details = f"Status: {response.status_code}, Response: {response.text}"
                
        except Exception as e:
            success = False
            details = f"Exception: {str(e)}"
        
        self.log_test("Djokovic Baseline Endpoint", success, details)
        return success

    def test_serve_analysis_endpoint(self):
        """Test the serve analysis endpoint with actual video"""
        if not os.path.exists(self.serve_video_path):
            self.log_test("Serve Analysis Endpoint", False, f"Video file not found: {self.serve_video_path}")
            return False
        
        try:
            # Prepare file upload
            with open(self.serve_video_path, 'rb') as video_file:
                files = {'file': ('serve.mp4', video_file, 'video/mp4')}
                
                print("   Uploading video for analysis (this may take 30-60 seconds)...")
                response = requests.post(
                    f"{self.base_url}/api/analyze-serve", 
                    files=files, 
                    timeout=120  # Extended timeout for video processing
                )
            
            success = response.status_code == 200
            
            if success:
                data = response.json()
                
                # Check for required response structure
                required_keys = ["analysis_id", "metrics", "comparison", "recommendations"]
                has_keys = all(key in data for key in required_keys)
                
                # Check comparison results
                comparison = data.get("comparison", {})
                has_comparison = all(key in comparison for key in ["overall_score", "grade", "knee_analysis"])
                
                # Check recommendations
                recommendations = data.get("recommendations", [])
                has_recommendations = isinstance(recommendations, list) and len(recommendations) > 0
                
                success = has_keys and has_comparison and has_recommendations
                
                if success:
                    score = comparison.get("overall_score", 0)
                    grade = comparison.get("grade", "N/A")
                    details = f"Score: {score:.1f}, Grade: {grade}, Recommendations: {len(recommendations)}"
                else:
                    details = f"Missing keys or invalid structure. Keys: {list(data.keys())}"
            else:
                details = f"Status: {response.status_code}, Response: {response.text[:200]}"
                
        except Exception as e:
            success = False
            details = f"Exception: {str(e)}"
        
        self.log_test("Serve Analysis Endpoint", success, details)
        return success

    def test_invalid_file_upload(self):
        """Test error handling for invalid file uploads"""
        try:
            # Create a fake text file
            fake_file_content = b"This is not a video file"
            files = {'file': ('fake.txt', fake_file_content, 'text/plain')}
            
            response = requests.post(
                f"{self.base_url}/api/analyze-serve", 
                files=files, 
                timeout=30
            )
            
            # Should return 400 for invalid file format
            success = response.status_code == 400
            
            if success:
                data = response.json()
                details = f"Error message: {data.get('detail', 'No detail')}"
            else:
                details = f"Expected 400, got {response.status_code}: {response.text[:100]}"
                
        except Exception as e:
            success = False
            details = f"Exception: {str(e)}"
        
        self.log_test("Invalid File Upload Handling", success, details)
        return success

    def test_root_endpoint(self):
        """Test the root API endpoint"""
        try:
            response = requests.get(f"{self.base_url}/api/", timeout=10)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                success = "message" in data and "Tennis Serve Analyzer" in data["message"]
                details = f"Message: {data.get('message', 'No message')}"
            else:
                details = f"Status: {response.status_code}, Response: {response.text}"
                
        except Exception as e:
            success = False
            details = f"Exception: {str(e)}"
        
        self.log_test("Root API Endpoint", success, details)
        return success

    def run_all_tests(self):
        """Run all backend API tests"""
        print("🎾 Tennis Serve Analyzer Backend API Tests")
        print("=" * 50)
        print(f"Testing against: {self.base_url}")
        print(f"Video file: {self.serve_video_path}")
        print()

        # Run tests in logical order
        tests = [
            self.test_root_endpoint,
            self.test_health_endpoint,
            self.test_djokovic_baseline_endpoint,
            self.test_invalid_file_upload,
            self.test_serve_analysis_endpoint,  # Most intensive test last
        ]

        for test in tests:
            test()

        # Print summary
        print("=" * 50)
        print(f"📊 Test Results: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All backend tests passed!")
            return 0
        else:
            print("⚠️  Some backend tests failed. Check the details above.")
            return 1

def main():
    """Main test execution"""
    tester = TennisServeAPITester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())