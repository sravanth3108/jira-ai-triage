import os
import json
import requests
from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel, Field, fields

class TicketTriage(BaseModel):
    category: str = Field(description="e.g. Network, Access/IAM, Hardware, Software, Security")
    urgency: str = Field(description="Low, Medium, High, or Critical")
    suggested_fix: str = Field(description="Actionable Tier-1 troubleshooting steps in 1-2 sentences")
    needs_escalation: bool = Field(description="True if Tier-2/Security/Engineering must handle it")

load_dotenv()

def fetch_jira_tickets(limit=5):
    domain = os.getenv("JIRA_DOMAIN")
    email = os.getenv("JIRA_EMAIL")
    token = os.getenv("JIRA_API_TOKEN")
    project_key = os.getenv("JIRA_PROJECT_KEY")

    url = f"https://{domain}/rest/api/3/search/jql"
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json"
    }
    payload = {
        "jql": f"project = {project_key} ORDER BY created DESC",
        "maxResults": limit,
        "fields": ["summary", "description"]
    }

    response= requests.post(url, headers=headers, auth=(email, token), json=payload, timeout = 15)
    response.raise_for_status()
    return response.json().get("issues", [])
    
def extract_text_from_adf(adf_node):
    if not adf_node:
        return ""
    if isinstance(adf_node, str):
        return adf_node
    texts = []
    if adf_node.get("type") == "text":
        texts.append(adf_node.get("text", ""))
    for child in adf_node.get("content", []):
        texts.append(extract_text_from_adf(child))
    return " ".join(texts)  


client = genai.Client()

def triage_issue(issue):
    key = issue.get("key", "UNKNOWN")
    fields = issue.get("fields", {})
    summary = fields.get("summary", "")
    description = extract_text_from_adf(fields.get("description"))

    prompt = f"""Analyze this IT Service Desk Jira ticket and classify it:
Ticket: {key}
Summary: {summary}
Description: {description}"""

    interaction = client.interactions.create(
        model="gemini-3.5-flash-lite",
        system_instruction="You are an expert Tier-1 IT Service Desk triage engineer.",
        input=prompt,
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": TicketTriage.model_json_schema(),
        },
    )
    return TicketTriage.model_validate_json(interaction.output_text)


def post_jira_comment(issue_key, triage_result):
    domain = os.getenv("JIRA_DOMAIN")
    email = os.getenv("JIRA_EMAIL")
    token = os.getenv("JIRA_API_TOKEN")

    url = f"https://{domain}/rest/api/3/issue/{issue_key}/comment"
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json"
    }

    # Format the structured Pydantic object into a clean, readable comment
    comment_text = (
        f"🤖 AI Triage Summary\n"
        f"• Category: {triage_result.category}\n"
        f"• Urgency: {triage_result.urgency}\n"
        f"• Needs Escalation: {triage_result.needs_escalation}\n"
        f"• Suggested Fix: {triage_result.suggested_fix}"
    )

    # Jira Cloud v3 requires comments to be wrapped in ADF (Atlassian Document Format)
    payload = {
        "body": {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "paragraph",
                    "content": [
                        {
                            "type": "text",
                            "text": comment_text
                        }
                    ]
                }
            ]
        }
    }

    response = requests.post(url, headers=headers, auth=(email, token), json=payload, timeout=15)
    response.raise_for_status()
    return response.json()

if __name__ == "__main__":
    print("Pulling live issues from Jira...")
    issues = fetch_jira_tickets(limit=5)
    print(f"Found {len(issues)} issues.\n")

    for issue in issues:
        key = issue["key"]
        result = triage_issue(issue)
        print(f"=== {key}: {issue['fields'].get('summary')} ===")
        print(json.dumps(result.model_dump(), indent=2))

        post_jira_comment(key, result)
        print(f"-> Posted AI triage comment to {key}\n")