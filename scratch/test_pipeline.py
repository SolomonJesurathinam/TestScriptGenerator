import sys
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend.indexer import sync_local_docs_folder
from backend.ranking import retrieve_relevant_context

def main():
    print("--- Running Local Docs Sync ---")
    summary = sync_local_docs_folder()
    print("Sync Summary:", summary)
    
    print("\n--- Querying Relevant Context for 'login' ---")
    results = retrieve_relevant_context("login to solomon portal", top_n=2, top_n_test_cases=2)
    
    print(f"Retrieved {len(results)} chunks:")
    for idx, chunk in enumerate(results):
        meta = chunk["metadata"]
        category = chunk.get("category", "N/A")
        print(f"\n#{idx+1} [Category: {category}] [Doc: {meta.get('doc_id')}] (RRF Score: {chunk.get('rrf_score')})")
        print("Text Preview:", chunk["text"][:250].replace("\n", " | "))

if __name__ == "__main__":
    main()
