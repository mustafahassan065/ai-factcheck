"""
Quick script to test and fix CORS issues
"""
import requests
import json

def test_cors():
    # Test without CORS headers
    print("Testing CORS without headers...")
    try:
        response = requests.get("http://localhost:8000/health")
        print(f"✅ Health check works: {response.status_code}")
        print(f"Response: {response.json()}")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    # Test with OPTIONS preflight
    print("\nTesting OPTIONS preflight...")
    try:
        response = requests.options(
            "http://localhost:8000/api/v1/factcheck/history",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "authorization,content-type"
            }
        )
        print(f"OPTIONS response: {response.status_code}")
        print(f"Headers: {dict(response.headers)}")
    except Exception as e:
        print(f"❌ OPTIONS error: {e}")
    
    # Test actual API call
    print("\nTesting API call with Origin header...")
    try:
        response = requests.get(
            "http://localhost:8000/api/v1/factcheck/history?skip=0&limit=10",
            headers={"Origin": "http://localhost:3000"}
        )
        print(f"API call: {response.status_code}")
        if response.status_code == 200:
            print(f"✅ Success! Got {len(response.json().get('data', {}).get('factchecks', []))} factchecks")
        else:
            print(f"Response: {response.text}")
    except Exception as e:
        print(f"❌ API call error: {e}")

if __name__ == "__main__":
    test_cors()