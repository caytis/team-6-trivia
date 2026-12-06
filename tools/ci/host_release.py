"""Root-side installer transported by the Azure agent; contains no secrets."""
import base64
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import uuid

FILES = {'compose.yml', 'lib.sh', 'release.sh', 'backup.sh', 'restore.sh', 'rollback.sh', 'ssh-command.sh'}


def install_and_release(bundle, image, commit, root=Path('/opt/trivia')):
    if (set(bundle) != FILES or not all(isinstance(value, str) for value in bundle.values())
            or not re.fullmatch(r'[a-f0-9]{40}', commit)
            or not re.fullmatch(r'ghcr\.io/caytis/team-6-trivia@sha256:[a-f0-9]{64}', image)):
        raise ValueError('Invalid deployment bundle or release identity')
    releases = root / 'releases'
    releases.mkdir(parents=True, exist_ok=True, mode=0o755)
    target = releases / commit
    if target.exists():
        if any((target / name).read_text(encoding='utf-8') != content for name, content in bundle.items()):
            raise ValueError('Existing release configuration differs from this checkout')
    else:
        staging = Path(tempfile.mkdtemp(prefix='.install-', dir=releases))
        try:
            staging.chmod(0o755)
            for name, content in bundle.items():
                path = staging / name
                path.write_text(content, encoding='utf-8', newline='\n')
                path.chmod(0o644)
            staging.rename(target)
        finally:
            if staging.exists():
                shutil.rmtree(staging)
    result = subprocess.run([
        'sudo', '-iu', 'trivia-deploy', '/bin/bash', str(target / 'release.sh'), image, commit,
    ], check=False)
    if result.returncode:
        return result.returncode
    # Preserve cloud-init's initial directory, then atomically move the stable
    # operator path to the successful configuration. Retain old release dirs.
    stable = root / 'deploy'
    pending = root / ('.deploy-' + uuid.uuid4().hex)
    pending.symlink_to(target, target_is_directory=True)
    if stable.exists() and not stable.is_symlink():
        stable.rename(root / ('deploy.bootstrap.' + uuid.uuid4().hex))
    os.replace(pending, stable)
    return 0


if __name__ == '__main__':
    import fcntl
    # Serialize config installation and release, in addition to release.sh's
    # existing lock shared with manual restore/rollback operations.
    with open('/var/lock/trivia-host-release.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        sys.exit(install_and_release(json.loads(base64.b64decode(sys.argv[1])), sys.argv[2], sys.argv[3]))
