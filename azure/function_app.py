"""
Incident Response MCP Server: Azure Functions edition
=====================================================
The same mock tools as the local server, built on the Azure Functions MCP
extension. The Functions platform handles the protocol mechanics (JSON-RPC
framing, tool discovery, Streamable HTTP); you write only the tool logic.

Local:   func start   (Azure Functions Core Tools v4)
Deploy:  func azure functionapp publish <your-app-name>

MCP endpoint once deployed (Streamable HTTP):
    https://<your-app>.azurewebsites.net/runtime/webhooks/mcp
Auth for the demo: send the 'mcp_extension' system key as the header
x-functions-key. Production should use Entra on-behalf-of instead.

Binding reference:
https://learn.microsoft.com/azure/azure-functions/functions-bindings-mcp
"""

import json
from datetime import datetime, timezone

import azure.functions as func

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)

# ---------------------------------------------------------------------------
# Mock state: module-level, so it persists per worker instance only.
# ---------------------------------------------------------------------------

INCIDENTS = {
    "INC-1001": {
        "id": "INC-1001",
        "title": "CRM integration jobs failing",
        "severity": "P2",
        "status": "open",
        "category": "integration",
        "assigned_to": None,
        "updates": [],
    },
    "INC-1002": {
        "id": "INC-1002",
        "title": "Dataverse sync latency above SLA",
        "severity": "P3",
        "status": "open",
        "category": "data-platform",
        "assigned_to": None,
        "updates": [],
    },
    "INC-1003": {
        "id": "INC-1003",
        "title": "SSO login failures for EU users",
        "severity": "P1",
        "status": "open",
        "category": "identity",
        "assigned_to": None,
        "updates": [],
    },
}

RUNBOOKS = {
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


def _args(context: str) -> dict:
    """Extract tool arguments from the mcpToolTrigger context payload."""
    content = json.loads(context)
    return content.get("arguments", {})


# ---------------------------------------------------------------------------
# Tool property schemas: the extension's equivalent of FastMCP type hints.
# These descriptions are what the agent sees when it chooses a tool.
# ---------------------------------------------------------------------------

PROPS_NONE = json.dumps([])

PROPS_INCIDENT_ID = json.dumps([
    {"propertyName": "incident_id", "propertyType": "string",
     "description": "Incident id, e.g. 'INC-1001'."},
])

PROPS_RUNBOOK = json.dumps([
    {"propertyName": "category", "propertyType": "string",
     "description": "Incident category: integration, data-platform, or identity."},
])

PROPS_ACK = json.dumps([
    {"propertyName": "incident_id", "propertyType": "string",
     "description": "Incident id to acknowledge, e.g. 'INC-1001'."},
    {"propertyName": "engineer", "propertyType": "string",
     "description": "Name of the engineer taking ownership."},
])

PROPS_UPDATE = json.dumps([
    {"propertyName": "incident_id", "propertyType": "string",
     "description": "Incident id to post the update to."},
    {"propertyName": "message", "propertyType": "string",
     "description": "Status update text to post to the incident channel."},
])


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@app.generic_trigger(
    arg_name="context",
    type="mcpToolTrigger",
    toolName="list_open_incidents",
    description="List all currently open IT incidents with id, title, severity, and status.",
    toolProperties=PROPS_NONE,
)
def list_open_incidents(context: str) -> str:
    return json.dumps([i for i in INCIDENTS.values() if i["status"] == "open"])


@app.generic_trigger(
    arg_name="context",
    type="mcpToolTrigger",
    toolName="get_incident",
    description="Get full details for a single incident by its id (e.g. 'INC-1001').",
    toolProperties=PROPS_INCIDENT_ID,
)
def get_incident(context: str) -> str:
    incident = INCIDENTS.get(_args(context).get("incident_id", ""))
    if incident is None:
        return json.dumps({"error": "Incident not found."})
    return json.dumps(incident)


@app.generic_trigger(
    arg_name="context",
    type="mcpToolTrigger",
    toolName="get_runbook",
    description="Retrieve the response runbook for an incident category "
                "(integration, data-platform, or identity).",
    toolProperties=PROPS_RUNBOOK,
)
def get_runbook(context: str) -> str:
    category = _args(context).get("category", "")
    return RUNBOOKS.get(
        category,
        f"No runbook for category '{category}'. Valid: {', '.join(RUNBOOKS)}.",
    )


@app.generic_trigger(
    arg_name="context",
    type="mcpToolTrigger",
    toolName="acknowledge_incident",
    description="Assign an incident to an engineer and mark it acknowledged. "
                "State-changing action: gate with human approval in production.",
    toolProperties=PROPS_ACK,
)
def acknowledge_incident(context: str) -> str:
    args = _args(context)
    incident = INCIDENTS.get(args.get("incident_id", ""))
    if incident is None:
        return json.dumps({"error": "Incident not found."})
    incident["assigned_to"] = args.get("engineer", "unknown")
    incident["status"] = "acknowledged"
    incident["updates"].append(
        {"at": _now(), "event": f"Acknowledged by {incident['assigned_to']}."}
    )
    return json.dumps(incident)


@app.generic_trigger(
    arg_name="context",
    type="mcpToolTrigger",
    toolName="post_status_update",
    description="Post a status update to the incident channel (mock Microsoft Teams post).",
    toolProperties=PROPS_UPDATE,
)
def post_status_update(context: str) -> str:
    args = _args(context)
    incident = INCIDENTS.get(args.get("incident_id", ""))
    if incident is None:
        return json.dumps({"error": "Incident not found."})
    update = {"at": _now(), "event": f"[Teams] {args.get('message', '')}"}
    incident["updates"].append(update)
    return json.dumps({"posted": True, "incident_id": incident["id"], "update": update})
