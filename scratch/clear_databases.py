import sys
import json
from pathlib import Path
import networkx as nx

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend.vector_db import get_collection
from backend.graph_db import save_graph
from config import SYNC_STATE_PATH

def clear_databases():
    print("--- Clearing Chroma Vector DB ---")
    try:
        collection = get_collection()
        all_ids = collection.get().get("ids", [])
        if all_ids:
            collection.delete(ids=all_ids)
            print(f"Successfully deleted {len(all_ids)} vectors from Chroma DB.")
        else:
            print("Chroma DB was already empty.")
    except Exception as e:
        print(f"Error clearing Chroma DB: {e}")

    print("\n--- Clearing Graph DB (graph.json) ---")
    try:
        empty_graph = nx.DiGraph()
        save_graph(empty_graph)
        print("Successfully reset Graph DB to an empty graph.")
    except Exception as e:
        print(f"Error resetting Graph DB: {e}")

    print("\n--- Resetting Sync State ---")
    try:
        SYNC_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(SYNC_STATE_PATH, "w", encoding="utf-8") as f:
            json.dump({}, f, indent=2)
        print("Successfully reset sync_state.json to {}")
    except Exception as e:
        print(f"Error resetting sync state file: {e}")

if __name__ == "__main__":
    clear_databases()
