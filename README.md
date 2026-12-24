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
