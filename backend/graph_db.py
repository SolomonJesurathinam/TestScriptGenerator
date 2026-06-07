import sys
import json
import hashlib
import re
from pathlib import Path
import networkx as nx
from networkx.readwrite import json_graph

# Add project root to sys.path to allow direct execution / imports
sys.path.append(str(Path(__file__).resolve().parent.parent))

from config import GRAPH_JSON_PATH, OPENROUTER_API_KEY, OPENROUTER_BASE_URL, DEFAULT_LLM_MODEL

# Global singletons
_llm_client = None

def get_llm_client():
    """Lazily loads and returns the OpenRouter LLM client."""
    global _llm_client
    if _llm_client is None:
        from openai import OpenAI
        if not OPENROUTER_API_KEY:
            raise ValueError("OPENROUTER_API_KEY is not set in environment or .env file.")
        _llm_client = OpenAI(
            base_url=OPENROUTER_BASE_URL,
            api_key=OPENROUTER_API_KEY,
            default_headers={
                "HTTP-Referer": "https://github.com/google/antigravity",
                "X-Title": "GraphRAG Test Script Generator"
            }
        )
    return _llm_client

def load_graph() -> nx.DiGraph:
    """
    Loads the NetworkX graph from graph.json.
    Returns a new directed graph (nx.DiGraph) if the file doesn't exist or is empty.
    """
    path = Path(GRAPH_JSON_PATH)
    if not path.exists() or path.stat().st_size == 0:
        return nx.DiGraph()
    
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return json_graph.node_link_graph(data)
    except Exception as e:
        print(f"Error loading graph from {path}: {e}. Returning a new empty graph.")
        return nx.DiGraph()

def save_graph(graph: nx.DiGraph):
    """Serializes and saves the graph to graph.json."""
    path = Path(GRAPH_JSON_PATH)
    try:
        data = json_graph.node_link_data(graph)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Error saving graph to {path}: {e}")

def calculate_hash(text: str) -> str:
    """Calculates the MD5 hash of a given text block."""
    return hashlib.md5(text.encode('utf-8', errors='replace')).hexdigest()

def get_document_hash(graph: nx.DiGraph, doc_id: str) -> str | None:
    """Retrieves the hash attribute of the document node from the graph."""
    if graph.has_node(doc_id):
        node_data = graph.nodes[doc_id]
        if node_data.get("type") == "document":
            return node_data.get("hash")
    return None

def delete_document(graph: nx.DiGraph, doc_id: str) -> nx.DiGraph:
    """
    Deletes the document node, all associated chunk nodes, and
    cleans up any orphaned entity nodes (degree 0) from the graph.
    """
    # 1. Find the document node and verify it exists
    if not graph.has_node(doc_id):
        return graph
        
    print(f"[{doc_id}] Deleting document and its chunks from graph...")
    
    # 2. Find all chunk nodes associated with this document
    chunks_to_remove = []
    for node, data in graph.nodes(data=True):
        if data.get("type") == "chunk" and data.get("doc_id") == doc_id:
            chunks_to_remove.append(node)
            
    # 3. Remove chunk nodes (automatically deletes connected edges)
    for chunk in chunks_to_remove:
        graph.remove_node(chunk)
        
    # 4. Remove the document node itself
    graph.remove_node(doc_id)
    
    # 5. Identify and remove orphaned entities (nodes of type 'entity' not reachable from any chunk)
    chunk_nodes = [n for n, d in graph.nodes(data=True) if d.get("type") == "chunk"]
    
    # Find all nodes reachable from active chunk nodes
    reachable_nodes = set(chunk_nodes)
    for chunk in chunk_nodes:
        reachable_nodes.update(nx.descendants(graph, chunk))
        
    orphaned_entities = []
    for node, data in graph.nodes(data=True):
        if data.get("type") == "entity" and node not in reachable_nodes:
            orphaned_entities.append(node)
            
    if orphaned_entities:
        print(f"[{doc_id}] Purging {len(orphaned_entities)} orphaned entities from graph: {orphaned_entities}")
        for entity in orphaned_entities:
            graph.remove_node(entity)
            
    return graph

def clean_json_response(text: str) -> str:
    """Extracts raw JSON content from markdown block wraps in response text."""
    text = text.strip()
    match = re.search(r'```(?:json)?\s*(.*?)\s*```', text, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return text

def extract_entities_and_relations(text_chunk: str) -> dict:
    """
    Calls OpenRouter LLM to extract entities and relations from a text chunk.
    Returns a parsed dict with 'entities' and 'relationships' lists.
    """
    client = get_llm_client()
    
    system_prompt = (
        "You are a precise technical domain modeler. Your task is to analyze the provided text chunk "
        "and extract high-level software engineering concepts (entities) and the structural relationships "
        "between them.\n\n"
        "You must return ONLY a raw JSON object with the following exact keys:\n"
        "{\n"
        "  \"entities\": [\n"
        "    {\"name\": \"Entity name (nouns, e.g. User, Database, Auth Token, API Endpoint)\", "
        "\"type\": \"Entity classification (e.g. Actor, System, Component, Rule, Action)\", "
        "\"description\": \"Brief contextual description of this entity\"}\n"
        "  ],\n"
        "  \"relationships\": [\n"
        "    {\"source\": \"Source Entity name\", "
        "\"target\": \"Target Entity name\", "
        "\"relation\": \"Description of how they interact (e.g., submits login request, queries database)\"}\n"
        "  ]\n"
        "}\n\n"
        "Rules:\n"
        "1. Extract ONLY key concepts directly related to the features, flows, constraints, or configurations.\n"
        "2. Keep entity names short, consistent, and clean (e.g., use 'User' instead of 'The authenticated website user').\n"
        "3. Ensure the source and target in relationships exactly match the entity names you extracted.\n"
        "4. If no entities or relationships are present in the text, return empty arrays.\n"
        "5. Respond with raw JSON only. Do not add conversational text."
    )
    
    try:
        response = client.chat.completions.create(
            model=DEFAULT_LLM_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Extract entities and relationships from this text chunk:\n\n{text_chunk}"}
            ],
            response_format={"type": "json_object"},
            max_tokens=1000,
            temperature=0.1
        )
        
        raw_content = response.choices[0].message.content
        cleaned_json = clean_json_response(raw_content)
        data = json.loads(cleaned_json)
        
        # Ensure correct structure
        if "entities" not in data:
            data["entities"] = []
        if "relationships" not in data:
            data["relationships"] = []
            
        return data
        
    except Exception as e:
        print(f"Warning: OpenRouter entity extraction failed: {e}. Skipping graph details for this chunk.")
        return {"entities": [], "relationships": []}

def upsert_document_to_graph(doc_id: str, text: str, source_type: str, title: str, status: str = None, assignee: str = None, timestamp: str = None) -> bool:
    """
    Calculates the MD5 hash. If it matches the graph's stored hash for this doc_id,
    skips. Otherwise, deletes old nodes, chunks the text, extracts entities and
    relationships via OpenRouter, updates the NetworkX graph, and saves it.
    
    Returns:
        bool: True if graph was updated, False if skipped.
    """
    if not text or not text.strip():
        print(f"[{doc_id}] Empty text content. Skipping Graph DB upsert.")
        return False
        
    new_hash = calculate_hash(text)
    graph = load_graph()
    existing_hash = get_document_hash(graph, doc_id)
    
    if existing_hash == new_hash:
        print(f"[{doc_id}] Graph DB already up-to-date (hash match).")
        return False
        
    print(f"[{doc_id}] Hash mismatch/new doc. Updating Graph DB (hash: {new_hash})...")
    
    # 1. Purge old graph nodes for this document
    graph = delete_document(graph, doc_id)
    
    # 2. Chunk text
    from backend.text_chunker import chunk_content
    chunks = chunk_content(text, source_type)
    if not chunks:
        return False
        
    # 3. Add Document node
    doc_attrs = {"type": "document", "title": title, "source_type": source_type, "hash": new_hash}
    if status is not None:
        doc_attrs["status"] = status
    if assignee is not None:
        doc_attrs["assignee"] = assignee
    if timestamp is not None:
        doc_attrs["timestamp"] = timestamp
    graph.add_node(doc_id, **doc_attrs)
    
    # 4. Ingest Chunks and extract entities/relations
    last_chunk_node_id = None
    for i, chunk_text in enumerate(chunks):
        chunk_node_id = f"{doc_id}_chunk_{i}"
        
        # Add Chunk node
        graph.add_node(
            chunk_node_id,
            type="chunk",
            doc_id=doc_id,
            chunk_index=i,
            text=chunk_text
        )
        
        # Draw Document -> Chunk edge
        graph.add_edge(doc_id, chunk_node_id, relation="contains")
        
        # Draw Chunk_i-1 -> Chunk_i sequential flow edge
        if last_chunk_node_id:
            graph.add_edge(last_chunk_node_id, chunk_node_id, relation="next")
        last_chunk_node_id = chunk_node_id
        
        # Call LLM to extract entities & relationships
        print(f"[{doc_id}] Calling OpenRouter to extract graph components for chunk {i+1}/{len(chunks)}...")
        extracted = extract_entities_and_relations(chunk_text)
        
        # Track active entity mappings (entity name string -> uppercase entity node key)
        entity_key_map = {}
        
        # Add Entity nodes
        for ent in extracted.get("entities", []):
            ent_name = ent.get("name", "").strip()
            if not ent_name:
                continue
                
            ent_key = ent_name.upper()
            entity_key_map[ent_name] = ent_key
            
            # Create or update entity node
            if graph.has_node(ent_key):
                # If node exists, merge details if they are new
                existing_data = graph.nodes[ent_key]
                existing_desc = existing_data.get("description", "")
                new_desc = ent.get("description", "").strip()
                if new_desc and new_desc not in existing_desc:
                    graph.nodes[ent_key]["description"] = f"{existing_desc} | {new_desc}".strip(" | ")
            else:
                graph.add_node(
                    ent_key,
                    type="entity",
                    name=ent_name,
                    entity_type=ent.get("type", "Concept"),
                    description=ent.get("description", "")
                )
                
            # Draw Chunk -> Entity reference edge
            graph.add_edge(chunk_node_id, ent_key, relation="references")
            
        # Add Semantic Relationship edges
        for rel in extracted.get("relationships", []):
            src_name = rel.get("source", "").strip()
            tgt_name = rel.get("target", "").strip()
            rel_desc = rel.get("relation", "").strip()
            
            if not src_name or not tgt_name:
                continue
                
            src_key = entity_key_map.get(src_name, src_name.upper())
            tgt_key = entity_key_map.get(tgt_name, tgt_name.upper())
            
            # Ensure entity nodes exist in the graph (fallback in case entity lists missed them)
            if not graph.has_node(src_key):
                graph.add_node(src_key, type="entity", name=src_name, entity_type="Concept", description="")
            if not graph.has_node(tgt_key):
                graph.add_node(tgt_key, type="entity", name=tgt_name, entity_type="Concept", description="")
                
            # Draw EntityA -> EntityB custom relation edge
            graph.add_edge(
                src_key,
                tgt_key,
                relation=rel_desc,
                source_chunk=chunk_node_id
            )
            
    # 5. Save graph back to json
    save_graph(graph)
    print(f"[{doc_id}] Successfully updated graph database.")
    return True

def query_pagerank(seed_chunks: list[str], top_n: int = 15) -> list[dict]:
    """
    Executes a Personalized PageRank traversal over the graph,
    biasing scores towards the seed_chunks (retrieved from vector DB).
    
    Returns:
        list[dict]: Sorted list of nodes with their PageRank score and node details.
    """
    graph = load_graph()
    if len(graph) == 0:
        return []
        
    personalization = {}
    valid_seeds = [seed for seed in seed_chunks if graph.has_node(seed)]
    
    # 1. Construct personalization dict biasing the seed nodes
    if valid_seeds:
        for node in graph.nodes():
            personalization[node] = 0.0
        for seed in valid_seeds:
            personalization[seed] = 1.0 / len(valid_seeds)
    else:
        # Fallback to standard uniform PageRank if seeds are missing from the graph
        personalization = None
        
    try:
        # 2. Run Personalized PageRank
        # alpha=0.85 is standard damping factor
        scores = nx.pagerank(graph, alpha=0.85, personalization=personalization)
        
        # 3. Sort and format nodes by score
        sorted_nodes = sorted(scores.items(), key=lambda item: item[1], reverse=True)
        
        results = []
        for node, score in sorted_nodes[:top_n]:
            results.append({
                "node_id": node,
                "score": round(score, 5),
                "attributes": graph.nodes[node]
            })
        return results
    except Exception as e:
        print(f"Error computing PageRank: {e}")
        return []

if __name__ == "__main__":
    print("--- Testing Graph DB Initializer ---")
    g = load_graph()
    print(f"Graph loaded successfully: {len(g.nodes())} nodes, {len(g.edges())} edges.")
