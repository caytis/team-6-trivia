#!/usr/bin/env python3
"""Deallocate this VM using its managed identity; no credentials on disk."""
from datetime import datetime
import json
import re
import sys
import time
import urllib.parse
import urllib.request


def deallocate(resource_id):
    if not re.fullmatch(
        r"/subscriptions/[0-9a-fA-F-]{36}/resourceGroups/[A-Za-z0-9_-]+"
        r"/providers/Microsoft\.Compute/virtualMachines/[A-Za-z0-9_-]+",
        resource_id,
    ):
        raise ValueError("Expected an exact VM resource ID")
    # IMDS must bypass proxies; ARM uses the same direct, trusted endpoint client.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    query = urllib.parse.urlencode({
        "api-version": "2018-02-01", "resource": "https://management.azure.com/"
    })
    request = urllib.request.Request(
        "http://169.254.169.254/metadata/identity/oauth2/token?" + query,
        headers={"Metadata": "true"},
    )
    with opener.open(request, timeout=30) as response:
        token = json.load(response)["access_token"]
    request = urllib.request.Request(
        "https://management.azure.com" + resource_id + "/deallocate?api-version=2024-07-01",
        data=b"", method="POST", headers={"Authorization": "Bearer " + token},
    )
    with opener.open(request, timeout=30):
        pass  # A successful request is asynchronous; Azure completes deallocation.


def run_if_due(resource_id, deadline):
    """Boot checks are harmless before the deadline and recover lost retries after it."""
    due = datetime.fromisoformat(deadline.replace("Z", "+00:00"))
    if due.tzinfo is None:
        raise ValueError("Deadline must include a timezone")
    if time.time() < due.timestamp():
        return
    deallocate(resource_id)
    # HTTP 202 only accepts an asynchronous operation. Keep systemd retrying
    # while this VM is alive, including if Azure later fails that operation.
    raise RuntimeError("Awaiting VM deallocation; retry while still running")


if __name__ == "__main__":
    try:
        run_if_due(sys.argv[1], sys.argv[2])
    except Exception as error:
        # No response bodies or authentication tokens in systemd's journal.
        print("VM deallocation request failed: " + type(error).__name__, file=sys.stderr)
        sys.exit(1)
