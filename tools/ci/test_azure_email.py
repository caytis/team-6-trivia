"""Django email contract at the Azure SDK boundary; never sends real mail."""
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src/backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
import django
django.setup()

from django.core.mail import EmailMessage
from django.test import SimpleTestCase, override_settings


@override_settings(AZURE_EMAIL_ENDPOINT='https://example.communication.azure.com')
class AzureEmailTests(SimpleTestCase):
    def backend(self, **kwargs):
        from backend.azure_email import EmailBackend
        return EmailBackend(**kwargs)

    def test_sends_plain_text_to_azure_and_counts_only_success(self):
        client = MagicMock()
        client.__enter__.return_value = client
        client.begin_send.return_value.result.return_value = {'status': 'Succeeded'}
        with patch('backend.azure_email.EmailClient', return_value=client), patch('backend.azure_email.ManagedIdentityCredential'):
            backend = self.backend()
            message = EmailMessage('Reset password', 'private reset body', 'sender@example.test', ['user@example.test'])
            self.assertEqual(backend.send_messages([message]), 1)
        payload = client.begin_send.call_args.args[0]
        self.assertEqual(payload, {'senderAddress': 'sender@example.test',
            'recipients': {'to': [{'address': 'user@example.test'}]},
            'content': {'subject': 'Reset password', 'plainText': 'private reset body'}})

    def test_provider_failure_is_sanitized_and_silent_mode_returns_zero(self):
        client = MagicMock()
        client.__enter__.return_value = client
        client.begin_send.side_effect = RuntimeError('secret token and recipient')
        with patch('backend.azure_email.EmailClient', return_value=client), patch('backend.azure_email.ManagedIdentityCredential'):
            message = EmailMessage('Reset', 'private', 'sender@example.test', ['user@example.test'])
            with self.assertRaisesRegex(OSError, '^Azure email delivery failed$') as caught:
                self.backend().send_messages([message])
            self.assertIsNone(caught.exception.__cause__)
            self.assertEqual(self.backend(fail_silently=True).send_messages([message]), 0)

    def test_unsuccessful_operation_is_not_counted_as_sent(self):
        client = MagicMock()
        client.__enter__.return_value = client
        client.begin_send.return_value.result.return_value = {'status': 'Failed'}
        with patch('backend.azure_email.EmailClient', return_value=client), patch('backend.azure_email.ManagedIdentityCredential'):
            with self.assertRaises(OSError):
                self.backend().send_messages([EmailMessage('Reset', 'private', 's@example.test', ['u@example.test'])])
