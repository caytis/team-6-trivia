"""Execute release scripts against controlled Docker/curl boundaries.

The doubles replace external services, not release ordering, state or validation.
Run on Linux, or set BASH_EXE to Git Bash on Windows.
"""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
BASH = os.environ.get('BASH_EXE', shutil.which('bash') or 'bash')
IMAGE = 'ghcr.io/caytis/team-6-trivia@sha256:' + 'a' * 64
COMMIT = 'b' * 40
OLD = 'ghcr.io/caytis/team-6-trivia@sha256:' + 'c' * 64


def shell_path(path):
    value = str(path).replace('\\', '/')
    if os.name == 'nt' and len(value) > 1 and value[1] == ':':
        return '/' + value[0].lower() + value[2:]
    return value


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.bin = self.path / 'bin'
        self.bin.mkdir()
        self.state = self.path / 'state'
        self.state.mkdir()
        (self.state / 'current').write_text(OLD + ' ' + 'd' * 40 + '\n', newline='\n')
        self.log = self.path / 'commands'
        config = self.path / 'production.env'
        config.write_text('SITE_HOST=trivia.example.com\nDB_NAME=trivia\nBACKUP_STORAGE_ACCOUNT=examplebackup\nBACKUP_CONTAINER=trivia-backups\n', newline='\n')
        self.env = {**os.environ, 'TRIVIA_ENV_FILE': shell_path(config),
                    'TRIVIA_STATE_DIR': shell_path(self.state),
                    'COMMAND_LOG': shell_path(self.log), 'HEALTH_COMMIT': COMMIT,
                    'IMAGE_COMMIT': COMMIT,
                    'PYTHON': str(Path(os.sys.executable)).replace('\\', '/'),
                    'FAIL_STAGE': '', 'TEST_BIN': shell_path(self.bin)}
        self.make_command('docker', '''#!/usr/bin/env bash
echo "$*" >> "$COMMAND_LOG"
case "$*" in
  "image inspect "*) echo "$IMAGE_COMMIT";;
  *mysqldump*) [[ "$FAIL_STAGE" != backup ]] || exit 9; echo '-- backup';;
  *"manage.py migrate"*) [[ "$FAIL_STAGE" != migration ]] || exit 10;;
esac
''')
        self.make_command('curl', '''#!/usr/bin/env bash
[[ "$FAIL_STAGE" != health ]] || exit 22
if [[ "$FAIL_STAGE" == assets && "$*" == *static/admin/css/base.css* ]]; then exit 22; fi
if [[ "$*" == *healthz* ]]; then
  printf '{"status":"ok","commit":"%s"}' "$HEALTH_COMMIT"
else
  echo '[]'
fi
''')
        self.make_command('az', '''#!/usr/bin/env bash
echo "$*" >> "$COMMAND_LOG"
[[ "$FAIL_STAGE" != upload ]] || exit 11
''')
        # Real flock is used on Linux; Git Bash lacks it, so Windows checks
        # process ordering/state only. Linux CI also runs the real lock test.
        if os.name == 'nt':
            self.make_command('flock', '#!/usr/bin/env bash\nexit 0\n')

    def make_command(self, name, body):
        path = self.bin / name
        path.write_text(body, newline='\n')
        path.chmod(0o755)

    def run_script(self, script='release.sh', image=IMAGE, commit=COMMIT, fail=''):
        env = {**self.env, 'FAIL_STAGE': fail}
        return subprocess.run(
            [BASH, '-c', 'export PATH="$TEST_BIN:$PATH"; bash "$@"', 'test',
             shell_path(ROOT / 'deploy' / script), image, commit],
            env=env, capture_output=True, text=True, timeout=30)

    def test_rejects_mutable_or_foreign_image_before_docker(self):
        for image in ['ghcr.io/caytis/team-6-trivia:latest', 'evil.example/x@sha256:' + 'a' * 64]:
            result = self.run_script(image=image)
            self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.log.exists())

    def test_rejects_invalid_commit_before_docker(self):
        result = self.run_script(commit='main;touch /tmp/unwanted')
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.log.exists())

    def test_backup_failure_never_migrates_or_replaces_app(self):
        result = self.run_script(fail='backup')
        self.assertNotEqual(result.returncode, 0)
        log = self.log.read_text()
        self.assertNotIn('manage.py migrate', log)
        self.assertNotIn('up -d --wait --wait-timeout 120 app caddy', log)
        self.assertTrue((self.state / 'current').read_text().startswith(OLD))

    def test_migration_failure_never_replaces_app(self):
        result = self.run_script(fail='migration')
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('up -d --wait --wait-timeout 120 app caddy', self.log.read_text())
        self.assertTrue((self.state / 'current').read_text().startswith(OLD))

    def test_off_vm_backup_failure_prevents_migration(self):
        result = self.run_script(fail='upload')
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('manage.py migrate', self.log.read_text())

    def test_success_records_previous_and_current_after_health(self):
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.state / 'current').read_text().strip(), IMAGE + ' ' + COMMIT)
        self.assertTrue((self.state / 'previous').read_text().startswith(OLD))
        log = self.log.read_text()
        self.assertLess(log.index('mysqldump'), log.index('manage.py migrate'))
        self.assertLess(log.index('manage.py migrate'), log.index('up -d --wait --wait-timeout 120 app caddy'))

    def test_health_failure_preserves_last_known_good_metadata(self):
        result = self.run_script(fail='health')
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue((self.state / 'current').read_text().startswith(OLD))
        self.assertTrue((self.state / 'attempted').read_text().startswith(IMAGE))

    def test_wrong_running_commit_is_failed_release(self):
        self.env['HEALTH_COMMIT'] = 'f' * 40
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue((self.state / 'current').read_text().startswith(OLD))

    def test_wrong_baked_commit_is_rejected_before_database_mutation(self):
        self.env['IMAGE_COMMIT'] = 'e' * 40
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        log = self.log.read_text()
        self.assertNotIn('up -d --wait --wait-timeout 180 db', log)
        self.assertNotIn('mysqldump', log)
        self.assertNotIn('manage.py migrate', log)
        self.assertTrue((self.state / 'current').read_text().startswith(OLD))

    def test_rollback_does_not_run_migrations(self):
        (self.state / 'previous').write_text(IMAGE + ' ' + COMMIT + '\n', newline='\n')
        result = self.run_script(script='rollback.sh', image='previous')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('manage.py migrate', self.log.read_text())

    def test_repeated_release_preserves_previous_distinct_target(self):
        first = self.run_script()
        self.assertEqual(first.returncode, 0, first.stderr)
        second = self.run_script()
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertTrue((self.state / 'previous').read_text().startswith(OLD))

    def test_missing_public_static_asset_fails_release(self):
        result = self.run_script(fail='assets')
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue((self.state / 'current').read_text().startswith(OLD))

    def test_restore_cleans_schema_without_local_release_metadata(self):
        import gzip
        backup = self.path / 'backup.sql.gz'
        with gzip.open(backup, 'wt') as output:
            output.write('-- test backup\n')
        (self.state / 'current').unlink()
        self.env['APP_IMAGE'] = IMAGE
        result = self.run_script(script='restore.sh', image=shell_path(backup),
                                 commit='--confirm-data-replacement')
        self.assertEqual(result.returncode, 0, result.stderr)
        log = self.log.read_text()
        self.assertIn('DROP DATABASE', log)
        self.assertLess(log.index('DROP DATABASE'), log.rindex('exec mysql -uroot'))

    @unittest.skipIf(os.name == 'nt', 'flock is a Linux host requirement')
    def test_busy_host_lock_rejects_release_before_docker(self):
        with (self.state / 'release.lock').open('w') as lock:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.log.exists())


if __name__ == '__main__':
    unittest.main()
