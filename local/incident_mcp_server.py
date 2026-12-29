"""
Incident Response MCP Server (local build)
==========================================
A minimal Model Context Protocol server exposing mock IT incident-response
tools. Built with FastMCP from the official Python SDK (`pip install "mcp[cli]"`).

MOCK DATA ONLY: no real systems, no real data.

Run options
-----------
1. Inspector (visual tool explorer):
       mcp dev incident_mcp_server.py

2. stdio (for VS Code agent mode / Claude Desktop via mcp.json):
       python incident_mcp_server.py

3. Streamable HTTP (the transport Copilot Studio and Azure expect):
       python incident_mcp_server.py --http
   Serves at http://127.0.0.1:8000/mcp

Key idea: each @mcp.tool() function's NAME, TYPE HINTS and DOCSTRING are
what the model "sees" when it decides which tool to call. Write them for
the model, not just for people.
"""

import sys
from datetime import datetime, timezone

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("incident-response")

# ---------------------------------------------------------------------------
# Mock state (in memory; resets on restart)
# ---------------------------------------------------------------------------

INCIDENTS: dict[str, dict] = {
    "INC-1001": {
        "id": "INC-1001",
        "title": "CRM integration jobs failing",
        "severity": "P2",
        "status": "open",
        "category": "integration",
        "assigned_to": None,
        "opened_at": "2026-06-10T13:05:00Z",
        "updates": [],
    },
    "INC-1002": {
        "id": "INC-1002",
        "title": "Dataverse sync latency above SLA",
        "severity": "P3",
        "status": "open",
        "category": "data-platform",
        "assigned_to": None,
        "opened_at": "2026-06-10T14:22:00Z",
        "updates": [],
    },
    "INC-1003": {
        "id": "INC-1003",
        "title": "SSO login failures for EU users",
        "severity": "P1",
        "status": "open",
        "category": "identity",
        "assigned_to": None,
        "opened_at": "2026-06-10T15:47:00Z",
        "updates": [],
    },
}

RUNBOOKS: dict[str, str] = {
    "integration": (
        "1) Check integration user token expiry. 2) Verify middleware queue depth. "
        "3) Replay failed jobs from DLQ. 4) If >30 min, escalate to platform team."
    ),
    "data-platform": (
        "1) Check Dataverse service health. 2) Review sync job concurrency. "
        "3) Throttle non-critical pipelines. 4) Notify data stewards if lag >1 hr."
    ),
    "identity": (
        "1) Check IdP status page. 2) Validate token signing cert expiry. "
        "3) Failover to secondary IdP if cert issue. 4) P1: open bridge call."
    ),
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------------
# Tools: the agent-facing surface
# ---------------------------------------------------------------------------

@mcp.tool()
def list_open_incidents() -> list[dict]:
    """List all currently open IT incidents with id, title, severity, and status.

    Use this first to discover active incidents before acting on any of them.
    """
    return [i for i in INCIDENTS.values() if i["status"] == "open"]


@mcp.tool()
def get_incident(incident_id: str) -> dict:
    """Get full details for a single incident by its id (e.g. 'INC-1001').

    Returns severity, category, assignment, and the update history.
    """
    incident = INCIDENTS.get(incident_id)
    if incident is None:
        return {"error": f"No incident found with id '{incident_id}'."}
    return incident


@mcp.tool()
def get_runbook(category: str) -> str:
    """Retrieve the response runbook for an incident category.

    Valid categories: integration, data-platform, identity.
    Use the incident's 'category' field from get_incident to pick the runbook.
    """
    runbook = RUNBOOKS.get(category)
    if runbook is None:
        return f"No runbook for category '{category}'. Valid: {', '.join(RUNBOOKS)}."
    return runbook


@mcp.tool()
def acknowledge_incident(incident_id: str, engineer: str) -> dict:
    """Assign an incident to an engineer and mark it acknowledged.

    This is a STATE-CHANGING action. In a production design, this is where
    human-in-the-loop approval would gate execution.
    """
    incident = INCIDENTS.get(incident_id)
    if incident is None:
        return {"error": f"No incident found with id '{incident_id}'."}
    incident["assigned_to"] = engineer
    incident["status"] = "acknowledged"
    incident["updates"].append({"at": _now(), "event": f"Acknowledged by {engineer}."})
    return incident


@mcp.tool()
def post_status_update(incident_id: str, message: str) -> dict:
    """Post a status update to the incident channel (mock Microsoft Teams post).

    Appends the message to the incident's update history and returns a
    confirmation. In production this would call the Microsoft Graph API.
    """
    incident = INCIDENTS.get(incident_id)
    if incident is None:
        return {"error": f"No incident found with id '{incident_id}'."}
    update = {"at": _now(), "event": f"[Teams] {message}"}
    incident["updates"].append(update)
    return {"posted": True, "incident_id": incident_id, "update": update}


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    if "--http" in sys.argv:
        # Streamable HTTP: the transport Copilot Studio and Azure Functions use.
        mcp.run(transport="streamable-http")
    else:
        # stdio: what VS Code agent mode and Claude Desktop launch locally.
        mcp.run()
