"""Azure agent success is not proof that the remote release script succeeded."""
import json
import os
import shutil
import subprocess
import unittest
import base64
import shlex
from unittest.mock import patch
from tools.ci import azure_release

REPO = "caytis/team-6-trivia"
COMMIT = "a" * 40
IMAGE = "ghcr.io/" + REPO + "@sha256:" + "b" * 64


class AzureReleaseTests(unittest.TestCase):
    def test_real_shell_failure_emits_failure_marker_and_nonzero_exit(self):
        bash = os.environ.get("BASH_EXE", shutil.which("bash") or "bash")
        script = "sudo() { echo simulated-release-failure; return 17; }\n"
        result = subprocess.run([bash, "--noprofile", "--norc", "-c",
                                 script + azure_release.release_script(IMAGE, COMMIT, "marker123")],
                                capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 17)
        self.assertIn("marker123=17", result.stdout)
        with self.assertRaises(RuntimeError):
            azure_release.verify_result({"value": [{"message": result.stdout}]}, "marker123")

    def test_script_uses_deploy_user_and_prints_completion_after_release(self):
        script = azure_release.release_script(IMAGE, COMMIT, "marker123")
        self.assertIn("sudo -iu trivia-deploy /bin/bash /opt/trivia/deploy/release.sh", script)
        self.assertIn(IMAGE + " " + COMMIT, script)
        self.assertLess(script.index("release.sh"), script.index("marker123"))

    def test_remote_failure_is_not_hidden_by_successful_azure_agent(self):
        payload = {"value": [{"code": "ProvisioningState/succeeded", "message": "marker123=17\n"}]}
        with self.assertRaises(RuntimeError):
            azure_release.verify_result(payload, "marker123")

    def test_missing_or_ambiguous_completion_fails_closed(self):
        for message in ["", "Release started", "marker123=0\nmarker123=1\n"]:
            with self.assertRaises(RuntimeError):
                azure_release.verify_result({"value": [{"message": message}]}, "marker123")

    def test_success_requires_exact_completion_marker(self):
        azure_release.verify_result({"value": [{"message": "logs\nmarker123=0\n"}]}, "marker123")

    def test_validated_release_uses_explicit_azure_target(self):
        with patch.object(azure_release.subprocess, "run") as run:
            run.return_value.stdout = json.dumps({"value": [{"message": "marker123=0\n"}]})
            azure_release.deploy({"image": IMAGE, "commit": COMMIT}, REPO, COMMIT,
                                 "subscription", "team6-trivia-rg", "team6-trivia-vm", "marker123")
        command = run.call_args.args[0]
        self.assertEqual(command[:4], ["az", "vm", "run-command", "invoke"])
        self.assertIn("--subscription", command)
        self.assertIn("team6-trivia-vm", command)
        self.assertNotIn("--no-wait", command)
        self.assertTrue(run.call_args.kwargs["check"])
        script = command[command.index('--scripts') + 1]
        remote_command = shlex.split(script.splitlines()[2])
        self.assertEqual(remote_command[:2], ['python3', '-c'])
        bundle = json.loads(base64.b64decode(remote_command[3]))
        self.assertIn('PASSWORD_RESET_ORIGIN', bundle['compose.yml'])
        self.assertIn('AZURE_EMAIL_ENDPOINT', bundle['compose.yml'])
        self.assertEqual(remote_command[-2:], [IMAGE, COMMIT])

    def test_invalid_image_cannot_reach_azure(self):
        with patch.object(azure_release.subprocess, "run") as run:
            with self.assertRaises(ValueError):
                azure_release.deploy({"image": "bad; command", "commit": COMMIT}, REPO, COMMIT,
                                     "subscription", "team6-trivia-rg", "team6-trivia-vm", "marker123")
            run.assert_not_called()
