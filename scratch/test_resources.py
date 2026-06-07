import sys
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend.indexer import get_synced_resources

def main():
    print("--- Fetching Synced Resources ---")
    resources = get_synced_resources()
    
    print("\n--- Jira Tickets ---")
    for r in resources.get("jira", [])[:2]:
        print(f"Key: {r.get('key')}, Timestamp: {r.get('timestamp')}, Chunks: {r.get('chunks')}")
        
    print("\n--- Local Files ---")
    for r in resources.get("file", [])[:3]:
        print(f"Filename: {r.get('filename')}, Type: {r.get('type')}, Timestamp: {r.get('timestamp')}, Chunks: {r.get('chunks')}")
        
    print("\n--- Confluence Pages ---")
    for r in resources.get("confluence", [])[:2]:
        print(f"ID: {r.get('id')}, Timestamp: {r.get('timestamp')}, Chunks: {r.get('chunks')}")

if __name__ == "__main__":
    main()
