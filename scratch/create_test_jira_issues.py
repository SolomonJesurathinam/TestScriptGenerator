import requests
from requests.auth import HTTPBasicAuth
import json

# Connection configuration
JIRA_URL = "https://soloyolo.atlassian.net"
EMAIL = "solomon258@gmail.com"
TOKEN = "ATATT3xFfGF0x_rWktsHYq9kinD7OpJ4i0-wUFRj4-QiuPtMkXtSsabpzOMo-w5JQeN7j6D2gWINZ2lKBud6dyEsyTvBWAABzWIluqRLeBi47UVOKUV6gSdvj-jr-iV0XFMfDJFPwn3CpqkNfPD5ArwvAC_wYAMtUDeqtNn3945XphYx109Qha4=6238995D"
PROJECT_KEY = "KAN" # QA Testing project

auth = HTTPBasicAuth(EMAIL, TOKEN)
headers = {
    "Accept": "application/json",
    "Content-Type": "application/json"
}

def get_issue_types():
    """Fetches the available issue types for the project to ensure we use valid types."""
    url = f"{JIRA_URL}/rest/api/3/issuetype"
    response = requests.get(url, auth=auth, headers=headers)
    if response.status_code == 200:
        return {it["name"].lower(): it["id"] for it in response.json()}
    else:
        print(f"Error fetching issue types: {response.text}")
        return {}

def create_issue(fields):
    """Creates a single Jira issue."""
    url = f"{JIRA_URL}/rest/api/3/issue"
    payload = {
        "fields": fields
    }
    response = requests.post(url, auth=auth, headers=headers, data=json.dumps(payload))
    if response.status_code == 201:
        issue = response.json()
        print(f"Created issue {issue.get('key')} successfully!")
        return issue.get('key')
    else:
        print(f"Error creating issue: {response.status_code} - {response.text}")
        return None

def main():
    print("Checking issue types on Jira...")
    issue_types = get_issue_types()
    if not issue_types:
        print("Could not retrieve issue types. Aborting.")
        return
        
    print(f"Available issue types: {list(issue_types.keys())}")
    
    # Check if 'epic' and 'story' or 'task' exist
    epic_type = issue_types.get("epic", issue_types.get("task", "10001"))
    story_type = issue_types.get("story", issue_types.get("task", "10001"))
    subtask_type = issue_types.get("sub-task", issue_types.get("subtask", "10003"))
    
    # 1. Create Epic for E-Commerce Checkout
    print("\nCreating Epic...")
    epic_fields = {
        "project": {"key": PROJECT_KEY},
        "summary": "E-Commerce Checkout & Payment Flow",
        "issuetype": {"id": epic_type},
        "description": {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "paragraph",
                    "content": [
                        {
                            "type": "text",
                            "text": "This epic covers the end-to-end user checkout experience, including user login validation, coupon discounts, payment gateway integration, and order confirmation."
                        }
                    ]
                }
            ]
        }
    }
    
    # Jira Cloud sometimes requires Epic Name custom field for Epics, but for modern Team-Managed projects, summary is enough.
    # Let's try creating a standard Task or Epic.
    epic_key = create_issue(epic_fields)
    if not epic_key:
        print("Failed to create Epic. Proceeding with standalone stories...")
        
    # Stories to create
    stories = [
        {
            "summary": "User Login & Validation at Checkout",
            "labels": ["sprint-1", "auth"],
            "description": "As a registered customer, I want to securely log in to the e-commerce app so that my cart and profile are loaded.\n\nAcceptance Criteria:\n1. Valid email and password matches allow access.\n2. Invalid password shows 'Invalid email or password' error.\n3. Account is locked for 15 minutes after 5 consecutive incorrect password attempts.\n4. User must be redirected back to the Checkout page upon successful login."
        },
        {
            "summary": "Apply Promo Code Discount",
            "labels": ["sprint-1", "billing"],
            "description": "As a customer, I want to apply discount coupons during checkout so that I can pay a reduced amount for my order.\n\nAcceptance Criteria:\n1. Coupon code input box should be visible on checkout page.\n2. Coupon code validation is case-insensitive (e.g. 'SAVE10' equals 'save10').\n3. Expired or invalid coupons show 'This coupon is invalid or expired'.\n4. Discount must be shown as a separate line item and subtracted from the total.\n5. Coupon discount cannot exceed 50% of the total cart value."
        },
        {
            "summary": "Select Payment Method & Pay via Credit Card",
            "labels": ["backlog", "payment"],
            "description": "As a customer, I want to pay for my checkout cart using a Credit Card so that my order is processed.\n\nAcceptance Criteria:\n1. Validate credit card number using Luhn algorithm.\n2. Expiry date must be in the future.\n3. CVV must be 3 digits (or 4 for AMEX).\n4. If card verification fails, display a clear, user-friendly error message detailing the failure."
        },
        {
            "summary": "Order Success Confirmation & Email Receipt",
            "labels": ["backlog", "notifications"],
            "description": "As a customer, I want to see an order confirmation page and receive an email invoice after successful payment.\n\nAcceptance Criteria:\n1. Successful payment redirects to Order Confirmation page showing Order ID.\n2. Email invoice sent containing detailed summary of purchased items, tax, discounts, and total.\n3. Email should contain a link to track the shipping status."
        }
    ]
    
    for story in stories:
        print(f"\nCreating story: {story['summary']}...")
        fields = {
            "project": {"key": PROJECT_KEY},
            "summary": story["summary"],
            "issuetype": {"id": story_type},
            "labels": story["labels"],
            "description": {
                "type": "doc",
                "version": 1,
                "content": [
                    {
                        "type": "paragraph",
                        "content": [
                            {
                                "type": "text",
                                "text": story["description"]
                            }
                        ]
                    }
                ]
            }
        }
        # Link to Epic if Epic was created
        if epic_key:
            # Modern Jira links epics via parent field
            fields["parent"] = {"key": epic_key}
            
        story_key = create_issue(fields)
        if story_key and "auth" in story["labels"]:
            # Add a comment to the Auth story to test comment parsing
            print(f"Adding comment to {story_key}...")
            comment_url = f"{JIRA_URL}/rest/api/3/issue/{story_key}/comment"
            comment_payload = {
                "body": {
                    "type": "doc",
                    "version": 1,
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [
                                {
                                    "type": "text",
                                    "text": "QA Discussion: Should we support login with phone number as well? PM: No, phone login is deferred to Phase 2. Email only."
                                }
                            ]
                        }
                    ]
                }
            }
            requests.post(comment_url, auth=auth, headers=headers, data=json.dumps(comment_payload))

if __name__ == "__main__":
    main()
