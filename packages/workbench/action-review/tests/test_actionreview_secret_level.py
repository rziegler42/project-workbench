"""The level of the secret scan (`docs/specs/action-review.md`, "The checks" and "As built: the level of the secret scan").

Plan `2026-12-19-secret-scan-level-per-project`, increment A. The owner may put a file `secret-scan.json` in the folder
`action-review` of the guarded store, and set the level of a project to `patterns-only`: the check `no_secret_lines` then runs the
15 patterns and not the random-looking-token test. Every file the engine cannot trust, and every project with no setting, is `full`,
which is the scan as it was. The scan functions are tested on text built at run time from pieces, so that no secret-looking line is in
this file; `review` is driven through `main` in a small project with a fake `describe` and a fake bridge, as the output tests do.
Written before the code."""

import hashlib
import json
import os
import unittest
import unittest.mock

import test_actionreview_checks as checks
import test_actionreview_output as output
import support_profile

SEED = "secret-level-seed"
ID = hashlib.sha256(SEED.encode("ascii")).hexdigest()
OTHER = hashlib.sha256(b"another-project").hexdigest()
HEX = hashlib.sha256(b"one").hexdigest()           # 64 lowercase hex digits: read as a secret by the random-looking test
DATED = "opponents-denying-expansions-20261218-123456.jsonl"  # a long dated name
IDENTIFIER = "ExpansionBotKeepsMemoryOfEveryUnseenEnemyTownhall"  # a long identifier
NOTE = "secret scan setting: secret-scan.json %s; the scan stays full"
UNREADABLE = NOTE % "cannot be read"
MALFORMED = NOTE % "is not in the form the engine accepts"
NO_ID = NOTE % "cannot be matched to this project"

# One text for each of the 15 patterns, built from pieces. The index is the pattern's place in `SECRET_PATTERNS`.
SHAPES = (
    "-----BEGIN " + "RSA PRIVATE" + " KEY-----", "AK" + "IA" + "ABCDEFGHIJKLMNOP", "gh" + "p_" + "a" * 36,
    "xox" + "b-" + "abcdefghij1234", "s" + "k-" + "a" * 24, "sk_" + "live_" + "a" * 20, "glp" + "at-" + "a" * 24,
    "np" + "m_" + "a" * 36, "AI" + "za" + "A" * 35, "ey" + "J" + "a" * 12 + "." + "b" * 12 + "." + "c" * 12,
    "Bear" + "er " + "a" * 20, "pass" + "word" + ' = "' + "x" * 12 + '"', "tok" + "en" + " = " + "a" * 14,
    "client_" + "secret" + " = " + "x" * 10, "https" + "://" + "u" + ":" + "p" + "@" + "host.invalid/",
)


def diff_of(line, path="notes.md"):
    return checks.section(path, line)


class Scan(checks.Base):
    """The two scan functions and the check, without the project around them."""

    def test_there_is_one_shape_for_each_of_the_15_patterns(self):
        self.assertEqual(15, len(self.helper.SECRET_PATTERNS))
        for index, shape in enumerate(SHAPES):
            self.assertIsNotNone(self.helper.SECRET_PATTERNS[index].search(shape), index)

    def test_the_random_looking_test_flags_a_hash_a_dated_name_and_a_long_identifier_by_default(self):
        expected = {"| 2026-12-18 | `%s` |" % HEX: "long_hex", "Result file `%s`, noted" % DATED: "high_entropy",
                    "class %s:" % IDENTIFIER: "high_entropy"}
        for line, kind in expected.items():
            with self.subTest(line=line[:30]):
                self.assertEqual(kind, self.helper.diff_secret_kind(diff_of(line)))
                self.assertEqual(kind, self.helper.diff_secret_kind(diff_of(line), entropy=True))
                self.assertEqual(kind, self.helper.secret_kind(line))

    def test_with_the_test_off_the_same_three_pass_in_a_diff_and_in_a_message(self):
        for line in ("| 2026-12-18 | `%s` |" % HEX, "Result file `%s`, noted" % DATED, "class %s:" % IDENTIFIER):
            with self.subTest(line=line[:30]):
                self.assertIsNone(self.helper.diff_secret_kind(diff_of(line), entropy=False))
                self.assertIsNone(self.helper.secret_kind(line, entropy=False))

    def test_with_the_test_off_each_of_the_15_patterns_is_still_found_in_a_diff_a_message_and_a_test_directory(self):
        for index, shape in enumerate(SHAPES):
            with self.subTest(index=index):
                self.assertEqual("pattern", self.helper.diff_secret_kind(diff_of(shape), entropy=False))
                self.assertEqual("pattern", self.helper.secret_kind(shape, entropy=False))
                if index not in (11, 12):  # the two generic assignment patterns are relaxed in a test directory, as before
                    self.assertEqual("pattern", self.helper.diff_secret_kind(diff_of(shape, "tests/a.txt"), entropy=False))

    def test_the_option_left_out_gives_the_answers_the_scan_gave_before(self):
        cases = ((diff_of("plain words"), None), (diff_of(HEX), "long_hex"), (diff_of(DATED), "high_entropy"),
                 (diff_of(IDENTIFIER), "high_entropy"), (diff_of(HEX, "package-lock.json"), None),
                 (diff_of(HEX, "workbench/shipped_approvals/packages/" + HEX + "/approval.json"), None),
                 ("", None), ("not a diff " + HEX + "\n", "long_hex"))
        cases += tuple((diff_of(shape), "pattern") for shape in SHAPES)
        for diff, kind in cases:
            with self.subTest(diff=diff[:40]):
                self.assertEqual(kind, self.helper.diff_secret_kind(diff))
                self.assertEqual(kind, self.helper.diff_secret_kind(diff, entropy=True))

    def test_the_option_is_merged_with_the_options_of_the_file_and_never_given_twice(self):
        review_file = ".workbench/workbench/review-engine/plan-0123456789abcdef/round-1.json"
        for entropy, hex_kind in ((True, "long_hex"), (False, None)):
            with self.subTest(entropy=entropy):
                self.assertIsNone(self.helper.diff_secret_kind(diff_of(HEX, "package-lock.json"), entropy=entropy))
                self.assertEqual(hex_kind, self.helper.diff_secret_kind(diff_of(HEX, review_file.replace("round-1", "ledger.md")), entropy=entropy))
                self.assertEqual(hex_kind, self.helper.diff_secret_kind(diff_of(HEX, "docs/a.md"), entropy=entropy))
                self.assertEqual(hex_kind, self.helper.diff_secret_kind("mode HEAD/" + HEX + "\n", entropy=entropy))
                self.assertEqual(hex_kind, self.helper.diff_secret_kind("not a diff " + HEX + "\n", entropy=entropy))
                self.assertEqual("pattern", self.helper.diff_secret_kind(diff_of(SHAPES[1], review_file), entropy=entropy))

    def test_run_checks_passes_the_option_to_the_secret_check_alone(self):
        subject_only = checks.doc(subject=HEX)
        self.assertEqual(("no_secret_lines",), self.run_checks(subject_only))
        self.assertEqual(("no_secret_lines",), self.helper.run_checks(self.rule(), subject_only, None, True))
        self.assertEqual((), self.helper.run_checks(self.rule(), subject_only, None, False))
        for facts in ({"diff": diff_of(HEX)}, {"body": "body " + HEX}, {"trailers": ["Plan: x", "Id: " + HEX]}):
            with self.subTest(facts=list(facts)):
                self.assertEqual(("no_secret_lines",), self.run_checks(checks.doc(**facts)))
                self.assertEqual((), self.helper.run_checks(self.rule(), checks.doc(**facts), None, False))

    def test_a_pattern_in_the_diff_the_subject_the_body_or_a_trailer_is_still_declined_with_the_test_off(self):
        for facts in ({"diff": diff_of(SHAPES[1])}, {"subject": SHAPES[2]}, {"body": SHAPES[0]}, {"trailers": ["Key: " + SHAPES[14]]}):
            with self.subTest(facts=list(facts)):
                self.assertEqual(("no_secret_lines",), self.helper.run_checks(self.rule(), checks.doc(**facts), None, False))

    def test_the_other_checks_are_unchanged_by_the_option(self):
        for document in (checks.doc(paths=[".env"]), checks.doc(truncated=True), checks.doc(not_regular_paths=["a"])):
            self.assertEqual(self.helper.run_checks(self.rule(), document), self.helper.run_checks(self.rule(), document, None, False))

    def test_a_check_patched_in_with_three_arguments_is_called_as_before_by_the_default_and_by_true(self):
        calls = []

        def patched(rule, document, positionals):
            calls.append(positionals)
            return True

        with unittest.mock.patch.dict(self.helper.CHECK_FUNCTIONS, {"no_secret_lines": patched}):
            self.assertEqual((), self.helper.run_checks(self.rule(), checks.doc(subject=HEX)))
            self.assertEqual((), self.helper.run_checks(self.rule(), checks.doc(subject=HEX), None, True))
        self.assertEqual(2, len(calls))


class Level(output.Base):
    """`review` through `main`, with the owner's file in a scratch home."""

    def setUp(self):
        self.root = self.project()
        with open(os.path.join(self.root, ".workbench", "manifest.json"), "w") as handle:
            json.dump({"seed": SEED}, handle)
        self.home = os.environ["HOME"]
        self.folder = os.path.join(support_profile.store(self.home), "action-review")

    def put(self, body, name="secret-scan.json"):
        os.makedirs(self.folder, mode=0o700, exist_ok=True)
        data = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body)).encode()
        path = os.path.join(self.folder, name)
        with open(path, "wb") as handle:
            handle.write(data)
        return path

    def level(self, level, key=ID, **more):
        document = {"format": 1, "projects": {key: level}}
        document.update(more)
        return document

    def run_it(self, line=None, describe=None, root=None, **kwargs):
        document = describe if describe is not None else output.described(output.commit_doc(diff=diff_of(line or HEX)))
        return self.review(describe=document, root=root or self.root, **kwargs)

    def declined(self, **kwargs):
        code, out, err, fakes = self.run_it(**kwargs)
        self.assertEqual(0, code, err)
        verdict = json.loads(out)
        self.assertEqual(("decline", ["no_secret_lines"]), (verdict["verdict"], verdict["failed_checks"]), out)
        self.assertEqual([], fakes.bridge_calls())
        return err

    def reached(self, **kwargs):
        code, out, err, fakes = self.run_it(**kwargs)
        self.assertEqual((0, "approve"), (code, json.loads(out)["verdict"]), err)
        self.assertEqual(1, len(fakes.bridge_calls()))
        return err

    # -- the default, and the level of a project -------------------------------------------------------------------

    def test_with_no_file_the_scan_is_in_full_and_says_nothing(self):
        for line in (HEX, DATED, IDENTIFIER):
            with self.subTest(line=line[:20]):
                self.assertEqual("", self.declined(line=line))

    def test_a_missing_file_in_an_existing_folder_says_nothing_either(self):
        os.makedirs(self.folder, mode=0o700)
        self.assertEqual("", self.declined())

    def test_patterns_only_for_the_project_lets_a_random_looking_only_diff_reach_the_model(self):
        self.put(self.level("patterns-only"))
        for line in (HEX, DATED, IDENTIFIER):
            with self.subTest(line=line[:20]):
                self.assertEqual("", self.reached(line=line))

    def test_the_subject_the_body_and_the_trailers_are_scanned_without_the_test_too(self):
        self.put(self.level("patterns-only"))
        for facts in ({"subject": "Fix " + HEX}, {"body": "see " + HEX}, {"trailers": ["Id: " + HEX]}):
            with self.subTest(facts=list(facts)):
                self.assertEqual("", self.reached(describe=output.described(output.commit_doc(**facts))))

    def test_a_pattern_is_still_declined_under_patterns_only_and_the_model_is_not_asked(self):
        self.put(self.level("patterns-only"))
        for index, shape in enumerate(SHAPES):
            with self.subTest(index=index):
                self.assertEqual("", self.declined(line=shape))
        for facts in ({"subject": SHAPES[2]}, {"body": SHAPES[0]}, {"trailers": ["Key: " + SHAPES[14]]}):
            with self.subTest(facts=list(facts)):
                self.assertEqual("", self.declined(describe=output.described(output.commit_doc(**facts))))

    def test_the_level_full_in_the_file_is_the_scan_as_it_was(self):
        self.put(self.level("full"))
        self.assertEqual("", self.declined())

    def test_the_default_serves_a_project_with_no_entry_and_needs_no_project_id(self):
        self.put({"format": 1, "default": "patterns-only"})
        with open(os.path.join(self.root, ".workbench", "manifest.json"), "w") as handle:
            handle.write("{}")  # no seed: the id cannot be read, and is not needed
        self.assertEqual("", self.reached())

    def test_the_entry_of_the_project_wins_over_the_default_in_both_directions(self):
        self.put({"format": 1, "default": "patterns-only", "projects": {ID: "full"}})
        self.assertEqual("", self.declined())
        self.put({"format": 1, "default": "full", "projects": {ID: "patterns-only"}})
        self.assertEqual("", self.reached())

    def test_the_entry_of_another_project_is_not_used(self):
        self.put(self.level("patterns-only", key=OTHER))
        self.assertEqual("", self.declined())
        self.put({"format": 1, "default": "patterns-only", "projects": {OTHER: "full"}})
        self.assertEqual("", self.reached())

    def test_the_level_is_read_for_each_review_and_nothing_is_kept_between_them(self):
        path = self.put(self.level("patterns-only"))
        self.assertEqual("", self.reached())
        os.remove(path)
        self.assertEqual("", self.declined())
        self.put(self.level("patterns-only"))
        self.assertEqual("", self.reached())

    def test_the_facts_are_the_same_whatever_the_level(self):
        def facts_hash():
            _, _, err, _ = self.run_main(["review", "--log-row", output.COMMAND], root=self.root,
                                         describe=output.described(output.commit_doc(diff=diff_of(HEX))))
            row = [line for line in err.splitlines() if line.startswith("log-row: ")][0][len("log-row: "):]
            return json.loads(row)["facts_sha256"]

        before = facts_hash()
        self.put(self.level("patterns-only"))
        self.assertEqual(before, facts_hash())

    # -- the forms that are refused --------------------------------------------------------------------------------

    def refused_forms(self):
        good = {"format": 1, "projects": {ID: "patterns-only"}}
        entries = {("%064x" % number): "full" for number in range(65)}
        return {
            "not JSON": b"not json PRIVATE-MARKER", "not an object": b'["PRIVATE-MARKER"]', "empty": b"",
            "a repeated key": b'{"format": 1, "format": 1, "projects": {"%s": "patterns-only"}}' % ID.encode(),
            "an unknown field": dict(good, extra="PRIVATE-MARKER"), "no format": {"projects": good["projects"]},
            "format 2": dict(good, format=2), "format true": dict(good, format=True), "format 1.0": b'{"format": 1.0, "projects": {"%s": "patterns-only"}}' % ID.encode(),
            "format text": dict(good, format="1"), "default of another type": dict(good, default=1),
            "default of a list": dict(good, default=["full"]), "an unknown level": {"format": 1, "projects": {ID: "off"}},
            "a level in another case": {"format": 1, "projects": {ID: "Patterns-Only"}},
            "an unknown default": {"format": 1, "default": "PRIVATE-MARKER"}, "projects not an object": dict(good, projects=[ID]),
            "an id in capitals": {"format": 1, "projects": {ID.upper(): "patterns-only"}},
            "an id of 63 digits": {"format": 1, "projects": {ID[:63]: "patterns-only"}},
            "an id with a space": {"format": 1, "projects": {ID + " ": "patterns-only"}},
            "a level that is not text": {"format": 1, "projects": {ID: None}},
            "65 entries": {"format": 1, "projects": dict(entries, **{ID: "patterns-only"})},
            "over 16 KiB": b'{"format": 1, "default": "patterns-only", "pad": "' + b"x" * 17000 + b'"}',
        }

    def test_every_refused_form_is_the_scan_in_full_with_one_fixed_note_that_quotes_nothing(self):
        for name, body in self.refused_forms().items():
            with self.subTest(form=name):
                self.put(body)
                note = self.declined()
                self.assertEqual(1, len(note.splitlines()), note)
                self.assertIn(note.strip(), (MALFORMED, UNREADABLE), note)
                self.assertNotIn("PRIVATE-MARKER", note)

    def test_a_link_a_directory_a_second_hard_link_and_a_link_in_the_path_are_refused_with_the_same_note(self):
        real = os.path.join(os.path.dirname(self.folder), "elsewhere.json")
        os.makedirs(self.folder, mode=0o700, exist_ok=True)
        with open(real, "w") as handle:
            json.dump(self.level("patterns-only"), handle)
        target = os.path.join(self.folder, "secret-scan.json")
        os.symlink(real, target)
        self.assertEqual(UNREADABLE, self.declined().strip())
        os.remove(target)
        os.mkdir(target)
        self.assertEqual(UNREADABLE, self.declined().strip())
        os.rmdir(target)
        os.link(real, target)
        self.assertEqual(UNREADABLE, self.declined().strip())
        os.remove(target)
        os.remove(real)
        os.rename(self.folder, self.folder + "-real")
        os.symlink(self.folder + "-real", self.folder)
        with open(os.path.join(self.folder + "-real", "secret-scan.json"), "w") as handle:
            json.dump(self.level("patterns-only"), handle)
        self.assertEqual(UNREADABLE, self.declined().strip())

    def test_a_guarded_store_that_is_missing_is_refused_with_a_note(self):
        root = self.project(setting=None)  # a home with no store at all
        with open(os.path.join(root, ".workbench", "manifest.json"), "w") as handle:
            json.dump({"seed": SEED}, handle)
        self.assertEqual(UNREADABLE, self.declined(root=root).strip())

    def test_a_project_whose_id_cannot_be_read_is_in_full_with_one_note_when_the_file_needs_the_id(self):
        self.put(self.level("patterns-only"))
        with open(os.path.join(self.root, ".workbench", "manifest.json"), "w") as handle:
            handle.write("{}")
        self.assertEqual(NO_ID, self.declined().strip())

    def test_a_removal_review_never_reads_the_file_and_never_has_the_note(self):
        self.put(b"not json PRIVATE-MARKER")
        document = {"contract": 1, "action": "remove", "ok": True, "truncated": False, "errors": [], "facts": {
            "confirm": True, "recursive": False, "requested_paths": ["old.txt"], "target_paths": ["old.txt"],
            "ignore_unknown_targets": [], "omitted": []}}
        with unittest.mock.patch.object(self.helper, "read_secret_level", side_effect=AssertionError("read")) as read:
            code, out, err, _ = self.review(output.REMOVE, describe=output.described(document), root=self.root)
        self.assertEqual((0, "approve", ""), (code, json.loads(out)["verdict"], err))
        read.assert_not_called()

    def test_a_note_is_printed_with_an_approve_too_and_a_reader_that_breaks_is_a_failure_not_an_approval(self):
        self.put(b"not json")
        code, out, err, fakes = self.run_it(line="plain words")
        self.assertEqual((0, "approve", MALFORMED), (code, json.loads(out)["verdict"], err.strip()))
        with unittest.mock.patch.object(self.helper, "read_secret_level", side_effect=RuntimeError("boom")):
            code, out, err, fakes = self.run_it(line="plain words")
        self.assertEqual((2, ""), (code, out))
        self.assertTrue(err.startswith("failed:"), err)
        self.assertEqual([], fakes.bridge_calls())

    # -- what selects the level ------------------------------------------------------------------------------------

    def test_nothing_but_the_file_under_the_home_directory_selects_the_level(self):
        elsewhere = os.path.join(os.path.dirname(self.root), "elsewhere-store")
        os.makedirs(os.path.join(elsewhere, "action-review"), exist_ok=True)
        self.addCleanup(__import__("shutil").rmtree, elsewhere, True)
        for where in (os.path.join(elsewhere, "action-review"), os.path.join(self.root, ".workbench"),
                      os.path.join(self.root, ".workbench", "workbench", "action-review")):
            with open(os.path.join(where, "secret-scan.json"), "w") as handle:
                json.dump(self.level("patterns-only"), handle)
        names = {"XDG_CONFIG_HOME": elsewhere, "WORKBENCH_SECRET_SCAN": "patterns-only", "WORKBENCH_STORE": elsewhere,
                 "SECRET_SCAN_LEVEL": "patterns-only"}
        with unittest.mock.patch.dict(os.environ, names):
            self.assertEqual("", self.declined())
        self.put(self.level("patterns-only"))
        with unittest.mock.patch.dict(os.environ, names):
            self.assertEqual("", self.reached())

    def test_the_helper_names_no_option_or_variable_for_the_level(self):
        with open(checks.support_helpers.find("action-review"), "rb") as handle:
            text = handle.read().decode()
        self.assertNotIn("--secret-level", text)
        self.assertNotIn("environ", text.split("def read_secret_level")[1].split("\ndef ")[0])

    # -- the reader by itself --------------------------------------------------------------------------------------

    def test_the_reader_returns_the_level_and_appends_its_notes(self):
        notes = []
        self.assertEqual("full", self.helper.read_secret_level(self.root, notes))
        self.put(self.level("patterns-only"))
        self.assertEqual("patterns-only", self.helper.read_secret_level(self.root, notes))
        self.assertEqual([], notes)
        self.put(b"not json")
        self.assertEqual("full", self.helper.read_secret_level(self.root, notes))
        self.assertEqual([MALFORMED], notes)


if __name__ == "__main__":
    unittest.main()
