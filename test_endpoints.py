#!/usr/bin/env python3
import requests
import json
import time

BASE_URL = "http://localhost:8000"

def test_endpoints():
    print("🧪 Testing all endpoints...")
    
    # 1. Test health check
    print("\n1. Testing health check...")
    response = requests.get(f"{BASE_URL}/")
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.text}")
    
    # 2. Test status
    print("\n2. Testing status...")
    response = requests.get(f"{BASE_URL}/status")
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"   Model loaded: {data.get('model_loaded')}")
        print(f"   Workers: {data.get('queue_info', {}).get('workers')}")
    
    # 3. Test queue info
    print("\n3. Testing queue info...")
    response = requests.get(f"{BASE_URL}/queue/info")
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"   Queue size: {data.get('queue_size')}")
    
    # 4. Test predict (submit task)
    print("\n4. Testing predict (submit task)...")
    with open("test_image.jpg", "rb") as f:
        files = {"file": ("test_image.jpg", f, "image/jpeg")}
        response = requests.post(f"{BASE_URL}/predict", files=files)
    
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        task_id = data.get("task_id")
        print(f"   Task ID: {task_id}")
        
        # Wait for processing
        print("   Waiting for task to complete...")
        time.sleep(3)
        
        # 5. Test get task result
        print("\n5. Testing get task result...")
        response = requests.get(f"{BASE_URL}/task/{task_id}")
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"   Task status: {data.get('status')}")
            print(f"   Processing time: {data.get('processing_time'):.3f}s")
            
            if data.get('status') == 'completed':
                # 6. Test get task image
                print("\n6. Testing get task image...")
                response = requests.get(f"{BASE_URL}/task/{task_id}/image")
                print(f"   Status: {response.status_code}")
                print(f"   Content-Type: {response.headers.get('content-type')}")
                print(f"   Content-Length: {len(response.content)} bytes")
                
                if response.status_code == 200:
                    with open("test_result.jpg", "wb") as f:
                        f.write(response.content)
                    print("   ✅ Image saved as test_result.jpg")
                else:
                    print(f"   ❌ Error: {response.text}")
            else:
                print(f"   ⚠️  Task not completed: {data.get('status')}")
        else:
            print(f"   ❌ Error getting task result: {response.text}")
    else:
        print(f"   ❌ Error submitting task: {response.text}")
    
    # 7. Test OpenAPI spec
    print("\n7. Testing OpenAPI spec...")
    response = requests.get(f"{BASE_URL}/openapi.json")
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        paths = data.get("paths", {})
        image_endpoints = [path for path in paths if "image" in path]
        print(f"   Image endpoints found: {image_endpoints}")
    
    print("\n✅ All tests completed!")

if __name__ == "__main__":
    test_endpoints()