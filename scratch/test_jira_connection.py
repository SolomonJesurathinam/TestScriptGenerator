import os
import requests
from requests.auth import HTTPBasicAuth

def test_connection():
    url = "https://soloyolo.atlassian.net/rest/api/3/project"
    email = "solomon258@gmail.com"
    token = "ATATT3xFfGF0x_rWktsHYq9kinD7OpJ4i0-wUFRj4-QiuPtMkXtSsabpzOMo-w5JQeN7j6D2gWINZ2lKBud6dyEsyTvBWAABzWIluqRLeBi47UVOKUV6gSdvj-jr-iV0XFMfDJFPwn3CpqkNfPD5ArwvAC_wYAMtUDeqtNn3945XphYx109Qha4=6238995D"
    
    auth = HTTPBasicAuth(email, token)
    headers = {
        "Accept": "application/json"
    }
    
    try:
        response = requests.get(url, auth=auth, headers=headers)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            projects = response.json()
            print("Successfully authenticated!")
            print(f"Found {len(projects)} projects:")
            for proj in projects:
                print(f"- {proj.get('name')} (Key: {proj.get('key')}, ID: {proj.get('id')})")
        else:
            print(f"Failed to fetch projects: {response.text}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_connection()
