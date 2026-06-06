import os
import sys
from pathlib import Path

# Add project root to sys.path so we can import backend
sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend.document_parser import parse_file

def main():
    docs_dir = Path(__file__).resolve().parent.parent / "docs"
    if not docs_dir.exists():
        print(f"Error: docs folder not found at {docs_dir}")
        return
        
    print(f"Scanning '{docs_dir.resolve()}' for project files...\n")
    
    files = sorted(list(docs_dir.iterdir()))
    for f in files:
        if f.is_file():
            print(f"\n==================================================")
            print(f" FILE: {f.name} (Size: {f.stat().st_size} bytes)")
            print(f"==================================================")
            try:
                text = parse_file(f)
                # Show first 5 lines of parsed output
                lines = text.split("\n")
                preview_lines = lines[:8]
                print("\n".join(preview_lines))
                if len(lines) > 8:
                    print("... [Truncated]")
                print(f"--> Success! Extracted {len(text)} characters.")
            except Exception as e:
                print(f"--> Failed to parse: {e}")

if __name__ == "__main__":
    main()
