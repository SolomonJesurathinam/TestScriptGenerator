import sys
import math
import re
import json
from collections import Counter
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend.vector_db import get_collection, query_top_k
from backend.graph_db import query_pagerank
from config import RETRIEVAL_FILTERS_PATH

def load_filters() -> dict:
    """Loads metadata filters from retrieval_filters.json."""
    if RETRIEVAL_FILTERS_PATH.exists():
        try:
            with open(RETRIEVAL_FILTERS_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[Reranker] Warning loading retrieval filters: {e}")
    return {}

def check_filters(metadata: dict, filters: dict) -> bool:
    """
    Checks if the chunk's metadata satisfies the configured filters.
    If it represents a Jira ticket, checks status and assignee rules.
    """
    if not filters:
        return True
        
    source_type = metadata.get("source_type")
    if not source_type:
        return True
        
    if source_type == "jira" and "jira" in filters:
        jira_filters = filters["jira"]
        
        # 1. Allowed Statuses Check
        allowed_statuses = jira_filters.get("allowed_statuses")
        status = metadata.get("status")
        if allowed_statuses and status:
            if not any(status.lower() == s.lower() for s in allowed_statuses):
                return False
                
        # 2. Allowed Assignees Check
        allowed_assignees = jira_filters.get("allowed_assignees")
        assignee = metadata.get("assignee")
        if allowed_assignees and assignee:
            if not any(a.lower() in assignee.lower() for a in allowed_assignees):
                return False
                
        # 3. Ignored Assignees Check
        ignored_assignees = jira_filters.get("ignored_assignees")
        if ignored_assignees and assignee:
            if any(a.lower() in assignee.lower() for a in ignored_assignees):
                return False
                
    return True

class BM25:
    """
    Lightweight, pure-Python BM25 keyword search implementation.
    """
    def __init__(self, corpus: list[dict], k1: float = 1.5, b: float = 0.75):
        """
        Args:
            corpus (list[dict]): List of dicts with {"id": chunk_id, "text": text}
            k1 (float): Term frequency saturation parameter.
            b (float): Document length normalization parameter.
        """
        self.k1 = k1
        self.b = b
        self.corpus_size = len(corpus)
        self.doc_lengths = {}
        self.doc_tfs = {}
        self.df = Counter()
        
        if self.corpus_size == 0:
            self.avg_doc_len = 0
            return
            
        total_len = 0
        for doc in corpus:
            doc_id = doc["id"]
            text = doc["text"]
            tokens = self.tokenize(text)
            self.doc_lengths[doc_id] = len(tokens)
            total_len += len(tokens)
            
            # Count term frequencies in this document
            tf = Counter(tokens)
            self.doc_tfs[doc_id] = tf
            
            # Count document frequency of each term
            for term in tf:
                self.df[term] += 1
                
        self.avg_doc_len = total_len / self.corpus_size
        
    def tokenize(self, text: str) -> list[str]:
        """Splits text into lowercase alphanumeric words."""
        if not text:
            return []
        return re.findall(r'\b\w+\b', text.lower())
        
    def score(self, query: str) -> list[tuple[str, float]]:
        """
        Scores each document against the query.
        Returns:
            list[tuple[str, float]]: Sorted list of (doc_id, score) tuples.
        """
        query_tokens = self.tokenize(query)
        scores = []
        
        for doc_id, tf in self.doc_tfs.items():
            doc_len = self.doc_lengths[doc_id]
            score = 0.0
            
            for token in query_tokens:
                if token not in tf:
                    continue
                
                # IDF calculation with smoothing
                df_val = self.df[token]
                idf = math.log((self.corpus_size - df_val + 0.5) / (df_val + 0.5) + 1.0)
                
                # Term Frequency factor with length normalization
                tf_val = tf[token]
                tf_factor = (tf_val * (self.k1 + 1)) / (tf_val + self.k1 * (1 - self.b + self.b * (doc_len / self.avg_doc_len)))
                
                score += idf * tf_factor
                
            scores.append((doc_id, score))
            
        # Sort descending by score
        return sorted(scores, key=lambda x: x[1], reverse=True)

def reciprocal_rank_fusion(ranked_lists: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    """
    Combines multiple ranked lists of chunk IDs using Reciprocal Rank Fusion (RRF).
    
    Args:
        ranked_lists (list[list[str]]): List of lists containing chunk ID strings.
        k (int): RRF constant (smoothing parameter, defaults to 60).
        
    Returns:
        list[tuple[str, float]]: Merged list of (chunk_id, rrf_score) sorted descending.
    """
    rrf_scores = {}
    
    for r_list in ranked_lists:
        for rank, chunk_id in enumerate(r_list):
            # Convert 0-indexed rank to 1-indexed position
            position = rank + 1
            rrf_scores[chunk_id] = rrf_scores.get(chunk_id, 0.0) + (1.0 / (k + position))
            
    return sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)

def is_approved_test_case(meta: dict) -> bool:
    """Checks if the chunk metadata indicates it is an approved test case."""
    doc_id = meta.get("doc_id", "")
    source_type = meta.get("source_type", "")
    return "approved_test_cases/" in doc_id or source_type == "approved_test_case"

def retrieve_relevant_context(query: str, top_n: int = 5, top_n_test_cases: int = 3) -> list[dict]:
    """
    Unified hybrid GraphRAG search:
    1. Runs Vector search (semantic relevance) via ChromaDB.
    2. Runs pure-Python BM25 search (keyword relevance) over all database chunks.
    3. Runs Personalized PageRank (structural graph relevance) via NetworkX using vector matches as seeds.
    4. Merges ranked outputs using Reciprocal Rank Fusion (RRF).
    5. Retrieves content details for the top merged chunk IDs.
    6. Splits results into specifications and approved test cases.
    
    Returns:
        list[dict]: Combined list of specs (up to top_n) and approved test cases (up to top_n_test_cases).
    """
    # --- Step 1: Vector similarity candidates ---
    print(f"[Reranker] Querying Vector similarity for: '{query}'...")
    vector_results = query_top_k(query, k=20)
    
    # Store vector scores mapped by chunk ID
    vector_scores = {}
    vector_chunk_ids = []
    for res in vector_results:
        meta = res["metadata"]
        cid = f"{meta['doc_id']}_chunk_{meta['chunk_index']}"
        vector_chunk_ids.append(cid)
        vector_scores[cid] = res.get("score", 0.0)

    # --- Step 2: BM25 keyword candidates ---
    print(f"[Reranker] Generating corpus and scoring via BM25...")
    collection = get_collection()
    all_data = collection.get(include=["documents", "metadatas"])
    
    bm25_corpus = []
    if all_data and all_data.get("ids"):
        for cid, doc in zip(all_data["ids"], all_data["documents"]):
            bm25_corpus.append({"id": cid, "text": doc})
            
    bm25_chunk_ids = []
    bm25_scores_dict = {}
    if bm25_corpus:
        bm25_searcher = BM25(bm25_corpus)
        bm25_scores = bm25_searcher.score(query)
        bm25_scores_dict = dict(bm25_scores)
        # Filter out chunks with 0 score, only rank active matches
        bm25_chunk_ids = [doc_id for doc_id, score in bm25_scores if score > 0]

    # --- Step 3: Personalized PageRank candidates ---
    print(f"[Reranker] Running Personalized PageRank traversal...")
    # Use top 5 vector search results as seeds
    seed_seeds = vector_chunk_ids[:5]
    pagerank_nodes = query_pagerank(seed_seeds, top_n=25)
    
    # Filter for nodes representing chunks only and store scores
    pagerank_chunk_ids = []
    pagerank_scores_dict = {}
    for node in pagerank_nodes:
        node_id = node["node_id"]
        pagerank_scores_dict[node_id] = node.get("score", 0.0)
        # Check if node matches chunk type
        node_attr = node.get("attributes", {})
        if node_attr.get("type") == "chunk":
            pagerank_chunk_ids.append(node_id)

    # --- Step 4: Reciprocal Rank Fusion ---
    print(f"[Reranker] Fusing lists (Vector size: {len(vector_chunk_ids)}, BM25: {len(bm25_chunk_ids)}, Graph PageRank: {len(pagerank_chunk_ids)}) using RRF...")
    fused_results = reciprocal_rank_fusion([
        vector_chunk_ids,
        bm25_chunk_ids,
        pagerank_chunk_ids
    ], k=60)
    
    # --- Step 5: Load candidates and apply metadata filters ---
    candidate_ids = [cid for cid, score in fused_results[:50]]
    if not candidate_ids:
        return []
        
    chunk_data = collection.get(ids=candidate_ids, include=["documents", "metadatas"])
    
    # Map by ID to preserve the RRF rank order
    id_to_content = {}
    if chunk_data and chunk_data.get("ids"):
        for cid, doc, meta in zip(chunk_data["ids"], chunk_data["documents"], chunk_data["metadatas"]):
            id_to_content[cid] = (doc, meta)
            
    # Load retrieval filters
    filters = load_filters()
    
    specifications = []
    approved_test_cases = []
    
    for cid, rrf_score in fused_results[:50]:
        if cid in id_to_content:
            doc, meta = id_to_content[cid]
            
            # Run metadata filtering check
            if check_filters(meta, filters):
                chunk_info = {
                    "chunk_id": cid,
                    "text": doc,
                    "metadata": meta,
                    "rrf_score": round(rrf_score, 5),
                    "vector_score": round(vector_scores.get(cid, 0.0), 4),
                    "bm25_score": round(bm25_scores_dict.get(cid, 0.0), 4),
                    "pagerank_score": round(pagerank_scores_dict.get(cid, 0.0), 5)
                }
                
                if is_approved_test_case(meta):
                    chunk_info["category"] = "approved_test_case"
                    approved_test_cases.append(chunk_info)
                else:
                    chunk_info["category"] = "specification"
                    specifications.append(chunk_info)
            else:
                print(f"[Reranker] Filtering out chunk '{cid}' (Status: {meta.get('status')}, Assignee: {meta.get('assignee')})")
            
    # Combine top slices from both categories
    final_ranked_chunks = specifications[:top_n] + approved_test_cases[:top_n_test_cases]
    print(f"[Reranker] Hybrid search complete. Retrieved {len(specifications[:top_n])} specs and {len(approved_test_cases[:top_n_test_cases])} test cases.")
    return final_ranked_chunks

if __name__ == "__main__":
    print("--- Testing Ranking Module ---")
    # Small RRF test check
    list1 = ["chunk_a", "chunk_b", "chunk_c"]
    list2 = ["chunk_b", "chunk_a", "chunk_d"]
    merged = reciprocal_rank_fusion([list1, list2], k=60)
    print("RRF Merged list:", merged)
