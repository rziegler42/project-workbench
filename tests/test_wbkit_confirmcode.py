"""The kit's confirmation code: what the owner types at a terminal to confirm a command, shown and checked once.

Plan `2026-12-22-one-confirmation-code-for-the-owner-typed-commands`, increment A. Every command the owner confirms by typing
ends with the same three lines and reads the answer the same way: typed-ahead input discarded, at most 200 characters read,
surrounding space and the spaces inside removed, letters compared without case."""

import io
import unittest
import unittest.mock

from workbench.wbkit import confirmcode

VALUE = "3f9a2c71b0de" + "45" * 26


class Stream(io.StringIO):
    def __init__(self, text):
        super().__init__(text)
        self.limits = []

    def fileno(self):
        return 99

    def readline(self, limit=-1):
        self.limits.append(limit)
        return super().readline(limit)


class Code(unittest.TestCase):
    def test_the_code_is_the_first_twelve_characters(self):
        self.assertEqual("3f9a2c71b0de", confirmcode.code_of(VALUE))
        self.assertEqual(12, confirmcode.LENGTH)

    def test_the_code_is_shown_in_three_groups_of_four(self):
        self.assertEqual("3f9a 2c71 b0de", confirmcode.shown(VALUE))

    def test_the_three_lines_name_the_value_the_verb_and_what_is_left_undone(self):
        self.assertEqual(["Confirmation code: 3f9a 2c71 b0de  (the first 12 characters of the digest above)",
                          "To upgrade, type the confirmation code and press Enter; the spaces are optional.",
                          "Anything else cancels and writes nothing."],
                         confirmcode.lines(VALUE, "upgrade", "the digest", "writes nothing"))

    def test_the_prompt_writes_the_lines_and_waits_on_the_same_line(self):
        out = io.StringIO()
        confirmcode.prompt(out, VALUE, "pin it", "the sha256", "records nothing")
        self.assertEqual("\n".join(confirmcode.lines(VALUE, "pin it", "the sha256", "records nothing")) + "\n> ",
                         out.getvalue())


class Answers(unittest.TestCase):
    def test_the_code_typed_plainly_in_groups_with_space_or_in_capitals_is_accepted(self):
        for answer in ("3f9a2c71b0de", "3f9a 2c71 b0de", "  3f9a 2c71 b0de \n", "3F9A2C71B0DE", "3f9a  2c71b0de",
                       "3 f 9 a 2 c 7 1 b 0 d e", "\t3f9a2c71b0de\r\n"):
            with self.subTest(answer=answer):
                self.assertTrue(confirmcode.matches(answer, VALUE))

    def test_anything_else_is_refused(self):
        for answer in ("", "\n", "yes", "3f9a2c71b0d", "3f9a2c71b0de4", "f9a2c71b0de4", "3f9a-2c71-b0de",
                       "3f9a\t2c71b0de", "3f9a2c71b0dé", "3f9a2c71b0de\x00", "3f9a2c71b0d\u0130", "3f9a2c71b0d\u212a",
                       "\u30003f9a2c71b0de", "3f9a2c71b0de\u00a0", "\u20283f9a2c71b0de", "\x1c3f9a2c71b0de", VALUE):
            with self.subTest(answer=answer):
                self.assertFalse(confirmcode.matches(answer, VALUE))

    def test_a_value_shorter_than_the_code_matches_nothing(self):
        self.assertFalse(confirmcode.matches("3f9a", "3f9a"))
        self.assertFalse(confirmcode.matches("", ""))

    def test_an_answer_that_is_not_text_matches_nothing(self):
        for answer in (None, b"3f9a2c71b0de", 3):
            self.assertFalse(confirmcode.matches(answer, VALUE))


class Reading(unittest.TestCase):
    def test_typed_ahead_input_is_discarded_before_the_read(self):
        order = []
        stream = Stream("3f9a 2c71 b0de\n")
        stream.readline = lambda limit=-1: order.append("read") or "3f9a 2c71 b0de\n"
        with unittest.mock.patch.object(confirmcode.termios, "tcflush",
                                        lambda fd, what: order.append(("flush", fd, what))):
            self.assertTrue(confirmcode.read_matches(stream, VALUE))
        self.assertEqual([("flush", 99, confirmcode.termios.TCIFLUSH), "read"], order)

    def test_the_answer_is_bounded(self):
        stream = Stream("3f9a2c71b0de\n")
        with unittest.mock.patch.object(confirmcode.termios, "tcflush"):
            self.assertTrue(confirmcode.read_matches(stream, VALUE))
        self.assertEqual([200], stream.limits)
        self.assertEqual(200, confirmcode.MAX_ANSWER)

    def test_a_long_answer_is_refused_and_only_its_bound_is_read(self):
        stream = Stream("3f9a2c71b0de" + " " * 300 + "\n")
        with unittest.mock.patch.object(confirmcode.termios, "tcflush"):
            self.assertTrue(confirmcode.read_matches(stream, VALUE))
        stream = Stream("x" * 300 + "\n")
        with unittest.mock.patch.object(confirmcode.termios, "tcflush"):
            self.assertFalse(confirmcode.read_matches(stream, VALUE))

    def test_a_stream_with_no_terminal_behind_it_is_still_read(self):
        self.assertTrue(confirmcode.read_matches(io.StringIO("3f9a2c71b0de\n"), VALUE))


if __name__ == "__main__":
    unittest.main()
