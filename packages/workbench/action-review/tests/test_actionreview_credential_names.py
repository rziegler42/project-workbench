"""The review engine keeps a copy of this module's credential names (plan `2026-12-08-continue-increments-without-the-owner`,
increment D, its security review): a round of an increment's review never names such a file to a reviewer. A helper cannot import
another's code, so this test is the one place that ties the two: the engine's list holds every name of the shipped rule of
commits, and the engine's matcher agrees with this helper's on every name of that list and on ordinary paths."""

import json
import os
import unittest

from tests import support_helpers

RULE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rules", "safe-git-commit.json")
ORDINARY = ("a.py", "docs/plans/2026-01-01-x.md", "lib/keys.py", "src/tokenizer.py", "README.md", "envelope.txt",
            "my.environment", "pemberton.md", "docs/secrets.md.txt")


class Tied(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = support_helpers.load("review-engine")
        cls.action = support_helpers.load("action-review")
        with open(RULE, encoding="utf-8") as handle:
            cls.names = json.load(handle)["lists"]["credential_names"]

    def test_the_engine_holds_every_credential_name_of_the_rule(self):
        self.assertEqual([], [name for name in self.names if name not in self.engine.CREDENTIAL_NAMES])

    def test_the_two_matchers_agree(self):
        samples = [name.replace("*", "x").rstrip("/") + ("/f" if name.endswith("/") else "") for name in self.names]
        for path in samples + ["deep/" + path for path in samples] + list(ORDINARY):
            with self.subTest(path=path):
                self.assertEqual(self.action.credential_path(path, self.names), self.engine.credential_name(path))
