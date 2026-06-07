import sys
import json
from pathlib import Path
from pypdf import PdfReader
import docx

def format_aom_tree(node: dict, indent: int = 0) -> str:
    """Recursively formats an Accessibility Object Model (AOM) node into a clean textual outline."""
    if not isinstance(node, dict):
        return str(node)
        
    role = node.get("role", "unknown")
    name = node.get("name", "")
    description = node.get("description", "")
    required = node.get("required", False)
    disabled = node.get("disabled", False)
    
    # Build attribute strings
    attrs = []
    if required:
        attrs.append("required")
    if disabled:
        attrs.append("disabled")
    if description:
        attrs.append(f"description: {description}")
        
    attr_str = f" ({', '.join(attrs)})" if attrs else ""
    name_str = f' "{name}"' if name else ""
    
    lines = [f"{'  ' * indent}[{role}]{name_str}{attr_str}"]
    
    # Process children nodes
    children = node.get("children", [])
    if isinstance(children, list):
        for child in children:
            if isinstance(child, dict):
                lines.append(format_aom_tree(child, indent + 1))
                
    return "\n".join(lines)

def load_json_or_aom(file_path: Path) -> str:
    """Loads a JSON file. If it contains AOM structure, formats it as text. Else, pretty prints."""
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        data = json.load(f)
        
    # Check if the structure is an AOM tree
    if isinstance(data, dict) and ("role" in data or "children" in data):
        return format_aom_tree(data)
    elif isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict) and "role" in data[0]:
        return "\n".join(format_aom_tree(node) for node in data)
    else:
        # Fallback to standard pretty print for generic JSON data
        return json.dumps(data, indent=2)

def parse_file(file_path: Path | str) -> str:
    """Extracts clean text content from TXT, MD, PDF, DOCX, and JSON/AOM files."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
        
    ext = path.suffix.lower()
    
    if ext in [".txt", ".md"]:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
            
    elif ext == ".pdf":
        reader = PdfReader(path)
        text_parts = []
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
        return "\n".join(text_parts)
        
    elif ext == ".docx":
        doc = docx.Document(path)
        text_parts = []
        
        # Read paragraphs
        for para in doc.paragraphs:
            if para.text.strip():
                text_parts.append(para.text)
                
        # Read tables (cell contents separated by '|')
        for table in doc.tables:
            for row in table.rows:
                row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                # Remove consecutive duplicates which occur in merged cells
                cleaned_row = []
                for cell in row_text:
                    if not cleaned_row or cleaned_row[-1] != cell:
                        cleaned_row.append(cell)
                if cleaned_row:
                    text_parts.append(" | ".join(cleaned_row))
                    
        return "\n".join(text_parts)
        
    elif ext in [".json", ".aom"]:
        return load_json_or_aom(path)
        
    elif ext in [".xlsx", ".xls"]:
        try:
            import pandas as pd
            xl = pd.ExcelFile(path)
            sheets_text = []
            for sheet_name in xl.sheet_names:
                df = xl.parse(sheet_name)
                if df.empty:
                    continue
                sheets_text.append(f"## Sheet: {sheet_name}\n")
                
                # Fill NaN with empty string and convert to string
                df_filled = df.fillna("").astype(str)
                
                headers = list(df_filled.columns)
                # Avoid empty columns headers
                headers = [h if not h.startswith("Unnamed:") else "" for h in headers]
                
                header_row = "| " + " | ".join(headers) + " |"
                sep_row = "| " + " | ".join(["---"] * len(headers)) + " |"
                sheets_text.append(header_row)
                sheets_text.append(sep_row)
                
                for _, row in df_filled.iterrows():
                    row_vals = [val.strip().replace("\n", "<br>") for val in row.values]
                    sheets_text.append("| " + " | ".join(row_vals) + " |")
                sheets_text.append("")
                
            return "\n".join(sheets_text)
        except Exception as e:
            raise ValueError(f"Failed to parse Excel file {path.name}: {e}")
            
    else:
        raise ValueError(f"Unsupported file format: {ext}")

if __name__ == "__main__":
    # Test script to run parser from command line
    if len(sys.argv) < 2:
        print("Usage: python document_parser.py <path_to_file>")
        sys.exit(1)
        
    test_path = Path(sys.argv[1])
    try:
        extracted_text = parse_file(test_path)
        print("--- Extracted Text Preview ---")
        # Print the first 1000 characters
        print(extracted_text[:1000])
        if len(extracted_text) > 1000:
            print("... [Truncated]")
        print("------------------------------")
        print(f"Total characters: {len(extracted_text)}")
    except Exception as e:
        print(f"Error parsing file: {e}")
        sys.exit(1)
