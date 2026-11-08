import unittest

from tools.ci.release_metadata import validate


class ReleaseMetadataTests(unittest.TestCase):
    def test_accepts_only_matching_commit_and_repository_digest(self):
        payload = {'image': 'ghcr.io/caytis/team-6-trivia@sha256:' + 'a' * 64,
                   'commit': 'b' * 40}
        self.assertEqual(validate(payload, 'caytis/team-6-trivia', 'b' * 40),
                         (payload['image'], payload['commit']))

    def test_rejects_injected_tag_foreign_image_and_wrong_commit(self):
        good = 'ghcr.io/caytis/team-6-trivia@sha256:' + 'a' * 64
        for image, commit in [
            (good + '\nmalicious', 'b' * 40),
            ('ghcr.io/caytis/team-6-trivia:latest', 'b' * 40),
            ('ghcr.io/other/repo@sha256:' + 'a' * 64, 'b' * 40),
            (good, 'c' * 40), (good, '$(bad-command)'), (None, 'b' * 40),
        ]:
            with self.subTest(image=image, commit=commit), self.assertRaises(ValueError):
                validate({'image': image, 'commit': commit}, 'caytis/team-6-trivia', 'b' * 40)
