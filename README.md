# Jira + Gemini AI Ticket Triage Engine

An automated, closed-loop IT Service Desk triage pipeline built with **Python**, **Jira Cloud REST API v3**, **Google Gemini (`gemini-3.5-flash-lite`)**, and **Pydantic**.

## What It Does
1. **Pulls live tickets** from a Jira Cloud project via the JQL search API (`/rest/api/3/search/jql`).
2. **Extracts plain text** from Jira's Atlassian Document Format (ADF) JSON descriptions.
3. **Classifies each ticket** using Gemini with structured output enforced by a Pydantic schema (`category`, `urgency`, `suggested_fix`, `needs_escalation`).
4. **Posts the triage summary back** onto the original Jira ticket as a live comment (`/rest/api/3/issue/{key}/comment`).

## Architecture
```text
Jira Cloud (KAN)
   │  POST /rest/api/3/search/jql
   ▼
Python Pipeline (jira_triage.py)
   │  ADF Text Extraction → Pydantic Schema
   ▼
Google Gemini API (gemini-3.5-flash-lite)
   │  Strict JSON Output
   ▼
Jira Cloud (KAN)
   │  POST /rest/api/3/issue/{key}/comment
   ▼
Live AI Triage Comment on Ticket
```

## Sample Output
```json
{
  "category": "Security",
  "urgency": "Critical",
  "suggested_fix": "Immediately revoke all active sessions for the user and force a password reset. Escalate to the Security Operations Center (SOC) to investigate potential credential compromise.",
  "needs_escalation": true
}
```

## Setup & Usage

1. **Clone the repository**
   ```bash
   git clone [https://github.com/sravanth3108/jira-ai-triage.git](https://github.com/sravanth3108/jira-ai-triage.git)
   cd jira-ai-triage
   ```

2. **Create a virtual environment & install dependencies**
   ```bash
   python -m venv venv
   # Windows:
   .\venv\Scripts\Activate.ps1
   # Mac/Linux:
   source venv/bin/activate

   pip install google-genai pydantic requests python-dotenv
   ```

3. **Configure environment variables**
   Create a `.env` file in the root directory:
   ```env
   GEMINI_API_KEY=your_gemini_api_key
   JIRA_DOMAIN=your-site.atlassian.net
   JIRA_EMAIL=your_email@example.com
   JIRA_API_TOKEN=your_jira_api_token
   JIRA_PROJECT_KEY=KAN
   ```

4. **Run the pipeline**
   ```bash
   python jira_triage.py
   ```

## Security Note
- `.env` and `venv/` are excluded via `.gitignore` so API keys and tokens are never committed.
- Intended for personal/sandbox Jira instances rather than production enterprise data without proper security review.

## Next Steps (Roadmap)
- Add a local **RAG** knowledge base (Chroma) so triage fixes cite actual IT troubleshooting documentation.
- Wrap the pipeline in a **FastAPI** webhook endpoint triggered automatically when new Jira tickets are created.
