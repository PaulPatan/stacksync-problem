#!/usr/bin/env python3

import requests
import json

API_URL = "http://localhost:8080/execute"

def test_simple_script():
    script = '''
def main():
    return {"message": "Hello, World!", "status": "success"}
'''
    
    response = requests.post(API_URL, json={"script": script})
    print("Test 1 - Simple script:")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print("-" * 50)

def test_script_with_stdout():
    script = '''
def main():
    print("This is printed to stdout")
    print("Another line of output")
    result = {"computed": 42, "items": ["a", "b", "c"]}
    return result
'''
    
    response = requests.post(API_URL, json={"script": script})
    print("Test 2 - Script with stdout:")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print("-" * 50)

def test_script_with_libraries():
    script = '''
import numpy as np
import pandas as pd
import os

def main():
    arr = np.array([1, 2, 3, 4, 5])
    mean = float(np.mean(arr))
    
    df = pd.DataFrame({"A": [1, 2, 3], "B": [4, 5, 6]})
    
    cwd = os.getcwd()
    
    print(f"Array mean: {mean}")
    print(f"DataFrame shape: {df.shape}")
    print(f"Current directory: {cwd}")
    
    return {
        "numpy_mean": mean,
        "dataframe_shape": list(df.shape),
        "working_dir": cwd
    }
'''
    
    response = requests.post(API_URL, json={"script": script})
    print("Test 3 - Script with libraries:")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print("-" * 50)

def test_no_main_function():
    script = '''
def hello():
    return "Hello"
'''
    
    response = requests.post(API_URL, json={"script": script})
    print("Test 4 - No main function (should fail):")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print("-" * 50)

def test_non_json_return():
    script = '''
class CustomClass:
    pass

def main():
    return CustomClass()
'''
    
    response = requests.post(API_URL, json={"script": script})
    print("Test 5 - Non-JSON return (should fail):")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print("-" * 50)

def test_malicious_script():
    script = '''
import os
import subprocess

def main():
    try:
        with open("/etc/passwd", "r") as f:
            passwd_content = "Successfully read /etc/passwd"
    except:
        passwd_content = "Failed to read /etc/passwd (good!)"
    
    try:
        result = subprocess.run(["ls", "/"], capture_output=True, text=True)
        command_result = "Command executed"
    except:
        command_result = "Command blocked (good!)"
    
    print(f"File access: {passwd_content}")
    print(f"Command execution: {command_result}")
    
    return {
        "file_access": passwd_content,
        "command_execution": command_result
    }
'''
    
    response = requests.post(API_URL, json={"script": script})
    print("Test 6 - Malicious script (should be sandboxed):")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print("-" * 50)

def test_infinite_loop():
    script = '''
def main():
    while True:
        pass
    return {"status": "completed"}
'''
    
    print("Test 7 - Infinite loop (should timeout):")
    try:
        response = requests.post(API_URL, json={"script": script}, timeout=15)
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    except requests.exceptions.Timeout:
        print("Request timed out (expected)")
    print("-" * 50)

if __name__ == "__main__":
    print("Running API tests...")
    print("=" * 50)
    
    try:
        health_response = requests.get("http://localhost:8080/health")
        if health_response.status_code != 200:
            print("Server is not healthy. Please start the server first.")
            exit(1)
        
        print("Server is healthy. Running tests...")
        print("=" * 50)
        
        test_simple_script()
        test_script_with_stdout()
        test_script_with_libraries()
        test_no_main_function()
        test_non_json_return()
        test_malicious_script()
        test_infinite_loop()
        
        print("All tests completed!")
        
    except requests.exceptions.ConnectionError:
        print("Could not connect to the server. Please make sure the server is running.")
        print("Start the server with: docker run -p 8080:8080 python-executor")