# mcp-authz-spicedb-demo

MCP server that uses [AuthZed Cloud](https://authzed.com/) (SpiceDB) to authorize every tool call before execution.

## Architecture

```
┌──────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│                  │     │                  │     │                  │
│   MCP Client     │────▶│   MCP Server     │────▶│  AuthZed Cloud   │
│  (Claude, etc.)  │     │  (this demo)     │     │  (SpiceDB)       │
│                  │◀────│                  │◀────│                  │
└──────────────────┘     └──────────────────┘     └──────────────────┘
                               │
                               ▼
                         ┌──────────────┐
                         │  In-Memory   │
                         │  Document &  │
                         │  Refund      │
                         │  Store       │
                         └──────────────┘
```

**Every tool call follows this flow:**

1. MCP client sends tool call (e.g., `read_document("q1-report")` as user `alice`)
2. MCP server extracts: **user**, **action**, **resource**
3. Server calls AuthZed Cloud: `CheckPermission(user:alice, read, document:q1-report)`
4. If **ALLOWED** → execute tool, return result
5. If **DENIED** → return `insufficient_scope` error

## Design Principles

- **Deny-by-default** — no tool executes without an explicit SpiceDB permission grant
- **ReBAC, not RBAC** — team membership flows through the permission graph
- **Separation of concerns** — MCP server handles tool execution; SpiceDB handles authorization

## SpiceDB Schema

```
definition user {}

definition team {
    relation member: user
}

definition document {
    relation owner: user
    relation editor: user | team#member
    relation viewer: user | team#member

    permission read = owner + editor + viewer
    permission write = owner + editor
}

definition refund {
    relation approver: user

    permission approve = approver
}
```

## Tools

| Tool | Description | SpiceDB Check |
|------|-------------|---------------|
| `list_documents` | List all documents the user can read | LookupResources(user, read, document) |
| `read_document` | Read a specific document | CheckPermission(user, read, document:X) |
| `edit_document` | Update a document | CheckPermission(user, write, document:X) |
| `approve_refund` | Approve a billing refund (high-risk) | CheckPermission(user, approve, refund:X) |

## Users & Permissions

| User | Role | Documents | Refunds |
|------|------|-----------|---------|
| alice | Admin/Owner | read/write on q1-report, api-design | approve |
| bob | Engineer | read q1-report (via team), read/write api-design (via team), owns onboarding-guide | **DENIED** |
| charlie | Viewer | read q1-report, api-design (via team), read onboarding-guide | **DENIED** |

## Quick Start

### Prerequisites

- Python 3.10+
- An [AuthZed Cloud](https://app.authzed.com) account with a permission system

### Setup

```bash
# Clone
git clone https://github.com/YOUR_USERNAME/mcp-authz-spicedb-demo.git
cd mcp-authz-spicedb-demo

# Virtual environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Credentials
cp .env.example .env
# Edit .env with your AuthZed Cloud endpoint and token

# Apply schema (via zed CLI or paste schema.zed into AuthZed dashboard)
zed schema write schema.zed --endpoint "$AUTHZED_ENDPOINT" --token "$AUTHZED_TOKEN"

# Seed sample data
python seed_data.py

# Run the demo (automated test scenarios)
python demo.py
```

### Run as MCP Server

```bash
# stdio transport (for Claude Desktop / MCP clients)
MCP_USER=alice python server.py

# Test with MCP Inspector
npx @modelcontextprotocol/inspector python server.py
```

## Expected Output

```
==================================================
  SpiceDB MCP Authorization Demo
  Running 8 test scenarios against AuthZed Cloud
==================================================

[1/8] user:alice -> read_document(q1-report)
  [AuthZ] CheckPermission: user:alice read document:q1-report -> ALLOWED
  Result: "Q1 Revenue Report"

[2/8] user:alice -> approve_refund(refund-1001)
  [AuthZ] CheckPermission: user:alice approve refund:refund-1001 -> ALLOWED
  WARNING: High-risk operation approved
  Result: Refund refund-1001 APPROVED ($2,847.00 to Acme Corp)

[5/8] user:bob -> edit_document(q1-report)
  [AuthZ] CheckPermission: user:bob write document:q1-report -> DENIED
  Error: Permission denied. user:bob does not have write access.

[6/8] user:bob -> approve_refund(refund-1001)
  [AuthZ] CheckPermission: user:bob approve refund:refund-1001 -> DENIED
  Error: Permission denied. Team membership alone is not sufficient.

==================================================
  Results: 5 ALLOWED, 3 DENIED (8/8 matched expected)
  All scenarios passed!
==================================================
```

## Best Practices Demonstrated

| Principle | Implementation |
|-----------|---------------|
| AuthZed: SpiceDB for MCP permissions | Every tool call checks AuthZed Cloud |
| MCP spec: Least privilege | Fine-grained per user, per document, per action |
| Industry: External authorization server | AuthZed Cloud as dedicated PDP |
| Industry: Deny-by-default | No execution without explicit permission |
| Industry: Audit logging | Every check logged with user, action, resource, decision |

**Intentionally excluded:** OAuth 2.1 token flow (authentication is a separate concern) and prompt injection defenses (out of scope for authorization demo).

## License

Apache 2.0
