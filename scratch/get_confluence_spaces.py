import requests
from requests.auth import HTTPBasicAuth

def check_confluence():
    email = "solomon258@gmail.com"
    token = "ATATT3xFfGF0x_rWktsHYq9kinD7OpJ4i0-wUFRj4-QiuPtMkXtSsabpzOMo-w5JQeN7j6D2gWINZ2lKBud6dyEsyTvBWAABzWIluqRLeBi47UVOKUV6gSdvj-jr-iV0XFMfDJFPwn3CpqkNfPD5ArwvAC_wYAMtUDeqtNn3945XphYx109Qha4=6238995D"
    auth = HTTPBasicAuth(email, token)
    
    # Test 1: Confluence Wiki Home
    print("Testing connection to https://soloyolo.atlassian.net/wiki...")
    try:
        res = requests.get("https://soloyolo.atlassian.net/wiki", auth=auth)
        print(f"Status Code: {res.status_code}")
        print(f"Headers: {res.headers.get('Content-Type')}")
    except Exception as e:
        print(f"Error Test 1: {e}")
        
    # Test 2: Confluence API v2 Spaces
    print("\nTesting Confluence v2 Spaces API...")
    try:
        res = requests.get("https://soloyolo.atlassian.net/wiki/api/v2/spaces", auth=auth)
        print(f"Status Code: {res.status_code}")
        if res.status_code == 200:
            print("Successfully connected to Confluence API!")
            print(res.json())
        else:
            print(f"API Returned: {res.status_code}")
            print(res.text[:500])
    except Exception as e:
        print(f"Error Test 2: {e}")

if __name__ == "__main__":
    check_confluence()
