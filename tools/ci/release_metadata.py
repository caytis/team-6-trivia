"""Validate the trusted CI run's artifact before requesting a remote release."""
import json
import os
from pathlib import Path
import re


def validate(payload, repository, expected_commit):
    if not isinstance(payload, dict):
        raise ValueError('Release metadata must be an object')
    image, commit = payload.get('image'), payload.get('commit')
    prefix = 'ghcr.io/' + repository.lower()
    if not isinstance(image, str) or not re.fullmatch(re.escape(prefix) + r'@sha256:[a-f0-9]{64}', image):
        raise ValueError('Release must use this repository and an immutable digest')
    if not isinstance(commit, str) or not re.fullmatch(r'[a-f0-9]{40}', commit) or commit != expected_commit:
        raise ValueError('Release commit does not match the originating CI run')
    return image, commit


if __name__ == '__main__':
    artifact = Path(os.environ['RUNNER_TEMP']) / 'release' / 'release.json'
    image, commit = validate(json.loads(artifact.read_text()), os.environ['GITHUB_REPOSITORY'], os.environ['SOURCE_SHA'])
    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
        output.write(f'image={image}\ncommit={commit}\n')
