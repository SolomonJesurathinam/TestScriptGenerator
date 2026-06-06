import sys
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend.indexer import sync_local_docs_folder, sync_jira_tickets, load_sync_state
from backend.vector_db import get_collection
import backend.graph_db as gdb

def main():
    print("=== Ingestion Coordinator Pipeline Test ===")
    
    # 1. Reset Sync State for test consistency
    state_file = Path(__file__).resolve().parent.parent / "graph_db" / "sync_state.json"
    if state_file.exists():
        try:
            state_file.unlink()
            print("Reset sync_state.json for clean test run.")
        except Exception as e:
            print(f"Error resetting sync state file: {e}")

    # 2. Inspect initial DB sizes
    chroma_col = get_collection()
    initial_chroma_count = chroma_col.count()
    graph_initial = gdb.load_graph()
    initial_graph_nodes = len(graph_initial.nodes())
    print(f"\nInitial State:")
    print(f" - ChromaDB Count: {initial_chroma_count}")
    print(f" - GraphDB Nodes: {initial_graph_nodes}")

    # 3. Sync local docs folder (All 12 files in docs/)
    print("\n--- Running docs folder sync (All local guidelines) ---")
    docs_summary = sync_local_docs_folder()
    
    # 4. Sync Jira Issues
    print("\n--- Running Jira Issues Sync ---")
    jira_summary = sync_jira_tickets()
    
    # Verify DB counts after first load
    chroma_count_mid = chroma_col.count()
    graph_mid = gdb.load_graph()
    graph_nodes_mid = len(graph_mid.nodes())
    print(f"\nDB State after First Sync:")
    print(f" - ChromaDB Count: {chroma_count_mid} (should be populated with all doc chunks + Jira tickets)")
    print(f" - GraphDB Nodes: {graph_nodes_mid}")

    # 5. Run Incremental Sync (Should skip indexing because hashes match, and append update time to JQL)
    print("\n--- Running Incremental Sync (Second Sync) ---")
    print("This should use the last sync time filter in the JQL and skip unchanged files/tickets.")
    
    docs_summary_inc = sync_local_docs_folder()
    jira_summary_inc = sync_jira_tickets()
    
    print("\nIncremental Sync Result Statistics:")
    print(f" - Local Docs Sync: {docs_summary_inc}")
    print(f" - Jira Sync: {jira_summary_inc}")
    
    # 6. Verify final DB sizes
    chroma_count_final = chroma_col.count()
    graph_final = gdb.load_graph()
    graph_nodes_final = len(graph_final.nodes())
    print(f"\nFinal State (should be unchanged from mid state):")
    print(f" - ChromaDB Count: {chroma_count_final}")
    print(f" - GraphDB Nodes: {graph_nodes_final}")
    print(f" - Sync State Time: {load_sync_state().get('last_jira_sync_time')}")

if __name__ == "__main__":
    main()
