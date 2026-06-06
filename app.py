import streamlit as st
import json
import os
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent))

# Import backend modules
from config import RETRIEVAL_FILTERS_PATH, DEFAULT_LLM_MODEL
import backend.graph_db as gdb
from backend.vector_db import get_collection
from backend.ranking import retrieve_relevant_context, load_filters
from backend.generator import get_jira_ticket_details, generate_test_scripts_with_context
from backend.indexer import sync_local_docs_folder, sync_jira_tickets, sync_confluence_pages

# Page Config
st.set_page_config(
    page_title="GraphRAG Manual Test Script Generator",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Premium Dark Theme Styling
st.markdown("""
    <style>
        /* Global Background & Font */
        .stApp {
            background-color: #0e1117;
            color: #eceff4;
            font-family: 'Inter', sans-serif;
        }
        
        /* Premium Header Styling */
        .main-header {
            font-size: 2.5rem;
            font-weight: 800;
            background: linear-gradient(90deg, #00f2fe 0%, #4facfe 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 0.5rem;
        }
        .sub-header {
            font-size: 1rem;
            color: #8fbcbb;
            margin-bottom: 2rem;
        }
        
        /* Custom Cards for Context Blocks */
        .context-card {
            background-color: #1b2b34;
            border-left: 5px solid #00f2fe;
            padding: 1rem;
            border-radius: 6px;
            margin-bottom: 1rem;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .context-title {
            font-weight: bold;
            font-size: 1.1rem;
            color: #00f2fe;
            margin-bottom: 0.5rem;
        }
        .context-meta {
            font-size: 0.85rem;
            color: #81a1c1;
            margin-bottom: 0.5rem;
        }
        .context-text {
            font-size: 0.95rem;
            line-height: 1.5;
            color: #eceff4;
        }

        /* Sidebar Stats Panel */
        .sidebar-stat-card {
            background-color: #1e2530;
            border-radius: 8px;
            padding: 1rem;
            border: 1px solid #343d46;
            margin-bottom: 0.8rem;
            text-align: center;
        }
        .sidebar-stat-val {
            font-size: 1.8rem;
            font-weight: bold;
            color: #00f2fe;
        }
        .sidebar-stat-label {
            font-size: 0.85rem;
            color: #8892b0;
        }
        
        /* Buttons styling */
        div.stButton > button {
            border-radius: 6px;
            font-weight: bold;
            transition: all 0.3s ease;
        }
        div.stButton > button:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 10px rgba(0,242,254,0.3);
        }
    </style>
""", unsafe_allow_html=True)

# Helper functions to fetch DB details
def get_db_stats():
    stats = {"chunks": 0, "nodes": 0, "edges": 0}
    # Count Vector DB Chunks
    try:
        collection = get_collection()
        stats["chunks"] = collection.count()
    except Exception as e:
        pass
        
    # Count Graph Nodes & Edges
    try:
        graph = gdb.load_graph()
        stats["nodes"] = graph.number_of_nodes()
        stats["edges"] = graph.number_of_edges()
    except Exception as e:
        pass
        
    return stats

# Initialize session state variables
if "ticket" not in st.session_state:
    st.session_state.ticket = None
if "context_chunks" not in st.session_state:
    st.session_state.context_chunks = None
if "generated_testcases" not in st.session_state:
    st.session_state.generated_testcases = None
if "current_ticket_id" not in st.session_state:
    st.session_state.current_ticket_id = ""

# Sidebar Ingest / Sync Operations
st.sidebar.markdown("### 📊 Database Statistics")
stats = get_db_stats()

col1, col2 = st.sidebar.columns(2)
with col1:
    st.markdown(f"""
        <div class="sidebar-stat-card">
            <div class="sidebar-stat-val">{stats['chunks']}</div>
            <div class="sidebar-stat-label">Vector Chunks</div>
        </div>
    """, unsafe_allow_html=True)
with col2:
    st.markdown(f"""
        <div class="sidebar-stat-card">
            <div class="sidebar-stat-val">{stats['nodes']}</div>
            <div class="sidebar-stat-label">Graph Nodes</div>
        </div>
    """, unsafe_allow_html=True)

st.sidebar.markdown(f"""
    <div style="text-align: center; font-size: 0.85rem; color: #8892b0; margin-bottom: 1.5rem;">
        Graph Edges: <b>{stats['edges']}</b>
    </div>
""", unsafe_allow_html=True)

st.sidebar.markdown("---")
st.sidebar.markdown("### 🔄 Ingest & Sync Coordinator")

if st.sidebar.button("📁 Sync Local Docs Folder", use_container_width=True):
    with st.spinner("Scanning docs folder..."):
        res = sync_local_docs_folder()
        st.sidebar.success(f"Docs Synced! Added/Updated: {res['added_or_updated']}, Deleted: {res['deleted']}")
        st.rerun()

if st.sidebar.button("🎫 Sync Jira Tickets", use_container_width=True):
    with st.spinner("Syncing Jira JQL..."):
        res = sync_jira_tickets()
        if "error" in res:
            st.sidebar.error(f"Jira sync failed: {res['error']}")
        else:
            st.sidebar.success(f"Jira Synced! Fetched: {res['fetched']}, Updated: {res['added_or_updated']}")
            st.rerun()

st.sidebar.markdown("### 🌐 Ingest Confluence Page")
confluence_input = st.sidebar.text_input("Page URL or ID", key="conf_url_id", placeholder="e.g. 8361730")
if st.sidebar.button("🔗 Ingest Page", use_container_width=True):
    if confluence_input.strip():
        with st.spinner("Fetching and indexing Confluence page..."):
            res = sync_confluence_pages([confluence_input])
            if res.get("errors", 0) > 0:
                st.sidebar.error("Failed to ingest page. Check logs.")
            else:
                st.sidebar.success(f"Page Indexed! Added/Updated: {res['added_or_updated']}")
                st.rerun()
    else:
        st.sidebar.warning("Please enter a page URL or numeric ID.")

# Main Layout Headers
st.markdown('<div class="main-header">🧪 GraphRAG Manual Test Script Generator</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Retrieve specs context and generate high-fidelity QA manual test cases</div>', unsafe_allow_html=True)

# Tabs
tab_gen, tab_explorer, tab_filters = st.tabs(["🚀 Test Case Generator", "🔍 Graph DB Explorer", "⚙️ Retrieval Filters"])

# Tab 1: Test Case Generator
with tab_gen:
    col_input, col_info = st.columns([2, 3])
    
    with col_input:
        st.subheader("1. Select Target User Story")
        ticket_id = st.text_input("Jira Ticket ID", value=st.session_state.current_ticket_id, placeholder="e.g. KAN-4, KAN-6").strip()
        
        btn_retrieve = st.button("🔍 Retrieve RAG Context", type="primary", use_container_width=True)
        
        if btn_retrieve:
            if ticket_id:
                st.session_state.current_ticket_id = ticket_id
                with st.spinner(f"Fetching ticket details & running hybrid retrieval..."):
                    # Fetch Ticket details
                    ticket = get_jira_ticket_details(ticket_id)
                    st.session_state.ticket = ticket
                    
                    # Run RAG context retrieval
                    query = f"{ticket['summary']} {ticket['description']}"
                    context_chunks = retrieve_relevant_context(query, top_n=5)
                    st.session_state.context_chunks = context_chunks
                    st.session_state.generated_testcases = None # Reset output on new retrieval
                    st.success("Context retrieved successfully!")
            else:
                st.warning("Please enter a Jira Ticket ID.")
        
        # Display Ticket details if retrieved
        if st.session_state.ticket:
            ticket = st.session_state.ticket
            st.markdown("---")
            st.markdown(f"### 🎫 Target Ticket: `{ticket['key']}`")
            st.write(f"**Summary:** {ticket['summary']}")
            st.write(f"**Status:** `{ticket['status']}` | **Assignee:** `{ticket['assignee']}`")
            
            with st.expander("Show Ticket Description & Comments"):
                st.markdown("**Description:**")
                st.text(ticket['description'])
                if ticket.get('comments'):
                    st.markdown("**Comments:**")
                    st.text(ticket['comments'])
                    
            # Generator trigger button
            st.markdown("---")
            st.subheader("2. Run LLM Test Generator")
            btn_generate = st.button("⚡ Generate Manual Test Scripts", type="primary", use_container_width=True)
            
            if btn_generate:
                with st.spinner("Calling OpenRouter with RAG context..."):
                    try:
                        markdown_output = generate_test_scripts_with_context(
                            st.session_state.ticket,
                            st.session_state.context_chunks
                        )
                        st.session_state.generated_testcases = markdown_output
                    except Exception as e:
                        st.error(f"Generation failed: {e}")

    with col_info:
        st.subheader("Retrieved Specifications & RAG Context")
        if st.session_state.context_chunks:
            st.write("Below are the 5 top context segments matching this ticket, ranked by hybrid search:")
            for idx, chunk in enumerate(st.session_state.context_chunks):
                title = chunk["metadata"].get("title", "Unknown Source")
                source_type = chunk["metadata"].get("source_type", "document")
                score = chunk.get("rrf_score", 0.0)
                
                st.markdown(f"""
                    <div class="context-card">
                        <div class="context-title">#{idx+1}. {title}</div>
                        <div class="context-meta">Type: <b>{source_type.upper()}</b> | RRF Score: <b>{score}</b></div>
                        <div class="context-text">{chunk['text']}</div>
                    </div>
                """, unsafe_allow_html=True)
        else:
            st.info("No context has been retrieved yet. Enter a Jira ID and click 'Retrieve RAG Context' to load specs.")

    # Show Generated Test Cases Full-Width at the bottom
    if st.session_state.generated_testcases:
        st.markdown("---")
        st.subheader("📋 Generated Manual Test Scripts")
        st.markdown(st.session_state.generated_testcases)
        
        # Download Action
        st.download_button(
            label="💾 Download Test Scripts Markdown",
            data=st.session_state.generated_testcases,
            file_name=f"generated_test_cases_{st.session_state.current_ticket_id}.md",
            mime="text/markdown",
            use_container_width=True
        )

# Tab 2: Graph DB Explorer
with tab_explorer:
    st.subheader("🔍 Knowledge Graph Explorer")
    st.write("Browse and search semantic entities and relationships extracted via GraphRAG.")
    
    try:
        graph = gdb.load_graph()
        
        # Build Dataframes
        entities = []
        relationships = []
        
        for node, attr in graph.nodes(data=True):
            if attr.get("type") == "entity":
                entities.append({
                    "Name": node,
                    "Classification": attr.get("attributes", {}).get("type", "Entity"),
                    "Description": attr.get("attributes", {}).get("description", "")
                })
                
        for u, v, attr in graph.edges(data=True):
            relationships.append({
                "Source Entity": u,
                "Target Entity": v,
                "Relation Detail": attr.get("description", "")
            })
            
        col_ent, col_rel = st.columns(2)
        
        with col_ent:
            st.markdown(f"### 🏷️ Extracted Entities ({len(entities)})")
            search_ent = st.text_input("Filter Entities by Name/Type", placeholder="e.g. Password")
            if entities:
                filtered_ent = [e for e in entities if search_ent.lower() in e["Name"].lower() or search_ent.lower() in e["Classification"].lower()]
                st.dataframe(filtered_ent, use_container_width=True)
            else:
                st.info("No entities found in graph.")
                
        with col_rel:
            st.markdown(f"### 🔗 Extracted Relationships ({len(relationships)})")
            search_rel = st.text_input("Filter Relationships by Entity Name", placeholder="e.g. User")
            if relationships:
                filtered_rel = [r for r in relationships if search_rel.lower() in r["Source Entity"].lower() or search_rel.lower() in r["Target Entity"].lower() or search_rel.lower() in r["Relation Detail"].lower()]
                st.dataframe(filtered_rel, use_container_width=True)
            else:
                st.info("No relationships found in graph.")
                
        # Neighbor Lookup Section
        st.markdown("---")
        st.markdown("### 🗺️ Entity Relationship Lookup")
        if entities:
            node_names = sorted([e["Name"] for e in entities])
            selected_node = st.selectbox("Select an Entity Node to view its immediate connections:", node_names)
            
            if selected_node:
                # Find connected edges
                incoming = []
                outgoing = []
                for u, v, attr in graph.edges(data=True):
                    if u == selected_node:
                        outgoing.append({"Target Entity": v, "Relation": attr.get("description", "")})
                    elif v == selected_node:
                        incoming.append({"Source Entity": u, "Relation": attr.get("description", "")})
                        
                col_in, col_out = st.columns(2)
                with col_in:
                    st.markdown(f"**Incoming Connections to** `{selected_node}`:")
                    if incoming:
                        st.table(incoming)
                    else:
                        st.write("No incoming connections.")
                with col_out:
                    st.markdown(f"**Outgoing Connections from** `{selected_node}`:")
                    if outgoing:
                        st.table(outgoing)
                    else:
                        st.write("No outgoing connections.")
                        
    except Exception as e:
        st.error(f"Could not load Knowledge Graph: {e}")

# Tab 3: Retrieval Filters Config
with tab_filters:
    st.subheader("⚙️ RAG Metadata Filters Configuration")
    st.write("Dynamically configure the statuses and assignees allowed in the hybrid retrieval stage.")
    
    # Load Current filters
    filters_data = load_filters()
    jira_filters = filters_data.get("jira", {})
    
    current_statuses = jira_filters.get("allowed_statuses", [])
    current_allowed_assignees = jira_filters.get("allowed_assignees", [])
    current_ignored_assignees = jira_filters.get("ignored_assignees", [])
    
    # UI form to edit
    with st.form("filters_form"):
        st.markdown("#### Jira Ticket Metadata Filters")
        
        # Allowed Statuses input
        statuses_str = st.text_area(
            "Allowed Statuses (comma-separated)",
            value=", ".join(current_statuses),
            help="Only retrieval chunks belonging to tickets with these statuses will be sent to context."
        )
        
        # Allowed Assignees input
        allowed_assignees_str = st.text_area(
            "Allowed Assignees (comma-separated, leave blank to allow all except ignored)",
            value=", ".join(current_allowed_assignees),
            help="If specified, only tickets matching these assignees (substring match) will be included."
        )
        
        # Ignored Assignees input
        ignored_assignees_str = st.text_area(
            "Ignored Assignees (comma-separated)",
            value=", ".join(current_ignored_assignees),
            help="Tickets matching these assignees (substring match) will be completely ignored."
        )
        
        btn_save_filters = st.form_submit_button("💾 Save Filters Configuration")
        
        if btn_save_filters:
            # Parse inputs into clean lists
            new_statuses = [s.strip() for s in statuses_str.split(",") if s.strip()]
            new_allowed_assignees = [a.strip() for a in allowed_assignees_str.split(",") if a.strip()]
            new_ignored_assignees = [i.strip() for i in ignored_assignees_str.split(",") if i.strip()]
            
            updated_filters = {
                "jira": {
                    "allowed_statuses": new_statuses,
                    "allowed_assignees": new_allowed_assignees,
                    "ignored_assignees": new_ignored_assignees
                }
            }
            
            try:
                RETRIEVAL_FILTERS_PATH.parent.mkdir(exist_ok=True)
                with open(RETRIEVAL_FILTERS_PATH, "w", encoding="utf-8") as f:
                    json.dump(updated_filters, f, indent=2, ensure_ascii=False)
                st.success("retrieval_filters.json updated successfully!")
                st.rerun()
            except Exception as e:
                st.error(f"Error saving filters: {e}")
