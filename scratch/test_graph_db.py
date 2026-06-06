import sys
import json
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend.document_parser import parse_file
from backend.graph_db import upsert_document_to_graph, query_pagerank, load_graph, save_graph, delete_document

def main():
    print("=== Graph DB Module Test Runner ===")
    
    # 1. Reset / inspect initial graph
    g_initial = load_graph()
    print(f"Initial Graph DB size: {len(g_initial.nodes())} nodes, {len(g_initial.edges())} edges.")
    
    # 2. Parse a test document
    docx_path = Path(__file__).resolve().parent.parent / "docs" / "user_auth_workflow.docx"
    doc_id = docx_path.name
    print(f"\n1. Parsing local document: {docx_path.name}...")
    
    if not docx_path.exists():
        print(f"Error: {docx_path} does not exist.")
        return
        
    text = parse_file(docx_path)
    print(f"Extracted {len(text)} characters.")
    
    # 3. Store document in Graph DB (First time - calls OpenRouter)
    print(f"\n2. Ingesting document '{doc_id}' into Graph DB (First Ingestion)...")
    updated = upsert_document_to_graph(
        doc_id=doc_id,
        text=text,
        source_type="file",
        title="User Authentication Workflow Specs"
    )
    print(f"Update performed: {updated}")
    
    # Reload to verify
    g_after = load_graph()
    print(f"Graph DB size after ingestion: {len(g_after.nodes())} nodes, {len(g_after.edges())} edges.")
    
    # 4. Ingest again (should skip because hash matches)
    print(f"\n3. Ingesting the same document '{doc_id}' again (Second Ingestion)...")
    updated_again = upsert_document_to_graph(
        doc_id=doc_id,
        text=text,
        source_type="file",
        title="User Authentication Workflow Specs"
    )
    print(f"Update performed (should be False): {updated_again}")
    
    # 5. Inspect Graph Nodes and Edges
    print("\n--- Inspecting extracted Nodes ---")
    for node, data in g_after.nodes(data=True):
        print(f"Node: {node:<35} | Type: {data.get('type'):<10} | Attributes: {list(data.keys())}")
        
    print("\n--- Inspecting extracted Edges (Relationships) ---")
    for u, v, data in g_after.edges(data=True):
        print(f"Edge: {u} -> {v} | Relation: {data.get('relation')}")

    # 6. Run PageRank Query
    seed = f"{doc_id}_chunk_0"
    print(f"\n4. Running Personalized PageRank (Seed Node: {seed})...")
    pagerank_results = query_pagerank([seed], top_n=10)
    print("\nPageRank Results (Top 10):")
    for res in pagerank_results:
        node_type = res['attributes'].get('type', 'Unknown')
        print(f" - Node: {res['node_id']:<30} | Score: {res['score']:.4f} | Type: {node_type}")
        
    # 7. Clean up graph and check (Commented out so graph.json remains populated for inspection)
    # print(f"\n5. Cleaning up: deleting document '{doc_id}' from graph...")
    # g_clean = load_graph()
    # g_clean = delete_document(g_clean, doc_id)
    # save_graph(g_clean)
    
    # g_final = load_graph()
    # print(f"Final Graph size after deletion (should be empty if initial was empty): {len(g_final.nodes())} nodes, {len(g_final.edges())} edges.")

if __name__ == "__main__":
    main()
