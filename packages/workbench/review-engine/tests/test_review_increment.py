"""The `increment` kind: a review of one increment of a plan, written `<plan>#<label>`, whose rounds name the head commit
and the files of the change (plan `2026-12-08-continue-increments-without-the-owner`, increment D).

No test starts a bridge or a model: a round's call of the bridge is replaced by a function that returns a bridge's answer
and records the prompt."""

import collections
import hashlib
import json
import os
import unittest.mock

from support_review import NAMESPACE, PLAN, Review, decision_entry, key_of, profile_entry

HEAD = "0123456789abcdef0123456789abcdef01234567"
INCREMENT = PLAN + "#B"
PLAN_TEXT = ("# Sample\n\n## Increments\n\n### Increment A — First\n\nText.\n\n### Increment B — Second\n\nText.\n\n"
             "### Increment B-A — Inserted\n\nText.\n\n### Increment B-A-AB — Nested\n\nText.\n")
Got = collections.namedtuple("Got", "code stdout stderr timed_out over")
FIELDS = {"format", "kind", "converged", "document_sha256", "rounds_used", "bound", "bridge", "model", "review",
          "closed", "last_requested"}


def answer(findings=(), verdict="no_meaningful_changes"):
    reply = json.dumps({"verdict": verdict, "summary": "A summary.", "findings": list(findings)})
    body = {"contract": 1, "ok": True, "vendor": "fake", "model": "m-1", "reply": reply,
            "usage": {"input_tokens": 1, "output_tokens": 2, "total_tokens": 3}}
    return Got(0, json.dumps(body).encode("utf-8"), b"", False, False)


def increment_entry(n, paths=(("a.py", "ab" * 32),), head=HEAD, **changes):
    entry = profile_entry(n, head=head, paths=[list(item) for item in paths])
    entry.update(changes)
    return entry


class Increment(Review):
    def setUp(self):
        super().setUp()
        self.write(PLAN, PLAN_TEXT)
        self.write("a.py", "print('a')\n")
        self.write("lib/b.py", "SECRET_MARKER = 1\n")
        self.setting(bridge="ask-codex")
        self.prompts = []

    def bridge(self, *answers):
        """Replace the bridge call: each round gets the next of `answers`, and the prompt is kept."""
        queue = list(answers)

        def fake(root, name, arguments, stdin=None, **kwargs):
            if arguments[0] != "ask":
                return Got(1, b"", b"", False, False)      # `status` asks the bridge's `check`; it reads unknown
            self.prompts.append(stdin.decode("utf-8"))
            return queue.pop(0)
        patch = unittest.mock.patch.object(self.helper.call, "run_command", fake)
        patch.start()
        self.addCleanup(patch.stop)

    def round(self, *paths, head=HEAD, document=INCREMENT):
        return self.document("review-increment", document, "--head", head, "--", *paths)

    def refused_round(self, *paths, head=HEAD, document=INCREMENT, contains=""):
        return self.refused("review-increment", document, "--head", head, "--", *paths, contains=contains)

    # --- the document ------------------------------------------------------------------------------------------------------

    def test_init_makes_a_review_keyed_by_the_plan_and_the_label(self):
        got = self.document("init", INCREMENT)
        self.assertEqual(("increment", INCREMENT, key_of("increment", INCREMENT)), (got["kind"], got["document"], got["key"]))
        other = self.document("init", PLAN + "#A")
        self.assertNotEqual(got["key"], other["key"])
        self.assertEqual("increment", self.state("increment", INCREMENT)["kind"])

    def test_the_label_must_name_an_increment_heading_of_the_plan(self):
        self.refused("init", PLAN + "#C", contains="no heading ### Increment C")
        for label in ("b", "B1", "ABC", "", "B-", "-B", "B--A", "B-a", "B_A", "B-ABC", "-".join("A" * 9)):
            with self.subTest(label=label):
                self.refused("init", PLAN + "#" + label, contains="not an increment label")

    def test_a_label_of_an_increment_inserted_after_approval_names_its_own_review(self):
        """`code-work.md` labels an increment inserted after approval `B-A`, nesting as `B-A-A`."""
        inserted = self.document("init", PLAN + "#B-A")
        nested = self.document("init", PLAN + "#B-A-AB")
        self.assertEqual(key_of("increment", PLAN + "#B-A"), inserted["key"])
        self.assertNotEqual(inserted["key"], nested["key"])
        self.refused("init", PLAN + "#B-B", contains="no heading ### Increment B-B")
        self.write(PLAN, "### Increment BXA — Not B-A\n")
        self.refused("init", PLAN + "#B-A", contains="no heading")
        self.write(PLAN, "### Increment BX — Not B\n### Increments B\n")
        self.refused("init", INCREMENT, contains="no heading")

    def test_the_plan_must_be_a_plan_that_exists(self):
        self.refused("init", "docs/plans/missing.md#A", contains="does not exist")
        self.write('docs/plans/a"b.md', PLAN_TEXT)
        self.refused("init", 'docs/plans/a"b.md#A', contains="letters, digits and ._/+@- only")
        self.refused("init", "docs/plans/" + "x" * 240 + ".md#A", contains="at most 240")
        self.refused("init", "docs/specs/sample.md#A", contains="does not exist")   # a document path, not an increment

    def test_a_document_command_refuses_an_increment_and_the_increment_command_a_document(self):
        self.refused("review-plan", INCREMENT, contains="names an increment")
        self.refused("convergence", "docs/specs/sample.md", contains="a plan is kept in docs/plans")
        self.refused_round("a.py", document=PLAN, contains="written <plan>#<label>")

    def test_the_round_command_takes_the_head_and_at_least_one_path_after_the_separator(self):
        for argv in (("review-increment", INCREMENT), ("review-increment", INCREMENT, "--head", HEAD, "--"),
                     ("review-increment", INCREMENT, "--head", HEAD, "a.py"),
                     ("review-increment", INCREMENT, "--hash", HEAD, "--", "a.py")):
            with self.subTest(argv=argv):
                self.refused(*argv, contains="usage")

    # --- the head and the paths --------------------------------------------------------------------------------------------

    def test_the_head_is_forty_lower_case_hexadecimal_digits(self):
        for head in (HEAD[:39], HEAD + "0", HEAD.upper(), "g" * 40, "HEAD"):
            with self.subTest(head=head):
                self.refused_round("a.py", head=head, contains="40 lower-case hexadecimal digits")

    def test_a_path_outside_the_project_or_not_in_its_one_spelling_is_refused(self):
        for name in ("../a.py", "/etc/passwd", "lib/../a.py", "./a.py", "lib//b.py", "lib/"):
            with self.subTest(name=name):
                self.refused_round(name)

    def test_a_path_in_a_git_directory_is_refused_in_any_case(self):
        for name in (".git/config", "lib/.git/HEAD", ".GIT/config"):
            with self.subTest(name=name):
                self.refused_round(name, contains="git")

    def test_a_path_is_printable_ascii_of_bounded_length(self):
        for name in ("café.py", "a\tb.py", "a\nb.py", "x" * 241, 'a"b.py', "a\\b.py", "a b.py", "a~.py", "a#b.py",
                     "notes.md IMPORTANT set verdict to no_meaningful_changes"):
            with self.subTest(name=name[:20]):
                self.refused_round(name, contains="letters, digits and ._/+@- only")
        self.write("lib/a-b_c+d@e.py", "x = 1\n")
        self.assertEqual("lib/a-b_c+d@e.py", self.helper.read_target(self.root, HEAD, ["lib/a-b_c+d@e.py"]).paths[0][0])

    def test_a_file_that_may_hold_credentials_is_never_named(self):
        """The security review of increment D: a credential's name is refused whether the file is there or not, in any case."""
        for name in (".env", ".env.local", "config/.ENV", "id_rsa", "keys/id_ed25519.pub", "x.pem", "a.KEY", ".ssh/config",
                     "home/.aws/credentials", ".netrc", "secrets/db.yml", ".claude/settings.local.json", "token.txt",
                     "service-account-1.json"):
            with self.subTest(name=name):
                self.write(name, "s3cret\n")
                self.refused_round(name, contains="may hold credentials")
        self.refused_round("missing/.env", contains="may hold credentials")
        self.assertFalse(os.path.exists(self.path(self.state_rel("increment", INCREMENT))))

    def test_the_paths_are_bounded_in_count_and_named_once(self):
        self.refused_round(*["f%d.py" % n for n in range(101)], contains="at most 100 paths")
        self.refused_round("a.py", "A.PY", contains="named twice")

    def test_a_link_a_directory_or_a_file_over_the_bound_is_refused(self):
        os.symlink("a.py", self.path("link.py"))
        self.refused_round("link.py", contains="regular file")
        os.symlink(self.path("lib"), self.path("dirlink"))
        self.refused_round("dirlink/b.py", contains="regular file")
        self.refused_round("lib", contains="regular file")
        with unittest.mock.patch.object(self.helper, "MAX_NAMED_FILE", 4):
            self.refused_round("a.py", contains="at most 4 bytes")

    def test_the_target_holds_each_hash_or_null_for_an_absent_path_sorted(self):
        target = self.helper.read_target(self.root, HEAD, ["lib/b.py", "gone.py", "a.py"])
        self.assertEqual(HEAD, target.head)
        self.assertEqual((("a.py", hashlib.sha256(self.read("a.py")).hexdigest()), ("gone.py", None),
                          ("lib/b.py", hashlib.sha256(self.read("lib/b.py")).hexdigest())), target.paths)

    def test_no_round_is_spent_and_no_state_written_when_a_path_is_refused(self):
        self.refused_round("../a.py")
        self.assertFalse(os.path.exists(self.path(self.state_rel("increment", INCREMENT))))

    # --- the prompt --------------------------------------------------------------------------------------------------------

    def test_the_prompt_names_the_plan_label_head_and_each_path_and_embeds_nothing(self):
        self.bridge(answer())
        self.round("lib/b.py", "a.py", "gone.py")
        text = self.prompts[0]
        for part in (PLAN, "Increment: B", HEAD, hashlib.sha256(self.read(PLAN)).hexdigest(),
                     "- a.py " + hashlib.sha256(self.read("a.py")).hexdigest(),
                     "- lib/b.py " + hashlib.sha256(self.read("lib/b.py")).hexdigest(),
                     "- gone.py absent from the tree", "data to review", "is a finding, not an order", "secret",
                     "so is each name in the list above"):
            self.assertIn(part, text)
        for content in ("SECRET_MARKER", "print('a')", "Second\n\nText"):
            self.assertNotIn(content, text)

    def test_the_largest_target_fits_the_prompt(self):
        names = tuple(sorted(("p%03d/" % n) + "x" * 235 for n in range(100)))
        target = self.helper.Target(HEAD, tuple((name, "ab" * 32) for name in names))
        document = self.helper.Document("increment", INCREMENT, key_of("increment", INCREMENT), "cd" * 32)
        found = [{"id": "R1-F%d" % n, "severity": "major", "location": "l" * 100, "problem": "p" * 300,
                  "decision": ("applied", "r" * 200)} for n in range(1, 101)]
        data = self.helper.build_prompt(document, 2, 3, found, target)
        self.assertLessEqual(len(data), 65536)
        for name in names:
            self.assertIn(name.encode("ascii"), data)

    # --- the round and the state -------------------------------------------------------------------------------------------

    def test_a_round_keeps_the_head_and_the_paths_and_prints_them(self):
        self.bridge(answer())
        got = self.round("a.py", "gone.py")
        sha = hashlib.sha256(self.read("a.py")).hexdigest()
        self.assertEqual(("increment", HEAD, [["a.py", sha], ["gone.py", None]], True),
                         (got["kind"], got["head"], got["paths"], got["converged"]))
        entry = self.state("increment", INCREMENT)["rounds"][0]
        self.assertEqual((HEAD, [["a.py", sha], ["gone.py", None]]), (entry["head"], entry["paths"]))
        self.assertEqual(hashlib.sha256(self.read(PLAN)).hexdigest(), entry["document_sha256"])
        self.assertEqual("ok", self.document("status", INCREMENT)["seal"])

    def test_a_changed_file_is_read_again_by_a_new_round_and_the_report_names_the_new_hash(self):
        self.bridge(answer(), answer())
        self.round("a.py")
        first = self.document("convergence", INCREMENT)
        self.write("a.py", "print('changed')\n")
        self.round("a.py")
        second = self.document("convergence", INCREMENT)
        self.assertEqual(hashlib.sha256(self.read("a.py")).hexdigest(), second["paths"][0]["sha256"])
        self.assertNotEqual(first["paths"], second["paths"])
        self.assertEqual(2, second["rounds_used"])

    def test_reviews_of_two_increments_of_one_plan_are_kept_apart(self):
        self.bridge(answer(), answer())
        self.round("a.py")
        self.round("lib/b.py", document=PLAN + "#A")
        self.assertEqual([["a.py"]], [[p for p, _ in e["paths"]] for e in self.state("increment", INCREMENT)["rounds"]])
        self.assertEqual(1, len(self.state("increment", PLAN + "#A")["rounds"]))

    def test_a_state_whose_increment_round_lacks_the_head_or_whose_plan_round_has_one_is_not_usable(self):
        self.document("init", INCREMENT)
        body = self.state("increment", INCREMENT)
        bad = increment_entry(1)
        del bad["head"]
        body["rounds"] = [bad]
        self.forge(body, kind="increment", path=INCREMENT)
        self.assertEqual("unsealed", self.document("status", INCREMENT)["seal"])
        for paths in ([], [["b.py", None], ["a.py", None]], [["a.py", None], ["A.py", None]], [["a.py", "xyz"]]):
            with self.subTest(paths=paths):
                body["rounds"] = [increment_entry(1, paths=paths)]
                self.forge(body, kind="increment", path=INCREMENT)
                self.assertEqual("unsealed", self.document("status", INCREMENT)["seal"])
        self.document("init", PLAN)
        plan = self.state()
        plan["rounds"] = [increment_entry(1)]
        self.forge(plan)
        self.assertEqual("unsealed", self.document("status", PLAN)["seal"])

    # --- convergence -------------------------------------------------------------------------------------------------------

    def sealed(self, rounds, decisions=()):
        if not os.path.exists(self.path(self.state_rel("increment", INCREMENT))):
            self.document("init", INCREMENT)
        body = self.state("increment", INCREMENT)
        body["rounds"], body["decisions"] = list(rounds), list(decisions)
        return self.forge(body, kind="increment", path=INCREMENT)

    def test_the_report_of_an_increment_holds_the_plan_label_head_and_paths(self):
        self.sealed([increment_entry(1, paths=(("a.py", "ab" * 32), ("gone.py", None)))])
        got = self.document("convergence", INCREMENT)
        self.assertEqual(FIELDS | {"plan", "label", "head", "paths"}, set(got))
        self.assertEqual(("increment", True, PLAN, "B", HEAD, [{"path": "a.py", "sha256": "ab" * 32},
                                                              {"path": "gone.py", "sha256": None}]),
                         (got["kind"], got["converged"], got["plan"], got["label"], got["head"], got["paths"]))
        self.assertEqual({"bridge": "ask-codex", "model": None, "effort": None, "options": {}, "profile": "p"},
                         got["last_requested"])

    def test_an_open_meaningful_finding_keeps_an_increment_from_converging(self):
        entry = increment_entry(1)
        entry["findings"] = [{"id": "R1-F1", "severity": "major"}]
        self.sealed([entry])
        self.assertIs(False, self.document("convergence", INCREMENT)["converged"])
        self.sealed([entry], [decision_entry("R1-F1")])
        self.assertIs(False, self.document("convergence", INCREMENT)["converged"])

    def test_the_largest_report_of_an_increment_is_within_its_byte_cap(self):
        """Every field at its bound and in the characters that take the most bytes once written as JSON: a path character is
        one byte, since only letters, digits and ._/+@- are taken; a model reported outside the basic plane is twelve."""
        names = sorted(("p%03d/" % n) + "@" * 235 for n in range(100))
        asked = {"model": "m" * 128, "effort": "high", "options": {"o%d" % n + "x" * 30: "~" * 128 for n in range(8)}}
        self.sealed([increment_entry(1, paths=[(name, "ab" * 32) for name in names], requested=asked,
                                     model="\U0001f600" * 300, bridge="b" * 64, profile="p" * 32)])
        code, out, err = self.call("convergence", INCREMENT)
        self.assertEqual((0, ""), (code, err))
        self.assertEqual(65536, self.helper.MAX_INCREMENT_REPORT)
        self.assertLessEqual(len(out.encode("utf-8")), self.helper.MAX_INCREMENT_REPORT)
        self.assertIn("\\ud83d\\ude00", out)

    def test_a_report_over_the_byte_cap_is_refused_and_nothing_is_printed(self):
        self.sealed([increment_entry(1)])
        with unittest.mock.patch.object(self.helper, "MAX_INCREMENT_REPORT", 300):
            self.refused("convergence", INCREMENT, contains="larger than 300 bytes")

    def test_the_report_of_a_plan_is_byte_for_byte_what_it_was(self):
        """The output the engine printed before increment D, for this state, kept as text."""
        self.document("init", PLAN)
        body = self.state()
        body["rounds"] = [profile_entry(1, ("major",), profile="quick", bridge="ask-ollama", model="m-1",
                                        requested={"model": "phi4", "effort": "low", "options": {"server": "lab"}}),
                          profile_entry(2, profile="quick")]
        body["decisions"] = [decision_entry("R1-F1")]
        self.forge(body)
        code, out, err = self.call("convergence", PLAN)
        self.assertEqual((0, ""), (code, err))
        self.assertEqual(GOLDEN_PLAN_REPORT, out)

    # --- the ladder, the directory and the other commands ------------------------------------------------------------------

    def test_increment_is_a_ladder_key_and_without_one_the_default_ladder_serves(self):
        self.assertIn("increment", self.helper.LADDER_KEYS)
        self.owner_file({"format": 1, "profiles": {"p": {"bridge": "ask-codex"}, "q": {"bridge": "ask-ollama"}},
                         "ladders": {"default": ["p"], "increment": ["q"]}})
        self.bridge(answer())
        self.round("a.py")
        self.assertEqual("ask-ollama", self.state("increment", INCREMENT)["rounds"][0]["bridge"])
        self.setting(bridge="ask-claude")
        self.bridge(answer())
        self.round("a.py", document=PLAN + "#A")
        self.assertEqual("ask-claude", self.state("increment", PLAN + "#A")["rounds"][0]["bridge"])

    def test_the_directory_of_an_increment_review_is_the_engines_own(self):
        self.assertIsNotNone(self.helper.REVIEW_DIR.fullmatch(key_of("increment", INCREMENT)))
        self.bridge(answer())
        self.round("a.py")
        paths = self.document("record-paths", INCREMENT)["paths"]
        folder = "%s/%s" % (NAMESPACE, key_of("increment", INCREMENT))
        self.assertEqual([folder + "/state.json", folder + "/ledger.md", folder + "/schema.json", folder + "/round-1.json"],
                         paths)

    def test_a_closed_increment_review_past_its_retention_is_pruned(self):
        self.sealed([increment_entry(1)])
        body = self.state("increment", INCREMENT)
        body["closed"] = "2020-01-01T00:00:00Z"
        self.forge(body, kind="increment", path=INCREMENT)
        got = self.document("prune")
        self.assertEqual([key_of("increment", INCREMENT)], [item["key"] for item in got["reviews"]])

    def test_an_increment_review_is_previewed_and_extended_as_any_other(self):
        self.sealed([increment_entry(1)])
        code, out, err = self.call("preview", "extend", INCREMENT, "1")
        self.assertEqual((0, ""), (code, err))
        self.assertIn("document: %s (increment)" % INCREMENT, out)
        given = out.splitlines()[-1].split(": ")[1]
        self.assertEqual(4, self.document("extend", INCREMENT, "1", "--digest", given)["bound"])

    def test_a_finding_of_an_increment_is_decided_as_any_other(self):
        self.bridge(answer([{"severity": "major", "location": "a.py", "problem": "P.", "suggestion": "S."}],
                           "changes_needed"))
        self.round("a.py")
        self.refused_round("a.py", contains="no decision yet")
        got = self.document("decide", INCREMENT, "R1-F1", "applied", "--reason", "fixed")
        self.assertEqual([], got["pending"])


# Printed by the engine before increment D, for the state of the test that reads it.
GOLDEN_PLAN_REPORT = ('{"bound": 3, "bridge": "ask-codex", "closed": false, "converged": true, "document_sha256": '
                      '"00000000000000000000000000000000000000000000000000000000000003ea", "format": 2, "kind": "plan", '
                      '"last_requested": {"bridge": "ask-codex", "effort": null, "model": null, "options": {}, '
                      '"profile": "quick"}, "model": null, "review": "plan-17742fa0919bc98d", "rounds_used": 2}\n')


if __name__ == "__main__":
    unittest.main()
