"""Seed AuthZed Cloud with sample users, teams, documents, and refunds.

Creates all relationships needed for the demo. Safe to run multiple times
(uses OPERATION_TOUCH which is an upsert).
"""

import os
import sys

from authzed.api.v1 import (
    Client,
    ObjectReference,
    Relationship,
    RelationshipUpdate,
    SubjectReference,
    WriteRelationshipsRequest,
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


def _rel(
    resource_type: str,
    resource_id: str,
    relation: str,
    subject_type: str,
    subject_id: str,
    subject_relation: str = "",
) -> RelationshipUpdate:
    """Build a RelationshipUpdate (TOUCH = upsert)."""
    subject_ref = SubjectReference(
        object=ObjectReference(
            object_type=subject_type,
            object_id=subject_id,
        ),
    )
    if subject_relation:
        subject_ref.optional_relation = subject_relation

    return RelationshipUpdate(
        operation=RelationshipUpdate.OPERATION_TOUCH,
        relationship=Relationship(
            resource=ObjectReference(
                object_type=resource_type,
                object_id=resource_id,
            ),
            relation=relation,
            subject=subject_ref,
        ),
    )


def seed() -> None:
    """Write all demo relationships to AuthZed Cloud."""
    credentials = composite_channel_credentials(
        ssl_channel_credentials(),
        access_token_call_credentials(_TOKEN),
    )
    client = Client(_ENDPOINT, credentials)

    updates = [
        # Team membership
        _rel("team", "engineering", "member", "user", "bob"),
        _rel("team", "engineering", "member", "user", "charlie"),
        # Document: q1-report (alice owns, engineering team views)
        _rel("document", "q1-report", "owner", "user", "alice"),
        _rel(
            "document", "q1-report", "viewer",
            "team", "engineering", "member",
        ),
        # Document: api-design (alice owns, engineering team edits)
        _rel("document", "api-design", "owner", "user", "alice"),
        _rel(
            "document", "api-design", "editor",
            "team", "engineering", "member",
        ),
        # Document: onboarding-guide (bob owns, charlie views)
        _rel("document", "onboarding-guide", "owner", "user", "bob"),
        _rel(
            "document", "onboarding-guide", "viewer",
            "user", "charlie",
        ),
        # Refunds: only alice can approve
        _rel("refund", "refund-1001", "approver", "user", "alice"),
        _rel("refund", "refund-1002", "approver", "user", "alice"),
    ]

    print(f"Writing {len(updates)} relationships to AuthZed Cloud...")
    resp = client.WriteRelationships(
        WriteRelationshipsRequest(updates=updates)
    )
    print(f"Done. Written at ZedToken: {resp.written_at}")
    print()
    print("Relationships created:")
    for update in updates:
        r = update.relationship
        subj = f"{r.subject.object.object_type}:{r.subject.object.object_id}"
        if r.subject.optional_relation:
            subj += f"#{r.subject.optional_relation}"
        print(
            f"  {r.resource.object_type}:{r.resource.object_id}"
            f" #{r.relation} -> {subj}"
        )


if __name__ == "__main__":
    seed()
