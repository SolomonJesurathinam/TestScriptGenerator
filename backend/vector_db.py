import sys
import hashlib
from pathlib import Path

# Add project root to sys.path to allow direct execution / imports
sys.path.append(str(Path(__file__).resolve().parent.parent))

from config import CHROMA_DB_DIR, EMBEDDING_MODEL_NAME, EMBEDDING_PROVIDER, OPENAI_API_KEY, OPENAI_EMBEDDING_MODEL

# Global singletons for lazy loading
_model = None
_openai_client = None
_chroma_client = None
_collection = None

def get_embedding_model():
    """Lazily loads and returns the local SentenceTransformer model."""
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        print(f"Loading local embedding model: {EMBEDDING_MODEL_NAME}...")
        # trust_remote_code=True is required for Nomic embed v1.5 custom architecture
        _model = SentenceTransformer(EMBEDDING_MODEL_NAME, trust_remote_code=True)
    return _model

def get_openai_client():
    """Lazily loads and returns the OpenAI API client."""
    global _openai_client
    if _openai_client is None:
        from openai import OpenAI
        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is not set in environment or .env file.")
        _openai_client = OpenAI(api_key=OPENAI_API_KEY)
    return _openai_client

def generate_embeddings(texts: list[str], is_query: bool = False) -> list[list[float]]:
    """
    Generates embeddings for a list of texts using the configured provider.
    For local Nomic provider, prepends prefix 'search_document: ' or 'search_query: '.
    For OpenAI provider, sends direct API requests for text-embedding-ada-002 (without prefixes).
    """
    provider = EMBEDDING_PROVIDER.lower()
    
    if provider == "openai":
        client = get_openai_client()
        # Call OpenAI Embeddings API (ADA-002 doesn't require any prefix)
        response = client.embeddings.create(
            input=texts,
            model=OPENAI_EMBEDDING_MODEL
        )
        return [data.embedding for data in response.data]
    else:
        # Default local sentence-transformers nomic-embed-text-v1.5
        model = get_embedding_model()
        prefix = "search_query: " if is_query else "search_document: "
        prefixed_texts = [f"{prefix}{t}" for t in texts]
        return model.encode(prefixed_texts, convert_to_numpy=True).tolist()

def get_chroma_client():
    """Lazily loads and returns the persistent ChromaDB client."""
    global _chroma_client
    if _chroma_client is None:
        import chromadb
        _chroma_client = chromadb.PersistentClient(path=str(CHROMA_DB_DIR))
    return _chroma_client

def get_collection():
    """Lazily retrieves or creates the vector collection with cosine similarity."""
    global _collection
    if _collection is None:
        client = get_chroma_client()
        # Set distance metric to cosine similarity (hnsw:space: cosine)
        _collection = client.get_or_create_collection(
            name="test_scripts_guidelines",
            metadata={"hnsw:space": "cosine"}
        )
    return _collection

def calculate_hash(text: str) -> str:
    """Calculates the MD5 hash of a given text block."""
    return hashlib.md5(text.encode('utf-8', errors='replace')).hexdigest()

def get_document_hash(doc_id: str) -> str | None:
    """
    Queries ChromaDB for a chunk of doc_id to fetch its stored hash.
    Returns None if document not found.
    """
    try:
        collection = get_collection()
        res = collection.get(
            where={"doc_id": doc_id},
            limit=1,
            include=["metadatas"]
        )
        if res and res.get("metadatas"):
            return res["metadatas"][0].get("hash")
    except Exception as e:
        print(f"Error querying hash for doc_id '{doc_id}': {e}")
    return None

def delete_document(doc_id: str):
    """Deletes all vector chunks associated with doc_id from ChromaDB."""
    try:
        collection = get_collection()
        # Delete using metadata filter
        collection.delete(where={"doc_id": doc_id})
        print(f"[{doc_id}] Deleted existing vectors from ChromaDB.")
    except Exception as e:
        print(f"Error deleting document '{doc_id}' from ChromaDB: {e}")

def upsert_document(doc_id: str, text: str, source_type: str, title: str, status: str = None, assignee: str = None, timestamp: str = None) -> bool:
    """
    Calculates the MD5 hash of the text. If it matches the existing hash in ChromaDB,
    skips the ingestion. Otherwise, deletes old chunks, processes new chunks,
    generates embeddings using Nomic local model, and inserts them into ChromaDB.
    
    Returns:
        bool: True if database was updated, False if skipped or failed.
    """
    if not text or not text.strip():
        print(f"[{doc_id}] Empty text content. Skipping vector DB upsert.")
        return False
 
    new_hash = calculate_hash(text)
    existing_hash = get_document_hash(doc_id)
 
    if existing_hash == new_hash:
        print(f"[{doc_id}] Vector DB already up-to-date (hash match).")
        return False
 
    print(f"[{doc_id}] Hash mismatch/new doc. Updating Vector DB (hash: {new_hash})...")
    
    # 1. Clear existing chunks to prevent duplicates/ghost chunks
    delete_document(doc_id)
 
    # 2. Chunk the text content
    from backend.text_chunker import chunk_content
    chunks = chunk_content(text, source_type)
    if not chunks:
        print(f"[{doc_id}] Text resulted in 0 chunks after splitting.")
        return False
 
    # 3. Create unique chunk IDs and metadata payloads
    ids = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]
    metadatas = []
    for i in range(len(chunks)):
        meta = {
            "doc_id": doc_id,
            "source_type": source_type,
            "chunk_index": i,
            "total_chunks": len(chunks),
            "title": title,
            "hash": new_hash
        }
        if status is not None:
            meta["status"] = status
        if assignee is not None:
            meta["assignee"] = assignee
        if timestamp is not None:
            meta["timestamp"] = timestamp
        metadatas.append(meta)

    # 4. Generate embeddings (using configured provider)
    try:
        print(f"[{doc_id}] Generating embeddings for {len(chunks)} chunks (Provider: {EMBEDDING_PROVIDER})...")
        embeddings = generate_embeddings(chunks, is_query=False)
        
        # 5. Insert into ChromaDB (passing clean, unprefixed chunks for raw document storage)
        collection = get_collection()
        collection.add(
            ids=ids,
            embeddings=embeddings,
            metadatas=metadatas,
            documents=chunks
        )
        print(f"[{doc_id}] Successfully indexed {len(chunks)} chunks in Vector DB.")
        return True
    except Exception as e:
        print(f"Error upserting document '{doc_id}' into ChromaDB: {e}")
        return False

def query_top_k(query_text: str, k: int = 5) -> list[dict]:
    """
    Queries ChromaDB for the top-k semantically relevant chunks.
    Automatically prepends 'search_query: ' prefix required by the Nomic embedding model.
    
    Returns:
        list[dict]: List of matches containing:
                    - 'text': raw chunk text
                    - 'metadata': dict with source information, title, hash
                    - 'distance': distance metric (cosine distance)
                    - 'score': cosine similarity score (1.0 - distance)
    """
    try:
        collection = get_collection()
        
        # Generate query embedding using configured provider
        query_emb = generate_embeddings([query_text], is_query=True)
        
        results = collection.query(
            query_embeddings=query_emb,
            n_results=k,
            include=["documents", "metadatas", "distances"]
        )
        
        formatted_results = []
        if results and results.get("documents") and len(results["documents"]) > 0:
            docs = results["documents"][0]
            metas = results["metadatas"][0]
            dists = results["distances"][0]
            
            for doc, meta, dist in zip(docs, metas, dists):
                formatted_results.append({
                    "text": doc,
                    "metadata": meta,
                    "distance": dist,
                    "score": round(1.0 - dist, 4)
                })
        return formatted_results
    except Exception as e:
        print(f"Error querying Vector DB: {e}")
        return []

if __name__ == "__main__":
    # Test script run if executed directly
    print("--- Testing Vector DB Initializer ---")
    try:
        collection = get_collection()
        print(f"Collection count: {collection.count()} items currently in Vector DB.")
    except Exception as e:
        print(f"Initialization test failed: {e}")
