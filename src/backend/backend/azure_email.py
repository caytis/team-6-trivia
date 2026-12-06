"""Password recovery mail via Azure Email and the VM's managed identity."""
from azure.communication.email import EmailClient
from azure.identity import ManagedIdentityCredential
from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend


class EmailBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        sent = 0
        if not email_messages:
            return sent
        try:
            with ManagedIdentityCredential() as credential, EmailClient(
                settings.AZURE_EMAIL_ENDPOINT, credential,
                connection_timeout=5, read_timeout=5, retry_total=0,
            ) as client:
                for message in email_messages:
                    if not message.recipients():
                        continue
                    # This backend intentionally supports the plain-text reset mail contract.
                    if message.attachments or message.content_subtype != 'plain':
                        raise ValueError('Unsupported email format')
                    payload = {
                        'senderAddress': message.from_email,
                        'recipients': {
                            key: [{'address': address} for address in addresses]
                            for key, addresses in [('to', message.to), ('cc', message.cc), ('bcc', message.bcc)]
                            if addresses
                        },
                        'content': {'subject': message.subject, 'plainText': message.body},
                    }
                    result = client.begin_send(payload, polling_interval=1).result(timeout=10)
                    if not result or result.get('status') != 'Succeeded':
                        raise OSError('Email operation did not succeed')
                    sent += 1
        except Exception:
            # Provider errors may contain recipients or reset links. Match the
            # view's existing OSError handling without exposing SDK diagnostics.
            if not self.fail_silently:
                raise OSError('Azure email delivery failed') from None
        return sent
