"""The helpers that `wb plan-status` and `wb increment-check` hand an agent's text to read it as a value, never as an action.

Increment B of plan ``2026-12-22-command-gate-reads-a-path-and-an-agent-safe-call``, point 4 of decision
``2026-12-22-command-gate-reads-a-literal-agent-safe-call-as-data``: the gate frees a literal call of these verbs whatever words
its arguments hold, which rests on the approval helper (`code-work`, action `region`) and the convergence helper (`review-engine`,
action `convergence`) taking their action from the first argument alone. Here the second argument holds the words of a relaxed
key, and each helper must still run the declared action on it."""

import io
import unittest
from unittest import mock

from tests import support_helpers

WORDY = ("docs/plans/extend.md", "docs/plans/groundwork-accept.md", "docs/plans/reset", "prune", "extend", "accept")


class TheRegionHelper(unittest.TestCase):

    def test_a_plan_path_that_holds_a_relaxed_word_reaches_region(self):
        helper = support_helpers.load("code-work")
        for plan in WORDY:
            with self.subTest(plan=plan):
                calls = []
                with mock.patch.object(helper, "find_root", return_value="/project"), \
                        mock.patch.object(helper, "command_region", side_effect=lambda *a: calls.append(a[1]) or 0):
                    self.assertEqual(0, helper.main(["region", plan], io.StringIO(), io.StringIO(), "/project"))
                self.assertEqual([plan], calls)


class TheConvergenceHelper(unittest.TestCase):

    def test_a_document_that_holds_a_relaxed_word_reaches_convergence(self):
        helper = support_helpers.load("review-engine")
        for plan in WORDY:
            document = plan + "#A"
            with self.subTest(document=document):
                calls = []
                with mock.patch.object(helper.project, "find_root", return_value="/project"), \
                        mock.patch.object(helper.project, "read_id", return_value="0" * 64), \
                        mock.patch.object(helper.os.path, "realpath", side_effect=lambda path: path), \
                        mock.patch.object(helper, "convergence", side_effect=lambda *a: calls.append(a[2]) or 0):
                    self.assertEqual(0, helper.run(["convergence", document], "/project", io.StringIO()))
                self.assertEqual([document], calls)


if __name__ == "__main__":
    unittest.main()
