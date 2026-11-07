"""Release readiness must check MySQL without disclosing failure details."""
from unittest.mock import patch

from django.db import OperationalError
from django.test import TestCase, override_settings


@override_settings(ROOT_URLCONF='backend.production_urls', APP_COMMIT='a' * 40)
class DeploymentHealthTests(TestCase):
    def test_health_reports_running_commit_after_database_query(self):
        response = self.client.get('/healthz/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok', 'commit': 'a' * 40})
        self.assertIn('no-store', response['Cache-Control'].split(', '))

    def test_database_outage_returns_sanitized_503(self):
        with patch('backend.health.connection.cursor', side_effect=OperationalError('password=secret')):
            response = self.client.get('/healthz/')
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {'status': 'unavailable'})
        self.assertNotIn(b'secret', response.content)
