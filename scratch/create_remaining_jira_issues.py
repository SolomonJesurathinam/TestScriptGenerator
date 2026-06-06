import requests
from requests.auth import HTTPBasicAuth
import json

JIRA_URL = "https://soloyolo.atlassian.net"
EMAIL = "solomon258@gmail.com"
TOKEN = "ATATT3xFfGF0x_rWktsHYq9kinD7OpJ4i0-wUFRj4-QiuPtMkXtSsabpzOMo-w5JQeN7j6D2gWINZ2lKBud6dyEsyTvBWAABzWIluqRLeBi47UVOKUV6gSdvj-jr-iV0XFMfDJFPwn3CpqkNfPD5ArwvAC_wYAMtUDeqtNn3945XphYx109Qha4=6238995D"
PROJECT_KEY = "KAN"

auth = HTTPBasicAuth(EMAIL, TOKEN)
headers = {
    "Accept": "application/json",
    "Content-Type": "application/json"
}

def create_issue(fields):
    url = f"{JIRA_URL}/rest/api/3/issue"
    payload = {"fields": fields}
    response = requests.post(url, auth=auth, headers=headers, data=json.dumps(payload))
    if response.status_code == 201:
        issue = response.json()
        print(f"Created issue {issue.get('key')}: {fields['summary']}")
        return issue.get('key')
    else:
        print(f"Error creating '{fields['summary']}': {response.text}")
        return None

def main():
    stories = [
        {
            "summary": "Shopping Cart Item Management",
            "labels": ["sprint-1", "cart"],
            "description": "As a shopper, I want to add, update quantity, and remove items in my cart so that I can control my purchase details.\n\nAcceptance Criteria:\n1. Users can add products to cart from search and product detail pages.\n2. Cart icon displays correct count of total items dynamically.\n3. In-cart controls allow increasing/decreasing quantity (max 99 per item).\n4. Removing an item removes it from the display and updates the subtotal immediately.\n5. If product inventory is low, show warning: 'Only X items left in stock'."
        },
        {
            "summary": "Apply Wallet Store Credit",
            "labels": ["sprint-1", "billing"],
            "description": "As a customer with store credit, I want to apply my balance to my order total so that I can pay less out of pocket.\n\nAcceptance Criteria:\n1. If user has store credit, show balance and option to apply it at checkout.\n2. Store credit can be used partially if it exceeds order total.\n3. Store credit can be combined with credit cards but NOT with other promotional coupon codes."
        },
        {
            "summary": "Shipping Address Validation at Checkout",
            "labels": ["sprint-1", "shipping"],
            "description": "As a customer checking out, I want to input my shipping address and have it validated to prevent shipping errors.\n\nAcceptance Criteria:\n1. Address form must require: Street, City, State, Country, and ZIP Code.\n2. Country must be selected from a dropdown.\n3. ZIP code must be validated numerically and match standard formatting for the selected country (e.g. 5 digits for USA, 6 alphanumeric for Canada).\n4. Display error message for unrecognized addresses."
        },
        {
            "summary": "Select Delivery Method & Calculate Shipping Costs",
            "labels": ["sprint-2", "shipping"],
            "description": "As a customer checking out, I want to choose my shipping speed and see delivery estimates and costs.\n\nAcceptance Criteria:\n1. Support three shipping speeds: Standard (3-5 days), Express (1-2 days), and Overnight (Next day).\n2. Calculate shipping cost dynamically based on total weight and selected speed.\n3. Offer Free Standard Shipping for orders over $50."
        },
        {
            "summary": "Guest User Checkout Flow",
            "labels": ["sprint-2", "checkout"],
            "description": "As an unregistered guest shopper, I want to complete checkout without creating an account so that my checkout is faster.\n\nAcceptance Criteria:\n1. Provide a 'Checkout as Guest' option on the login gate.\n2. Collect guest email and shipping details.\n3. Show an option at the order confirmation page: 'Create an account with these details' to convert guest to registered user."
        },
        {
            "summary": "Save Credit Card for Future Purchases",
            "labels": ["sprint-2", "payment"],
            "description": "As a returning customer, I want to securely save my credit card details so that I don't have to re-enter them next time.\n\nAcceptance Criteria:\n1. Show checkbox: 'Save card for future purchases' in checkout.\n2. Card details must never be stored in plain text locally; must tokenized through payment gateway.\n3. Display saved cards as masked options (e.g. Visa ending in *1234) on subsequent checkouts."
        },
        {
            "summary": "Order Tracking & Status Page",
            "labels": ["sprint-2", "notifications"],
            "description": "As a customer, I want to track my order shipment status so that I know when it will arrive.\n\nAcceptance Criteria:\n1. Order history page must display active shipments.\n2. Status states: Ordered ➔ Processing ➔ Shipped ➔ Out for Delivery ➔ Delivered.\n3. Display carrier tracking link (FedEx/UPS/DHL) once order status changes to 'Shipped'."
        },
        {
            "summary": "Product Catalog Search & Filters",
            "labels": ["backlog", "search"],
            "description": "As a user, I want to search and filter products by category, price, and rating so that I can find what I want quickly.\n\nAcceptance Criteria:\n1. Search input must match product titles, tags, and descriptions.\n2. Support filters: Category, Price Range, and Rating (1-5 stars).\n3. Allow sorting by: Relevance, Price (Low to High), and Avg. Customer Review."
        },
        {
            "summary": "Submit Customer Review & Rating",
            "labels": ["backlog", "reviews"],
            "description": "As a customer who purchased an item, I want to leave a review and a star rating so that other buyers have feedback.\n\nAcceptance Criteria:\n1. Only verified purchasers are permitted to submit a review for an item.\n2. Review must contain a star rating (1-5 stars) and optional text comment (max 1000 characters).\n3. Allow uploading up to 3 photos of the product."
        },
        {
            "summary": "Initiate Return & Refund Flow",
            "labels": ["backlog", "returns"],
            "description": "As a customer dissatisfied with my purchase, I want to request a return and refund online within the eligible window.\n\nAcceptance Criteria:\n1. Eligible return window is 30 days from delivery date.\n2. User selects return reason (e.g. damaged, wrong size, changed mind).\n3. Generate a pre-paid shipping label for printing.\n4. Process refund back to original payment method once item is marked as received by warehouse."
        }
    ]

    for story in stories:
        fields = {
            "project": {"key": PROJECT_KEY},
            "summary": story["summary"],
            "issuetype": {"name": "Story"},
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
        create_issue(fields)

if __name__ == "__main__":
    main()
