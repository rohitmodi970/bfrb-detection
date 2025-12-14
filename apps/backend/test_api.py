"""
Test script for Smartwatch Gesture Recognition API
"""
import requests
import json
import sys
import time

API_URL = 'http://localhost:5000'

def test_health():
    """Test health endpoint"""
    print("\n" + "="*60)
    print("TEST 1: Health Check")
    print("="*60)
    
    try:
        response = requests.get(f'{API_URL}/health', timeout=5)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 200 and response.json().get('status') == 'healthy':
            print("✅ Health check PASSED")
            return True
        else:
            print("❌ Health check FAILED")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ ERROR: Cannot connect to API. Make sure the server is running!")
        print("   Run: python app.py")
        return False
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        return False

def test_root():
    """Test root endpoint"""
    print("\n" + "="*60)
    print("TEST 2: API Information")
    print("="*60)
    
    try:
        response = requests.get(f'{API_URL}/', timeout=5)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 200:
            print("✅ Root endpoint PASSED")
            return True
        else:
            print("❌ Root endpoint FAILED")
            return False
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        return False

def test_predict(test_file=r'D:\final_year_project\cmi-detect-behavior-with-sensor-data\test.csv'):
    """Test prediction endpoint"""
    print("\n" + "="*60)
    print("TEST 3: Prediction")
    print("="*60)
    
    try:
        # Check if test file exists
        with open(test_file, 'r') as f:
            print(f"✓ Test file found: {test_file}")
        
        # Upload file
        print(f"Uploading {test_file}...")
        with open(test_file, 'rb') as f:
            files = {'file': f}
            start_time = time.time()
            response = requests.post(f'{API_URL}/predict', files=files, timeout=120)
            end_time = time.time()
        
        print(f"Status Code: {response.status_code}")
        print(f"Response Time: {end_time - start_time:.2f} seconds")
        
        if response.status_code == 200:
            result = response.json()
            print(f"\n✓ Success: {result.get('success', False)}")
            print(f"✓ Number of sequences: {result.get('num_sequences', 0)}")
            
            # Print summary
            if 'summary' in result:
                print(f"\nSummary:")
                summary = result['summary']
                print(f"  - Total sequences: {summary.get('total_sequences', 0)}")
                print(f"  - Average confidence: {summary.get('average_confidence', 0):.2%}")
                
                if 'gesture_distribution' in summary:
                    print(f"\n  Gesture Distribution:")
                    for gesture, count in summary['gesture_distribution'].items():
                        print(f"    • {gesture}: {count}")
            
            # Print first few predictions
            if 'predictions' in result and len(result['predictions']) > 0:
                print(f"\nFirst 3 predictions:")
                for i, pred in enumerate(result['predictions'][:3], 1):
                    print(f"\n  Prediction {i}:")
                    print(f"    - Sequence ID: {pred.get('sequence_id', 'N/A')}")
                    print(f"    - Predicted Gesture: {pred.get('predicted_gesture', 'N/A')}")
                    print(f"    - Confidence: {pred.get('confidence', 0):.2%}")
            
            print("\n✅ Prediction test PASSED")
            return True
        else:
            print(f"Response: {response.text}")
            print("❌ Prediction test FAILED")
            return False
            
    except FileNotFoundError:
        print(f"❌ ERROR: Test file '{test_file}' not found!")
        print(f"   Please provide a valid test CSV file.")
        return False
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_predict_batch(test_file=r'D:\final_year_project\cmi-detect-behavior-with-sensor-data\test.csv'):
    """Test batch prediction endpoint"""
    print("\n" + "="*60)
    print("TEST 4: Batch Prediction")
    print("="*60)
    
    try:
        with open(test_file, 'rb') as f:
            files = {'file': f}
            start_time = time.time()
            response = requests.post(f'{API_URL}/predict_batch', files=files, timeout=120)
            end_time = time.time()
        
        print(f"Status Code: {response.status_code}")
        print(f"Response Time: {end_time - start_time:.2f} seconds")
        
        if response.status_code == 200:
            result = response.json()
            print(f"Response: {json.dumps(result, indent=2)}")
            
            # Check if predictions file was created
            import os
            if os.path.exists('predictions.csv'):
                print("\n✓ Predictions file created: predictions.csv")
                import pandas as pd
                df = pd.read_csv('predictions.csv')
                print(f"✓ Number of predictions: {len(df)}")
                print(f"\nFirst 5 predictions:")
                print(df.head())
            
            print("\n✅ Batch prediction test PASSED")
            return True
        else:
            print(f"Response: {response.text}")
            print("❌ Batch prediction test FAILED")
            return False
            
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        return False

def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("SMARTWATCH GESTURE RECOGNITION API - TEST SUITE")
    print("="*60)
    
    # Check if test file is provided
    test_file = sys.argv[1] if len(sys.argv) > 1 else r'D:\final_year_project\cmi-detect-behavior-with-sensor-data\test.csv'
    
    results = {
        'Health Check': test_health(),
        'API Information': test_root(),
    }
    
    # Only run prediction tests if health check passed
    if results['Health Check']:
        results['Prediction'] = test_predict(test_file)
        results['Batch Prediction'] = test_predict_batch(test_file)
    else:
        print("\n⚠️  Skipping prediction tests (server not running)")
        results['Prediction'] = False
        results['Batch Prediction'] = False
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name}: {status}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests PASSED! Your API is working correctly.")
        return 0
    else:
        print("\n⚠️  Some tests FAILED. Please check the errors above.")
        return 1

if __name__ == '__main__':
    sys.exit(main())