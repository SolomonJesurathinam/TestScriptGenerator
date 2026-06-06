import requests
from requests.auth import HTTPBasicAuth
import json

JIRA_URL = "https://soloyolo.atlassian.net"
EMAIL = "solomon258@gmail.com"
TOKEN = "ATATT3xFfGF0x_rWktsHYq9kinD7OpJ4i0-wUFRj4-QiuPtMkXtSsabpzOMo-w5JQeN7j6D2gWINZ2lKBud6dyEsyTvBWAABzWIluqRLeBi47UVOKUV6gSdvj-jr-iV0XFMfDJFPwn3CpqkNfPD5ArwvAC_wYAMtUDeqtNn3945XphYx109Qha4=6238995D"
SPACE_ID = "131076" # Software Development space ID

auth = HTTPBasicAuth(EMAIL, TOKEN)
headers = {
    "Accept": "application/json",
    "Content-Type": "application/json"
}

def create_confluence_page(title, html_content):
    url = f"{JIRA_URL}/wiki/api/v2/pages"
    payload = {
        "spaceId": SPACE_ID,
        "status": "current",
        "title": title,
        "body": {
            "representation": "storage",
            "value": html_content
        }
    }
    response = requests.post(url, auth=auth, headers=headers, data=json.dumps(payload))
    if response.status_code == 200:
        page = response.json()
        print(f"Created Confluence page '{title}' (ID: {page.get('id')}) successfully!")
        return page.get('id')
    else:
        print(f"Error creating '{title}': {response.status_code} - {response.text}")
        return None

def main():
    pages = [
        {
            "title": "User Authentication & Registration Specs",
            "html": """
            <h2>1. User Registration Validation Rules</h2>
            <p>To register a new account on the E-Commerce portal, users must satisfy the following guidelines:</p>
            <ul>
                <li><strong>Email format</strong>: Must match standard pattern (e.g. <code>user@domain.com</code>) and be unique.</li>
                <li><strong>Username</strong>: 3 to 20 alphanumeric characters only. No special symbols.</li>
                <li><strong>Age limit</strong>: Must be 18 years or older.</li>
            </ul>
            
            <h2>2. Password Policy</h2>
            <p>Passwords must be verified according to these strict security policies:</p>
            <table border="1">
                <thead>
                    <tr>
                        <th>Rule Category</th>
                        <th>Details</th>
                        <th>Required UI Error Message</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>Length</td>
                        <td>Minimum 8 characters, maximum 128 characters.</td>
                        <td>Password must be at least 8 characters long.</td>
                    </tr>
                    <tr>
                        <td>Complexity</td>
                        <td>Must include: 1 uppercase, 1 lowercase, 1 number, and 1 special character.</td>
                        <td>Password does not meet complexity requirements.</td>
                    </tr>
                </tbody>
            </table>
            
            <h2>3. Account Security</h2>
            <p>If a user enters an incorrect password more than 5 times consecutively, their account must be locked for 15 minutes. The user must receive an email notification.</p>
            """
        },
        {
            "title": "Billing & Store Credit Policies",
            "html": """
            <h2>1. Coupon Code Validation</h2>
            <p>Coupons applied at checkout must meet these conditions:</p>
            <ul>
                <li><strong>Case-Sensitivity</strong>: Coupon codes are case-insensitive (e.g. <code>SAVE10</code> equals <code>save10</code>). Code must be normalized to uppercase before calling validation API.</li>
                <li><strong>Expiration</strong>: Expired or inactive coupons must return error: <code>"This coupon is invalid or expired"</code>.</li>
                <li><strong>Limit</strong>: Coupon discount cannot exceed 50% of the total cart subtotal.</li>
            </ul>
            
            <h2>2. Store Credit Wallet</h2>
            <p>Customers can use their wallet store credit to pay for orders:</p>
            <ul>
                <li>Store credit balance is loaded dynamically from the user's wallet table.</li>
                <li>Store credit can be combined with credit cards to pay the remaining balance.</li>
                <li>Store credit <strong>cannot</strong> be combined with promotional coupon codes on the same checkout.</li>
            </ul>
            """
        },
        {
            "title": "Shipping Options & Cost Calculations",
            "html": """
            <h2>1. Delivery Methods</h2>
            <p>The checkout system supports three shipping speeds. Costs are calculated dynamically based on package weight:</p>
            <table border="1">
                <thead>
                    <tr>
                        <th>Shipping Method</th>
                        <th>Cost Calculation</th>
                        <th>Delivery Timeframe</th>
                        <th>Free Shipping Threshold</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>Standard</td>
                        <td>Flat $5.99</td>
                        <td>3-5 business days</td>
                        <td>Free for orders over $50</td>
                    </tr>
                    <tr>
                        <td>Express</td>
                        <td>Flat $14.99 + $1.00/lb</td>
                        <td>1-2 business days</td>
                        <td>N/A</td>
                    </tr>
                    <tr>
                        <td>Overnight</td>
                        <td>Flat $29.99 + $2.00/lb</td>
                        <td>Next business day</td>
                        <td>N/A</td>
                    </tr>
                </tbody>
            </table>
            
            <h2>2. Address Validation</h2>
            <p>All shipping addresses must require street, city, state, country, and zip code. Zip code formats must be validated against the selected country format.</p>
            """
        }
    ]
    
    for page in pages:
        create_confluence_page(page["title"], page["html"])

if __name__ == "__main__":
    main()
