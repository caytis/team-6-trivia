"""Match the host deployment configuration to the tested release checkout."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools.ci import host_release

IMAGE = 'ghcr.io/caytis/team-6-trivia@sha256:' + 'a' * 64
COMMIT = 'b' * 40


class HostReleaseTests(unittest.TestCase):
    @unittest.skipIf(os.name == 'nt', 'Atomic symlink promotion is verified on the Linux deployment platform')
    def test_release_runs_with_new_compose_and_only_promotes_after_success(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            old = root / 'deploy'
            old.mkdir()
            (old / 'compose.yml').write_text('old configuration')
            bundle = {name: 'new ' + name for name in host_release.FILES}
            def release(command, **kwargs):
                script = Path(command[4])
                self.assertEqual((script.parent / 'compose.yml').read_text(), bundle['compose.yml'])
                self.assertEqual((old / 'compose.yml').read_text(), 'old configuration')
                return type('Result', (), {'returncode': 0})()
            with patch.object(host_release.subprocess, 'run', side_effect=release):
                self.assertEqual(host_release.install_and_release(bundle, IMAGE, COMMIT, root), 0)
            self.assertEqual((old / 'compose.yml').read_text(), bundle['compose.yml'])
            self.assertTrue(any(root.glob('deploy.bootstrap.*')))

    def test_failed_release_preserves_operator_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'deploy').mkdir()
            (root / 'deploy/compose.yml').write_text('old configuration')
            with patch.object(host_release.subprocess, 'run') as run:
                run.return_value.returncode = 17
                self.assertEqual(host_release.install_and_release(
                    {name: 'new' for name in host_release.FILES}, IMAGE, COMMIT, root), 17)
            self.assertEqual((root / 'deploy/compose.yml').read_text(), 'old configuration')

    def test_unexpected_file_cannot_be_installed(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                host_release.install_and_release({'../escape': 'bad'}, IMAGE, COMMIT, Path(directory))

    def test_retries_use_same_configuration_and_reject_changed_bundle(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bundle = {name: 'new' for name in host_release.FILES}
            with patch.object(host_release.subprocess, 'run') as run:
                run.return_value.returncode = 17
                host_release.install_and_release(bundle, IMAGE, COMMIT, root)
                self.assertEqual(host_release.install_and_release(bundle, IMAGE, COMMIT, root), 17)
                with self.assertRaises(ValueError):
                    host_release.install_and_release({**bundle, 'compose.yml': 'changed'}, IMAGE, COMMIT, root)
