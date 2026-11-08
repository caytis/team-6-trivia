"""Offline boundary checks for the VM's one-purpose deallocation client."""
import importlib.util
import io
import json
from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch

SPEC = importlib.util.spec_from_file_location(
    "expiry", Path(__file__).resolve().parents[2] / "infra/terraform/deallocate.py"
)
expiry = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(expiry)
VM = "/subscriptions/11111111-1111-1111-1111-111111111111/resourceGroups/trivia-rg/providers/Microsoft.Compute/virtualMachines/trivia-vm"


class ExpiryTests(unittest.TestCase):
    def test_boot_check_never_shuts_down_before_deadline(self):
        with patch.object(expiry.time, "time", return_value=0), patch.object(expiry, "deallocate") as stop:
            expiry.run_if_due(VM, "2026-12-13T07:00:00Z")
            stop.assert_not_called()

    def test_boot_after_deadline_requests_shutdown_and_keeps_retrying(self):
        with patch.object(expiry.time, "time", return_value=9999999999), patch.object(expiry, "deallocate") as stop:
            with self.assertRaises(RuntimeError):
                expiry.run_if_due(VM, "2026-12-13T07:00:00Z")
            stop.assert_called_once_with(VM)

    def test_only_deallocates_requested_vm_with_managed_identity(self):
        opener = MagicMock()
        opener.open.side_effect = [
            io.BytesIO(json.dumps({"access_token": "test-token"}).encode()),
            io.BytesIO(b""),
        ]
        with patch.object(expiry.urllib.request, "build_opener", return_value=opener):
            expiry.deallocate(VM)
        first, second = [call.args[0] for call in opener.open.call_args_list]
        self.assertTrue(first.full_url.startswith("http://169.254.169.254/metadata/identity/oauth2/token?"))
        self.assertEqual(first.get_header("Metadata"), "true")
        self.assertEqual(second.full_url, "https://management.azure.com" + VM + "/deallocate?api-version=2024-07-01")
        self.assertEqual(second.get_method(), "POST")
        self.assertEqual(second.get_header("Authorization"), "Bearer test-token")
        self.assertTrue(all(call.kwargs["timeout"] == 30 for call in opener.open.call_args_list))

    def test_token_failure_never_calls_arm(self):
        opener = MagicMock()
        opener.open.side_effect = OSError("identity unavailable")
        with patch.object(expiry.urllib.request, "build_opener", return_value=opener):
            with self.assertRaises(OSError):
                expiry.deallocate(VM)
        self.assertEqual(opener.open.call_count, 1)

    def test_invalid_target_never_uses_network(self):
        with patch.object(expiry.urllib.request, "build_opener") as build:
            for target in ["https://example.com", VM + "?redirect=evil", VM + "/../other"]:
                with self.assertRaises(ValueError):
                    expiry.deallocate(target)
            build.assert_not_called()


if __name__ == "__main__":
    unittest.main()
