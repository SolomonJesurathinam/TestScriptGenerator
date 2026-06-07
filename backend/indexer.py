import sys
import json
from datetime import datetime, timezone
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from config import BASE_DIR, DOCS_DIR, GRAPH_DB_DIR, SYNC_STATE_PATH
from backend.document_parser import parse_file
from backend.vector_db import upsert_document, delete_document, get_collection
import backend.graph_db as gdb

def load_sync_state() -> dict:
    """Loads the sync state dictionary from sync_state.json."""
    path = Path(SYNC_STATE_PATH)
    if path.exists() and path.stat().st_size > 0:
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[Indexer] Warning loading sync state: {e}")
    return {}

def save_sync_state(state: dict):
    """Saves the sync state dictionary to sync_state.json."""
    path = Path(SYNC_STATE_PATH)
    path.parent.mkdir(exist_ok=True)
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"[Indexer] Error saving sync state: {e}")

def index_file(filepath: Path) -> bool:
    """
    Parses a single file, hashes it, and indexes it into both
    Vector DB and Graph DB if it has changed.
    
    Returns:
        bool: True if either DB was updated, False if skipped.
    """
    if not filepath.exists():
        print(f"[Indexer] File not found: {filepath}")
        return False
        
    try:
        relative_path = filepath.relative_to(DOCS_DIR)
        doc_id = str(relative_path).replace("\\", "/")
    except ValueError:
        doc_id = filepath.name

    try:
        text = parse_file(filepath)
        if not text or not text.strip():
            print(f"[Indexer] Skipping empty file: {doc_id}")
            return False
            
        # Get file modification timestamp
        try:
            mtime = filepath.stat().st_mtime
            from datetime import datetime, timezone
            timestamp = datetime.fromtimestamp(mtime, timezone.utc).isoformat()
        except Exception:
            timestamp = None

        print(f"[Indexer] Indexing local file '{doc_id}'...")
        # 1. Index in Vector DB
        updated_vector = upsert_document(
            doc_id=doc_id,
            text=text,
            source_type="file",
            title=doc_id,
            timestamp=timestamp
        )
        
        # 2. Index in Graph DB
        updated_graph = gdb.upsert_document_to_graph(
            doc_id=doc_id,
            text=text,
            source_type="file",
            title=doc_id,
            timestamp=timestamp
        )
        
        return updated_vector or updated_graph
    except Exception as e:
        print(f"[Indexer] Error indexing file '{doc_id}': {e}")
        return False

def sync_local_docs_folder() -> dict:
    """
    Scans the docs folder, indexes new/modified files, and
    removes files from database that are no longer present on disk.
    
    Returns:
        dict: Sync summary statistics.
    """
    docs_dir = Path(DOCS_DIR)
    docs_dir.mkdir(exist_ok=True)
    
    # 1. Scan folder recursively for present files
    present_files = list(docs_dir.rglob("*"))
    present_doc_ids = {str(f.relative_to(docs_dir)).replace("\\", "/") for f in present_files if f.is_file()}
    
    added_or_updated = 0
    skipped = 0
    
    for filepath in present_files:
        if filepath.is_file():
            updated = index_file(filepath)
            if updated:
                added_or_updated += 1
            else:
                skipped += 1
                
    # 2. Identify deleted files that exist in the databases
    # A. Fetch file doc_ids in ChromaDB
    collection = get_collection()
    chroma_files = set()
    try:
        all_chroma = collection.get(where={"source_type": "file"}, include=["metadatas"])
        if all_chroma and all_chroma.get("metadatas"):
            chroma_files = {m["doc_id"] for m in all_chroma["metadatas"]}
    except Exception as e:
        print(f"[Indexer] Error fetching Chroma file list: {e}")
        
    # B. Fetch file doc_ids in GraphDB
    graph = gdb.load_graph()
    graph_files = {node for node, attr in graph.nodes(data=True) if attr.get("type") == "document" and attr.get("source_type") == "file"}
    
    # Combined deleted files candidates
    all_db_files = chroma_files.union(graph_files)
    deleted_files = all_db_files - present_doc_ids
    
    deleted_count = 0
    if deleted_files:
        print(f"[Indexer] Cleaning up deleted files from database: {list(deleted_files)}")
        for doc_id in deleted_files:
            # Delete from Vector DB
            delete_document(doc_id)
            # Delete from Graph DB
            graph = gdb.delete_document(graph, doc_id)
            deleted_count += 1
            
        gdb.save_graph(graph)
        
    summary = {
        "added_or_updated": added_or_updated,
        "skipped": skipped,
        "deleted": deleted_count
    }
    print(f"[Indexer] Docs Folder Sync complete: {summary}")
    return summary

def sync_jira_tickets() -> dict:
    """
    Fetches Jira tickets matching the JQL defined in jira_jql.txt.
    Supports incremental syncing: appends 'updated >= last_sync_time' to JQL if available.
    Indexes issues in both Vector DB and Graph DB.
    
    Returns:
        dict: Sync summary statistics.
    """
    from backend.atlassian_client import fetch_jira_issues
    
    # 1. Read JQL from jira_jql.txt
    jql_path = Path(BASE_DIR) / "jira_jql.txt"
    base_jql = "project = KAN" # Default fallback
    if jql_path.exists():
        try:
            with open(jql_path, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if content:
                    base_jql = content
        except Exception as e:
            print(f"[Indexer] Error reading jira_jql.txt: {e}")
            
    # 2. Get last synced timestamp
    state = load_sync_state()
    last_sync = state.get("last_jira_sync_time")
    
    # Formulate JQL
    jql = base_jql
    is_incremental = False
    if last_sync:
        # Jira JQL updated comparison syntax: updated >= "YYYY-MM-DD HH:MM"
        jql = f"({base_jql}) AND updated >= '{last_sync}'"
        is_incremental = True
        
    print(f"[Indexer] Syncing Jira JQL: \"{jql}\" (Incremental: {is_incremental})")
    
    # Record current UTC time as the new sync checkpoint
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    
    try:
        issues = fetch_jira_issues(jql)
        print(f"[Indexer] Retrieved {len(issues)} issues from Jira.")
        
        added_or_updated = 0
        skipped = 0
        
        for issue in issues:
            ticket_key = issue["key"]
            
            # Format raw ticket string keeping description and comments whole
            comments_text = ""
            if issue.get("comments"):
                comments_text = "\n\nComments:\n" + "\n".join(
                    [f"- {c['author']} ({c['created'][:16]}): {c['body']}" for c in issue["comments"]]
                )
                
            ticket_text = (
                f"Jira Ticket Key: {ticket_key}\n"
                f"Summary: {issue['summary']}\n"
                f"Status: {issue['status']}\n"
                f"Parent Epic/Task: {issue.get('parent_key') or 'None'}\n\n"
                f"Description:\n{issue['description']}"
                f"{comments_text}"
            )
            
            title = f"Jira Issue {ticket_key}: {issue['summary']}"
            
            # Index in Vector DB
            updated_vector = upsert_document(
                doc_id=ticket_key,
                text=ticket_text,
                source_type="jira",
                title=title,
                status=issue["status"],
                assignee=issue["assignee"],
                timestamp=issue.get("updated")
            )
            
            # Index in Graph DB
            updated_graph = gdb.upsert_document_to_graph(
                doc_id=ticket_key,
                text=ticket_text,
                source_type="jira",
                title=title,
                status=issue["status"],
                assignee=issue["assignee"],
                timestamp=issue.get("updated")
            )
            
            if updated_vector or updated_graph:
                added_or_updated += 1
            else:
                skipped += 1
                
        # Update sync checkpoint
        state["last_jira_sync_time"] = now_str
        save_sync_state(state)
        
        summary = {
            "fetched": len(issues),
            "added_or_updated": added_or_updated,
            "skipped": skipped
        }
        print(f"[Indexer] Jira Sync complete: {summary}")
        return summary
        
    except Exception as e:
        print(f"[Indexer] Error performing Jira Sync: {e}")
        return {"error": str(e)}

def sync_confluence_pages(page_urls_or_ids: list[str]) -> dict:
    """
    Fetches Confluence pages by ID or URL and indexes them in
    both Vector DB and Graph DB.
    
    Returns:
        dict: Sync summary statistics.
    """
    from backend.atlassian_client import fetch_confluence_page
    
    added_or_updated = 0
    skipped = 0
    errors = 0
    
    for query in page_urls_or_ids:
        query = query.strip()
        if not query:
            continue
            
        try:
            print(f"[Indexer] Fetching Confluence page: {query}...")
            page = fetch_confluence_page(query)
            
            # Format doc_id to represent Confluence uniquely
            doc_id = f"confluence_{page['id']}"
            title = f"Confluence Page: {page['title']}"
            
            # Index in Vector DB (recursive character split with overlap is applied here)
            updated_vector = upsert_document(
                doc_id=doc_id,
                text=page["content"],
                source_type="confluence",
                title=title,
                timestamp=page.get("updated")
            )
            
            # Index in Graph DB
            updated_graph = gdb.upsert_document_to_graph(
                doc_id=doc_id,
                text=page["content"],
                source_type="confluence",
                title=title,
                timestamp=page.get("updated")
            )
            
            if updated_vector or updated_graph:
                added_or_updated += 1
            else:
                skipped += 1
        except Exception as e:
            print(f"[Indexer] Error syncing Confluence page '{query}': {e}")
            errors += 1
            
    summary = {
        "added_or_updated": added_or_updated,
        "skipped": skipped,
        "errors": errors
    }
    print(f"[Indexer] Confluence Sync complete: {summary}")
    return summary

def get_synced_resources() -> dict:
    """
    Retrieves all synced resources currently indexed in the Vector DB (ChromaDB),
    categorized by source type ('file', 'jira', 'confluence').
    
    Returns:
        dict: {
            "jira": list of dicts (key, summary, status, assignee, chunks),
            "file": list of dicts (filename, title, chunks),
            "confluence": list of dicts (id, title, chunks)
        }
    """
    try:
        collection = get_collection()
        res = collection.get(include=["metadatas"])
        
        jira_docs = {}
        file_docs = {}
        conf_docs = {}
        
        if res and res.get("metadatas"):
            for meta in res["metadatas"]:
                source_type = meta.get("source_type", "file")
                doc_id = meta.get("doc_id")
                if not doc_id:
                    continue
                title = meta.get("title", doc_id)
                
                if source_type == "jira":
                    if doc_id not in jira_docs:
                        summary = title
                        if title.startswith(f"Jira Issue {doc_id}: "):
                            summary = title.replace(f"Jira Issue {doc_id}: ", "")
                        elif ": " in title:
                            summary = title.split(": ", 1)[1]
                        jira_docs[doc_id] = {
                            "key": doc_id,
                            "summary": summary,
                            "status": meta.get("status", "Unknown"),
                            "assignee": meta.get("assignee", "Unassigned"),
                            "timestamp": meta.get("timestamp", "Unknown"),
                            "chunks": 0
                        }
                    jira_docs[doc_id]["chunks"] += 1
                    
                elif source_type == "confluence":
                    if doc_id not in conf_docs:
                        conf_title = title
                        if title.startswith("Confluence Page: "):
                            conf_title = title.replace("Confluence Page: ", "")
                        conf_id = doc_id.replace("confluence_", "")
                        conf_docs[doc_id] = {
                            "id": conf_id,
                            "title": conf_title,
                            "timestamp": meta.get("timestamp", "Unknown"),
                            "chunks": 0
                        }
                    conf_docs[doc_id]["chunks"] += 1
                    
                else: # file
                    if doc_id not in file_docs:
                        file_type = "Test Cases" if "approved_test_cases/" in doc_id else "Specs"
                        
                        # Get modification time from disk if possible
                        from datetime import datetime, timezone
                        file_ts = meta.get("timestamp", "Unknown")
                        try:
                            from config import DOCS_DIR
                            filepath = Path(DOCS_DIR) / doc_id
                            if filepath.exists():
                                mtime = filepath.stat().st_mtime
                                file_ts = datetime.fromtimestamp(mtime, timezone.utc).isoformat()
                        except Exception:
                            pass
                            
                        file_docs[doc_id] = {
                            "filename": doc_id,
                            "title": title,
                            "type": file_type,
                            "timestamp": file_ts,
                            "chunks": 0
                        }
                    file_docs[doc_id]["chunks"] += 1
                    
        return {
            "jira": list(jira_docs.values()),
            "file": list(file_docs.values()),
            "confluence": list(conf_docs.values())
        }
    except Exception as e:
        print(f"[Indexer] Error fetching synced resources: {e}")
        return {"jira": [], "file": [], "confluence": []}

if __name__ == "__main__":
    print("=== Runing Full Local Ingest / Sync Pipeline ===")
    sync_local_docs_folder()
