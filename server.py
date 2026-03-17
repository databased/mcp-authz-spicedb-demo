"""MCP server with SpiceDB authorization on every tool call.

Exposes four tools (list_documents, read_document, edit_document,
approve_refund), each gated by an AuthZed Cloud permission check.
"""

import os

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

import document_store
import spicedb_client

load_dotenv()

mcp = FastMCP("spicedb-mcp-guard")

_USER = os.environ.get("MCP_USER", "alice")


def _deny_response(
    user_id: str,
    permission: str,
    resource_type: str,
    resource_id: str,
) -> str:
    """Format a permission-denied error message."""
    return (
        f"Permission denied (insufficient_scope). "
        f"user:{user_id} does not have {permission} access "
        f"to {resource_type}:{resource_id}."
    )


@mcp.tool()
def list_documents() -> str:
    """List all documents the current user can read.

    Uses SpiceDB LookupResources to find accessible documents.
    """
    print(f"\n> user:{_USER} -> list_documents()")
    resource_ids = spicedb_client.lookup_resources(
        _USER, "read", "document"
    )
    if not resource_ids:
        return "No documents accessible."

    lines = ["Documents you can read:"]
    for doc_id in sorted(resource_ids):
        doc = document_store.get("document", doc_id)
        title = doc["title"] if doc else "(unknown)"
        lines.append(f"  - {doc_id}: {title}")
    return "\n".join(lines)


@mcp.tool()
def read_document(document_id: str) -> str:
    """Read a document's content. Requires read permission.

    Args:
        document_id: The document to read (e.g. "q1-report").
    """
    print(f"\n> user:{_USER} -> read_document({document_id!r})")
    if not spicedb_client.check_permission(
        _USER, "read", "document", document_id
    ):
        return _deny_response(_USER, "read", "document", document_id)

    doc = document_store.get("document", document_id)
    if not doc:
        return f"Document {document_id} not found."
    return f"{doc['title']}\n---\n{doc['content']}"


@mcp.tool()
def edit_document(document_id: str, new_content: str) -> str:
    """Update a document's content. Requires write permission.

    Args:
        document_id: The document to edit (e.g. "api-design").
        new_content: The new content to write.
    """
    print(f"\n> user:{_USER} -> edit_document({document_id!r})")
    if not spicedb_client.check_permission(
        _USER, "write", "document", document_id
    ):
        return _deny_response(_USER, "write", "document", document_id)

    doc = document_store.get("document", document_id)
    if not doc:
        return f"Document {document_id} not found."
    document_store.put("document", document_id, new_content)
    return f"Document {document_id} updated successfully."


@mcp.tool()
def approve_refund(refund_id: str) -> str:
    """Approve a billing refund. Requires approve permission.

    This is a high-risk operation: only explicitly authorized approvers
    can execute it. Team membership alone is not sufficient.

    Args:
        refund_id: The refund to approve (e.g. "refund-1001").
    """
    print(f"\n> user:{_USER} -> approve_refund({refund_id!r})")
    if not spicedb_client.check_permission(
        _USER, "approve", "refund", refund_id
    ):
        return _deny_response(_USER, "approve", "refund", refund_id)

    refund = document_store.get("refund", refund_id)
    if not refund:
        return f"Refund {refund_id} not found."
    print(
        f"  WARNING: High-risk operation — approving "
        f"refund {refund_id} ({refund['amount']})"
    )
    return (
        f"Refund {refund_id} APPROVED.\n"
        f"  Customer: {refund['customer']}\n"
        f"  Amount: {refund['amount']}\n"
        f"  Reason: {refund['reason']}"
    )


if __name__ == "__main__":
    mcp.run()
