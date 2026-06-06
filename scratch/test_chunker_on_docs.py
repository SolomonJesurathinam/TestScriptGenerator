import os
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend.document_parser import parse_file
from backend.text_chunker import chunk_content

def main():
    docx_path = Path(__file__).resolve().parent.parent / "docs" / "user_auth_workflow.docx"
    print(f"Loading and parsing {docx_path.name}...")
    
    text = parse_file(docx_path)
    print(f"Extracted {len(text)} characters. Running text chunker...")
    
    # Chunk size 300, overlap 60
    chunks = chunk_content(text, "guideline", chunk_size=300, chunk_overlap=60)
    
    print(f"\nGenerated {len(chunks)} chunks:")
    for i, chunk in enumerate(chunks):
        print(f"\n[Chunk {i+1} - Size: {len(chunk)} characters]")
        print(chunk)
        print("-" * 50)

if __name__ == "__main__":
    main()
