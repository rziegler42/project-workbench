"""The secret scan's confirmed false hits, narrowed by token form (plan `2026-12-08-describe-bounds-the-lines-that-differ`,
increment B; `docs/specs/action-review.md`, the secret scan).

A sample of the last 200 commits of this repository and of the owner's knowledge-base project found shapes that are not
credentials but read as random tokens. The owner named four; three are narrowed here: a plain name set to a number of up
to 6 digits (`NAME_OF_IT=1`), a character-set literal, and the name of a review directory or key. The fourth, a
`{placeholder}` as an assigned value, was dropped, since a random lowercase secret in braces reads the same. Each has a
test that it no longer hits, and guards that a real key of every kind the change could touch still hits, in a file of the
same class. Every token here is built at run time from pieces, so this file holds none whole."""

import random
import unittest

from tests import support_helpers


def piece(*parts):
    return "".join(parts)


def section(path, *added):
    count = len(added)
    return "--- HEAD/%s\n+++ work/%s\n@@ -0,0 +1%s @@\n%s" % (
        path, path, ",%d" % count if count != 1 else "", "".join("+%s\n" % line for line in added))


_GENERATOR = random.Random(20261208)
_BASE64 = piece("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz", "0123456789")


def random_token(length, alphabet=_BASE64):
    return "".join(_GENERATOR.choice(alphabet) for _ in range(length))


RANDOM40 = random_token(40)
HEX64 = random_token(64, "0123456789abcdef")
HEX16 = piece("f7b95d79", "ebc87670")           # a review key's 16 hex, as the sample found one
ALPHABET = piece("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz", "0123456789")
PLAN, CODE, TEST = "docs/plans/2026-01-01-a.md", "workbench/a.py", "tests/test_a.py"


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.helper = support_helpers.load("action-review")

    def scan(self, path, line):
        return self.helper.diff_secret_kind(section(path, line))

    def clear(self, path, line):
        self.assertIsNone(self.scan(path, line), (path, line))

    def caught(self, path, line, kind=None):
        found = self.scan(path, line)
        self.assertIsNotNone(found, (path, line))
        if kind:
            self.assertEqual(kind, found, (path, line))


class NameEqualsValue(Base):
    """#1: a name of plain words joined by `_` or `-`, then `=`, then nothing or a number of up to 6 digits. Any other value
    is judged with its name as one token, as before. Matchers: `_token_kind` (the `high_entropy` and `long_hex` tests). The
    patterns do not change and still read the whole line."""

    def test_a_plain_name_set_to_a_number_is_not_a_secret(self):
        for path, line in (
                (PLAN, piece("Set `", "GRAPHIFY_NO", "_USER_CACHE=1", "` for every run.")),
                (PLAN, piece("run it with `", "SAFE_GIT_DESCRIBE", "_MAX_COST=200000`")),
                (CODE, piece("refill(", "max_refill_requests", "_per_round=5", ")")),
                (TEST, piece("    run(", "keep_cache_between", "_test_runs=0", ")"))):
            with self.subTest(line=line):
                self.clear(path, line)

    def test_guard_a_random_value_after_a_plain_name_still_hits(self):
        for path in (PLAN, CODE, TEST):
            self.caught(path, piece("DEPLOY_HOOK", "_VALUE=", RANDOM40), "high_entropy")
            self.caught(path, piece("some_service", "_value=", RANDOM40), "high_entropy")
            self.caught(path, piece("BUILD_CACHE", "_DIGEST_VALUE=", HEX64))

    def test_guard_a_short_or_hex_value_after_a_plain_name_is_judged_with_its_name_as_before(self):
        # The reviewer's F1: a value of 13 characters or fewer, an exact 40-hex value or a hex value under 32 characters is
        # never suspect on its own, so such a value is judged with its name, as the unchanged scan judged it. The names
        # here match none of the 15 patterns, so only the entropy test can catch them.
        alnum = piece("ABCDEFGHJKLMNPQRSTUVWXYZ", "abcdefghijkmnopqrstuvwxyz", "23456789")
        values = (random_token(12, alnum), random_token(10, alnum), HEX64[:40], HEX64[:28], HEX64[:24],
                  random_token(13, alnum) + "/" + random_token(6, alnum),
                  piece("qmzx", "_", "8371", "_", "PLKQ"),                       # a random value split by `_`
                  piece("/opt/", random_token(22, alnum.replace("23456789", "")), "/bin"),  # a mixed-case path segment
                  piece("/qmzx", "_", "8371", "_", "PLKQ"))                       # the reviewer's round 2: a path of random words
        for path in (PLAN, CODE, TEST):
            for name in (piece("DB_ADMIN", "_PASS"), piece("DEPLOY_GITHUB", "_PAT"), piece("SERVICE_SIGNING", "_KEY"),
                         piece("db_admin", "_pass")):
                for value in values:
                    with self.subTest(path=path, name=name, value=len(value)):
                        self.caught(path, piece(name, "=", value))

    def test_guard_a_word_or_a_longer_number_after_a_plain_name_is_judged_with_its_name_as_before(self):
        # The reviewer's round 2: one random word in one case, and a number past 6 digits. Each pair is one the unchanged
        # scan flags, so the guard shows that nothing it caught is lost.
        word = random_token(24, "abcdefghijklmnopqrstuvwxyz")
        for path in (PLAN, CODE, TEST):
            for name in (piece("DEPLOY_GITHUB", "_PAT"), piece("SERVICE_SIGNING", "_KEY")):
                for value in (word, random_token(7, "123456789"), random_token(12, "123456789")):
                    with self.subTest(path=path, name=name, value=len(value)):
                        self.caught(path, piece(name, "=", value), "high_entropy")

    def test_guard_a_named_credential_still_hits_its_pattern(self):
        for path in (PLAN, CODE):
            for name in ("API_KEY", "SECRET", "TOKEN", "PASSWORD", "AWS_SECRET_ACCESS_KEY", "CLIENT_SECRET"):
                with self.subTest(path=path, name=name):
                    self.caught(path, piece(name, "=", RANDOM40[:20]), "pattern")

    def test_guard_a_random_token_with_an_equals_sign_still_hits(self):
        for path in (PLAN, CODE, TEST):
            self.caught(path, piece(RANDOM40, "=="))             # base64 padding
            self.caught(path, piece(RANDOM40[:20], "=", RANDOM40[20:]))


class CharacterSet(Base):
    """#2: a character-set literal, runs of consecutive letters or digits. Matcher: `_token_kind`."""

    def test_an_alphabet_literal_is_not_a_secret(self):
        for path in (CODE, TEST, PLAN):
            for token in (ALPHABET, ALPHABET[26:] + ALPHABET[:26], piece("0123456789", "abcdefghijklmnopqrstuvwxyz")):
                with self.subTest(path=path, token=token):
                    self.clear(path, piece('SAFE = frozenset("', token, '._/-")'))

    def test_guard_a_random_token_or_one_that_only_begins_with_an_alphabet_run_still_hits(self):
        for path in (CODE, TEST, PLAN):
            self.caught(path, piece('SAFE = "', random_token(62), '"'))
            self.caught(path, piece('SAFE = "', ALPHABET[:10], RANDOM40, '"'))
            self.caught(path, piece('SAFE = "', ALPHABET[:26], RANDOM40[:20], '"'))

    def test_guard_a_random_key_that_ends_in_a_run_of_consecutive_characters_still_hits(self):
        for path in (CODE, TEST, PLAN):
            for run in (ALPHABET[:4], ALPHABET[26:36], ALPHABET[52:62], ALPHABET[:26]):
                with self.subTest(path=path, run=run):
                    self.caught(path, piece('KEY = "', RANDOM40, run, '"'), "high_entropy")


class ReviewKey(Base):
    """#4: the name of a review directory or key, `<plan|spec|roadmap|adr|increment>-<16 lowercase hex>`, alone or as a
    segment of a path. Matcher: `_token_kind`. A look-alike is scanned as before."""

    def test_a_review_key_or_a_path_through_a_review_directory_is_not_a_secret(self):
        for path, line in (
                (PLAN, piece("Review files: `.workbench/workbench/review-engine/", "plan-", HEX16, "/`.")),
                (PLAN, piece("`.workbench/workbench/review-engine/", "plan-", HEX16, "/round-2.json`")),
                (TEST, piece('REVIEW = "', "increment-", HEX16, '"')),
                (CODE, piece('key = "', "roadmap-", HEX16, '"'))):
            with self.subTest(line=line):
                self.clear(path, line)

    def test_guard_a_look_alike_of_a_review_key_still_hits(self):
        for path in (PLAN, CODE, TEST):
            self.caught(path, piece('k = "', "increment-", HEX64[:32], '"'), "high_entropy")   # 32 hex, not 16
            self.caught(path, piece('k = "', "increment-", HEX16, RANDOM40[:12], '"'))
            self.caught(path, piece("see review-engine/", "plan-", HEX16, "/", RANDOM40, "/x"))
            self.caught(path, piece("see review-engine/", "plan-", HEX16, "/", HEX64, "/x"))
