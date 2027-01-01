"""For the tests of the commands the owner confirms by typing: the confirmation code as the command showed it.

Plan `2026-12-22-one-confirmation-code-for-the-owner-typed-commands`. A test answers with what the owner reads on the screen,
the code in groups of four, and checks that it is the first 12 characters of the value the command printed."""

import re

CODE = re.compile(r"^Confirmation code: ([0-9a-f]{4} [0-9a-f]{4} [0-9a-f]{4})  \(the first 12 characters of (.+?) above\)$",
                  re.M)
DIGEST = re.compile(r"^digest: ([0-9a-f]{64})$", re.M)


def as_shown(text):
    """The last code the command printed, in its groups, as the owner would type it."""
    return CODE.findall(text.replace("\r", ""))[-1][0]


def check_shown(case, text, value=None, what="the digest"):
    """Assert that the request ends with the three lines, for `value` (by default the last 64-character digest printed)."""
    text = text.replace("\r", "")
    found = CODE.findall(text)
    case.assertTrue(found, text)
    code, named = found[-1]
    if value is None:
        value = DIGEST.findall(text)[-1]
    case.assertEqual(value[:12], code.replace(" ", ""))
    case.assertEqual(what, named)
    case.assertIn("type the confirmation code and press Enter; the spaces are optional.", text)
    case.assertNotIn("type the first", text.lower())   # the old prompt, which began with a capital letter
