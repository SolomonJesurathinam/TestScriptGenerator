import os
import pandas as pd
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
APPROVED_DIR = BASE_DIR / "docs" / "approved_test_cases"
APPROVED_DIR.mkdir(parents=True, exist_ok=True)

excel_path = APPROVED_DIR / "login_style_guide.xlsx"

# Create dataframe
data = {
    "Test Case ID": ["TC_LGN_001", "TC_LGN_002"],
    "Test Type": ["Happy Path", "Negative"],
    "Scenario Name": ["Successful login with valid credentials", "Login fails with empty password"],
    "Pre-conditions": ["User is on the Solomon Portal login page.", "User is on the Solomon Portal login page."],
    "Test Steps": [
        "1. Enter valid email in username field.\n2. Enter valid password.\n3. Click on the 'Login to portal' button.",
        "1. Enter valid email in username field.\n2. Leave password field blank.\n3. Click on the 'Login to portal' button."
    ],
    "Expected Result / UI Error Message": [
        "User is redirected to the dashboard page.",
        "System displays error: 'Password cannot be blank' and user remains on login page."
    ]
}

df = pd.DataFrame(data)

# Save to Excel
with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
    df.to_excel(writer, sheet_name="Login Scenarios", index=False)

print(f"Sample Excel style guide created successfully at: {excel_path}")
