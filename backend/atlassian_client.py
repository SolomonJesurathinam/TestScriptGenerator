import sys
import re
import requests
from requests.auth import HTTPBasicAuth
from pathlib import Path

# Add project root to sys.path to allow direct execution
sys.path.append(str(Path(__file__).resolve().parent.parent))
from config import JIRA_URL, JIRA_EMAIL, JIRA_API_TOKEN

# Setup Basic Auth
_auth = None
if JIRA_EMAIL and JIRA_API_TOKEN:
    _auth = HTTPBasicAuth(JIRA_EMAIL, JIRA_API_TOKEN)

_headers = {
    "Accept": "application/json",
    "Content-Type": "application/json"
}

def get_auth():
    """Returns the basic auth handler for requests."""
    global _auth
    if not _auth:
        raise ValueError("Atlassian credentials are not configured in .env file.")
    return _auth

def extract_text_from_adf(node) -> str:
    """Recursively extracts plain text from Atlassian Document Format (ADF) JSON structure."""
    if not node:
        return ""
    if isinstance(node, str):
        return node
    if isinstance(node, dict):
        text_parts = []
        if node.get("type") == "text":
            text_parts.append(node.get("text", ""))
        
        # If it is a paragraph or bullet, add spacing
        node_type = node.get("type", "")
        
        children = node.get("content", [])
        if isinstance(children, list):
            for child in children:
                text_parts.append(extract_text_from_adf(child))
                
        result = "".join(text_parts)
        if node_type in ["paragraph", "heading", "listItem"]:
            return result + "\n"
        return result
        
    if isinstance(node, list):
        return "".join(extract_text_from_adf(item) for item in node)
        
    return ""

def clean_html(html_text: str) -> str:
    """Converts Confluence storage format (HTML/XML) to clean, readable plain text."""
    if not html_text:
        return ""
    
    # Replace common tags with structural spacing
    text = html_text
    text = re.sub(r'<h1>', '\n# ', text)
    text = re.sub(r'<h2>', '\n## ', text)
    text = re.sub(r'<h3>', '\n### ', text)
    text = re.sub(r'<p>', '\n', text)
    text = re.sub(r'<br\s*/?>', '\n', text)
    text = re.sub(r'<li>', '\n* ', text)
    text = re.sub(r'<tr>', '\n', text)
    text = re.sub(r'<td[^>]*>', ' | ', text)
    
    # Strip remaining XML/HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    
    # Normalize multiple newlines and spaces
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n\s*\n', '\n\n', text)
    
    return text.strip()

def parse_confluence_page_id(url_or_id: str) -> str:
    """Extracts numeric page ID from a Confluence URL or returns it directly if it is already an ID."""
    url_or_id = url_or_id.strip()
    if url_or_id.isdigit():
        return url_or_id
        
    # Match standard patterns like /pages/12345/Title or pageId=12345
    patterns = [
        r'/pages/(\d+)',
        r'pageId=(\d+)',
        r'pages/viewpage\.action\?pageId=(\d+)'
    ]
    for pattern in patterns:
        match = re.search(pattern, url_or_id)
        if match:
            return match.group(1)
            
    # Fallback: find any run of 5+ digits in the URL which is likely the ID
    match = re.search(r'/(\d{5,})', url_or_id)
    if match:
        return match.group(1)
        
    raise ValueError(f"Could not parse Confluence Page ID from URL: {url_or_id}")

def fetch_jira_issues(jql: str) -> list[dict]:
    """
    Fetches issues from Jira using a JQL query.
    Returns a list of simplified issue dictionaries with summary, description, and comments.
    """
    auth = get_auth()
    url = f"{JIRA_URL}/rest/api/3/search/jql"
    
    issues = []
    start_at = 0
    max_results = 50
    
    while True:
        # Fetch key fields we need: summary, description, comments, labels, status, updated, epic/parent, assignee
        params = {
            "jql": jql,
            "fields": "summary,description,comment,labels,status,updated,parent,assignee",
            "startAt": start_at,
            "maxResults": max_results
        }
        
        response = requests.get(url, auth=auth, headers=_headers, params=params)
        if response.status_code != 200:
            raise Exception(f"Jira JQL Query failed: {response.status_code} - {response.text}")
            
        results = response.json()
        current_issues = results.get("issues", [])
        
        if not current_issues:
            break
            
        for item in current_issues:
            fields = item.get("fields", {})
            
            # Parse description (it can be string in API v2 or ADF dict in API v3)
            raw_desc = fields.get("description")
            description = ""
            if isinstance(raw_desc, dict):
                description = extract_text_from_adf(raw_desc)
            elif isinstance(raw_desc, str):
                description = raw_desc
                
            # Parse comments
            comments = []
            raw_comments = fields.get("comment", {}).get("comments", [])
            for c in raw_comments:
                body = c.get("body")
                c_text = extract_text_from_adf(body) if isinstance(body, dict) else str(body)
                comments.append({
                    "author": c.get("author", {}).get("displayName", "Unknown"),
                    "body": c_text.strip(),
                    "created": c.get("created")
                })
                
            parent = fields.get("parent", {})
            
            # Parse Assignee
            assignee_info = fields.get("assignee")
            assignee = assignee_info.get("displayName", "Unassigned") if assignee_info else "Unassigned"
            
            issues.append({
                "id": item.get("id"),
                "key": item.get("key"),
                "summary": fields.get("summary", ""),
                "description": description.strip(),
                "status": fields.get("status", {}).get("name", ""),
                "assignee": assignee,
                "labels": fields.get("labels", []),
                "updated": fields.get("updated", ""),
                "parent_key": parent.get("key"),
                "comments": comments
            })
            
        # Check if we've fetched all issues
        total = results.get("total", 0)
        start_at += len(current_issues)
        if start_at >= total:
            break
            
    return issues

def fetch_confluence_page(url_or_id: str) -> dict:
    """
    Fetches a Confluence page using page ID or URL.
    Returns page details including title, clean text body, and last updated timestamp.
    """
    auth = get_auth()
    page_id = parse_confluence_page_id(url_or_id)
    
    # Use Confluence v2 Page API
    url = f"{JIRA_URL}/wiki/api/v2/pages/{page_id}"
    params = {
        "body-format": "storage"
    }
    
    response = requests.get(url, auth=auth, headers=_headers, params=params)
    if response.status_code != 200:
        raise Exception(f"Failed to fetch Confluence page {page_id}: {response.status_code} - {response.text}")
        
    data = response.json()
    body_html = data.get("body", {}).get("storage", {}).get("value", "")
    clean_body = clean_html(body_html)
    
    return {
        "id": data.get("id"),
        "title": data.get("title", ""),
        "content": clean_body,
        "updated": data.get("version", {}).get("createdAt", ""),
        "version": data.get("version", {}).get("number", 1)
    }

if __name__ == "__main__":
    # Small test block
    import sys
    if len(sys.argv) < 2:
        print("Usage: python atlassian_client.py <jira_jql> OR <confluence_url/id>")
        sys.exit(1)
        
    query = sys.argv[1]
    try:
        if "http" in query and "wiki" in query or query.isdigit():
            print(f"Fetching Confluence page: {query}...")
            page = fetch_confluence_page(query)
            print("\n--- Confluence Page Title ---")
            print(page["title"])
            print("\n--- Confluence Page Content Preview ---")
            print(page["content"][:800])
            print(f"\n--> Success! Extracted {len(page['content'])} characters.")
        else:
            print(f"Running Jira JQL search: '{query}'...")
            issues = fetch_jira_issues(query)
            print(f"\nFound {len(issues)} issues:")
            
            # Set console output encoding to utf-8 safe printing
            def safe_print(text):
                print(text.encode(sys.stdout.encoding or 'utf-8', errors='replace').decode(sys.stdout.encoding or 'utf-8'))
                
            for issue in issues:
                safe_print(f"\n[{issue['key']}] {issue['summary']} (Status: {issue['status']})")
                safe_print(f"Description: {issue['description'][:200]}...")
                if issue['comments']:
                    safe_print(f"Comments ({len(issue['comments'])}): {issue['comments'][0]['author']}: {issue['comments'][0]['body'][:100]}...")
    except Exception as e:
        print(f"Error executing test: {e}")
