"""Thin wrapper around authzed-py for SpiceDB authorization checks.

Provides check_permission() and lookup_resources() with console logging
of every authorization decision.
"""

import os
import sys
import time

from authzed.api.v1 import (
    CheckPermissionRequest,
    CheckPermissionResponse,
    Client,
    Consistency,
    LookupResourcesRequest,
    ObjectReference,
    SubjectReference,
)
from dotenv import load_dotenv
from grpc import (
    access_token_call_credentials,
    composite_channel_credentials,
    ssl_channel_credentials,
)

load_dotenv()

_ENDPOINT = os.environ.get("AUTHZED_ENDPOINT", "")
_TOKEN = os.environ.get("AUTHZED_TOKEN", "")

if not _ENDPOINT or not _TOKEN:
    sys.exit(
        "Error: AUTHZED_ENDPOINT and AUTHZED_TOKEN must be set. "
        "Copy .env.example to .env and add your credentials."
    )

_credentials = composite_channel_credentials(
    ssl_channel_credentials(),
    access_token_call_credentials(_TOKEN),
)
client = Client(_ENDPOINT, _credentials)


def check_permission(
    user_id: str,
    permission: str,
    resource_type: str,
    resource_id: str,
) -> bool:
    """Check if a user has a specific permission on a resource.

    Args:
        user_id: The user identifier (e.g. "alice").
        permission: The permission to check (e.g. "read", "write").
        resource_type: The resource type (e.g. "document", "refund").
        resource_id: The resource identifier (e.g. "q1-report").

    Returns:
        True if permission is granted, False otherwise.
    """
    start = time.monotonic()
    resp = client.CheckPermission(
        CheckPermissionRequest(
            consistency=Consistency(fully_consistent=True),
            resource=ObjectReference(
                object_type=resource_type,
                object_id=resource_id,
            ),
            permission=permission,
            subject=SubjectReference(
                object=ObjectReference(
                    object_type="user",
                    object_id=user_id,
                ),
            ),
        )
    )
    elapsed_ms = (time.monotonic() - start) * 1000
    allowed = (
        resp.permissionship
        == CheckPermissionResponse.PERMISSIONSHIP_HAS_PERMISSION
    )
    status = "ALLOWED" if allowed else "DENIED"
    print(
        f"  [AuthZ] CheckPermission: user:{user_id} "
        f"{permission} {resource_type}:{resource_id} "
        f"-> {status} ({elapsed_ms:.1f}ms)"
    )
    return allowed


def lookup_resources(
    user_id: str,
    permission: str,
    resource_type: str,
) -> list[str]:
    """Find all resources of a type that a user can access.

    Args:
        user_id: The user identifier (e.g. "alice").
        permission: The permission to check (e.g. "read").
        resource_type: The resource type (e.g. "document").

    Returns:
        List of resource IDs the user has the permission on.
    """
    start = time.monotonic()
    results = client.LookupResources(
        LookupResourcesRequest(
            consistency=Consistency(fully_consistent=True),
            resource_object_type=resource_type,
            permission=permission,
            subject=SubjectReference(
                object=ObjectReference(
                    object_type="user",
                    object_id=user_id,
                ),
            ),
        )
    )
    resource_ids = [r.resource_object_id for r in results]
    elapsed_ms = (time.monotonic() - start) * 1000
    print(
        f"  [AuthZ] LookupResources: user:{user_id} "
        f"{permission} {resource_type} "
        f"-> {resource_ids} ({elapsed_ms:.1f}ms)"
    )
    return resource_ids
