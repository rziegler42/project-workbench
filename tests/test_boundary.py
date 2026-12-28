"""The installer names no first-party module, helper, command, harness or harness path, but by a listed pair.

Decision `2026-12-27-the-boundary-scan-covers-the-installer-with-exact-exceptions`: the scan reads `workbench/`, a word an
installer file names on purpose is allowed only by an exact (path, word) pair with the decision that needs it, and the tests
are not scanned. The words come from the `module.json` files under `packages/` (see `tests/support_words.py`), so adding a
module widens the rule without touching this file. A word is matched case-folded as a substring, so a
name in a comment or docstring is caught as well as one in code."""

import json
import os
import tempfile
import unittest

from tests import support_words

ROOT = support_words.ROOT
MAXIMUM = 1 << 20
CACHE = "__pycache__"
# The trees the scan walks, relative to the root. The fixtures hold made-up data and a sample package, and the
# shipped approvals are records of the modules, so neither is scanned when its tree is; each is skipped by its exact
# path, so a directory of the same name elsewhere is.
#
# The repository's scan reads the installer alone; its tests may name the first-party modules (decision
# ``2026-12-27-the-boundary-scan-covers-the-installer-with-exact-exceptions``, items 1 and 7).
SCANNED = ("workbench",)
UNSCANNED = (os.path.join("tests", "fixtures"), os.path.join("workbench", "shipped_approvals"))
# The words an installer file names on purpose, each by an exact (path, word) pair with the accepted decision that needs it
# (the same decision, items 2 and 3). A new pair is the owner's decision, not an edit made to get the test to pass (item 6).
ALLOWED = (
    (os.path.join("workbench", "harnessplan.py"), "claude",
     "2026-12-22-modules-declare-advisory-hooks-and-a-status-line, item 4: the rendered command's prefix env -u CLAUDE_ENV_FILE"),
    (os.path.join("workbench", "doctor.py"), "claude",
     "2026-12-22-modules-declare-advisory-hooks-and-a-status-line, item 4: doctor reads that prefix back"),
    (os.path.join("workbench", "reviewrecords.py"), "review-engine",
     "2026-11-16-acknowledge-counts-added-review-engine-records: the engine's record folder"),
)


def scan(root, sources, scanned=SCANNED, unscanned=UNSCANNED, allowed=ALLOWED):
    """A line for each place under `root/<scanned>` where a file's name or a line of its text names a word of
    `sources` (a mapping of each word to where it came from), for each file that cannot be read or is too
    large, and for each symlink to a directory. An unreadable or oversized file is a failure, never a skip.
    A word in a file that a ``(path, word, decision)`` entry of `allowed` names by its exact path is not reported; any other
    word in that file is. An entry whose path is not under a scanned tree is a ``ValueError``."""
    pairs = set()
    for path, word, _ in allowed:
        if path.split(os.sep)[0] not in scanned:
            raise ValueError("an allowed pair names a file outside the scanned trees: %s" % path)
        pairs.add((path, word))
    found = []

    def names(rel, text, where):
        folded = text.casefold()
        found.extend("%s%s: %s (%s)" % (rel, where, word, source) for word, source in sources.items()
                     if word in folded and (rel, word) not in pairs)

    for top in scanned:
        for folder, dirs, files in os.walk(os.path.join(root, top)):
            kept = []
            for name in sorted(dirs):
                path = os.path.join(folder, name)
                rel = os.path.relpath(path, root)
                if name == CACHE or rel in unscanned:
                    continue
                if os.path.islink(path):
                    found.append("%s: a symlink to a directory, not scanned" % rel)
                    continue
                names(rel, name, ": the directory name")
                kept.append(name)
            dirs[:] = kept
            for name in sorted(files):
                path = os.path.join(folder, name)
                rel = os.path.relpath(path, root)
                names(rel, name, ": the file name")
                try:
                    if os.path.getsize(path) > MAXIMUM:
                        found.append("%s: larger than %d bytes, not scanned" % (rel, MAXIMUM))
                        continue
                    with open(path, encoding="utf-8") as handle:
                        lines = handle.read().splitlines()
                except (OSError, UnicodeDecodeError) as problem:
                    found.append("%s: cannot be read (%s)" % (rel, type(problem).__name__))
                    continue
                for number, line in enumerate(lines, 1):
                    names(rel, line, ":%d" % number)
    return found


def unneeded(root, sources, allowed, scanned=SCANNED, unscanned=UNSCANNED):
    """The entries of `allowed` whose word their file no longer names: a pair that matches nothing has outlived its reason.
    A hit in a file's text, its file name or a directory name all count. A pair whose word no module declares any more is
    reported too; the repository test lets a distribution with no module at all off, as it declares no word."""
    hits = set()
    for line in scan(root, sources, scanned, unscanned, allowed=()):
        where, rest = line.split(": ", 1)
        for name_kind in ("the file name: ", "the directory name: "):
            if rest.startswith(name_kind):
                rest = rest[len(name_kind):]
        hits.add((where.split(":")[0], rest.rsplit(" (", 1)[0]))
    return [entry for entry in allowed if (entry[0], entry[1]) not in hits]


class Synthetic(unittest.TestCase):
    """A distribution with one made-up harness and one made-up module with a helper and a command."""

    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.root = os.path.realpath(holder.name)
        self.packages = os.path.join(self.root, "packages")
        self.fixture = os.path.join(self.root, "words.json")
        self.module("pkg", "zedharness", {
            "type": "harness",
            "layout": {"root": {"file": "ZED.md"},
                       "kinds": {"skill": {"path": ".zed/skills/{name}/SKILL.md"}},
                       "local_settings": {"path": ".zed/local.json"},
                       "exclude": ["ZED.md", ".zed/"], "tolerated": [".zed/shared.json"]}})
        self.module("pkg", "make-things", {"type": "process", "ships": ["helper/maker"],
                                           "commands": {"build-all": {"helper": "helper/maker"}},
                                           "checks": [{"helper": "helper/lintify", "kit": 1}]})
        with open(self.fixture, "w", encoding="utf-8") as handle:
            json.dump({"harnesses": ["Spare"]}, handle)

    def module(self, package, name, fields):
        folder = os.path.join(self.packages, package, name)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "module.json"), "w", encoding="utf-8") as handle:
            json.dump(dict(fields, name=name), handle)

    def words(self):
        return support_words.words(self.packages, self.fixture)

    def sources(self):
        return support_words.sources(self.packages, self.fixture)

    def put(self, rel, data="x = 1\n"):
        full = os.path.join(self.root, *rel.split("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb" if isinstance(data, bytes) else "w") as handle:
            handle.write(data)


class Derivation(Synthetic):
    def test_each_kind_of_word_is_derived_case_folded(self):
        found = self.words()
        for word in ("zedharness", "make-things", "makethings", "maker", "lintify", "build-all", "spare",
                     "zed.md", ".zed/skills", ".zed/local.json", ".zed/shared.json", ".zed"):
            self.assertIn(word, found)

    def test_a_word_of_two_characters_or_fewer_is_ignored(self):
        self.module("pkg", "ab", {"type": "module"})
        self.assertNotIn("ab", self.words())

    def test_the_neutral_format_is_not_a_word(self):
        found = self.words()
        for word in ("skill.md", "skills", "{name}"):
            self.assertNotIn(word, found)

    def test_an_empty_distribution_has_only_the_listed_harnesses(self):
        self.assertEqual(["spare"], support_words.words(os.path.join(self.root, "none"), self.fixture))


class Guard(Synthetic):
    def test_the_walk_finds_a_declaration_the_derivation_does_not_look_for(self):
        self.assertEqual(2, len(declared(self.packages)))
        self.assertEqual(2, len(list(support_words.declarations(self.packages))))
        deeper = os.path.join(self.packages, "pkg", "group", "inner")
        os.makedirs(deeper)
        with open(os.path.join(deeper, "module.json"), "w", encoding="utf-8") as handle:
            json.dump({"name": "inner"}, handle)
        self.assertEqual(3, len(declared(self.packages)))
        self.assertEqual(2, len(list(support_words.declarations(self.packages))))

    def test_a_distribution_with_no_module_has_none_to_find(self):
        self.assertEqual([], declared(os.path.join(self.root, "none")))


class Scanning(Synthetic):
    def scanned(self):
        # The walk itself is tested over both trees; the repository's own scan reads the installer alone.
        return scan(self.root, self.sources(), scanned=("workbench", "tests"), allowed=())

    def hits(self):
        """The scan without the sources, as `where: word`."""
        return [line.rsplit(" (", 1)[0] for line in self.scanned()]

    def test_a_tree_that_names_none_passes(self):
        self.put("workbench/a.py", "# nothing named here\nSKILL = 'SKILL.md'\n")
        self.put("tests/test_a.py", "import os\n")
        self.assertEqual([], self.scanned())

    def test_each_kind_of_word_fails_with_the_file_and_line(self):
        cases = {"workbench/m.py": ("A Zedharness note", "zedharness"),
                 "workbench/h.py": ("run(MAKER)", "maker"),
                 "workbench/c.py": ("use build-all here", "build-all"),
                 "tests/test_p.py": ("path = '.zed/skills/x'", ".zed/skills"),
                 "tests/test_q.py": ("name = 'Spare'", "spare")}
        for rel, (line, word) in cases.items():
            self.put(rel, "x = 1\n" + line + "\n")
        found = self.hits()
        for rel, (line, word) in cases.items():
            self.assertIn("%s:2: %s" % (rel, word), found)

    def test_a_hit_says_where_the_word_came_from(self):
        self.put("workbench/a.py", "# lintify\n# Zedharness\n# ZED.md\n")
        self.assertEqual(["workbench/a.py:1: lintify (helper of the module make-things)",
                          "workbench/a.py:2: zedharness (module of the module zedharness)",
                          "workbench/a.py:3: zed.md (layout path of the module zedharness)"],
                         self.scanned())

    def test_a_file_or_directory_name_is_matched(self):
        self.put("workbench/zedharness_helpers.py")
        self.put("tests/maker/notes.txt")
        self.assertCountEqual(["tests/maker: the directory name: maker",
                               "workbench/zedharness_helpers.py: the file name: zedharness"], self.hits())

    def test_the_content_of_a_name_the_scan_skips_is_not_read(self):
        self.put("tests/fixtures/zedharness.json", '{"zedharness": 1}\n')
        self.assertEqual([], self.scanned())

    def test_a_symlink_to_a_directory_is_a_failure_not_a_skip(self):
        self.put("tests/real/a.py")
        self.put("workbench/b.py")
        os.symlink(os.path.join(self.root, "tests", "real"), os.path.join(self.root, "workbench", "link"))
        self.assertEqual(["workbench/link: a symlink to a directory, not scanned"], self.scanned())

    def test_a_path_is_matched_as_a_unit(self):
        self.put("workbench/a.py", "# skills live under a directory\n")
        self.assertEqual([], self.scanned())

    def test_the_fixtures_the_approvals_and_the_cache_are_not_scanned(self):
        self.put("tests/fixtures/data.json", '{"zedharness": 1}\n')
        self.put("workbench/shipped_approvals/x.json", '{"zedharness": 1}\n')
        self.put("workbench/__pycache__/x.pyc", b"\xff\xfe")
        self.assertEqual([], self.scanned())

    def test_the_default_scan_reads_the_installer_and_not_its_tests(self):
        # Decision 2026-12-27-the-boundary-scan-covers-the-installer-with-exact-exceptions, item 1.
        self.put("tests/test_a.py", "x = 'zedharness'\n")
        self.put("workbench/a.py", "x = 'zedharness'\n")
        found = [line.rsplit(" (", 1)[0] for line in scan(self.root, self.sources(), allowed=())]
        self.assertEqual(["workbench/a.py:1: zedharness"], found)

    def test_a_listed_pair_lets_its_word_through_in_its_file_only(self):
        # The same decision, item 2: a (path, word) pair, never a whole file.
        self.put("workbench/a.py", "x = 'zedharness'\ny = 'maker'\n")
        self.put("workbench/b.py", "x = 'zedharness'\n")
        pairs = ((os.path.join("workbench", "a.py"), "zedharness", "a made-up decision"),)
        found = [line.rsplit(" (", 1)[0] for line in scan(self.root, self.sources(), allowed=pairs)]
        self.assertEqual(["workbench/a.py:2: maker", "workbench/b.py:1: zedharness"], found)

    def test_a_pair_outside_the_scanned_tree_is_refused(self):
        with self.assertRaises(ValueError):
            scan(self.root, self.sources(), allowed=((os.path.join("tests", "a.py"), "zedharness", "a made-up decision"),))

    def test_a_pair_that_matches_nothing_is_reported_as_not_needed(self):
        # The same decision, item 3.
        self.put("workbench/a.py", "x = 'zedharness'\n")
        pairs = ((os.path.join("workbench", "a.py"), "zedharness", "a made-up decision"),
                 (os.path.join("workbench", "a.py"), "maker", "a made-up decision"))
        self.assertEqual([pairs[1]], unneeded(self.root, self.sources(), pairs))

    def test_a_pair_matched_only_by_a_file_or_directory_name_is_needed(self):
        self.put("workbench/zedharness_helpers.py")
        self.put("workbench/maker/notes.txt")
        pairs = ((os.path.join("workbench", "zedharness_helpers.py"), "zedharness", "a made-up decision"),
                 (os.path.join("workbench", "maker"), "maker", "a made-up decision"))
        self.assertEqual([], unneeded(self.root, self.sources(), pairs))

    def test_a_pair_whose_word_no_module_declares_any_more_is_reported_as_not_needed(self):
        # A renamed or removed module leaves its pair stale; only a distribution with no module at all is let off, in the
        # repository test.
        self.put("workbench/a.py", "x = 1\n")
        pairs = ((os.path.join("workbench", "a.py"), "nosuchmodule", "a made-up decision"),)
        self.assertEqual(list(pairs), unneeded(self.root, self.sources(), pairs))

    def test_a_directory_of_the_same_name_elsewhere_is_scanned(self):
        self.put("tests/shipped_approvals/x.json", '{"zedharness": 1}\n')
        self.put("tests/sub/fixtures/y.json", '{"zedharness": 1}\n')
        self.assertEqual(["tests/shipped_approvals/x.json:1: zedharness",
                          "tests/sub/fixtures/y.json:1: zedharness"], self.hits())

    def test_an_unreadable_file_is_a_failure_not_a_skip(self):
        self.put("workbench/bin.dat", b"\xff\xfe\x00")
        self.assertEqual(["workbench/bin.dat: cannot be read (UnicodeDecodeError)"], self.scanned())

    def test_an_oversized_file_is_a_failure_not_a_skip(self):
        self.put("tests/big.txt", "a" * (MAXIMUM + 1))
        self.assertEqual(["tests/big.txt: larger than %d bytes, not scanned" % MAXIMUM], self.scanned())


def declared(packages):
    """The `module.json` files anywhere under `packages`, found by a walk and not by the derivation's glob."""
    return [os.path.join(folder, name) for folder, _, files in os.walk(packages)
            for name in files if name == "module.json"]


class Repository(unittest.TestCase):
    def test_the_words_are_derived_from_the_real_modules(self):
        """A guard against a rule that passes because it looks for nothing. A distribution with no module
        declares no word, which is not the glob missing them: a walk must find none either."""
        if not declared(support_words.PACKAGES):
            return self.assertEqual([], support_words.module_names())
        self.assertTrue(support_words.module_names())
        self.assertTrue(support_words.harness_names())
        self.assertTrue(support_words.command_names())
        self.assertTrue(support_words.helper_names())
        self.assertTrue(support_words.layout_paths())
        self.assertGreaterEqual(len(support_words.sources()), 10)

    def test_the_installer_names_no_module_helper_harness_or_path_but_by_a_listed_pair(self):
        self.assertEqual([], scan(ROOT, support_words.sources()))

    def test_each_listed_pair_is_still_needed(self):
        """Decision ``2026-12-27-the-boundary-scan-covers-the-installer-with-exact-exceptions``, items 2, 3 and 6: the pairs are the
        three the decision lists, each matches a word the installer still names, and a new one is the owner's decision."""
        self.assertEqual({(os.path.join("workbench", "harnessplan.py"), "claude"), (os.path.join("workbench", "doctor.py"), "claude"),
                          (os.path.join("workbench", "reviewrecords.py"), "review-engine")},
                         {(path, word) for path, word, _ in ALLOWED})
        if not declared(support_words.PACKAGES):
            return  # with `packages/` emptied no module declares a word, so no pair can match and none is stale
        self.assertEqual([], unneeded(ROOT, support_words.sources(), ALLOWED))


if __name__ == "__main__":
    unittest.main()
