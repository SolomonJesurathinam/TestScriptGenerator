import sys
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend.document_parser import parse_file
from backend.vector_db import upsert_document
from backend.graph_db import upsert_document_to_graph
from backend.ranking import retrieve_relevant_context

def main():
    print("=== Hybrid RAG Ranking Module Test Runner ===")
    
    docs_to_index = [
        ("user_auth_workflow.docx", "file", "User Authentication Workflow Specs"),
        ("pci_compliance_guidelines.md", "file", "PCI Compliance Guidelines"),
        ("store_credit_rules.txt", "file", "Store Credit Rules")
    ]
    
    docs_dir = Path(__file__).resolve().parent.parent / "docs"
    
    # 1. Index all test documents in Vector DB and Graph DB
    print("\n1. Indexing test documents in Vector and Graph DBs...")
    for filename, source_type, title in docs_to_index:
        filepath = docs_dir / filename
        if not filepath.exists():
            print(f"Warning: {filepath} not found. Skipping...")
            continue
            
        print(f"\nProcessing: {filename}...")
        text = parse_file(filepath)
        
        # Upsert in Vector DB
        updated_vector = upsert_document(filename, text, source_type, title)
        # Upsert in Graph DB
        updated_graph = upsert_document_to_graph(filename, text, source_type, title)
        print(f"Vector DB updated: {updated_vector} | Graph DB updated: {updated_graph}")
        
    # 2. Run Hybrid Search Query
    query = "What are the rules for password length and complexity?"
    print(f"\n2. Running Hybrid Retrieve for query: '{query}'...")
    results = retrieve_relevant_context(query, top_n=3)
    
    print("\n=== Hybrid Context Retrieval Results ===")
    for i, res in enumerate(results):
        print(f"\nRank {i+1} [RRF Score: {res['rrf_score']}]")
        print(f"Chunk ID: {res['chunk_id']}")
        print(f"Document Title: {res['metadata']['title']}")
        print(f"Content Preview:\n{res['text'][:300]}...")
        print("-" * 50)

    # 3. Run another Query to see semantic diff
    query_2 = "PCI compliance security requirements for credit card data"
    print(f"\n3. Running Hybrid Retrieve for query: '{query_2}'...")
    results_2 = retrieve_relevant_context(query_2, top_n=3)
    
    print("\n=== Hybrid Context Retrieval Results (Query 2) ===")
    for i, res in enumerate(results_2):
        print(f"\nRank {i+1} [RRF Score: {res['rrf_score']}]")
        print(f"Chunk ID: {res['chunk_id']}")
        print(f"Document Title: {res['metadata']['title']}")
        print(f"Content Preview:\n{res['text'][:300]}...")
        print("-" * 50)

if __name__ == "__main__":
    main()
