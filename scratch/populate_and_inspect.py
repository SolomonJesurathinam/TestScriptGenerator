import sys
import sqlite3
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend.document_parser import parse_file
from backend.vector_db import upsert_document, get_collection

def main():
    docx_path = Path(__file__).resolve().parent.parent / "docs" / "user_auth_workflow.docx"
    doc_id = docx_path.name
    text = parse_file(docx_path)
    
    print("Populating ChromaDB with user_auth_workflow.docx...")
    upsert_document(
        doc_id=doc_id,
        text=text,
        source_type="file",
        title="User Authentication Workflow Specs"
    )
    
    db_path = Path(__file__).resolve().parent.parent / "chroma_db" / "chroma.sqlite3"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("\n" + "="*60)
    print("INSPECTING CHROMADB SQLITE TABLES AFTER INGESTION")
    print("="*60)
    
    # 1. Inspect 'collections'
    cursor.execute("SELECT id, name, dimension FROM collections;")
    col = cursor.fetchone()
    print(f"\n--- Collections Table ---")
    print(f"Collection ID: {col[0]}, Name: {col[1]}, Dimension: {col[2]}")
    
    # 2. Inspect 'embedding_metadata' (Note: In Chroma v0.4+, metadata is stored in embedding_metadata table)
    print(f"\n--- Embedding Metadata Table (sample rows) ---")
    cursor.execute("SELECT id, key, string_value, int_value FROM embedding_metadata LIMIT 15;")
    rows = cursor.fetchall()
    for row in rows:
        print(f"ID Reference: {row[0]} | Key: {row[1]:<15} | String Val: {row[2]} | Int Val: {row[3]}")
        
    # 3. Inspect 'embeddings'
    print(f"\n--- Embeddings Table (sample rows) ---")
    cursor.execute("SELECT id, embedding_id, seq_id FROM embeddings LIMIT 5;")
    rows = cursor.fetchall()
    for row in rows:
        print(f"ID: {row[0]} | Embedding ID (User Key): {row[1]} | Seq ID: {row[2]}")

    conn.close()

if __name__ == "__main__":
    main()
