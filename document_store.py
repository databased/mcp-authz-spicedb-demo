"""Simple in-memory storage for documents and refunds.

Pre-populated with sample data matching the SpiceDB seed relationships.
"""

_DOCUMENTS: dict[str, dict] = {
    "q1-report": {
        "title": "Q1 Revenue Report",
        "content": (
            "Q1 Revenue Report - Confidential.\n"
            "Revenue: $4.2M | Expenses: $3.1M | Net: $1.1M\n"
            "Key wins: Enterprise deal closed with Acme Corp."
        ),
    },
    "api-design": {
        "title": "API Design Specification",
        "content": (
            "API Design Spec v2.1\n"
            "Endpoints: /v1/permissions/check, /v1/schema/write\n"
            "Auth: Bearer token required on all requests."
        ),
    },
    "onboarding-guide": {
        "title": "Engineering Onboarding Guide",
        "content": (
            "Welcome to the engineering team!\n"
            "1. Set up dev environment (see wiki)\n"
            "2. Complete SpiceDB tutorial\n"
            "3. Shadow on-call for one week"
        ),
    },
}

_REFUNDS: dict[str, dict] = {
    "refund-1001": {
        "customer": "Acme Corp",
        "amount": "$2,847.00",
        "reason": "Service outage on 2026-02-15",
        "status": "pending_approval",
    },
    "refund-1002": {
        "customer": "Globex Inc",
        "amount": "$950.00",
        "reason": "Duplicate billing for March",
        "status": "pending_approval",
    },
}

_STORES: dict[str, dict[str, dict]] = {
    "document": _DOCUMENTS,
    "refund": _REFUNDS,
}


def get(resource_type: str, resource_id: str) -> dict | None:
    """Retrieve a resource by type and ID.

    Args:
        resource_type: Either "document" or "refund".
        resource_id: The resource identifier.

    Returns:
        The resource dict, or None if not found.
    """
    store = _STORES.get(resource_type, {})
    return store.get(resource_id)


def put(resource_type: str, resource_id: str, content: str) -> None:
    """Update a resource's content.

    Args:
        resource_type: Either "document" or "refund".
        resource_id: The resource identifier.
        content: The new content string.
    """
    store = _STORES.get(resource_type, {})
    if resource_id in store:
        store[resource_id]["content"] = content


def list_ids(resource_type: str) -> list[str]:
    """List all resource IDs of a given type.

    Args:
        resource_type: Either "document" or "refund".

    Returns:
        List of resource IDs.
    """
    store = _STORES.get(resource_type, {})
    return list(store.keys())
