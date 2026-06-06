import sys
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend.document_parser import parse_file
from backend.vector_db import upsert_document, query_top_k, delete_document, get_collection

def main():
    print("=== Vector DB Module Test Runner ===")
    
    # 1. Inspect initial database size
    collection = get_collection()
    initial_count = collection.count()
    print(f"Initial DB collection count: {initial_count}")
    
    # 2. Parse a test document
    docx_path = Path(__file__).resolve().parent.parent / "docs" / "user_auth_workflow.docx"
    doc_id = docx_path.name
    print(f"\n1. Parsing local document: {docx_path.name}...")
    
    if not docx_path.exists():
        print(f"Error: {docx_path} does not exist. Ensure the docs folder has user_auth_workflow.docx.")
        return
        
    text = parse_file(docx_path)
    print(f"Extracted {len(text)} characters.")
    
    # 3. Store document in Vector DB (First time)
    print(f"\n2. Inserting document '{doc_id}' into Vector DB (First Ingestion)...")
    updated = upsert_document(
        doc_id=doc_id,
        text=text,
        source_type="file",
        title="User Authentication Workflow Specs"
    )
    print(f"Update performed: {updated}")
    print(f"DB count after insertion: {collection.count()}")
    
    # 4. Ingest again (should skip because hash matches)
    print(f"\n3. Ingesting the same document '{doc_id}' again (Second Ingestion)...")
    updated_again = upsert_document(
        doc_id=doc_id,
        text=text,
        source_type="file",
        title="User Authentication Workflow Specs"
    )
    print(f"Update performed (should be False): {updated_again}")
    print(f"DB count (should be unchanged): {collection.count()}")
    
    # 5. Query the database semantically
    query = "What happens if a user inputs the wrong password too many times?"
    print(f"\n4. Querying database semantically for: '{query}'...")
    results = query_top_k(query, k=2)
    
    print(f"\nQuery Results (Top 2 matches):")
    for i, res in enumerate(results):
        print(f"\nResult {i+1} [Score: {res['score']}, Distance: {res['distance']}]")
        print(f"Source ID: {res['metadata']['doc_id']}")
        print(f"Title: {res['metadata']['title']}")
        print(f"Chunk Index: {res['metadata']['chunk_index']} of {res['metadata']['total_chunks']}")
        print(f"Content:\n{res['text']}")
        print("-" * 50)
        
    # 6. Delete the document
    print(f"\n5. Cleaning up: deleting document '{doc_id}'...")
    delete_document(doc_id)
    print(f"DB count after deletion (should return to initial count): {collection.count()}")
    
    # 7. Query again to verify it is gone
    print(f"\n6. Querying database again after deletion...")
    results_after = query_top_k(query, k=2)
    print(f"Results returned (should be 0 or unrelated): {len(results_after)}")

if __name__ == "__main__":
    main()
