import os
import docx
from pathlib import Path

def create_sample_docx():
    doc = docx.Document()
    
    # Add Title
    doc.add_heading('User Authentication Process and Workflow Specs', level=0)
    
    # Add Introduction
    doc.add_heading('1. Overview', level=1)
    doc.add_paragraph(
        "This document describes the specifications and rules for the user authentication system. "
        "All login flows and manual QA validations must follow these parameters."
    )
    
    # Add Password Policy Section
    doc.add_heading('2. Password Validation Rules', level=1)
    doc.add_paragraph("The signup validation rules are detailed in the table below:")
    
    # Add Table
    table = doc.add_table(rows=1, cols=3)
    table.style = 'Light Shading Accent 1'
    
    # Header cells
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'Field Name'
    hdr_cells[1].text = 'Rule Details'
    hdr_cells[2].text = 'Expected UI Error Message'
    
    # Row 1
    row_cells = table.add_row().cells
    row_cells[0].text = 'Email'
    row_cells[1].text = 'Must be unique and match standard email syntax.'
    row_cells[2].text = 'Please enter a valid email address.'
    
    # Row 2
    row_cells = table.add_row().cells
    row_cells[0].text = 'Password Length'
    row_cells[1].text = 'Minimum 8 characters, maximum 128 characters.'
    row_cells[2].text = 'Password must be at least 8 characters long.'
    
    # Row 3
    row_cells = table.add_row().cells
    row_cells[0].text = 'Password Complexity'
    row_cells[1].text = 'Must contain at least 1 uppercase, 1 lowercase, 1 number, and 1 special character.'
    row_cells[2].text = 'Password does not meet complexity requirements.'
    
    # Add Security Warning Section
    doc.add_heading('3. Security Requirements', level=1)
    doc.add_paragraph(
        "Important: If a user enters an incorrect password more than 5 times consecutively, "
        "their account must be locked for 15 minutes. The user must receive an email notification."
    )
    
    # Save the document
    out_dir = Path(__file__).resolve().parent.parent / "docs"
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / "user_auth_workflow.docx"
    doc.save(out_path)
    print(f"Sample DOCX created at: {out_path}")

if __name__ == "__main__":
    create_sample_docx()
