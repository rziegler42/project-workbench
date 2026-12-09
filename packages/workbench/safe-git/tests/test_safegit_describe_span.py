"""`safe-git describe commit`: the diff of a file is bounded by the cost of comparing the regions that differ, not by
the distance between its first and its last change (plan `2026-12-08-describe-bounds-the-lines-that-differ`, increment A;
`docs/specs/safe-git.md`, "As built, and its limits").

Before this plan a file whose changes were more than 500 lines apart was left out whole, so a commit that changed a
plan's status line and appended to its result declined before any model saw it. The bound that replaces it keeps one
comparison no slower than the old bound's worst, timed in the same run (the reference below), and within 1.0 s."""

import difflib
import random
import re
import time
import unittest
import unittest.mock

import test_safegit_commit as C
import test_safegit_describe_changes as DCH
from support_git import git

H = C.H

CEILING = 1.0          # seconds: the plan's absolute figure for one file's comparison
_HEADER = re.compile(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@\n\Z")


def _start(first, count):
    """Where a hunk side begins, counted from 0, from its header: a side of no lines names the line before it."""
    return first if count == 0 else first - 1


def apply_diff(old, diff):
    """The lines that `diff`, as `describe` writes it, makes of the lines `old` (each as `H._lines` gives them). Each hunk
    header is checked on both sides: where it starts and how many lines it holds."""
    rows = []
    pieces = diff.split("\n")                 # on the line feed only, as git and `H._lines` split; never on CR or U+2028
    assert pieces[-1] == "", pieces[-1:]
    for line in (piece + "\n" for piece in pieces[:-1]):
        if line.startswith("\\ ") and rows:
            rows[-1] += line                  # the marker of a missing final newline belongs to the line before it
        else:
            rows.append(line)
    assert rows[0].startswith("--- HEAD/") and rows[1].startswith("+++ work/"), rows[:2]
    result, at, index = [], 0, 2
    while index < len(rows):
        found = _HEADER.match(rows[index])
        assert found, rows[index]
        old_count = 1 if found.group(2) is None else int(found.group(2))
        new_count = 1 if found.group(4) is None else int(found.group(4))
        begin = _start(int(found.group(1)), old_count)
        assert begin >= at, (begin, at)
        result += old[at:begin]
        at = begin
        assert _start(int(found.group(3)), new_count) == len(result), (rows[index], len(result))
        seen_old = seen_new = 0
        index += 1
        while index < len(rows) and not rows[index].startswith("@@ -"):
            row = rows[index]
            assert row[0] in " -+", row
            if row[0] in " -":
                assert old[at] == row[1:], (at, old[at], row)
                at += 1
                seen_old += 1
            if row[0] in " +":
                result.append(row[1:])
                seen_new += 1
            index += 1
        assert (seen_old, seen_new) == (old_count, new_count), (seen_old, seen_new, old_count, new_count)
    return result + old[at:]


def best_of_two(call):
    """The shorter of two timings of `call`, and its result: the same rule for the reference and for each input."""
    times, result = [], None
    for _ in range(2):
        started = time.perf_counter()
        result = call()
        times.append(time.perf_counter() - started)
    return min(times), result


def costly(kind, count):
    """`count` lines of a shape that is costly for `difflib` against lines of `a`: ``a``, ``ab`` or ``aab``."""
    if kind == "a":
        return ["a\n"] * count
    if kind == "ab":
        return ["a\n" if n % 2 == 0 else "b\n" for n in range(count)]
    return ["a\n" if n % 3 else "b\n" for n in range(count)]


class FarApart(DCH.Changes):
    """A small change far apart in a long file is diffed whole (these failed before the change)."""

    def commit_then_change(self, name, before, after):
        self.write(name, before)
        git(self.repo, "add", name)
        git(self.repo, "commit", "-q", "-m", "base")
        self.first = self.head()
        self.write(name, after)
        return self.facts(name)

    def test_a_plan_whose_status_and_result_change_1200_lines_apart_is_diffed_whole(self):
        lines = ["# A plan\n", "\n", "Status: Proposed\n"] + ["Line %d of the plan.\n" % n for n in range(1200)]
        after = list(lines)
        after[2] = "Status: Completed\n"
        after += ["\n", "Committed as `abc1234`.\n"]
        facts = self.commit_then_change("plan.md", "".join(lines), "".join(after))
        self.assertIn("diff", facts)
        self.assertEqual(H._lines("".join(after).encode()), apply_diff(H._lines("".join(lines).encode()), facts["diff"]))
        self.assertIn("-Status: Proposed\n+Status: Completed\n", facts["diff"])
        self.assertIn("+Committed as `abc1234`.\n", facts["diff"])

    def test_a_source_file_with_two_small_edits_far_apart_and_many_repeated_lines_is_diffed_whole(self):
        body = []
        for n in range(400):
            body += ["def f%d(x):\n" % n, "    return x\n", "\n"]
        after = list(body)
        after[1] = "    return x + 1\n"
        after[-2] = "    return x - 1\n"
        facts = self.commit_then_change("m.py", "".join(body), "".join(after))
        self.assertIn("diff", facts)
        self.assertEqual(H._lines("".join(after).encode()), apply_diff(H._lines("".join(body).encode()), facts["diff"]))

    def test_a_new_file_of_more_than_500_lines_is_diffed_whole(self):
        self.write("seed.txt", "x\n")
        git(self.repo, "add", "seed.txt")
        git(self.repo, "commit", "-q", "-m", "seed")
        self.first = self.head()
        self.write("new.txt", "".join("row %d\n" % n for n in range(900)))
        git(self.repo, "add", "-N", "new.txt")
        facts = self.facts("new.txt")
        self.assertEqual(["new.txt"], facts["new_paths"])
        self.assertIn("diff", facts)
        added = [line for line in facts["diff"].split("\n") if line.startswith("+") and not line.startswith("+++")]
        self.assertEqual(["+row %d" % n for n in range(900)], added)


class Bound(unittest.TestCase):
    """The hostile inputs take no longer than the reference, timed in the same run, and at most `CEILING`, or are left
    out. The reference is the old bound's worst: 500 lines of `a` against 500 of `abab...`, compared whole by `difflib`."""

    @classmethod
    def setUpClass(cls):
        first, second = costly("a", 500), costly("ab", 500)
        cls.reference, _ = best_of_two(
            lambda: difflib.SequenceMatcher(None, first, second, autojunk=False).get_opcodes())

    def within(self, seconds, what):
        self.assertLessEqual(seconds, self.reference, "%s took %.3f s, the reference %.3f s" % (what, seconds,
                                                                                               self.reference))
        self.assertLessEqual(seconds, CEILING, "%s took %.3f s" % (what, seconds))

    def diff(self, old, new):
        return best_of_two(lambda: H._text_diff("p", "".join(old).encode(), "".join(new).encode()))

    def test_the_costly_shapes_at_every_ratio_and_both_orientations_are_within_the_reference(self):
        for ratio in (1, 2, 4, 8, 20):
            small = int((H.MAX_COST / ratio) ** 0.5)
            large = H.MAX_COST // small
            for kind in ("ab", "aab"):
                for p, q, x, y in ((small, large, "a", kind), (large, small, "a", kind),
                                   (small, large, kind, "a"), (large, small, kind, "a")):
                    first, second = costly(x, p), costly(y, q)
                    with self.subTest(ratio=ratio, first=(x, p), second=(y, q)):
                        seconds, codes = best_of_two(lambda: H._middle_codes(first, second))
                        self.assertIsNotNone(codes)
                        self.within(seconds, "%d %s against %d %s" % (p, x, q, y))
                        over = H._middle_codes(costly(x, p + 1), costly(y, q + 1))
                        self.assertIsNone(over)          # one more line a side passes the bound, with no anchor

    def test_a_costly_region_between_unique_lines_in_a_long_file_is_compared_within_the_reference(self):
        unique = ["u%d\n" % n for n in range(3000)]
        old = unique[:1500] + costly("a", 316) + unique[1500:]
        new = unique[:1500] + costly("ab", 632) + unique[1500:]
        new[10], new[-10] = "changed first\n", "changed last\n"   # so the middle spans the file and needs the anchors
        with unittest.mock.patch.object(H, "_anchors", wraps=H._anchors) as anchors:
            seconds, diff = self.diff(old, new)
        self.assertTrue(anchors.called)
        self.assertIsNotNone(diff)                # 316 × 632 = 199,712, and two regions of 1 × 1
        self.assertEqual(new, apply_diff(old, diff))
        self.within(seconds, "one costly region between anchors")

    def blocks(self, regions, size):
        old, new = [], []
        for region in range(regions):
            old += ["anchor %d\n" % region] + costly("a", size)
            new += ["anchor %d\n" % region] + costly("ab", size)
        return old + ["end\n"], new + ["end\n"]

    def test_costly_blocks_between_anchors_just_under_the_bound_are_compared_within_the_reference(self):
        old, new = self.blocks(4, 223)            # 4 × 223 × 223 = 198,916
        seconds, diff = self.diff(old, new)
        self.assertIsNotNone(diff)
        self.assertEqual(new, apply_diff(old, diff))
        self.within(seconds, "four costly blocks")

    def test_costly_blocks_between_anchors_just_over_the_bound_are_left_out(self):
        old, new = self.blocks(4, 224)            # 4 × 224 × 224 = 200,704
        seconds, diff = self.diff(old, new)
        self.assertIsNone(diff)
        self.within(seconds, "four costly blocks over the bound")

    def test_tens_of_thousands_of_one_line_regions_near_the_read_cap_are_within_the_reference(self):
        old, new, n = [], [], 0
        while sum(map(len, old)) < H.MAX_SIDE - 16:
            old += ["%x\n" % n, "x\n"]
            new += ["%x\n" % n, "y\n"]
            n += 1
        self.assertGreater(n, 30000)
        seconds, diff = self.diff(old, new)
        self.assertIsNotNone(diff)
        self.assertEqual(new, apply_diff(old, diff))
        self.within(seconds, "%d one-line regions" % n)

    def test_a_side_near_the_read_cap_of_anchors_and_changed_blocks_past_the_bound_is_left_out(self):
        old, new, n = [], [], 0
        while sum(map(len, old)) < H.MAX_SIDE - 4096:
            old += ["anchor %d\n" % n] + ["a\n", "b\n"] * 10
            new += ["anchor %d\n" % n] + ["b\n", "a\n"] * 10
            n += 1
        seconds, diff = self.diff(old, new)
        self.assertIsNone(diff)                   # thousands of regions of 20 × 20 pass the bound in all
        self.within(seconds, "anchors and blocks near the read cap")

    def test_the_first_security_pass_inputs_are_within_the_reference_or_left_out(self):
        first = ["%02d\n" % (n % 100) for n in range(87000)]
        second = ["%02d\n" % ((n * 7 + n // 100) % 100) for n in range(87000)]
        seconds, diff = self.diff(first, second)
        self.assertIsNone(diff)
        self.within(seconds, "the M2 rewrite")
        alternating, other = costly("ab", 1000), costly("ab", 1001)[1:]
        seconds, diff = self.diff(alternating, other)
        self.within(seconds, "1,000 alternating lines")
        if diff is not None:
            self.assertEqual(other, apply_diff(alternating, diff))


class RoundTrip(unittest.TestCase):
    """Applying the diff to the old side gives the new side, and the hunk headers are right on both sides (a guard on
    the anchored comparison, which counts what it compared so that it cannot pass on nothing)."""

    def test_scattered_edits_in_a_long_file_are_diffed_whole(self):
        generator = random.Random(8)
        for trial in range(20):
            old = ["line %d\n" % n for n in range(1500)]
            new = list(old)
            for _ in range(4):
                new[generator.randrange(len(new))] = "changed %d\n" % generator.randrange(999)
            diff = H._text_diff("p", "".join(old).encode(), "".join(new).encode())
            with self.subTest(trial=trial):
                self.assertIsNotNone(diff)
                self.assertEqual(new, apply_diff(old, diff))

    def test_random_files_with_repeated_lines_moved_blocks_and_many_anchors_round_trip(self):
        generator = random.Random(20261208)
        repeated = ["same\n", "\n", "    pass\n", "cr\r\n", "lone\rcr\n", "vt\x0bff\x0c\n", "ls\u2028nel\x85\n"]
        trials, compared, anchored = 120, 0, 0
        for trial in range(trials):
            old = [generator.choice(repeated) if generator.random() < 0.2 else "line %d\n" % n
                   for n in range(generator.randrange(600, 1500))]
            new = list(old)
            for _ in range(generator.randrange(2, 12)):
                choice = generator.random()
                where = generator.randrange(0, len(new) + 1)
                if choice < 0.3 and len(new) > 20:
                    start = generator.randrange(0, len(new) - 10)
                    block = new[start:start + generator.randrange(1, 10)]
                    del new[start:start + len(block)]
                    target = generator.randrange(0, len(new) + 1)
                    new[target:target] = block           # a moved block
                elif choice < 0.6 and new:
                    del new[min(where, len(new) - 1)]
                else:
                    new.insert(where, generator.choice(repeated + ["new %d\n" % generator.randrange(99)]))
            old_bytes, new_bytes = "".join(old).encode(), "".join(new).encode()
            if generator.random() < 0.2:
                new_bytes = new_bytes.rstrip(b"\n")
            if generator.random() < 0.1:
                old_bytes = old_bytes.rstrip(b"\n")
            with unittest.mock.patch.object(H, "_anchors", wraps=H._anchors) as anchors:
                diff = H._text_diff("p", old_bytes, new_bytes)
            with self.subTest(trial=trial):
                if diff is None:
                    continue
                compared += 1
                anchored += anchors.called
                if old_bytes == new_bytes:
                    self.assertEqual("", diff)
                else:
                    self.assertEqual(H._lines(new_bytes), apply_diff(H._lines(old_bytes), diff))
        self.assertGreaterEqual(compared, trials * 9 // 10, "compared %d of %d" % (compared, trials))
        self.assertGreaterEqual(anchored, trials // 2, "anchored %d of %d" % (anchored, trials))
