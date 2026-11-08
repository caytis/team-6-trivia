"""Deploy a validated CI release through Azure's VM agent, without runner SSH."""
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import uuid

from tools.ci.release_metadata import validate


def release_script(image, commit, marker):
    command = shlex.join([
        "sudo", "-iu", "trivia-deploy", "/bin/bash",
        "/opt/trivia/deploy/release.sh", image, commit,
    ])
    return ("#!/bin/sh\nset +e\n" + command + "\nresult=$?\n"
            + "printf '\\n" + marker + "=%s\\n' \"$result\"\nexit \"$result\"\n")


def verify_result(payload, marker):
    messages = "\n".join(item.get("message", "") for item in payload.get("value", []))
    print(messages)
    results = re.findall(r"^" + re.escape(marker) + r"=([0-9]+)\s*$", messages, re.MULTILINE)
    if results != ["0"]:
        raise RuntimeError("Remote release failed or did not report unambiguous completion")


def deploy(payload, repository, expected_commit, subscription, group, vm, marker=None):
    image, commit = validate(payload, repository, expected_commit)
    marker = marker or ("TRIVIA_RELEASE_" + uuid.uuid4().hex)
    result = subprocess.run([
        "az", "vm", "run-command", "invoke", "--subscription", subscription,
        "--resource-group", group, "--name", vm, "--command-id", "RunShellScript",
        "--scripts", release_script(image, commit, marker), "--only-show-errors", "-o", "json",
    ], check=True, capture_output=True, text=True, timeout=1080)
    verify_result(json.loads(result.stdout), marker)


if __name__ == "__main__":
    artifact = Path(os.environ["RUNNER_TEMP"]) / "release" / "release.json"
    deploy(json.loads(artifact.read_text()), os.environ["GITHUB_REPOSITORY"],
           os.environ["SOURCE_SHA"], os.environ["AZURE_SUBSCRIPTION_ID"],
           os.environ["AZURE_RESOURCE_GROUP"], os.environ["AZURE_VM_NAME"])
