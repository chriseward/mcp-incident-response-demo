# MCP incident-response demo

An MCP (Model Context Protocol) server that gives AI agents a small set of IT incident tools: list open incidents, read one, pull its runbook, acknowledge it, and post a status update.

**Everything here is mock data.** It's a public version of an MCP server I built for a life sciences tools company and validated locally against a ServiceNow development instance. That version stays private; this one uses three made-up incidents.

## Why MCP

Most enterprise AI work stalls at the integration layer: every new agent gets its own fragile, hand-built API wrapper. MCP flips that. You build a tool once on a server, and any authorized agent can discover it and use it. Add a tool to the server and every connected agent sees it, with no client changes.

For regulated environments the bigger win is governance:

- **Bounded tools, not raw APIs.** Agents can only do what a tool allows.
- **Risk tiering.** Read-only tools run freely. State-changing tools (`acknowledge_incident`, `post_status_update`) are the place for a human approval step in production.
- **Audit trail.** Execution happens server-side, so every tool call can be logged (Application Insights on Azure).
- **Identity.** In production, tools should act with the user's identity (Entra on-behalf-of), not a shared service account.

More in [docs/architecture.md](docs/architecture.md).

## What's in the repo

| Path | What it is |
|---|---|
| `local/incident_mcp_server.py` | The server, built with FastMCP from the official Python SDK. Runs over stdio or Streamable HTTP. |
| `azure/function_app.py` | The same tools on the Azure Functions MCP extension. Not deployed; included to show the hosted pattern. |
| `.vscode/mcp.json` | Connects VS Code agent mode to the local server (and to an Azure endpoint, if you deploy one). |
| `docs/architecture.md` | Where this server fits in a multi-agent incident-response design. |

## Run it locally

```bash
cd local
pip install -r requirements.txt
mcp dev incident_mcp_server.py      # opens MCP Inspector in your browser
```

In Inspector, call `list_open_incidents`, then `get_incident`, then `acknowledge_incident`, then `get_incident` again to see the state change.

To use it from an agent, open the repo in VS Code, start the `incident-response-local` server from `.vscode/mcp.json`, and try:

> Triage the open incidents: pull the runbook for the P1, acknowledge it to Sam, and post a status update.

The tool names and descriptions are written so an agent can chain the calls on its own.

To run the server over Streamable HTTP, the transport Copilot Studio uses:

```bash
python incident_mcp_server.py --http   # serves http://127.0.0.1:8000/mcp
```

That address only works on your own computer. Copilot Studio needs a public HTTPS address, such as the Azure Functions version once it is deployed.

## Azure Functions version

The Functions runtime needs local storage, so start [Azurite](https://learn.microsoft.com/azure/storage/common/storage-use-azurite) in a second terminal first.

```bash
cd azure
cp local.settings.sample.json local.settings.json
func start          # Azure Functions Core Tools v4
```

The MCP endpoint is `http://localhost:7071/runtime/webhooks/mcp`. Once deployed, Copilot Studio can connect through its Model Context Protocol tool wizard with the function's system key.

## How it was built

I directed the design and decisions and used AI as a co-developer for the code.

**Tested:** the local server in MCP Inspector over stdio, and the Azure Functions version running locally, in Inspector over Streamable HTTP.

**Not done yet:** an Azure deployment and a Copilot Studio connection. The VS Code config is included as a starting point.
