import sys
import json
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from config import DEFAULT_LLM_MODEL
from backend.graph_db import get_llm_client
from backend.ranking import retrieve_relevant_context
from backend.vector_db import get_collection
from backend.atlassian_client import fetch_jira_issues

def get_jira_ticket_details(ticket_key: str) -> dict:
    """
    Fetches the Jira ticket details from the Jira API.
    If the Jira API is offline, credentials are missing, or the issue is not found,
    falls back to retrieving the indexed document from the local Chroma DB.
    """
    ticket_key = ticket_key.strip()
    
    # 1. Try to fetch from Jira API
    try:
        jql = f"key = {ticket_key}"
        print(f"[Generator] Fetching ticket '{ticket_key}' from Jira API...")
        issues = fetch_jira_issues(jql)
        if issues:
            issue = issues[0]
            # Construct standard dictionary format
            return {
                "key": issue["key"],
                "summary": issue["summary"],
                "description": issue["description"],
                "status": issue["status"],
                "assignee": issue["assignee"],
                "comments": "\n".join([f"{c['author']}: {c['body']}" for c in issue.get("comments", [])])
            }
    except Exception as e:
        print(f"[Generator] Jira API fetch failed or skipped: {e}. Trying local fallback...")
        
    # 2. Local Fallback: retrieve from persistent Chroma DB
    try:
        collection = get_collection()
        res = collection.get(ids=[ticket_key], include=["metadatas", "documents"])
        if res and res.get("documents") and res.get("metadatas"):
            doc_text = res["documents"][0]
            meta = res["metadatas"][0]
            
            # Extract description and comments from raw ticket text or use defaults
            summary = meta.get("title", f"Jira Issue {ticket_key}")
            if ": " in summary:
                summary = summary.split(": ", 1)[1]
                
            return {
                "key": ticket_key,
                "summary": summary,
                "description": doc_text,
                "status": meta.get("status", "Unknown"),
                "assignee": meta.get("assignee", "Unassigned"),
                "comments": ""
            }
    except Exception as e:
        print(f"[Generator] Local Chroma DB fallback failed: {e}")
        
    # 3. Last resort fallback (return basic dict)
    return {
        "key": ticket_key,
        "summary": "Unknown Issue",
        "description": "No local or API data found for this ticket key.",
        "status": "Unknown",
        "assignee": "Unassigned",
        "comments": ""
    }

def generate_test_scripts_with_context(ticket: dict, context_chunks: list[dict]) -> str:
    """
    Assembles prompts and requests test script generation using pre-retrieved context chunks.
    """
    # Format the context text nicely
    formatted_context = ""
    for idx, chunk in enumerate(context_chunks):
        title = chunk["metadata"].get("title", "Unknown Doc")
        formatted_context += f"--- Context Block #{idx + 1} (Source: {title}) ---\n"
        formatted_context += f"{chunk['text']}\n\n"
        
    if not formatted_context:
        formatted_context = "No relevant background documentation or specifications found in the local knowledge base."
        
    # 3. Construct System Prompt
    system_prompt = (
        "You are an expert Senior QA Lead and Manual Tester. Your goal is to write high-quality, "
        "comprehensive, yet clean and concise manual test scripts based on a Jira User Story "
        "and retrieved technical specification documents.\n\n"
        "Instructions:\n"
        "1. DO NOT create junk or filler test cases. Focus on writing meaningful, high-value, "
        "and actionable scenarios that cover the main logical path, functional boundaries, and error flows.\n"
        "2. You MUST strictly align your test cases with the retrieved specifications and business rules "
        "in the Context. If a rule specifies a validation (e.g. password length 8-128 characters, "
        "or Luhn algorithm for credit cards, or tokenization), your test steps must test those specific bounds, "
        "and your Expected Results must list the exact UI error messages or behaviors defined in the context.\n"
        "3. Output two separate Markdown tables: one for 'Happy Path Workflows' and one for 'Edge Cases & Error Handling'.\n"
        "4. The Markdown tables must use these exact columns:\n"
        "| Test Case ID | Scenario Name | Pre-conditions | Test Steps | Expected Result / UI Error Message |\n\n"
        "Be professional, precise, and avoid verbose descriptions. Keep test steps clear and executable."
    )
    
    # 4. Construct User Prompt
    user_prompt = (
        f"JIRA TICKET DETAILS:\n"
        f"Key: {ticket['key']}\n"
        f"Summary: {ticket['summary']}\n"
        f"Status: {ticket['status']}\n"
        f"Assignee: {ticket['assignee']}\n"
        f"Description:\n{ticket['description']}\n\n"
        f"Comments:\n{ticket.get('comments', '')}\n\n"
        f"================================================\n"
        f"RETRIEVED SPECIFICATIONS & KNOWLEDGE BASE CONTEXT:\n"
        f"{formatted_context}\n"
        f"================================================\n\n"
        f"Generate the Happy Path and Edge Case manual test script tables now:"
    )
    
    # 5. Send to OpenRouter LLM client
    client = get_llm_client()
    print(f"[Generator] Requesting manual test cases from OpenRouter using {DEFAULT_LLM_MODEL}...")
    
    response = client.chat.completions.create(
        model=DEFAULT_LLM_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        max_tokens=2000,
        temperature=0.2
    )
    
    test_scripts_markdown = response.choices[0].message.content
    return test_scripts_markdown

def generate_test_scripts(ticket_key: str) -> str:
    """
    Full pipeline to generate test scripts:
    1. Fetches Jira ticket details.
    2. Uses summary & description to query GraphRAG hybrid retrieval.
    3. Feeds context and ticket details into OpenRouter to generate concise, high-value QA test cases.
    """
    # 1. Fetch ticket details
    ticket = get_jira_ticket_details(ticket_key)
    
    # 2. Retrieve relevant context from GraphRAG
    query = f"{ticket['summary']} {ticket['description']}"
    print(f"[Generator] Retrieving GraphRAG hybrid context for query: '{ticket['summary']}'...")
    context_chunks = retrieve_relevant_context(query, top_n=5)
    
    return generate_test_scripts_with_context(ticket, context_chunks)

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python generator.py <ticket_key>")
        sys.exit(1)
        
    key = sys.argv[1]
    output = generate_test_scripts(key)
    print("\n" + "="*40 + " GENERATED MANUAL TEST CASES " + "="*40 + "\n")
    print(output)
