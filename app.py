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
from backend.indexer import sync_local_docs_folder, sync_jira_tickets, sync_confluence_pages, get_synced_resources

def format_timestamp(ts_str: str) -> str:
    if not ts_str or ts_str == "Unknown":
        return "N/A"
    try:
        import pandas as pd
        # Parse and convert to local system timezone
        dt = pd.to_datetime(ts_str)
        local_dt = dt.to_pydatetime().astimezone()
        return local_dt.strftime("%Y-%m-%d %H:%M")
    except Exception:
        try:
            clean_ts = ts_str.replace("T", " ")
            if "." in clean_ts:
                clean_ts = clean_ts.split(".")[0]
            return clean_ts[:16]
        except Exception:
            return ts_str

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
            background-color: #0A0E17;
            color: #E2E8F0;
            font-family: 'Inter', 'Outfit', sans-serif;
        }
        
        /* Premium Header Styling */
        .main-header {
            font-size: 2.6rem;
            font-weight: 800;
            background: linear-gradient(90deg, #00f2fe 0%, #4facfe 50%, #a15dfb 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 0.2rem;
            letter-spacing: -0.5px;
        }
        .sub-header {
            font-size: 1.05rem;
            color: #94A3B8;
            margin-bottom: 2rem;
            font-weight: 450;
        }
        
        /* Custom Cards for Context Blocks */
        .context-card {
            background: rgba(30, 41, 59, 0.45);
            border-left: 4px solid #00f2fe;
            border-right: 1px solid rgba(255, 255, 255, 0.05);
            border-top: 1px solid rgba(255, 255, 255, 0.05);
            border-bottom: 1px solid rgba(255, 255, 255, 0.05);
            padding: 1.25rem;
            border-radius: 10px;
            margin-bottom: 1.25rem;
            box-shadow: 0 8px 16px rgba(0,0,0,0.15);
            backdrop-filter: blur(8px);
            transition: all 0.3s ease;
        }
        .context-card:hover {
            transform: translateY(-2px);
            border-left-color: #4facfe;
            box-shadow: 0 12px 20px rgba(0,242,254,0.15);
        }
        .context-title {
            font-weight: 700;
            font-size: 1.15rem;
            color: #00f2fe;
            margin-bottom: 0.4rem;
        }
        .context-meta {
            font-size: 0.85rem;
            color: #94A3B8;
            margin-bottom: 0.75rem;
        }
        .context-text {
            font-size: 0.95rem;
            line-height: 1.6;
            color: #E2E8F0;
        }

        /* Glassmorphic custom container card */
        .glass-card {
            background: rgba(22, 30, 49, 0.6);
            border: 1px solid rgba(255, 255, 255, 0.07);
            border-radius: 12px;
            padding: 1.25rem;
            margin-bottom: 1.25rem;
            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.25);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
        }

        /* Sidebar Stats Panel */
        .sidebar-stat-card {
            background: rgba(20, 27, 45, 0.7);
            border-radius: 10px;
            padding: 1rem;
            border: 1px solid rgba(255, 255, 255, 0.05);
            margin-bottom: 0.8rem;
            text-align: center;
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        }
        .sidebar-stat-val {
            font-size: 1.8rem;
            font-weight: 800;
            color: #00f2fe;
        }
        .sidebar-stat-label {
            font-size: 0.85rem;
            color: #94A3B8;
            font-weight: 500;
        }
        
        /* Badges styling */
        .badge {
            display: inline-block;
            padding: 0.2rem 0.5rem;
            font-size: 0.75rem;
            font-weight: 700;
            line-height: 1;
            text-align: center;
            white-space: nowrap;
            vertical-align: middle;
            border-radius: 6px;
            color: #ffffff !important;
            margin-left: 0.25rem;
            margin-right: 0.25rem;
        }
        
        /* Buttons styling */
        div.stButton > button {
            border-radius: 8px;
            font-weight: 700;
            padding: 0.6rem 1.5rem;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
            background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
            border: 1px solid rgba(255,255,255,0.08);
            color: #eceff4;
        }
        div.stButton > button:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 15px rgba(0,242,254,0.15);
            border-color: #00f2fe;
            color: #00f2fe;
        }
        
        /* Primary button styling */
        div.stButton > button[type="primary"] {
            background: linear-gradient(90deg, #00f2fe 0%, #4facfe 100%) !important;
            color: #0E1117 !important;
            border: none !important;
        }
        div.stButton > button[type="primary"]:hover {
            box-shadow: 0 8px 20px rgba(0,242,254,0.45) !important;
            color: #0E1117 !important;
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

def render_step_header(step_num, title, status):
    if status == "active":
        color = "#00f2fe"
        bg = "rgba(0, 242, 254, 0.1)"
        border = "1px solid rgba(0, 242, 254, 0.3)"
        icon = "🔵"
        status_lbl = "ACTIVE"
    elif status == "completed":
        color = "#10b981"
        bg = "rgba(16, 185, 129, 0.1)"
        border = "1px solid rgba(16, 185, 129, 0.3)"
        icon = "🟢"
        status_lbl = "COMPLETED"
    else: # locked
        color = "#64748b"
        bg = "rgba(100, 116, 139, 0.05)"
        border = "1px solid rgba(100, 116, 139, 0.1)"
        icon = "🔒"
        status_lbl = "LOCKED"
        
    html = f"""
    <div style="
        background: {bg};
        border: {border};
        border-radius: 8px;
        padding: 0.75rem 1rem;
        margin-top: 1rem;
        margin-bottom: 0.8rem;
        display: flex;
        align-items: center;
        justify-content: space-between;
    ">
        <span style="font-weight: bold; color: {color}; font-size: 1.05rem;">
            {icon} Step {step_num}: {title}
        </span>
        <span style="
            background: rgba(255,255,255,0.05);
            border: 1px solid {color};
            border-radius: 4px;
            font-size: 0.75rem;
            padding: 0.15rem 0.4rem;
            color: {color};
            font-weight: bold;
            letter-spacing: 0.5px;
        ">
            {status_lbl}
        </span>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)

def parse_markdown_tables(md_text: str) -> dict:
    """
    Parses a markdown string containing markdown tables into pandas DataFrames.
    Returns:
        dict: A dictionary mapping sheet names to DataFrames.
    """
    import re
    import pandas as pd
    
    lines = [line.strip() for line in md_text.splitlines()]
    
    tables = []
    current_table_rows = []
    current_title = "Sheet"
    
    for line in lines:
        if line.startswith("#"):
            if current_table_rows:
                tables.append((current_title, current_table_rows))
                current_table_rows = []
            current_title = line.strip("#").strip()
        elif line.startswith("|"):
            if re.match(r'^\|[\s:\-\|]+$', line):
                continue
            cells = []
            for cell in line.split("|")[1:-1]:
                val = cell.strip()
                # Clean up <br> tags and replace with newlines for comfortable multiline rendering in Excel
                val = re.sub(r'\s*<br\s*/?>\s*', '\n', val, flags=re.IGNORECASE)
                cells.append(val)
            current_table_rows.append(cells)
            
    if current_table_rows:
        tables.append((current_title, current_table_rows))
        
    dfs = {}
    for title, rows in tables:
        if len(rows) > 1:
            headers = rows[0]
            data = rows[1:]
            clean_data = []
            for r in data:
                if len(r) < len(headers):
                    r = r + [""] * (len(headers) - len(r))
                elif len(r) > len(headers):
                    r = r[:len(headers)]
                clean_data.append(r)
                
            clean_title = re.sub(r'[\\/*?:\[\]]', '', title)[:30]
            if not clean_title:
                clean_title = f"Table_{len(dfs)+1}"
                
            dfs[clean_title] = pd.DataFrame(clean_data, columns=headers)
            
    if not dfs:
        dfs["Test Cases"] = pd.DataFrame([{"Content": md_text}])
        
    return dfs

def dataframes_to_excel_bytes(dfs: dict) -> bytes:
    import io
    import pandas as pd
    from openpyxl.styles import Font, PatternFill, Alignment
    
    combined_df = pd.DataFrame()
    for sheet_name, df in dfs.items():
        if not df.empty:
            # Check if the dataframe is a raw text fallback
            if "Content" in df.columns and len(df.columns) == 1:
                combined_df = df
                break
            if combined_df.empty:
                combined_df = df
            else:
                # Concatenate with alignment
                combined_df = pd.concat([combined_df, df], ignore_index=True)
                
    if combined_df.empty:
        combined_df = pd.DataFrame([{"Content": "No test cases generated."}])
        
    towrite = io.BytesIO()
    with pd.ExcelWriter(towrite, engine='openpyxl') as writer:
        combined_df.to_excel(writer, sheet_name="Test Cases", index=False)
        
        workbook = writer.book
        worksheet = writer.sheets["Test Cases"]
        
        # Styles for a premium look
        header_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid") # Dark Slate Header
        header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        
        cell_font = Font(name="Segoe UI", size=10)
        cell_alignment = Alignment(vertical="center", wrap_text=True)
        
        # Format headers
        for col_num in range(1, len(combined_df.columns) + 1):
            cell = worksheet.cell(row=1, column=col_num)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            
        # Format data cells and set row height
        worksheet.row_dimensions[1].height = 28 # Taller header row
        
        for r_idx in range(2, worksheet.max_row + 1):
            worksheet.row_dimensions[r_idx].height = 24 # Comfortable row height
            for c_idx in range(1, worksheet.max_column + 1):
                cell = worksheet.cell(row=r_idx, column=c_idx)
                cell.font = cell_font
                cell.alignment = cell_alignment
                
        # Auto-fit column widths
        for col in worksheet.columns:
            max_len = 0
            col_letter = col[0].column_letter
            for cell in col:
                val = str(cell.value or '')
                # Handle line breaks by measuring the longest line
                val_lines = val.split('\n')
                max_len = max(max_len, max(len(l) for l in val_lines) if val_lines else 0)
            
            # Set width with bounds to look neat
            worksheet.column_dimensions[col_letter].width = min(max(max_len + 4, 15), 55)
            
    towrite.seek(0)
    return towrite.getvalue()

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
tab_gen, tab_kb, tab_explorer, tab_filters = st.tabs([
    "🚀 Test Case Generator", 
    "📚 Synced Knowledge", 
    "🔍 Graph DB Explorer", 
    "⚙️ Retrieval Filters"
])

# Tab 1: Test Case Generator
with tab_gen:
    col_input, col_info = st.columns([2, 3])
    
    # Determine step statuses
    step1_status = "active"
    step2_status = "locked"
    step3_status = "locked"

    if st.session_state.ticket:
        step1_status = "completed"
        if st.session_state.context_chunks:
            step2_status = "completed"
            step3_status = "active"
            if st.session_state.generated_testcases:
                step3_status = "completed"
        else:
            step2_status = "active"

    with col_input:
        # Step 1: Get Story Details
        render_step_header(1, "Get User Story Details", step1_status)
        ticket_id = st.text_input("Jira Ticket ID", value=st.session_state.current_ticket_id, placeholder="e.g. KAN-4, KAN-6").strip()
        
        btn_fetch_story = st.button("🎫 Get Story Details", type="primary", use_container_width=True)
        
        if btn_fetch_story:
            if ticket_id:
                st.session_state.current_ticket_id = ticket_id
                # Reset downstream states on a fresh ticket fetch
                st.session_state.ticket = None
                st.session_state.context_chunks = None
                st.session_state.generated_testcases = None
                
                with st.spinner(f"Fetching details for {ticket_id}..."):
                    ticket = get_jira_ticket_details(ticket_id)
                    st.session_state.ticket = ticket
                    st.rerun()
            else:
                st.warning("Please enter a Jira Ticket ID.")
        
        # Display Ticket details if retrieved
        if st.session_state.ticket:
            ticket = st.session_state.ticket
            st.markdown(f"""
                <div class="glass-card" style="padding: 1rem; border-left: 4px solid #10b981; margin-top: 0.5rem; margin-bottom: 0.5rem;">
                    <div style="font-weight: bold; color: #10b981; margin-bottom: 0.25rem;">🎫 Target Ticket: {ticket['key']}</div>
                    <div style="font-size: 0.95rem; font-weight: 600; margin-bottom: 0.5rem;">{ticket['summary']}</div>
                    <div style="font-size: 0.85rem; color: #94a3b8;">
                        Status: <span class="badge" style="background-color: #3b82f6;">{ticket['status']}</span> | 
                        Assignee: <span class="badge" style="background-color: #64748b;">{ticket['assignee']}</span>
                    </div>
                </div>
            """, unsafe_allow_html=True)
            
            with st.expander("🔍 Show Story Description & Comments"):
                st.markdown("**Description:**")
                st.text(ticket['description'])
                if ticket.get('comments'):
                    st.markdown("**Comments:**")
                    st.text(ticket['comments'])
        
        # Step 2: Retrieve Specs Context (RAG)
        render_step_header(2, "Retrieve Specs Context (RAG)", step2_status)
        if step2_status != "locked":
            btn_retrieve_rag = st.button("🔍 Retrieve RAG Context", type="primary", use_container_width=True)
            if btn_retrieve_rag:
                ticket = st.session_state.ticket
                st.session_state.generated_testcases = None
                
                with st.spinner("Running hybrid PageRank & vector retrieval..."):
                    query = f"{ticket['summary']} {ticket['description']}"
                    context_chunks = retrieve_relevant_context(query, top_n=5)
                    st.session_state.context_chunks = context_chunks
                    st.rerun()
        else:
            st.info("Complete Step 1 to unlock this step.")
            
        # Step 3: Generate Test Cases
        render_step_header(3, "Generate Test Cases", step3_status)
        if step3_status != "locked":
            btn_generate = st.button("⚡ Generate Manual Test Scripts", type="primary", use_container_width=True)
            if btn_generate:
                with st.spinner("Generating test cases using OpenRouter..."):
                    try:
                        markdown_output = generate_test_scripts_with_context(
                            st.session_state.ticket,
                            st.session_state.context_chunks
                        )
                        st.session_state.generated_testcases = markdown_output
                        st.rerun()
                    except Exception as e:
                        st.error(f"Generation failed: {e}")
        else:
            st.info("Complete Step 2 to unlock this step.")

    with col_info:
        st.subheader("Retrieved Specifications & RAG Context")
        if st.session_state.context_chunks:
            st.write("Below are the top retrieved context segments matching this ticket, ranked by hybrid search:")
            for idx, chunk in enumerate(st.session_state.context_chunks):
                title = chunk["metadata"].get("title", "Unknown Source")
                source_type = chunk["metadata"].get("source_type", "document")
                score = chunk.get("rrf_score", 0.0)
                
                category = chunk.get("category")
                if not category:
                    from backend.ranking import is_approved_test_case
                    category = "approved_test_case" if is_approved_test_case(chunk["metadata"]) else "specification"
                
                if category == "approved_test_case":
                    badge_style = "background-color: #7b2cbf;"
                    label = "APPROVED TEST CASE"
                elif source_type == "jira":
                    badge_style = "background-color: #0052cc;"
                    label = "JIRA"
                elif source_type == "confluence":
                    badge_style = "background-color: #ff5630;"
                    label = "CONFLUENCE"
                else:
                    badge_style = "background-color: #36b37e;"
                    label = "FILE"
                
                st.markdown(f"""
                    <div class="context-card">
                        <div class="context-title">#{idx+1}. {title}</div>
                        <div style="font-size: 0.85rem; color: #94a3b8; margin-bottom: 0.5rem; line-height: 1.6;">
                            Type: <span class="badge" style="{badge_style}">{label}</span> | 
                            RRF Score: <b style="color: #00f2fe;">{score}</b> | 
                            Vector: <b>{chunk.get('vector_score', 0.0)}</b> | 
                            BM25: <b>{chunk.get('bm25_score', 0.0)}</b> | 
                            PageRank: <b>{chunk.get('pagerank_score', 0.0)}</b>
                        </div>
                        <div class="context-text">{chunk['text']}</div>
                    </div>
                """, unsafe_allow_html=True)
        elif st.session_state.ticket:
            st.info("💡 Ticket details loaded. Proceed to Step 2 and click 'Retrieve RAG Context' to load specifications.")
        else:
            st.info("💡 No context has been retrieved yet. Enter a Jira ID in Step 1 to load ticket details, then retrieve specifications in Step 2.")

    # Show Generated Test Cases Full-Width at the bottom
    if st.session_state.generated_testcases:
        from backend.exporters import (
            export_to_csv,
            export_to_gherkin,
            export_to_playwright_ts,
            score_test_suite,
        )

        st.markdown("---")
        st.subheader("📋 Generated Manual Test Scripts")

        # QA Coverage & Quality Score Banner
        q_report = score_test_suite(st.session_state.generated_testcases)
        q_col1, q_col2, q_col3, q_col4 = st.columns(4)
        q_col1.metric("QA Quality Score", f"{q_report['score']}/100")
        q_col2.metric("Total Test Cases", q_report["total_cases"])
        q_col3.metric("Edge / Negative", q_report["breakdown"]["edge_or_negative"])
        q_col4.metric("Security / Boundary", q_report["breakdown"]["security_or_boundary"])
        if q_report["suggestions"]:
            st.info("Coverage hints: " + " · ".join(q_report["suggestions"]))

        st.markdown(st.session_state.generated_testcases)
        
        # Multi-Format Download Actions
        tid = st.session_state.current_ticket_id or "suite"
        col_dl_md, col_dl_xlsx, col_dl_bdd, col_dl_pw, col_dl_csv = st.columns(5)
        with col_dl_md:
            st.download_button(
                label="💾 Markdown",
                data=st.session_state.generated_testcases,
                file_name=f"generated_test_cases_{tid}.md",
                mime="text/markdown",
                use_container_width=True
            )
        with col_dl_xlsx:
            try:
                dfs = parse_markdown_tables(st.session_state.generated_testcases)
                excel_bytes = dataframes_to_excel_bytes(dfs)
                st.download_button(
                    label="📊 Excel (XLSX)",
                    data=excel_bytes,
                    file_name=f"generated_test_cases_{tid}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )
            except Exception as ex:
                st.error(f"Excel error: {ex}")
        with col_dl_bdd:
            st.download_button(
                label="🥒 Gherkin (.feature)",
                data=export_to_gherkin(st.session_state.generated_testcases, feature_name=f"Ticket {tid}"),
                file_name=f"{tid}.feature",
                mime="text/plain",
                use_container_width=True
            )
        with col_dl_pw:
            st.download_button(
                label="🎭 Playwright (.spec.ts)",
                data=export_to_playwright_ts(st.session_state.generated_testcases, suite_name=f"Ticket {tid}"),
                file_name=f"{tid}.spec.ts",
                mime="text/plain",
                use_container_width=True
            )
        with col_dl_csv:
            st.download_button(
                label="📄 TestRail CSV",
                data=export_to_csv(st.session_state.generated_testcases),
                file_name=f"test_cases_{tid}.csv",
                mime="text/csv",
                use_container_width=True
            )

# Tab 2: Synced Knowledge Base
with tab_kb:
    st.subheader("📚 Synced Knowledge Base")
    st.write("Browse resources that have already been indexed in the RAG vector store and are available as context.")
    
    # Refresh button
    btn_refresh = st.button("🔄 Refresh Synced Resources")
    
    # Retrieve synced resources
    synced_resources = get_synced_resources()
    
    jira_list = synced_resources.get("jira", [])
    file_list = synced_resources.get("file", [])
    confluence_list = synced_resources.get("confluence", [])
    
    # Metric cards
    m_col1, m_col2, m_col3 = st.columns(3)
    with m_col1:
        st.markdown(f"""
            <div class="sidebar-stat-card" style="border-left: 4px solid #0052cc;">
                <div class="sidebar-stat-val" style="color: #0052cc;">{len(jira_list)}</div>
                <div class="sidebar-stat-label">Synced Jira Tickets</div>
            </div>
        """, unsafe_allow_html=True)
    with m_col2:
        st.markdown(f"""
            <div class="sidebar-stat-card" style="border-left: 4px solid #36b37e;">
                <div class="sidebar-stat-val" style="color: #36b37e;">{len(file_list)}</div>
                <div class="sidebar-stat-label">Synced Local Files</div>
            </div>
        """, unsafe_allow_html=True)
    with m_col3:
        st.markdown(f"""
            <div class="sidebar-stat-card" style="border-left: 4px solid #ff5630;">
                <div class="sidebar-stat-val" style="color: #ff5630;">{len(confluence_list)}</div>
                <div class="sidebar-stat-label">Synced Confluence Pages</div>
            </div>
        """, unsafe_allow_html=True)
        
    st.markdown("---")
    
    # Sub-tabs for each category
    kb_jira, kb_files, kb_confluence = st.tabs([
        "🎫 Jira Tickets", 
        "📁 Local Files", 
        "🔗 Confluence Pages"
    ])
    
    with kb_jira:
        st.markdown("### 🎫 Synced Jira Tickets")
        if jira_list:
            import pandas as pd
            df_jira = pd.DataFrame(jira_list)
            # Create a full URL column for the link config
            from config import JIRA_URL
            jira_base = (JIRA_URL or "").rstrip("/")
            df_jira["Ticket Link"] = df_jira["key"].apply(lambda k: f"{jira_base}/browse/{k}" if jira_base else "")
            df_jira["Last Updated"] = df_jira["timestamp"].apply(format_timestamp)
            
            # Ensure columns are in the correct order
            df_jira = df_jira[["Ticket Link", "summary", "status", "assignee", "Last Updated", "chunks"]]
            df_jira.columns = ["Ticket Link", "Summary/Title", "Status", "Assignee", "Last Updated", "Vector Chunks"]
            
            st.dataframe(
                df_jira,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Ticket Link": st.column_config.LinkColumn("Ticket Key", display_text=r"browse/([^/]+)")
                }
            )
        else:
            st.info("No Jira tickets synced yet.")
            
    with kb_files:
        st.markdown("### 📁 Synced Local Files")
        if file_list:
            import pandas as pd
            df_file = pd.DataFrame(file_list)
            df_file["Last Updated"] = df_file["timestamp"].apply(format_timestamp)
            df_file = df_file[["filename", "title", "type", "Last Updated", "chunks"]]
            df_file.columns = ["Filename", "Title", "Type", "Last Updated", "Vector Chunks"]
            st.dataframe(df_file, use_container_width=True, hide_index=True)
        else:
            st.info("No local files synced yet.")
            
    with kb_confluence:
        st.markdown("### 🔗 Synced Confluence Pages")
        if confluence_list:
            import pandas as pd
            df_conf = pd.DataFrame(confluence_list)
            from config import JIRA_URL
            jira_base = (JIRA_URL or "").rstrip("/")
            df_conf["Page Link"] = df_conf["id"].apply(lambda pid: f"{jira_base}/wiki/pages/viewpage.action?pageId={pid}" if jira_base else "")
            df_conf["Last Updated"] = df_conf["timestamp"].apply(format_timestamp)
            
            df_conf = df_conf[["Page Link", "title", "Last Updated", "chunks"]]
            df_conf.columns = ["Page Link", "Title", "Last Updated", "Vector Chunks"]
            
            st.dataframe(
                df_conf,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Page Link": st.column_config.LinkColumn("Page ID", display_text=r"pageId=(.+)")
                }
            )
        else:
            st.info("No Confluence pages synced yet.")

# Tab 3: Graph DB Explorer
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
