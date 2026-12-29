# Where this server fits

This repo is the tool layer of a larger incident-response design: an orchestrator moves an alert through triage, diagnosis, remediation and communication, and each step uses MCP tools instead of hard-coded integrations.

```
                        ┌─────────────────────────────┐
   trigger ──────────▶  │   ORCHESTRATION             │
   (monitor alert)      │   triage → diagnose →       │
                        │   remediate → communicate   │
                        └──────────┬──────────────────┘
                                   │  agents pick tools through
                                   │  one protocol, any server
                                   ▼
                  ┌────────────────────────────────┐
                  │     MCP TOOL LAYER             │
                  │  ┌──────────┐  ┌────────────┐  │   governance boundary:
                  │  │ incident │  │ other MCP  │  │   Entra auth (on-behalf-of),
                  │  │ server   │  │ servers    │  │   DLP via connector policies,
                  │  │ (this)   │  │            │  │   Application Insights logging
                  │  └──────────┘  └────────────┘  │
                  └────────────────┬───────────────┘
                                   ▼
              ITSM │ Teams │ monitoring │ business data
                                   │
              Human approval (for example in Teams)
              before any state-changing tool runs
```

## Five points

1. **Why MCP.** It replaces N×M custom integrations. Tools are discovered, not hard-coded, so adding a tool to the server updates every agent with no client changes.
2. **Auth.** This demo uses a function key. Production should use Entra on-behalf-of, so each tool acts with the user's identity and permissions.
3. **Governance.** Copilot Studio reaches MCP servers through Power Platform connector infrastructure, so it inherits DLP policies and environment isolation.
4. **Human in the loop.** Read-only tools run freely. State-changing tools wait for a person's approval.
5. **Observability.** Every tool call is logged server-side, which gives you an audit trail regulated industries care about.

## Reference

- MCP spec and concepts: https://modelcontextprotocol.io
- Azure Functions MCP bindings: https://learn.microsoft.com/azure/azure-functions/functions-bindings-mcp
- Microsoft Python sample: https://github.com/Azure-Samples/remote-mcp-functions-python
- Adding an MCP server to Copilot Studio: https://learn.microsoft.com/microsoft-copilot-studio/mcp-add-existing-server-to-agent
