import sqlite3
from pathlib import Path

def inspect_db():
    db_path = Path(__file__).resolve().parent.parent / "chroma_db" / "chroma.sqlite3"
    print(f"Connecting to SQLite database: {db_path}\n")
    
    if not db_path.exists():
        print("Error: chroma.sqlite3 database file not found.")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 1. Get list of all tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row[0] for row in cursor.fetchall()]
    print(f"Found {len(tables)} tables:")
    for t in sorted(tables):
        print(f" - {t}")
        
    print("\n" + "="*50 + "\n")
    
    # Inspect collections table columns and records
    if "collections" in tables:
        print("--- Table: collections ---")
        cursor.execute("PRAGMA table_info(collections);")
        cols = [c[1] for c in cursor.fetchall()]
        print(f"Columns: {cols}")
        
        cursor.execute(f"SELECT {', '.join(cols)} FROM collections;")
        rows = cursor.fetchall()
        for r in rows:
            print(dict(zip(cols, r)))
            
    print("\n" + "="*50 + "\n")
    
    # Inspect embedding_metadata table columns and records
    if "embedding_metadata" in tables:
        print("--- Table: embedding_metadata (sample) ---")
        cursor.execute("PRAGMA table_info(embedding_metadata);")
        cols = [c[1] for c in cursor.fetchall()]
        print(f"Columns: {cols}")
        
        # Get count of metadata records
        cursor.execute("SELECT count(*) FROM embedding_metadata;")
        count = cursor.fetchone()[0]
        print(f"Total metadata records: {count}")
        
        cursor.execute(f"SELECT {', '.join(cols)} FROM embedding_metadata LIMIT 10;")
        rows = cursor.fetchall()
        for r in rows:
            print(dict(zip(cols, r)))

    print("\n" + "="*50 + "\n")

    # Inspect embeddings table
    if "embeddings" in tables:
        print("--- Table: embeddings (sample) ---")
        cursor.execute("PRAGMA table_info(embeddings);")
        cols = [c[1] for c in cursor.fetchall()]
        print(f"Columns: {cols}")
        
        # Get count of embeddings
        cursor.execute("SELECT count(*) FROM embeddings;")
        count = cursor.fetchone()[0]
        print(f"Total embeddings: {count}")
        
        # Print without the vector column if it exists
        select_cols = [c for c in cols if c != "vector"]
        cursor.execute(f"SELECT {', '.join(select_cols)} FROM embeddings LIMIT 5;")
        rows = cursor.fetchall()
        for r in rows:
            print(dict(zip(select_cols, r)))

    conn.close()

if __name__ == "__main__":
    inspect_db()
