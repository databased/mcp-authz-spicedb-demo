"""Automated test runner for the SpiceDB MCP authorization demo.

Runs 8 scenarios directly against the authorization layer and document
store, printing clean formatted output. Does not require MCP protocol.
"""

import os
import sys

from dotenv import load_dotenv

load_dotenv()

# Ensure credentials are loaded before importing spicedb_client
import document_store
import spicedb_client

# Each scenario: (user, tool_name, args, expected_allowed)
SCENARIOS = [
    {
        "user": "alice",
        "tool": "read_document",
        "resource_type": "document",
        "resource_id": "q1-report",
        "permission": "read",
        "expected": True,
        "reason": "alice is owner",
    },
    {
        "user": "alice",
        "tool": "approve_refund",
        "resource_type": "refund",
        "resource_id": "refund-1001",
        "permission": "approve",
        "expected": True,
        "reason": "alice is approver",
    },
    {
        "user": "bob",
        "tool": "read_document",
        "resource_type": "document",
        "resource_id": "q1-report",
        "permission": "read",
        "expected": True,
        "reason": "bob is viewer via team:engineering",
    },
    {
        "user": "bob",
        "tool": "edit_document",
        "resource_type": "document",
        "resource_id": "api-design",
        "permission": "write",
        "expected": True,
        "reason": "bob is editor via team:engineering",
    },
    {
        "user": "bob",
        "tool": "edit_document",
        "resource_type": "document",
        "resource_id": "q1-report",
        "permission": "write",
        "expected": False,
        "reason": "bob is only viewer on q1-report",
    },
    {
        "user": "bob",
        "tool": "approve_refund",
        "resource_type": "refund",
        "resource_id": "refund-1001",
        "permission": "approve",
        "expected": False,
        "reason": "bob is not an approver — team membership doesn't help",
    },
    {
        "user": "charlie",
        "tool": "read_document",
        "resource_type": "document",
        "resource_id": "q1-report",
        "permission": "read",
        "expected": True,
        "reason": "charlie is viewer via team:engineering",
    },
    {
        "user": "charlie",
        "tool": "approve_refund",
        "resource_type": "refund",
        "resource_id": "refund-1001",
        "permission": "approve",
        "expected": False,
        "reason": "charlie is not an approver",
    },
]


def run_scenario(index: int, scenario: dict) -> bool:
    """Run a single test scenario and return whether it matched expected.

    Args:
        index: The 1-based scenario number.
        scenario: Dict with user, tool, resource_type, resource_id,
            permission, expected, and reason.

    Returns:
        True if the actual result matched the expected result.
    """
    user = scenario["user"]
    tool = scenario["tool"]
    resource_type = scenario["resource_type"]
    resource_id = scenario["resource_id"]
    permission = scenario["permission"]
    expected = scenario["expected"]
    reason = scenario["reason"]

    print(
        f"[{index}/8] user:{user} -> "
        f"{tool}({resource_id})"
    )
    allowed = spicedb_client.check_permission(
        user, permission, resource_type, resource_id
    )

    if allowed and expected:
        # Execute the tool to show real output
        resource = document_store.get(resource_type, resource_id)
        if resource and resource_type == "document":
            print(f"  Result: \"{resource['title']}\"")
        elif resource and resource_type == "refund":
            print(
                f"  WARNING: High-risk operation approved"
            )
            print(
                f"  Result: Refund {resource_id} APPROVED "
                f"({resource['amount']} to {resource['customer']})"
            )
    elif not allowed and not expected:
        print(
            f"  Error: Permission denied (insufficient_scope). "
            f"user:{user} does not have {permission} access "
            f"to {resource_type}:{resource_id}."
        )
    print(f"  ({reason})")

    matched = allowed == expected
    if not matched:
        print(
            f"  *** MISMATCH: expected "
            f"{'ALLOW' if expected else 'DENY'}, "
            f"got {'ALLOW' if allowed else 'DENY'} ***"
        )
    print()
    return matched


def main() -> None:
    """Run all test scenarios and print summary."""
    print("=" * 50)
    print("  SpiceDB MCP Authorization Demo")
    print("  Running 8 test scenarios against AuthZed Cloud")
    print("=" * 50)
    print()

    allowed_count = 0
    denied_count = 0
    matched_count = 0

    for i, scenario in enumerate(SCENARIOS, 1):
        matched = run_scenario(i, scenario)
        if scenario["expected"]:
            allowed_count += 1
        else:
            denied_count += 1
        if matched:
            matched_count += 1

    print("=" * 50)
    print(
        f"  Results: {allowed_count} ALLOWED, {denied_count} DENIED "
        f"({matched_count}/8 matched expected)"
    )
    if matched_count == 8:
        print("  All scenarios passed!")
    else:
        print(
            f"  WARNING: {8 - matched_count} scenario(s) "
            f"did not match expected results."
        )
    print("=" * 50)

    if matched_count < 8:
        sys.exit(1)


if __name__ == "__main__":
    main()
