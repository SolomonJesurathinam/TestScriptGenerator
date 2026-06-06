import os
import json
import docx
from pathlib import Path

def main():
    docs_dir = Path(__file__).resolve().parent.parent / "docs"
    docs_dir.mkdir(exist_ok=True)
    
    # 1. docs/shopping_cart_rules.md
    sc_content = """# Shopping Cart Item Management Guidelines

## Inventory and Item Limits
* Max quantity per item is **99**.
* If inventory is less than what user requests, display error: `"Only X items left in stock"`.
* Subtotal must dynamically update on the page instantly when quantities change.

## Item Add/Removal
* Adding a product already in cart increments its quantity (subject to max limit).
* Removing an item must prompt confirmation if cart total is over $100.
* Display shipping badge: `"You are $X away from Free Shipping!"` when subtotal is under $50.
"""
    with open(docs_dir / "shopping_cart_rules.md", "w", encoding="utf-8") as f:
        f.write(sc_content)
        
    # 2. docs/store_credit_rules.txt
    credit_content = """Store Credit Usage Policies

1. Balance Check:
Store credit must be loaded dynamically from the user's wallet table.

2. Combination and Exclusions:
- Store credit CAN be combined with Credit Cards or Debit Cards to pay order balance.
- Store credit CANNOT be combined with any coupon codes or promotional discounts.

3. Calculation rules:
- If Order Total <= Store Credit: Order Balance = $0, Store Credit Balance = Store Credit - Order Total.
- If Order Total > Store Credit: Order Balance = Order Total - Store Credit, Store Credit Balance = $0.
"""
    with open(docs_dir / "store_credit_rules.txt", "w", encoding="utf-8") as f:
        f.write(credit_content)
        
    # 3. docs/shipping_address_page.aom
    addr_aom = {
        "role": "page",
        "name": "Shipping Address",
        "children": [
            {"role": "textbox", "name": "Full Name", "required": True},
            {"role": "textbox", "name": "Street Address", "required": True},
            {"role": "textbox", "name": "City", "required": True},
            {"role": "combobox", "name": "Country", "description": "Select country", "required": True},
            {"role": "textbox", "name": "State/Province", "required": False},
            {"role": "textbox", "name": "ZIP/Postal Code", "description": "Numeric or Alphanumeric ZIP", "required": True},
            {"role": "button", "name": "Submit Address", "disabled": False}
        ]
    }
    with open(docs_dir / "shipping_address_page.aom", "w", encoding="utf-8") as f:
        json.dump(addr_aom, f, indent=2)
        
    # 4. docs/delivery_shipping_costs.docx
    doc1 = docx.Document()
    doc1.add_heading('Delivery Methods and Shipping Cost Matrix', level=0)
    doc1.add_paragraph("This document details the cost calculations and thresholds for shipping speeds.")
    
    table1 = doc1.add_table(rows=1, cols=4)
    table1.style = 'Light Shading Accent 1'
    hdr = table1.rows[0].cells
    hdr[0].text = 'Method'
    hdr[1].text = 'Cost Calculation'
    hdr[2].text = 'Delivery Timeframe'
    hdr[3].text = 'Free Threshold'
    
    r1 = table1.add_row().cells
    r1[0].text = 'Standard'
    r1[1].text = 'Flat $5.99'
    r1[2].text = '3-5 business days'
    r1[3].text = 'Free for orders over $50'
    
    r2 = table1.add_row().cells
    r2[0].text = 'Express'
    r2[1].text = 'Flat $14.99 + $1.00/lb'
    r2[2].text = '1-2 business days'
    r2[3].text = 'N/A'
    
    r3 = table1.add_row().cells
    r3[0].text = 'Overnight'
    r3[1].text = 'Flat $29.99 + $2.00/lb'
    r3[2].text = 'Next business day'
    r3[3].text = 'N/A'
    
    doc1.save(docs_dir / "delivery_shipping_costs.docx")
    
    # 5. docs/guest_checkout_rules.txt
    guest_content = """Guest Checkout System Requirements

1. Access Gate:
User must have the option to "Checkout as Guest" without creating password.

2. Invoice & Conversion:
- After checkout, send order confirmation to guest email.
- Display a button on the confirmation page: "Save my details for next time" (asks for password).
- If guest converts, load the guest shipping address as their default profile address.
"""
    with open(docs_dir / "guest_checkout_rules.txt", "w", encoding="utf-8") as f:
        f.write(guest_content)
        
    # 6. docs/pci_compliance_guidelines.md
    pci_content = """# Credit Card Security & PCI Guidelines

## Card Tokenization
* The app must never store raw card numbers, CVV, or PINs on the database.
* Card data must be directly posted to Stripe payment gateway.
* Stripe returns a token (`tok_XXXXX`) which is used for transactions.

## Masked Display
* Returning cards must only display the card brand and the last 4 digits (e.g. `Visa ending in 4242`).
* Expiry date must be displayed to help users identify expired cards.
"""
    with open(docs_dir / "pci_compliance_guidelines.md", "w", encoding="utf-8") as f:
        f.write(pci_content)
        
    # 7. docs/order_tracking_page.aom
    track_aom = {
        "role": "page",
        "name": "Order Tracking",
        "children": [
            {"role": "heading", "name": "Order Status Tracking"},
            {"role": "status", "name": "Active shipment tracker"},
            {"role": "text", "name": "Carrier status description"},
            {"role": "link", "name": "Carrier Tracking Link", "description": "External redirect to carrier tracking"},
            {"role": "button", "name": "Contact Customer Support"}
        ]
    }
    with open(docs_dir / "order_tracking_page.aom", "w", encoding="utf-8") as f:
        json.dump(track_aom, f, indent=2)
        
    # 8. docs/search_filter_specs.docx
    doc2 = docx.Document()
    doc2.add_heading('Product Search and Catalog Specifications', level=0)
    doc2.add_paragraph("Requirements for search matching, filters, and sorting.")
    
    table2 = doc2.add_table(rows=1, cols=3)
    table2.style = 'Light Shading Accent 1'
    hdr2 = table2.rows[0].cells
    hdr2[0].text = 'Filter Category'
    hdr2[1].text = 'Filter Controls'
    hdr2[2].text = 'Behavior Description'
    
    r1 = table2.add_row().cells
    r1[0].text = 'Category'
    r1[1].text = 'Checkbox List'
    r1[2].text = 'Limits search results to selected departments (e.g. Electronics, Clothing).'
    
    r2 = table2.add_row().cells
    r2[0].text = 'Price Range'
    r2[1].text = 'Double Slider'
    r2[2].text = 'Filters products between minimum and maximum bounds.'
    
    r3 = table2.add_row().cells
    r3[0].text = 'Customer Rating'
    r3[1].text = 'Star Rating (1-5)'
    r3[2].text = 'Filters products having average rating >= selected star value.'
    
    doc2.save(docs_dir / "search_filter_specs.docx")
    
    # 9. docs/reviews_policy.md
    reviews_content = """# Customer Reviews Policy

## Submission Verification
* Only verified purchasers of a product (where order status is 'Delivered') can write a review.
* Max review text length: **1000 characters**.
* Reviews must contain a star rating of 1 to 5.

## Media Upload
* Users can optionally upload up to **3 images** (JPEG or PNG format, max 5MB per image).
* Media must run through moderation API before displaying publicly.
"""
    with open(docs_dir / "reviews_policy.md", "w", encoding="utf-8") as f:
        f.write(reviews_content)
        
    # 10. docs/refund_policy.docx
    doc3 = docx.Document()
    doc3.add_heading('Product Return and Refund Policies', level=0)
    doc3.add_paragraph("Standard operational guidelines for returns and refunds.")
    
    table3 = doc3.add_table(rows=1, cols=3)
    table3.style = 'Light Shading Accent 1'
    hdr3 = table3.rows[0].cells
    hdr3[0].text = 'Condition Type'
    hdr3[1].text = 'Return Window'
    hdr3[2].text = 'Refund Method'
    
    r1 = table3.add_row().cells
    r1[0].text = 'Standard Return'
    r1[1].text = '30 days from delivery'
    r1[2].text = 'Original Payment Method or Store Credit'
    
    r2 = table3.add_row().cells
    r2[0].text = 'Damaged / Wrong Item'
    r2[1].text = '30 days from delivery'
    r2[2].text = 'Original Payment Method (Free Prepaid Shipping Label)'
    
    r3 = table3.add_row().cells
    r3[0].text = 'Holiday Returns'
    r3[1].text = 'Extended (November 1 - January 15)'
    r3[2].text = 'Original Payment Method or Store Credit'
    
    doc3.save(docs_dir / "refund_policy.docx")
    
    print("All 10 remaining document specifications generated in docs/")

if __name__ == "__main__":
    main()
