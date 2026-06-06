import requests
from requests.auth import HTTPBasicAuth
import json

def try_create_page(space_key):
    url = "https://soloyolo.atlassian.net/wiki/rest/api/content"
    email = "solomon258@gmail.com"
    token = "ATATT3xFfGF0x_rWktsHYq9kinD7OpJ4i0-wUFRj4-QiuPtMkXtSsabpzOMo-w5JQeN7j6D2gWINZ2lKBud6dyEsyTvBWAABzWIluqRLeBi47UVOKUV6gSdvj-jr-iV0XFMfDJFPwn3CpqkNfPD5ArwvAC_wYAMtUDeqtNn3945XphYx109Qha4=6238995D"
    
    auth = HTTPBasicAuth(email, token)
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json"
    }
    
    payload = {
        "type": "page",
        "title": f"Project Guidelines for Space {space_key}",
        "space": {
            "key": space_key
        },
        "body": {
            "storage": {
                "value": "<h1>E-Commerce Project Quality Guidelines</h1><p>All forms must use data-testid attributes and passwords must exceed 8 characters.</p>",
                "representation": "storage"
            }
        }
    }
    
    try:
        response = requests.post(url, auth=auth, headers=headers, data=json.dumps(payload))
        print(f"Space {space_key} - Status: {response.status_code}")
        if response.status_code == 200:
            print("Successfully created page!")
            print(response.json())
        else:
            print(response.text[:300])
    except Exception as e:
        print(f"Error for space {space_key}: {e}")

if __name__ == "__main__":
    for key in ["KAN", "SAM1", "DS", "QA"]:
        print(f"Trying to create page in space: {key}")
        try_create_page(key)
