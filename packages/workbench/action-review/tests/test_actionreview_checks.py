"""The code checks for `commit` (`docs/specs/action-review.md`, "The checks"; the counterparts are those of
`docs/specs/safe-git.md`, "Each check of the approver, and where it goes").

Plan `2026-10-26-action-review-engine`, increment F. A check is a pure function of the `describe` object, so the
checks are tested on objects built by hand and on the objects the real `safe-git describe commit` prints for a scratch
repository. The secret scan is tested on text built at run time from pieces, so that no secret-looking line is in this
file, and a test never asserts on, or prints, the text a pattern matched."""

import copy
import hashlib
import io
import json
import os
import re
import subprocess
import tempfile
import time
import unittest
import unittest.mock

from tests import support_helpers, support_install

HEAD = "a" * 40
DIFF = "--- HEAD/a.txt\n+++ work/a.txt\n@@ -1 +1 @@\n-one\n+two\n"
FACTS = {
    "head": HEAD, "expected_head": HEAD, "leave_other_staged": False, "path_count": 1, "subject": "Change a",
    "trailers": [], "body": None, "attribution_allowed": False, "program_findings": [], "staged_paths": [],
    "requested_paths": ["a.txt"], "paths": ["a.txt"], "new_paths": [], "modified_paths": ["a.txt"],
    "deleted_paths": [], "unchanged_paths": [], "binary_paths": [], "not_regular_paths": [], "diff": DIFF,
    "state_digest": None, "given_state_digest": None, "omitted": [],
}
ALL = ("head_matches", "repo_config_safe", "staging_state_ok", "paths_valid", "message_valid",
       "paths_not_credentials", "paths_regular", "facts_complete", "no_secret_lines", "state_digest_matches")
NAMES = (".env", "id_rsa*", "*.pem", ".pem", "credentials", ".ssh/")

# The error codes of `describe commit` and the check each one fails (spec, "The checks").
CODES = {
    "head_matches": ("expected_head_invalid", "head_mismatch", "head_unreadable"),
    "repo_config_safe": ("repo_selects_program", "operation_in_progress"),
    "staging_state_ok": ("index_has_staged_changes", "path_already_staged"),
    "paths_valid": ("usage", "path_refused", "path_duplicate", "path_unmerged", "path_in_nested_repository",
                    "path_not_a_file", "path_unknown", "path_converts_on_add", "whitespace_errors"),
    "message_valid": ("subject_invalid", "body_invalid", "trailer_invalid", "message_character_refused",
                      "attribution_refused", "setting_invalid"),
    "facts_complete": ("repository_unreadable", "index_unreadable"),
    "state_digest_matches": ("state_digest_unsupported",),
}


def doc(ok=True, truncated=False, errors=(), **facts):
    return {"contract": 1, "action": "commit", "ok": ok, "truncated": truncated,
            "errors": [{"code": code, "message": "m"} for code in errors], "facts": dict(FACTS, **facts)}


def refused(*codes):
    """What a refusal looks like: no fact the refusal prevented, the others as given."""
    facts = {name: ([] if isinstance(value, list) else None if isinstance(value, (str, type(None))) else value)
             for name, value in FACTS.items()}
    return {"contract": 1, "action": "commit", "ok": False, "truncated": False,
            "errors": [{"code": code, "message": "m"} for code in codes], "facts": facts}


def without_fact(document, name):
    result = copy.deepcopy(document)
    del result["facts"][name]
    return result


def piece(*parts):
    return "".join(parts)


def section(path, *added):
    count = len(added)
    return "--- HEAD/%s\n+++ work/%s\n@@ -0,0 +1%s @@\n%s" % (
        path, path, ",%d" % count if count != 1 else "", "".join("+%s\n" % line for line in added))


KEY = piece("-----BEGIN ", "RSA PRIVATE", " KEY-----")
AWS = piece("AK", "IA", "ABCDEFGHIJKLMNOP")
GITHUB = piece("gh", "p_", "a" * 36)
LOGIN = piece("pass", "word", ' = "', "x" * 12, '"')
URL = piece("https", "://", "u", ":", "p", "@", "host.invalid/")
RANDOM = piece("aB3dE5gH7jK9mN2", "pQ4sT6vW8yZ1xC0")
# Not runs of consecutive characters, which the scan reads as a character-set literal (plan
# `2026-12-08-describe-bounds-the-lines-that-differ`, increment B).
HEX64 = "0f1e2d3c4b5a6978" * 4


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.helper = support_helpers.load("action-review")

    def rule(self, checks=ALL, lists=None, action="commit"):
        lists = {"credential_names": NAMES} if lists is None else lists
        return self.helper.Rule("safe-git-%s.json" % action, ("wb", "run", "safe-git"), action, "safe-git", action,
                                {}, None, tuple(checks), action, (), lists)

    def run_checks(self, document, **options):
        return self.helper.run_checks(self.rule(**options), document)


class SecretScan(Base):
    def kind(self, text, **options):
        return self.helper.secret_kind(text, **options)

    def test_each_kind_of_secret_shape_is_named_by_its_kind_and_not_by_its_text(self):
        for text in (KEY, AWS, GITHUB, LOGIN, URL, "Bearer " + "a" * 20, "token: " + "q" * 14):
            self.assertEqual("pattern", self.kind(text))
        self.assertEqual("long_hex", self.kind(HEX64))
        self.assertEqual("high_entropy", self.kind(RANDOM))

    def test_ordinary_text_is_not_a_secret(self):
        for text in ("", "Change a", "the quick brown fox", "a" * 40, "0123456789abcdef0123456789abcdef01234567",
                     "see docs/specs/action-review.md for the details", "test_observation_includes_public_history"):
            self.assertIsNone(self.kind(text))

    def test_a_long_line_of_a_scheme_like_run_is_scanned_in_linear_time(self):
        # Security pass, finding 4: the scheme part of the URL pattern was unanchored, so a 98,000 character lowercase
        # line took about 30 seconds, past the hook's limit.
        for unit in ("z", "q1", "q.", "q-", "q+"):
            diff = section("a.txt", (unit * 98000)[:98000])
            started = time.monotonic()
            self.assertIsNone(self.helper.diff_secret_kind(diff), unit)
            self.assertLess(time.monotonic() - started, 5, unit)

    def test_a_credential_in_a_url_is_seen_after_a_long_run_and_after_a_digit(self):
        for text in ("z" * 40 + "://u:p@host.invalid/", "1https://u:p@host.invalid/"):
            self.assertEqual("pattern", self.kind(text), text)

    def test_a_marker_of_a_diff_line_does_not_hide_a_secret(self):
        self.assertEqual("pattern", self.kind("+" + AWS + "\n"))

    def test_a_secret_written_with_escapes_is_seen(self):
        self.assertEqual("pattern", self.kind("".join("%%%02X" % ord(c) for c in AWS)))
        self.assertEqual("pattern", self.kind("".join("\\u%04x" % ord(c) for c in AWS)))

    def test_the_entropy_check_can_be_skipped_and_the_generic_patterns_relaxed(self):
        self.assertIsNone(self.kind(RANDOM, entropy=False))
        self.assertEqual("pattern", self.kind(AWS, entropy=False))
        self.assertIsNone(self.kind(LOGIN, relaxed=True))
        self.assertEqual("pattern", self.kind(AWS, relaxed=True))

    def test_a_digest_on_a_line_that_says_so_is_not_a_secret_and_a_bare_one_is(self):
        self.assertIsNone(self.kind("checksum: " + HEX64))
        self.assertEqual("long_hex", self.kind("value " + HEX64))

    def test_a_lock_file_skips_only_the_entropy_check(self):
        self.assertIsNone(self.helper.diff_secret_kind(section("package-lock.json", RANDOM)))
        self.assertEqual("pattern", self.helper.diff_secret_kind(section("package-lock.json", AWS)))
        self.assertEqual("high_entropy", self.helper.diff_secret_kind(section("src/lock.json", RANDOM)))

    RECORD_DIR = "ab" * 32  # 64 lowercase hexadecimal characters: the form of a release record's directory name

    def record(self, directory=None, name="approval.json"):
        return "workbench/shipped_approvals/packages/%s/%s" % (directory or self.RECORD_DIR, name)

    def test_the_install_manifest_and_a_release_record_skip_only_the_entropy_check(self):
        for path in (".workbench/manifest.json", self.record()):
            with self.subTest(path=path):
                hashes = '"tree": "%s",' % HEX64
                self.assertIsNone(self.helper.diff_secret_kind(section(path, hashes)))
                self.assertEqual("pattern", self.helper.diff_secret_kind(section(path, hashes, AWS)))
                self.assertEqual("pattern", self.helper.diff_secret_kind(section(path, hashes, KEY)))
                self.assertEqual("pattern", self.helper.diff_secret_kind(section(path, hashes, GITHUB)))

    def test_a_look_alike_of_those_two_paths_is_scanned_with_the_entropy_check(self):
        paths = (
            "sub/.workbench/manifest.json", "workbench/.workbench/manifest.json", ".workbench/manifest.json.bak",
            ".workbench/manifest.jsonx", "manifest.json", ".workbench/other.json",
            "workbench/shipped_approvals/approval.json", "workbench/shipped_approvals/packages/a/b/approval.json",
            "workbench/shipped_approvals/packages/a/other.json", "other/approval.json",
            "x/workbench/shipped_approvals/packages/%s/approval.json" % self.RECORD_DIR,
            self.record(name="approval.jsonx"), self.record(name="approval.json.txt"),
            self.record("not-a-hash"), self.record("ab" * 31 + "a"), self.record("ab" * 32 + "a"),
            self.record("Ab" + "ab" * 31), self.record("ab" * 31 + "AB"),
        )
        for path in paths:
            with self.subTest(path=path):
                self.assertEqual("long_hex", self.helper.diff_secret_kind(section(path, '"tree": "%s",' % HEX64)))

    def test_an_exempt_file_hides_nothing_in_the_files_beside_it(self):
        manifest = section(".workbench/manifest.json", '"tree": "%s",' % HEX64)
        self.assertIsNone(self.helper.diff_secret_kind(manifest + section(self.record(), HEX64)))
        self.assertEqual("long_hex", self.helper.diff_secret_kind(manifest + section("src/a.py", HEX64)))
        self.assertEqual("pattern", self.helper.diff_secret_kind(manifest + section("src/a.py", AWS)))

    def test_a_diff_of_an_unknown_shape_that_names_an_exempt_path_is_scanned_as_a_whole(self):
        for path in (".workbench/manifest.json", self.record()):
            with self.subTest(path=path):
                diff = "--- HEAD/%s\n+++ work/other\n+%s\n" % (path, HEX64)
                self.assertEqual("long_hex", self.helper.diff_secret_kind(diff))

    def test_a_header_like_line_inside_a_hunk_does_not_claim_an_exemption(self):
        for path in (".workbench/manifest.json", self.record()):
            with self.subTest(path=path):
                spoof = ("--- HEAD/src/a.py\n+++ work/src/a.py\n@@ -1 +1,2 @@\n--- HEAD/%s\n+++ work/%s\n+%s\n"
                         % (path, path, HEX64))
                self.assertEqual("long_hex", self.helper.diff_secret_kind(spoof))

    STATE_KEY = "ab12" * 4  # 16 lowercase hexadecimal characters: the form of a review's key (plan `2026-11-08-secret-scan-skips-review-state`)

    def state(self, kind="plan", key=None, name="state.json"):
        return ".workbench/workbench/review-engine/%s-%s/%s" % (kind, key or self.STATE_KEY, name)

    def test_a_review_state_file_skips_only_the_entropy_check(self):
        # The line that the scan flags in a real state file is the seal: a 64-hex value on a line that names no checksum.
        seal = '"seal": "%s",' % HEX64
        content = ('"format": 1,', seal, '"generation": 4')
        for kind in ("plan", "spec", "roadmap", "adr", "increment"):
            path = self.state(kind)
            with self.subTest(path=path):
                self.assertIsNone(self.helper.diff_secret_kind(section(path, *content)))
                self.assertIsNone(self.helper.diff_secret_kind(section(path, seal)))
                self.assertEqual("pattern", self.helper.diff_secret_kind(section(path, seal, AWS)))
                self.assertEqual("pattern", self.helper.diff_secret_kind(section(path, seal, KEY)))
                self.assertEqual("pattern", self.helper.diff_secret_kind(section(path, seal, GITHUB)))
                self.assertEqual("pattern", self.helper.diff_secret_kind(section(path, seal, LOGIN)))

    def test_a_look_alike_of_the_review_state_path_is_scanned_with_the_entropy_check(self):
        base = ".workbench/workbench/review-engine/"
        paths = (
            self.state("note"), self.state("plans"), self.state("Plan"), self.state("default"), self.state("action-review"),
            self.state("plan", "ab12" * 3 + "ab1"), self.state("plan", "ab12" * 4 + "a"), self.state("plan", "AB12" * 4),
            self.state("plan", "ab12" * 3 + "ab1g"), self.state("plan", "ab" * 32),
            self.state(name="state.jsonx"), self.state(name="state.json.bak"), self.state(name="State.json"),
            self.state(name="round-1.json"), self.state(name="ledger.md"), self.state(name="schema.json"),
            "x/" + self.state(), "x" + self.state(), base[1:] + "plan-%s/state.json" % self.STATE_KEY,
            ".workbench/review-engine/plan-%s/state.json" % self.STATE_KEY,
            "workbench/review-engine/plan-%s/state.json" % self.STATE_KEY,
            base + "plan-%s/sub/state.json" % self.STATE_KEY, base + "plan-%s/x/y/state.json" % self.STATE_KEY,
            base + "state.json", base + "plan/state.json", base + "plan-/state.json", base + "-%s/state.json" % self.STATE_KEY,
            base + "plan%s/state.json" % self.STATE_KEY, base + "plan_%s/state.json" % self.STATE_KEY,
            base + "plan-%s-x/state.json" % self.STATE_KEY, base + "x-plan-%s/state.json" % self.STATE_KEY,
            ".workbench/workbench/review-engine-x/plan-%s/state.json" % self.STATE_KEY,
            ".workbench/workbench/other/plan-%s/state.json" % self.STATE_KEY,
            ".workbench/workbenchx/review-engine/plan-%s/state.json" % self.STATE_KEY,
            "docs/plans/plan-%s/state.json" % self.STATE_KEY, "plan-%s/state.json" % self.STATE_KEY, "state.json",
            "xworkbench/workbench/review-engine/plan-%s/state.json" % self.STATE_KEY,
            ".workbench/workbench/review-engine/plan-%s/stateXjson" % self.STATE_KEY,
            ".workbench/workbench/review-engine/plan-%s/state.json " % self.STATE_KEY,
            ".workbench/workbench/review-engine/plan-%s/state.json\n" % self.STATE_KEY,
        )
        for path in paths:
            with self.subTest(path=path):
                # The options themselves, so that a path the diff parser would not carry (a trailing newline) is still tested
                # against the pattern and not only through the fallback for a diff of unknown shape.
                self.assertIsNone(self.helper.REVIEW_STATE_PATH.fullmatch(path))
                self.assertTrue(self.helper._scan_options(path)["entropy"])
                self.assertEqual("long_hex", self.helper.diff_secret_kind(section(path, '"seal": "%s",' % HEX64)))

    def test_the_options_of_a_review_state_path_skip_only_the_entropy_check(self):
        for kind in ("plan", "spec", "roadmap", "adr", "increment"):
            with self.subTest(kind=kind):
                self.assertEqual({"entropy": False, "relaxed": False}, self.helper._scan_options(self.state(kind)))

    def test_a_review_state_file_hides_nothing_in_the_files_beside_it(self):
        state = section(self.state(), '"seal": "%s",' % HEX64)
        self.assertIsNone(self.helper.diff_secret_kind(state + section(self.state("adr", "cd34" * 4), HEX64)))
        self.assertIsNone(self.helper.diff_secret_kind(state + section(".workbench/manifest.json", HEX64)))
        self.assertEqual("long_hex", self.helper.diff_secret_kind(state + section("src/a.py", HEX64)))
        self.assertEqual("long_hex", self.helper.diff_secret_kind(state + section(self.state(name="round-1.json"), HEX64)))
        self.assertEqual("pattern", self.helper.diff_secret_kind(state + section("src/a.py", AWS)))
        self.assertEqual("long_hex", self.helper.diff_secret_kind(section("src/a.py", HEX64) + state))

    def test_a_diff_of_an_unknown_shape_that_names_a_review_state_path_is_scanned_as_a_whole(self):
        diff = "--- HEAD/%s\n+++ work/other\n+%s\n" % (self.state(), HEX64)
        self.assertEqual("long_hex", self.helper.diff_secret_kind(diff))

    def test_a_header_like_line_inside_a_hunk_does_not_claim_the_review_state_exemption(self):
        spoof = ("--- HEAD/src/a.py\n+++ work/src/a.py\n@@ -1 +1,2 @@\n--- HEAD/%s\n+++ work/%s\n+%s\n"
                 % (self.state(), self.state(), HEX64))
        self.assertEqual("long_hex", self.helper.diff_secret_kind(spoof))

    def test_a_test_directory_relaxes_only_the_generic_assignment_patterns(self):
        self.assertIsNone(self.helper.diff_secret_kind(section("tests/fixture.py", LOGIN)))
        self.assertEqual("pattern", self.helper.diff_secret_kind(section("tests/fixture.py", AWS)))
        self.assertEqual("pattern", self.helper.diff_secret_kind(section("src/fixture.py", LOGIN)))
        self.assertEqual("pattern", self.helper.diff_secret_kind(section("tests", LOGIN)))

    def test_each_file_of_a_diff_is_scanned_under_its_own_options(self):
        diff = section("package-lock.json", RANDOM) + section("src/a.py", RANDOM)
        self.assertEqual("high_entropy", self.helper.diff_secret_kind(diff))
        self.assertIsNone(self.helper.diff_secret_kind(section("package-lock.json", RANDOM)
                                                       + section("tests/a.py", LOGIN)))

    def test_a_line_that_looks_like_a_file_header_inside_a_hunk_changes_no_option(self):
        spoof = ("--- HEAD/src/a.py\n+++ work/src/a.py\n@@ -1 +1,2 @@\n--- HEAD/package-lock.json\n"
                 "+++ work/package-lock.json\n+" + RANDOM + "\n")
        self.assertEqual("high_entropy", self.helper.diff_secret_kind(spoof))

    def test_a_diff_whose_shape_is_not_understood_is_scanned_as_a_whole(self):
        for diff in (RANDOM, "garbage\n" + RANDOM + "\n", "--- HEAD/package-lock.json\n+++ work/other\n+" + RANDOM + "\n",
                     "--- HEAD/package-lock.json\n+++ work/package-lock.json\n@@ -0,0 +1 @@\n+a\n+" + RANDOM + "\n",
                     "--- HEAD/package-lock.json\n+++ work/package-lock.json\n@@ -0,0 +1,9 @@\n+" + RANDOM + "\n",
                     "--- HEAD/package-lock.json\n+++ work/package-lock.json\n@@ nonsense @@\n+" + RANDOM + "\n"):
            self.assertEqual("high_entropy", self.helper.diff_secret_kind(diff))

    def test_a_mode_line_and_a_missing_final_newline_are_part_of_a_diff_that_is_understood(self):
        diff = ("mode HEAD/run.sh 100644 -> work/run.sh 100755\n"
                "--- HEAD/package-lock.json\n+++ work/package-lock.json\n@@ -1 +1 @@\n-a\n+" + RANDOM
                + "\n\\ No newline at end of file\n")
        self.assertIsNone(self.helper.diff_secret_kind(diff))
        self.assertEqual("pattern", self.helper.diff_secret_kind("mode HEAD/" + AWS + " 100644 -> work/x 100755\n"))

    def test_a_hunk_header_with_an_absurd_count_is_a_shape_not_understood_and_not_an_error(self):
        diff = "--- HEAD/package-lock.json\n+++ work/package-lock.json\n@@ -0,0 +1,%s @@\n+%s\n" % ("9" * 5000, RANDOM)
        self.assertIsNotNone(self.helper.diff_secret_kind(diff))

    def test_an_empty_diff_has_no_secret(self):
        self.assertIsNone(self.helper.diff_secret_kind(""))


class ReviewFilePath(Base):
    """The header exemption of a review file's path (plan `2026-11-08-secret-scan-skips-review-file-paths`). Since plan
    `2026-12-08-describe-bounds-the-lines-that-differ`, increment B, a review key, `<kind>-<16 hex>`, is not read as a random
    token anywhere (`REVIEW_KEY_RE`; its own tests are in `test_actionreview_scan_shapes.py`). These tests check the header
    exemption itself, which needs a key the scan would flag, so they run with that rule off and the keys read as before."""

    def setUp(self):
        patcher = unittest.mock.patch.object(self.helper, "REVIEW_KEY_RE", re.compile(r"(?!)"))
        patcher.start()
        self.addCleanup(patcher.stop)

    # The path of a review file (plan `2026-11-08-secret-scan-skips-review-file-paths`). A review directory is named `<kind>-<16 hex>`, and
    # that name can read as a random token by chance, so the header of a diff section with such a path was reported. The tests need a key
    # that does: it is found by the unchanged rule, so that no test passes on a key that was never a problem.
    REVIEW_BASE = ".workbench/workbench/review-engine/"
    REVIEW_NAMES = ("state.json", "ledger.md", "schema.json", "round-1.json", "round-2.json", "round-999.json", "round-1000.json")
    _flagged_keys = {}

    def review_path(self, kind="plan", key=None, name="ledger.md"):
        return "%s%s-%s/%s" % (self.REVIEW_BASE, kind, key or self.flagged_key(kind), name)

    def header_of(self, path):
        return "--- HEAD/%s\n+++ work/%s\n" % (path, path)

    def flagged_key(self, kind):
        """A 16-hex key whose directory name makes the unchanged scan say high_entropy for the header of a review file."""
        if kind not in self._flagged_keys:
            for number in range(4000):
                key = hashlib.sha256(b"review key %d" % number).hexdigest()[:16]
                if self.helper.secret_kind(self.header_of(self.review_path(kind, key))) == "high_entropy":
                    self._flagged_keys[kind] = key
                    break
            else:
                self.fail("no key found")
        return self._flagged_keys[kind]

    def test_the_keys_of_the_tests_are_flagged_by_the_unchanged_rule_in_their_headers(self):
        for kind in ("plan", "spec", "roadmap", "adr", "increment"):
            with self.subTest(kind=kind):
                path = self.review_path(kind)
                self.assertEqual("high_entropy", self.helper.secret_kind(self.header_of(path)))
                self.assertEqual("high_entropy", self.helper.secret_kind(self.header_of(path), **self.helper._scan_options(path)))

    def test_the_header_of_a_review_file_does_not_fail_the_entropy_test(self):
        for kind in ("plan", "spec", "roadmap", "adr", "increment"):
            for name in self.REVIEW_NAMES:
                path = self.review_path(kind, name=name)
                with self.subTest(path=path):
                    self.assertIsNone(self.helper.diff_secret_kind(section(path, "an ordinary line")))
                    self.assertIsNone(self.helper.diff_secret_kind(section(path, "an ordinary line", "and another")))

    def test_the_content_of_a_review_file_is_still_scanned(self):
        for kind in ("plan", "adr"):
            for name in ("ledger.md", "schema.json", "round-1.json", "round-1000.json"):
                path = self.review_path(kind, name=name)
                with self.subTest(path=path):
                    self.assertEqual("high_entropy", self.helper.diff_secret_kind(section(path, RANDOM)))
                    self.assertEqual("long_hex", self.helper.diff_secret_kind(section(path, "value " + HEX64)))
                    self.assertEqual("pattern", self.helper.diff_secret_kind(section(path, AWS)))
                    self.assertEqual("pattern", self.helper.diff_secret_kind(section(path, "fine", KEY)))
                    self.assertIsNone(self.helper.diff_secret_kind(section(path, "checksum: " + HEX64)))

    def test_the_state_file_keeps_what_the_review_state_exemption_gave_it(self):
        path = self.review_path(name="state.json")
        self.assertIsNone(self.helper.diff_secret_kind(section(path, '"seal": "%s",' % HEX64)))
        self.assertIsNone(self.helper.diff_secret_kind(section(path, RANDOM)))
        self.assertEqual("pattern", self.helper.diff_secret_kind(section(path, '"seal": "%s",' % HEX64, AWS)))

    def test_the_options_of_a_review_file_are_those_of_any_other_file(self):
        for name in ("ledger.md", "schema.json", "round-1.json"):
            self.assertEqual({"entropy": True, "relaxed": False}, self.helper._scan_options(self.review_path(name=name)))

    def test_the_patterns_still_run_on_the_header_of_a_review_file(self):
        """No real header in this grammar can hold one of the 15 patterns (its only free part is 16 hex characters and a number), so a
        pattern that matches this test's own key is added for the test only: the section is then reported, and without it, it is not."""
        path = self.review_path(name="ledger.md")
        diff = section(path, "an ordinary line")
        self.assertIsNone(self.helper.diff_secret_kind(diff))
        extra = re.compile(re.escape(self.flagged_key("plan")))
        with unittest.mock.patch.object(self.helper, "SECRET_PATTERNS", self.helper.SECRET_PATTERNS + (extra,)):
            self.assertEqual("pattern", self.helper.diff_secret_kind(diff))

    def test_the_round_number_of_a_review_file_is_one_to_a_thousand_without_a_leading_zero(self):
        for number in ("1", "2", "9", "10", "99", "100", "999", "1000"):
            path = self.review_path(name="round-%s.json" % number)
            with self.subTest(number=number):
                self.assertIsNotNone(self.helper.REVIEW_FILE_PATH.fullmatch(path))
                self.assertIsNone(self.helper.diff_secret_kind(section(path, "an ordinary line")))
        for number in ("0", "00", "01", "001", "1001", "1010", "2000", "9999", "10000", "-1", "1.5", "x", ""):
            path = self.review_path(name="round-%s.json" % number)
            with self.subTest(number=number):
                self.assertIsNone(self.helper.REVIEW_FILE_PATH.fullmatch(path))
                self.assertEqual("high_entropy", self.helper.diff_secret_kind(section(path, "an ordinary line")))

    def test_a_look_alike_of_a_review_file_path_is_scanned_as_before_header_included(self):
        key, base = self.flagged_key("plan"), self.REVIEW_BASE
        paths = (
            self.review_path("note"), self.review_path("plans"), self.review_path("Plan"), self.review_path("default"),
            self.review_path("plan", key[:15]), self.review_path("plan", key + "a"), self.review_path("plan", key.upper()),
            self.review_path("plan", key[:15] + "g"), self.review_path("plan", key * 2),
            self.review_path(name="ledger.mdx"), self.review_path(name="ledger.md.bak"), self.review_path(name="Ledger.md"),
            self.review_path(name="ledger.txt"), self.review_path(name="schema.jsonx"), self.review_path(name="state.json.bak"),
            self.review_path(name="round-.json"), self.review_path(name="round.json"), self.review_path(name="rounds-1.json"),
            self.review_path(name="round-1.jsonx"), self.review_path(name="other.json"), self.review_path(name="notes.md"),
            self.review_path(name="ledgerXmd"), self.review_path(name="schemaXjson"), self.review_path(name="stateXjson"),
            self.review_path(name="round-1Xjson"), self.review_path(name="ledger_md"), self.review_path(name="ledger-md"),
            self.review_path(name="sub/ledger.md"), self.review_path(name="x/y/round-1.json"),
            "x/" + self.review_path(), "x" + self.review_path(), self.review_path()[1:],
            ".workbench/review-engine/plan-%s/ledger.md" % key, "workbench/review-engine/plan-%s/ledger.md" % key,
            base + "ledger.md", base + "plan/ledger.md", base + "plan-/ledger.md", base + "-%s/ledger.md" % key,
            base + "plan%s/ledger.md" % key, base + "plan_%s/ledger.md" % key, base + "plan-%s-x/ledger.md" % key,
            base + "x-plan-%s/ledger.md" % key,
            ".workbench/workbench/review-engine-x/plan-%s/ledger.md" % key, ".workbench/workbench/other/plan-%s/ledger.md" % key,
            ".workbench/workbenchx/review-engine/plan-%s/ledger.md" % key,
            "docs/plans/plan-%s/ledger.md" % key, "plan-%s/ledger.md" % key, "ledger.md", "src/ledger.md",
            self.review_path() + " ", self.review_path() + "\n", " " + self.review_path(),
        )
        flagged = 0
        for path in paths:
            with self.subTest(path=path):
                self.assertIsNone(self.helper.REVIEW_FILE_PATH.fullmatch(path))
                text = section(path, "an ordinary line")
                expected = self.helper.secret_kind(text, **self.helper._scan_options(path))
                self.assertEqual(expected, self.helper.diff_secret_kind(text))
                flagged += expected is not None
        self.assertGreaterEqual(flagged, 20)  # not vacuous: most of the look-alikes read as a random token in their header

    def test_a_diff_of_an_unknown_shape_that_names_a_review_file_path_is_scanned_as_a_whole(self):
        path = self.review_path()
        diff = "--- HEAD/%s\n+++ work/other\n+an ordinary line\n" % path
        self.assertEqual("high_entropy", self.helper.diff_secret_kind(diff))

    def test_a_header_like_line_inside_a_hunk_does_not_claim_the_review_file_exemption(self):
        path = self.review_path()
        spoof = "--- HEAD/src/a.py\n+++ work/src/a.py\n@@ -1 +1,2 @@\n--- HEAD/%s\n+++ work/%s\n+an ordinary line\n" % (path, path)
        self.assertEqual("high_entropy", self.helper.diff_secret_kind(spoof))

    def test_an_exempt_header_hides_nothing_in_the_sections_around_it(self):
        exempt = section(self.review_path(), "an ordinary line")
        self.assertIsNone(self.helper.diff_secret_kind(exempt + section(".workbench/manifest.json", HEX64)))
        self.assertEqual("long_hex", self.helper.diff_secret_kind(exempt + section("src/a.py", HEX64)))
        self.assertEqual("long_hex", self.helper.diff_secret_kind(section("src/a.py", HEX64) + exempt))
        self.assertEqual("high_entropy", self.helper.diff_secret_kind(exempt + section(self.review_path(name="ledger.mdx"), "x")))
        self.assertEqual("pattern", self.helper.diff_secret_kind(exempt + section("src/a.py", AWS)))
        self.assertEqual("high_entropy", self.helper.diff_secret_kind(section("src/a.py", "x") + section(self.review_path(name="ledger.mdx"), "x")))

    def test_a_section_with_only_a_header_is_not_an_error(self):
        path = self.review_path()
        self.assertIsNone(self.helper.diff_secret_kind("--- HEAD/%s\n+++ work/%s\n" % (path, path)))


class StateDigest(Base):
    """`state_digest_matches` (plan `2026-11-08-safe-git-commit-state-digest`, increment B): a digest given with the command must be the
    one `describe` computed for the same arguments. No digest given is nothing to bind: the engine passes it and the hook that decides
    is what requires one."""
    GIVEN, OTHER = "a" * 64, "b" * 64

    def failed(self, **facts):
        return self.run_checks(doc(**facts))

    def test_no_digest_given_is_nothing_to_bind(self):
        for computed in (None, self.GIVEN):
            self.assertEqual((), self.failed(state_digest=computed, given_state_digest=None), computed)

    def test_a_given_digest_that_equals_the_computed_one_passes(self):
        self.assertEqual((), self.failed(state_digest=self.GIVEN, given_state_digest=self.GIVEN))

    def test_a_given_digest_that_is_not_64_lowercase_hex_fails_even_when_it_equals_the_computed_one(self):
        """`describe` echoes only a valid digest, so the engine never sees this from the real helper; the check does not rely on that."""
        for text in ("", "a" * 63, "a" * 65, "A" * 64, "g" * 64, "a" * 63 + "\n", " " + "a" * 63, "0x" + "a" * 62):
            self.assertEqual(("state_digest_matches",), self.failed(state_digest=text, given_state_digest=text), repr(text))

    def test_a_given_digest_that_differs_fails_only_this_check(self):
        self.assertEqual(("state_digest_matches",), self.failed(state_digest=self.OTHER, given_state_digest=self.GIVEN))

    def test_a_given_digest_when_none_could_be_computed_fails(self):
        self.assertEqual(("state_digest_matches",), self.failed(state_digest=None, given_state_digest=self.GIVEN))

    def test_a_missing_or_mistyped_fact_fails_the_check_and_facts_complete(self):
        for name in ("state_digest", "given_state_digest"):
            self.assertEqual(("facts_complete", "state_digest_matches"), self.run_checks(without_fact(doc(), name)), name)
            for wrong in (5, True, ["x"], {"a": 1}):
                self.assertEqual(("facts_complete", "state_digest_matches"), self.failed(**{name: wrong}), (name, wrong))

    def test_it_runs_last_so_no_other_list_of_failed_checks_changes(self):
        failed = self.run_checks(doc(ok=False, errors=("head_mismatch",), state_digest=self.OTHER, given_state_digest=self.GIVEN))
        self.assertEqual(("head_matches", "state_digest_matches"), failed)

    def test_the_unsupported_code_fails_this_check_and_nothing_else(self):
        unsupported = doc(ok=False, errors=("state_digest_unsupported",))
        self.assertEqual(("state_digest_matches",), self.run_checks(unsupported))
        self.assertEqual(("facts_complete",), self.run_checks(unsupported, checks=("head_matches",)))

    def test_a_rule_without_the_check_does_not_read_the_facts(self):
        self.assertEqual((), self.run_checks(without_fact(doc(), "state_digest"), checks=("head_matches",)))


class CredentialNames(Base):
    def hit(self, path, names=NAMES):
        return self.helper.credential_path(path, names)

    def test_a_listed_name_matches_the_final_segment_in_any_case(self):
        for path in (".env", "a/.env", "a/b/.ENV", "A/Credentials", "x/id_rsa", "x/ID_RSA.pub", "dir/id_rsa_backup"):
            self.assertTrue(self.hit(path), path)

    def test_an_extension_that_begins_with_a_dot_ends_the_name(self):
        self.assertTrue(self.hit("a/server.pem"))
        self.assertTrue(self.hit("a/SERVER.PEM"))
        self.assertTrue(self.hit("a/x.env"))
        self.assertFalse(self.hit("a/pem"))

    def test_a_name_that_does_not_begin_with_a_dot_is_not_a_suffix(self):
        self.assertFalse(self.hit("a/mycredentials"))
        self.assertTrue(self.hit("a/credentials"))
        self.assertFalse(self.hit("credentials/readme.md"))

    def test_only_the_final_segment_is_matched_against_a_name(self):
        self.assertFalse(self.hit(".env/readme.md"))
        self.assertFalse(self.hit("id_rsa/readme.md"))

    def test_a_star_stands_for_any_run_of_characters_within_the_final_segment(self):
        self.assertTrue(self.hit("a/id_rsa"))
        self.assertTrue(self.hit("a/id_rsa.old"))
        self.assertFalse(self.hit("a/id_dsa"))
        self.assertTrue(self.hit("a/x.pem", ("*.pem",)))
        self.assertFalse(self.hit("a/x.pem.txt", ("*.pem",)))

    def test_an_entry_with_a_final_slash_names_a_directory_anywhere_above_the_file(self):
        self.assertTrue(self.hit(".ssh/config"))
        self.assertTrue(self.hit("home/.ssh/known_hosts"))
        self.assertTrue(self.hit("home/.SSH/a/b/c"))
        self.assertFalse(self.hit("home/ssh/config"))
        self.assertFalse(self.hit("a/.ssh"))
        self.assertTrue(self.hit(".config/gh/hosts.yml", (".config/gh/",)))
        self.assertTrue(self.hit("home/.config/gh/hosts.yml", (".config/gh/",)))
        self.assertFalse(self.hit("home/x.config/gh/hosts.yml", (".config/gh/",)))
        self.assertFalse(self.hit("home/.config/ghost/hosts.yml", (".config/gh/",)))

    def test_no_list_matches_nothing(self):
        self.assertFalse(self.hit(".env", ()))

    def test_the_shipped_list_also_covers_the_names_the_security_pass_found_missing(self):
        path = os.path.join(support_install.ROOT, "packages", "workbench", "action-review", "rules",
                            "safe-git-commit.json")
        with open(path, encoding="utf-8") as handle:
            names = json.load(handle)["lists"]["credential_names"]
        for credential in ("prod.tfvars", "infra/terraform.tfvars", "AuthKey.p8", ".dockercfg",
                           "application_default_credentials.json", ".vault-pass", ".vault_pass", "htpasswd",
                           "secrets/db.yaml", "deploy/secrets/prod.env.txt"):
            self.assertTrue(self.hit(credential, names), credential)
        for ordinary in ("a.tfvars.md", "docs/p8.md", "secretsanta/a.txt", "htpasswd.md"):
            self.assertFalse(self.hit(ordinary, names), ordinary)

    def test_the_shipped_list_covers_what_the_approver_covered(self):
        path = os.path.join(support_install.ROOT, "packages", "workbench", "action-review", "rules",
                            "safe-git-commit.json")
        with open(path, encoding="utf-8") as handle:
            names = json.load(handle)["lists"]["credential_names"]
        self.assertLessEqual(len(names), 256)
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual([name.lower() for name in names], names)
        for credential in (".env", "app/.env", ".env.local", "id_rsa", "id_rsa.pub", "id_dsa", "id_ecdsa", "id_ed25519",
                           "a/b/server.pem", "a.key", "a.p12", "a.pfx", "a.keystore", "a.jks", ".netrc", "_netrc",
                           ".npmrc", ".pypirc", ".git-credentials", "credentials", "credentials.json", "secrets.yml",
                           "secret.txt", "a.kdbx", "a.ovpn", ".pgpass", ".htpasswd", ".boto", "kubeconfig",
                           "a.tfstate", "a.tfstate.backup", "service-account-prod.json", "my_id_rsa_old",
                           "token", "token.txt", "a.token", ".ssh/config", ".aws/config", ".gnupg/pubring.kbx",
                           ".kube/config", ".docker/config.json", ".config/gh/hosts.yml", ".git/config",
                           "x/.git/hooks/pre-commit", "A/.ENV", "x/ID_RSA"):
            self.assertTrue(self.hit(credential, names), credential)
        for ordinary in ("README.md", "src/main.py", "docs/specs/action-review.md", "src/environment.py", ".envrc",
                         "keyboard.txt", "a/ssh/config", "src/credential.py", "id.txt", "a.txt"):
            self.assertFalse(self.hit(ordinary, names), ordinary)


class Checking(Base):
    def test_a_good_commit_object_fails_no_check(self):
        self.assertEqual((), self.run_checks(doc()))

    def test_the_result_is_a_tuple_of_check_names_in_the_order_of_the_engines_list_not_the_rule(self):
        bad = doc(head="b" * 40, staged_paths=["z"], not_regular_paths=["a.txt"], subject=AWS)
        failed = self.run_checks(bad, checks=tuple(reversed(ALL)))
        self.assertEqual(("head_matches", "staging_state_ok", "paths_regular", "no_secret_lines"), failed)
        self.assertIsInstance(failed, tuple)

    def test_a_check_the_rule_does_not_name_is_not_run(self):
        bad = doc(head="b" * 40, staged_paths=["z"])
        self.assertEqual(("head_matches",), self.run_checks(bad, checks=("head_matches", "paths_regular")))
        self.assertEqual((), self.run_checks(bad, checks=("paths_regular",)))

    def test_a_check_with_no_function_fails_and_names_itself(self):
        functions = {name: f for name, f in self.helper.CHECK_FUNCTIONS.items() if name != "paths_regular"}
        with unittest.mock.patch.dict(self.helper.CHECK_FUNCTIONS, functions, clear=True):
            self.assertEqual(("paths_regular",), self.run_checks(doc()))

    def test_head_matches(self):
        for facts in ({"head": "b" * 40}, {"expected_head": "b" * 40}, {"head": None},
                      {"head": None, "expected_head": None}, {"head": HEAD, "expected_head": None},
                      {"head": HEAD, "expected_head": "none"}):
            self.assertEqual(("head_matches",), self.run_checks(doc(**facts)), facts)
        self.assertEqual((), self.run_checks(doc(head=None, expected_head="none")))

    def test_repo_config_safe(self):
        self.assertEqual(("repo_config_safe",), self.run_checks(doc(program_findings=["core.fsmonitor"])))

    def test_staging_state_ok(self):
        self.assertEqual(("staging_state_ok",), self.run_checks(doc(staged_paths=["b.txt"])))
        self.assertEqual((), self.run_checks(doc(staged_paths=["b.txt"], leave_other_staged=True)))
        self.assertEqual((), self.run_checks(doc(staged_paths=[], leave_other_staged=True)))

    def test_paths_not_credentials_reads_the_requested_paths_and_the_validated_ones(self):
        self.assertEqual(("paths_not_credentials",), self.run_checks(doc(requested_paths=["x/.env"])))
        self.assertEqual(("paths_not_credentials",), self.run_checks(doc(paths=["id_rsa"])))
        self.assertEqual((), self.run_checks(doc(requested_paths=["x/a.txt"], paths=["x/a.txt"])))

    def test_paths_not_credentials_fails_without_the_list_it_reads(self):
        for lists in (None, {}, {"reviewer_facing_paths": ("AGENTS.md",)}):
            rule = self.helper.Rule("safe-git-commit.json", ("wb", "run", "safe-git"), "commit", "safe-git", "commit",
                                    {}, None, ALL, "commit", (), lists)
            self.assertEqual(("paths_not_credentials",), self.helper.run_checks(rule, doc()))
        rule = self.helper.Rule("safe-git-commit.json", ("wb", "run", "safe-git"), "commit", "safe-git", "commit",
                                {}, None, ALL, "commit", (), {"credential_names": ()})
        self.assertEqual((), self.helper.run_checks(rule, doc()))

    def test_paths_regular(self):
        self.assertEqual(("paths_regular",), self.run_checks(doc(not_regular_paths=["a.txt"])))

    def test_facts_complete(self):
        self.assertEqual(("facts_complete",), self.run_checks(doc(truncated=True)))
        self.assertEqual(("facts_complete",), self.run_checks(doc(binary_paths=["a.bin"])))

    def test_no_secret_lines_reads_the_diff_the_subject_the_body_and_each_trailer(self):
        for facts in ({"diff": section("a.txt", AWS)}, {"subject": GITHUB}, {"body": KEY},
                      {"trailers": ["Plan: x", "Key: " + URL]}, {"diff": section("src/a.py", RANDOM)}):
            self.assertEqual(("no_secret_lines",), self.run_checks(doc(**facts)), list(facts))
        self.assertEqual((), self.run_checks(doc(diff=section("package-lock.json", RANDOM))))
        self.assertEqual((), self.run_checks(doc(body="a body", trailers=["Plan: a#B"])))

    def test_an_object_that_is_not_ok_fails_the_check_that_each_error_code_names(self):
        for name, codes in CODES.items():
            for code in codes:
                failed = self.run_checks(refused(code))
                self.assertIn(name, failed, code)
                self.assertTrue(failed, code)

    def test_an_error_code_that_only_the_named_check_reads_fails_that_check_alone_on_a_complete_object(self):
        for name, codes in CODES.items():
            for code in codes:
                self.assertEqual((name,), self.run_checks(doc(ok=False, errors=(code,))), code)

    def test_an_error_code_with_no_mapping_fails_facts_complete(self):
        for code in ("unheard_of", "target_missing", "git_metadata_refused"):
            self.assertEqual(("facts_complete",), self.run_checks(doc(ok=False, errors=(code,))), code)

    def test_ok_false_with_no_error_fails_facts_complete(self):
        self.assertEqual(("facts_complete",), self.run_checks(doc(ok=False)))

    def test_a_failure_that_the_rule_does_not_name_is_reported_as_facts_complete(self):
        bad = doc(ok=False, errors=("head_mismatch", "subject_invalid"))
        self.assertEqual(("head_matches", "message_valid"), self.run_checks(bad))
        self.assertEqual(("head_matches", "facts_complete"), self.run_checks(bad, checks=("head_matches",)))
        self.assertEqual(("facts_complete",), self.run_checks(bad, checks=("paths_regular",)))

    def test_two_codes_for_one_check_name_it_once(self):
        self.assertEqual(("paths_valid",), self.run_checks(doc(ok=False, errors=("usage", "path_refused"))))

    NEEDS = {
        "head_matches": ("head", "expected_head"), "repo_config_safe": ("program_findings",),
        "staging_state_ok": ("staged_paths", "leave_other_staged"), "paths_not_credentials": ("requested_paths", "paths"),
        "paths_regular": ("not_regular_paths",), "facts_complete": ("binary_paths",),
        "no_secret_lines": ("diff", "subject", "body", "trailers"),
        "state_digest_matches": ("state_digest", "given_state_digest"),
    }

    def test_a_fact_that_a_check_reads_and_that_is_absent_fails_that_check_and_facts_complete(self):
        for check, names in self.NEEDS.items():
            for name in names:
                failed = self.run_checks(without_fact(doc(), name))
                self.assertIn(check, failed, name)
                self.assertIn("facts_complete", failed, name)

    def test_a_fact_of_the_wrong_type_fails_that_check_and_facts_complete(self):
        wrong = {"head": 5, "expected_head": ["x"], "program_findings": "none", "staged_paths": None,
                 "leave_other_staged": "no", "requested_paths": "a.txt", "paths": 3, "not_regular_paths": None,
                 "binary_paths": "no", "diff": [], "subject": 5, "body": ["b"], "trailers": "Plan: x",
                 "state_digest": 5, "given_state_digest": ["x"]}
        owner = {name: check for check, names in self.NEEDS.items() for name in names}
        for name, value in wrong.items():
            failed = self.run_checks(doc(**{name: value}))
            self.assertIn(owner[name], failed, name)
            self.assertIn("facts_complete", failed, name)

    def test_a_list_of_something_other_than_text_is_the_wrong_type(self):
        for name in ("program_findings", "staged_paths", "requested_paths", "paths", "not_regular_paths",
                     "binary_paths", "trailers"):
            self.assertIn("facts_complete", self.run_checks(doc(**{name: [1]})), name)

    def test_a_fact_that_no_check_reads_does_not_matter(self):
        document = doc()
        del document["facts"]["unchanged_paths"]
        document["facts"]["something_new"] = "x"
        self.assertEqual((), self.run_checks(document))

    def test_a_null_text_fact_of_an_object_that_is_not_ok_is_nothing_to_scan(self):
        failed = self.run_checks(refused("subject_invalid"))
        self.assertIn("message_valid", failed)
        self.assertNotIn("no_secret_lines", failed)

    def test_a_null_text_fact_of_an_ok_object_is_a_missing_fact(self):
        for name in ("subject", "diff"):
            failed = self.run_checks(doc(**{name: None}))
            self.assertIn("no_secret_lines", failed, name)
            self.assertIn("facts_complete", failed, name)

    def test_the_failed_checks_hold_only_names_of_the_fixed_list(self):
        bad = doc(head="b" * 40, subject=AWS, diff=section("a.txt", GITHUB), body=KEY, requested_paths=[".env"])
        for name in self.run_checks(bad):
            self.assertIn(name, self.helper.CHECKS)
            self.assertNotIn(AWS, name)


class RealCommit(Base):
    """The objects the real `safe-git describe commit` prints for a scratch repository."""

    def setUp(self):
        self.safe_git = support_helpers.load("safe-git")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = os.path.realpath(self.temp.name)
        self.git("init", "-q")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "t")
        self.write("a.txt", "one\n")
        self.git("add", "a.txt")
        self.git("commit", "-q", "-m", "first")
        self.head = self.git("rev-parse", "HEAD").strip()
        self.write("a.txt", "two\n")

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.dir, check=True, capture_output=True, text=True).stdout

    def write(self, name, text):
        mode = "wb" if isinstance(text, bytes) else "w"
        with open(os.path.join(self.dir, name), mode) as handle:
            handle.write(text)

    def checked(self, *paths, head=None, subject="Change a", extra=(), **options):
        args = ["describe", "commit", "--expected-head", head or self.head, "--subject", subject, *extra, "--",
                *(paths or ("a.txt",))]
        out, err = io.StringIO(), io.StringIO()
        code = self.safe_git.main(args, out, err, self.dir)
        self.assertEqual(0, code, err.getvalue()[:200])
        document = self.helper.read_description(out.getvalue().encode("utf-8"), "commit")
        return self.run_checks(document, **options)

    def test_a_plain_change_fails_no_check(self):
        self.assertEqual((), self.checked())

    def test_a_head_that_does_not_match(self):
        self.assertIn("head_matches", self.checked(head="0" * 40))

    def test_a_staged_path_without_leave_other_staged(self):
        self.write("b.txt", "b\n")
        self.git("add", "b.txt")
        self.assertIn("staging_state_ok", self.checked())
        self.assertEqual((), self.checked(extra=("--leave-other-staged",)))

    def test_a_repository_that_selects_a_program(self):
        self.git("config", "core.fsmonitor", "some-program")
        self.assertIn("repo_config_safe", self.checked())

    def test_a_refused_path(self):
        self.assertIn("paths_valid", self.checked("/etc/hosts"))
        self.assertIn("paths_valid", self.checked("nothing-here.txt"))

    def test_a_refused_message(self):
        self.assertIn("message_valid", self.checked(subject=""))

    def test_a_credential_file_name(self):
        self.write(".env", "x=1\n")
        self.assertEqual(("paths_not_credentials",), self.checked(".env"))
        os.makedirs(os.path.join(self.dir, ".ssh"))
        self.write(".ssh/config", "host\n")
        self.assertEqual(("paths_not_credentials",), self.checked(".ssh/config"))

    def test_a_binary_path(self):
        self.write("blob.bin", b"\x00\x01\x02")
        self.assertEqual(("facts_complete",), self.checked("blob.bin"))

    def described_digest(self, *paths):
        out, err = io.StringIO(), io.StringIO()
        args = ["describe", "commit", "--expected-head", self.head, "--subject", "Change a", "--"] + list(paths or ("a.txt",))
        self.assertEqual(0, self.safe_git.main(args, out, err, self.dir), err.getvalue()[:200])
        return json.loads(out.getvalue())["facts"]["state_digest"]

    def test_the_digest_of_the_real_describe_passes_a_stale_one_and_a_wrong_one_do_not_and_none_is_nothing_to_bind(self):
        digest = self.described_digest()
        self.assertRegex(digest, r"\A[0-9a-f]{64}\Z")
        self.assertEqual((), self.checked(extra=("--state-digest", digest)))
        self.assertEqual(("state_digest_matches",), self.checked(extra=("--state-digest", "0" * 64)))
        self.assertEqual((), self.checked())
        self.write("a.txt", "three\n")
        self.assertEqual(("state_digest_matches",), self.checked(extra=("--state-digest", digest)))

    def test_a_digest_in_a_repository_that_cannot_give_one_fails_this_check(self):
        self.git("config", "core.fileMode", "false")
        # The helper refuses a digest here before it reads HEAD, so the object has no HEAD and `head_matches` fails with it, as it does
        # for a repository that selects a program (spec, "The checks"). Either way the command is declined.
        self.assertEqual(("head_matches", "state_digest_matches"), self.checked(extra=("--state-digest", "0" * 64)))
        self.assertEqual((), self.checked())

    def test_a_secret_in_the_diff(self):
        self.write("a.txt", "two\n" + AWS + "\n")
        self.assertEqual(("no_secret_lines",), self.checked())

    def test_a_secret_in_a_new_file_of_a_lock_file_name_is_seen_by_a_pattern_and_not_by_entropy(self):
        self.write("package-lock.json", RANDOM + "\n")
        self.assertEqual((), self.checked("package-lock.json"))
        self.write("package-lock.json", RANDOM + "\n" + AWS + "\n")
        self.assertEqual(("no_secret_lines",), self.checked("package-lock.json"))

    def test_the_hashes_of_a_new_manifest_and_a_new_release_record_do_not_fail_the_secret_scan(self):
        record = "workbench/shipped_approvals/packages/%s/approval.json" % ("ab" * 32)
        manifest = '{\n  "tree": "%s",\n  "declaration": "%s"\n}\n' % (HEX64, HEX64)
        for path in (".workbench/manifest.json", record):
            with self.subTest(path=path):
                os.makedirs(os.path.dirname(os.path.join(self.dir, path)), exist_ok=True)
                self.write(path, manifest)
                self.assertEqual((), self.checked(path))

    def test_the_same_hashes_in_a_file_that_is_not_one_of_them_still_fail_the_secret_scan(self):
        self.write("manifest.json", '{\n  "tree": "%s"\n}\n' % HEX64)
        self.assertEqual(("no_secret_lines",), self.checked("manifest.json"))

    def test_a_key_in_a_new_manifest_is_still_seen_by_a_pattern(self):
        os.makedirs(os.path.join(self.dir, ".workbench"))
        self.write(".workbench/manifest.json", '{\n  "tree": "%s",\n  "note": "%s"\n}\n' % (HEX64, AWS))
        self.assertEqual(("no_secret_lines",), self.checked(".workbench/manifest.json"))

    def test_the_hashes_of_a_new_review_state_file_do_not_fail_the_secret_scan(self):
        content = '{\n  "format": 1,\n  "rounds": [\n    {"document_sha256": "%s"}\n  ],\n  "seal": "%s"\n}\n' % (HEX64, HEX64)
        for kind in ("plan", "spec", "roadmap", "adr", "increment"):
            path = ".workbench/workbench/review-engine/%s-%s/state.json" % (kind, "ab12" * 4)
            with self.subTest(path=path):
                os.makedirs(os.path.dirname(os.path.join(self.dir, path)), exist_ok=True)
                self.write(path, content)
                self.assertEqual((), self.checked(path))

    def test_the_same_hashes_in_another_file_of_a_review_still_fail_the_secret_scan(self):
        directory = ".workbench/workbench/review-engine/plan-%s" % ("ab12" * 4)
        os.makedirs(os.path.join(self.dir, directory))
        self.write(directory + "/round-1.json", '{\n  "format": 1,\n  "seal": "%s"\n}\n' % HEX64)
        self.assertEqual(("no_secret_lines",), self.checked(directory + "/round-1.json"))

    def test_a_key_in_a_new_review_state_file_is_still_seen_by_a_pattern(self):
        directory = ".workbench/workbench/review-engine/plan-%s" % ("ab12" * 4)
        os.makedirs(os.path.join(self.dir, directory))
        self.write(directory + "/state.json", '{\n  "format": 1,\n  "seal": "%s",\n  "reason": "%s"\n}\n' % (HEX64, AWS))
        self.assertEqual(("no_secret_lines",), self.checked(directory + "/state.json"))

    def flagged_review_directory(self):
        """A review directory, relative to the scratch repository, whose key makes the scan report its files' headers when
        the review-key rule of plan `2026-12-08-describe-bounds-the-lines-that-differ`, increment B, is off: the key that
        plan `2026-11-08-secret-scan-skips-review-file-paths` needed. The commit itself runs with the rule on."""
        for number in range(4000):
            key = hashlib.sha256(b"review key %d" % number).hexdigest()[:16]
            path = ".workbench/workbench/review-engine/plan-%s/ledger.md" % key
            with unittest.mock.patch.object(self.helper, "REVIEW_KEY_RE", re.compile(r"(?!)")):
                kind = self.helper.secret_kind("--- HEAD/%s\n+++ work/%s\n" % (path, path))
            if kind == "high_entropy":
                os.makedirs(os.path.join(self.dir, os.path.dirname(path)))
                return os.path.dirname(path)
        self.fail("no key found")

    def test_the_files_of_a_new_review_do_not_fail_the_secret_scan_for_the_name_of_their_directory(self):
        directory = self.flagged_review_directory()
        for name, content in (("ledger.md", "# Ledger\n\nRound 1 of 3.\n"), ("schema.json", '{\n  "format": 1\n}\n'),
                              ("round-1.json", '{\n  "findings": []\n}\n'), ("state.json", '{\n  "format": 1,\n  "seal": "%s"\n}\n' % HEX64)):
            with self.subTest(name=name):
                self.write(directory + "/" + name, content)
                self.assertEqual((), self.checked(directory + "/" + name))

    def test_a_token_in_a_new_review_file_is_still_seen_whatever_the_name_of_its_directory(self):
        directory = self.flagged_review_directory()
        for name in ("ledger.md", "schema.json", "round-1.json"):
            with self.subTest(name=name):
                self.write(directory + "/" + name, "a line\n" + RANDOM + "\n")
                self.assertEqual(("no_secret_lines",), self.checked(directory + "/" + name))

    def test_a_secret_in_the_subject(self):
        self.assertEqual(("no_secret_lines",), self.checked(subject="Add " + GITHUB))

    def test_a_secret_in_the_body_or_a_trailer(self):
        self.assertEqual(("no_secret_lines",), self.checked(extra=("--body", "see " + KEY)))
        self.assertEqual(("no_secret_lines",), self.checked(extra=("--trailer", "Key: " + URL)))

    def test_a_secret_in_a_test_directory_diff_that_only_a_generic_pattern_finds_is_relaxed(self):
        os.makedirs(os.path.join(self.dir, "tests"))
        self.write("tests/fixture.py", LOGIN + "\n")
        self.assertEqual((), self.checked("tests/fixture.py"))
