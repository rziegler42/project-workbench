"""The ``todo`` helper of ``groundwork``: what an item is about, its anchor, and ``list --about``.

Plan ``2026-12-21-todo-triage``, Increment A (``docs/specs/todo-triage.md``). The helper is loaded by its path and run in process. A test that
needs git makes a throwaway repository in its own temporary folder, with a fixed author, committer and date and with the owner's git
configuration kept out; a fake ``git`` placed first on the PATH records the arguments and the environment of every call the helper makes."""

import datetime
import io
import json
import os
import shutil
import subprocess
import sys
import time
import unittest
import unittest.mock

from tests import support_docs, support_helpers

todo = support_helpers.load("todo")

FOLDER = ".workbench/local/todo"
TODAY = datetime.date(2026, 12, 21)
GITHUB = "gh" + "p_" + "A" * 36
REAL_GIT = shutil.which("git")
PLAN = "2026-11-01-alpha"


def header(title, added, **more):
    lines = ["title: " + title, "added: " + added]
    lines += ["%s: %s" % (key, value) for key, value in more.items()]
    return "\n".join(lines) + "\n\n"


class Base(support_docs.Base):
    """A project whose ``.git`` is an empty folder: not a repository git can read."""

    def setUp(self):
        super().setUp()
        self.home = os.path.join(self.base, "home")
        os.mkdir(self.home)
        environment = unittest.mock.patch.dict(os.environ, {"HOME": self.home, "XDG_CONFIG_HOME": self.home})
        environment.start()
        self.addCleanup(environment.stop)
        self.make_git()
        os.makedirs(os.path.join(self.root, ".workbench"), exist_ok=True)
        self.put(".workbench/manifest.json", json.dumps({"seed": "seed-one"}))
        patcher = unittest.mock.patch.object(todo, "today", lambda: TODAY)
        patcher.start()
        self.addCleanup(patcher.stop)

    def make_git(self):
        os.mkdir(os.path.join(self.root, ".git"))

    def call(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        code = todo.main(list(argv), io.StringIO(""), out, err, self.root, False)
        return code, out.getvalue(), err.getvalue()

    def lines(self, *argv):
        code, out, err = self.call(*argv)
        self.assertEqual((0, ""), (code, err), out)
        return out.split("\n")[:-1]

    def refused(self, *argv):
        code, out, err = self.call(*argv)
        self.assertEqual((1, ""), (code, out), err)
        self.assertTrue(err.startswith("refused: "), err)
        return err

    def path(self, name=""):
        return os.path.join(self.root, *FOLDER.split("/"), *([name] if name else []))

    def item(self, identifier, title, added="2026-11-01", body="", **more):
        self.put("%s/%s.md" % (FOLDER, identifier), header(title, added, **more) + body)

    def read(self, identifier):
        with open(self.path(identifier + ".md"), encoding="utf-8") as handle:
            return handle.read()

    def files(self):
        return sorted(os.listdir(self.path())) if os.path.isdir(self.path()) else []


class RepoBase(Base):
    """A project that is a real git repository, made by the test."""

    def make_git(self):
        self.when = datetime.datetime(2026, 11, 1, 12, 0, 0)
        self.git("init", "-q", "-b", "main")

    def git_env(self, when):
        stamp = when.strftime("%Y-%m-%dT%H:%M:%S+0000")
        env = {"HOME": self.home, "PATH": os.environ.get("PATH", "/usr/bin:/bin"), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
               "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.invalid", "GIT_COMMITTER_NAME": "Test",
               "GIT_COMMITTER_EMAIL": "test@example.invalid", "GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp, "TZ": "UTC"}
        return env

    def git(self, *args, when=None):
        result = subprocess.run([REAL_GIT, "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"] + list(args), cwd=self.root,
                                env=self.git_env(when or self.when),
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        if result.returncode:
            raise AssertionError("git %s failed: %s" % (" ".join(args), result.stderr.decode("utf-8", "replace")))
        return result.stdout.decode("utf-8").strip()

    def commit(self, message, files=None, when=None, remove=()):
        """One commit of `files` ({path: text}) and the removal of `remove`, dated `when` (a date or a datetime), with `message`."""
        if when is not None:
            self.when = when if isinstance(when, datetime.datetime) else datetime.datetime(when.year, when.month, when.day, 12, 0, 0)
        for rel, text in (files or {}).items():
            self.put(rel, text)
            self.git("add", "--", rel)
        for rel in remove:
            self.git("rm", "-q", "--", rel)
        self.git("commit", "-q", "--allow-empty", "-m", message)
        return self.git("rev-parse", "HEAD")

    def plan_text(self, status="Completed", candidate=None):
        return "# A plan\n\nStatus: %s\nCreated: 2026-11-01\n%s\n## Goal\n\nText.\n" % (
            status, "Candidate: %s\n" % candidate if candidate else "")


class Documents(RepoBase):
    """A repository with two plans whose stems share a start, a spec, a decision and a roadmap with a candidate in each heading form."""

    def setUp(self):
        super().setUp()
        self.head = self.commit("Add the documents", {
            "docs/plans/%s.md" % PLAN: self.plan_text(),
            "docs/plans/%s-beta.md" % PLAN: self.plan_text(),
            "docs/specs/todo-list.md": "# todo list\n\nStatus: Current. Approved.\n",
            "docs/decisions/2026-10-19-rule.md": "# A rule\n\nStatus: Accepted by the owner\n",
            "docs/roadmaps/v1.md": "# v1\n\nStatus: Current\n\n### cand-one: The first\n\nText.\n\n### cand-two \u2014 The second\n\nText.\n",
        })
        self.put("docs/plans/2026-11-02-untracked.md", self.plan_text())


class AddAbout(Documents):
    def added(self, *about, title="An item"):
        argv = ["add", "--title", title]
        for reference in about:
            argv += ["--about", reference]
        code, out, err = self.call(*argv)
        self.assertEqual((0, ""), (code, err), out)
        identifier = out.split("\n")[0][len("added: "):]
        return self.read(identifier)

    def about_line(self, text):
        found = [line for line in text.split("\n\n")[0].split("\n") if line.startswith("about: ")]
        return found[0][len("about: "):] if found else None

    def test_each_spelling_of_a_plan_reference_is_written_in_one_form(self):
        for number, spelling in enumerate((PLAN, "plan:" + PLAN, "docs/plans/%s.md" % PLAN)):
            with self.subTest(spelling=spelling):
                self.assertEqual("plan:" + PLAN, self.about_line(self.added(spelling, title="Plain %d" % number)))
        for number, spelling in enumerate((PLAN + "#A", "plan:%s#A" % PLAN, "docs/plans/%s.md#A" % PLAN)):
            with self.subTest(spelling=spelling):
                self.assertEqual("plan:%s#A" % PLAN, self.about_line(self.added(spelling, title="Labelled %d" % number)))

    def test_spec_decision_roadmap_and_path_references_are_written_in_one_form(self):
        cases = (("docs/specs/todo-list.md", "spec:todo-list"), ("spec:todo-list", "spec:todo-list"),
                 ("docs/decisions/2026-10-19-rule.md", "decision:2026-10-19-rule"), ("decision:2026-10-19-rule", "decision:2026-10-19-rule"),
                 ("roadmap:v1#cand-one", "roadmap:v1#cand-one"), ("roadmap:v1#cand-two", "roadmap:v1#cand-two"),
                 ("path:src/not/made/yet.py", "path:src/not/made/yet.py"))
        for number, (spelling, written) in enumerate(cases):
            with self.subTest(spelling=spelling):
                self.assertEqual(written, self.about_line(self.added(spelling, title="Item %d" % number)))

    def test_several_references_are_written_on_one_line_in_the_order_given_and_a_repeat_once(self):
        text = self.added(PLAN + "#A", "spec:todo-list", "docs/plans/%s.md#A" % PLAN, "path:a.py")
        self.assertEqual("plan:%s#A spec:todo-list path:a.py" % PLAN, self.about_line(text))

    def test_the_header_order_puts_about_and_anchor_after_the_existing_fields(self):
        code, out, err = self.call("add", "--title", "Ordered", "--source", "s", "--step", "p", "--size", "quick", "--owner", "--about", "spec:todo-list",
                                   "--body", "b")
        self.assertEqual(0, code, err)
        keys = [line.split(": ")[0] for line in self.read("ordered").split("\n\n")[0].split("\n")]
        self.assertEqual(["title", "added", "source", "step", "size", "owner", "about", "anchor"], keys)

    def test_a_reference_that_is_not_right_is_refused_naming_the_field_and_nothing_is_written(self):
        for reference in ("2026-11-02-untracked", "docs/plans/2026-11-09-missing.md", "spec:nothing", "decision:nothing", "roadmap:v1#cand-three",
                          "roadmap:nothing#cand-one", "roadmap:v1", "path:../outside", "path:a/../../b", "path:/etc/passwd", "path:-rf", "path:.git/config",
                          "path:a/.git/x", "path:.git", "path:.workbench/local/todo/x.md", "path:.workbench/local", "path:", "plan:", "nonsense:thing",
                          "Has Capitals", "plan:%s#" % PLAN, "path:a//b"):
            with self.subTest(reference=reference):
                err = self.refused("add", "--title", "Bad", "--about", reference)
                self.assertIn("about", err)
                self.assertEqual([], [name for name in self.files() if name.endswith(".md")])

    def test_more_than_eight_references_or_a_line_over_400_characters_are_refused(self):
        argv = ["add", "--title", "Many"]
        for number in range(9):
            argv += ["--about", "path:file%d.py" % number]
        self.assertIn("about", self.refused(*argv))
        long = ["add", "--title", "Long"]
        for number in range(3):
            long += ["--about", "path:" + ("d%d/" % number) + "x" * 140]
        self.assertIn("400", self.refused(*long))
        self.assertEqual([], [name for name in self.files() if name.endswith(".md")])

    def test_eight_references_pass(self):
        argv = ["add", "--title", "Eight"]
        for number in range(8):
            argv += ["--about", "path:file%d.py" % number]
        self.assertEqual(0, self.call(*argv)[0])

    def test_a_credential_shaped_about_is_refused_naming_the_field_and_not_the_text(self):
        err = self.refused("add", "--title", "Secret", "--about", "path:" + GITHUB)
        self.assertIn("about", err)
        self.assertIn("github-token", err)
        self.assertNotIn(GITHUB, err)

    def test_add_writes_the_full_hash_of_head_as_the_anchor(self):
        text = self.added("spec:todo-list")
        self.assertIn("\nanchor: %s\n" % self.head, text.split("\n\n")[0] + "\n")
        self.assertEqual(40, len(self.head))

    def test_an_item_with_no_about_still_gets_an_anchor(self):
        code, out, err = self.call("add", "--title", "Plain")
        self.assertEqual(0, code, err)
        self.assertIn("anchor: " + self.head, self.read("plain"))


class NoRepository(Base):
    def test_outside_a_repository_add_writes_no_anchor_and_says_nothing_more(self):
        self.assertEqual((0, "added: plain\n", ""), self.call("add", "--title", "Plain"))
        self.assertNotIn("anchor", self.read("plain"))

    def test_outside_a_repository_a_path_reference_is_accepted_and_a_document_reference_refused(self):
        self.assertEqual(0, self.call("add", "--title", "A path", "--about", "path:x.py")[0])
        self.assertIn("path:x.py", self.read("a-path"))
        self.assertIn("about", self.refused("add", "--title", "A plan", "--about", "plan:" + PLAN))


class NoCommit(RepoBase):
    def test_a_repository_with_no_commit_gives_no_anchor(self):
        self.assertEqual((0, "added: plain\n", ""), self.call("add", "--title", "Plain"))
        self.assertNotIn("anchor", self.read("plain"))


class Reading(Base):
    def test_an_item_with_the_new_fields_is_read_and_shown(self):
        anchor = "a" * 40
        self.item("a", "With fields", about="plan:%s#A path:x.py" % PLAN, anchor=anchor, confirmed="2026-12-01 " + "b" * 40)
        lines = self.lines("show", "a")
        self.assertIn("about: plan:%s#A path:x.py" % PLAN, lines)
        self.assertIn("anchor: " + anchor, lines)
        self.assertIn("confirmed: 2026-12-01 " + "b" * 40, lines)
        self.assertEqual(1, len(self.lines("list")))

    def test_the_bound_of_an_item_is_6_kib(self):
        self.assertEqual(6144, todo.MAX_ITEM)
        body = "b" * 4096
        self.item("fits", "\U0001f600" * 120, about="path:" + "x" * 395, anchor="a" * 64, confirmed="2026-12-01 " + "b" * 64,
                  source="s" * 200, step="p" * 200, body=body)
        size = os.path.getsize(self.path("fits.md"))
        self.assertTrue(5120 < size <= 6144, size)   # over the old bound of 5 KiB: the new bound is what admits it
        self.assertEqual(["id: fits"], self.lines("show", "fits")[:1])

    def test_a_hand_written_about_or_anchor_that_is_not_right_does_not_make_the_item_unreadable(self):
        self.item("a", "Odd", about="path:-rf nonsense", anchor="not-a-hash", confirmed="yesterday")
        self.assertEqual(["id: a"], self.lines("show", "a")[:1])
        self.assertFalse(any(line.startswith("unreadable") for line in self.lines("list")))

    def test_a_credential_shaped_about_on_disk_is_named_and_not_printed(self):
        self.item("a", "Odd", about="path:" + GITHUB)
        out = "\n".join(self.lines("show", "a"))
        self.assertNotIn(GITHUB, out)
        self.assertIn("about not shown", out)


class ListAbout(Documents):
    def setUp(self):
        super().setUp()
        self.item("recorded", "Recorded", about="plan:%s#A" % PLAN)
        self.item("recorded-plain", "Recorded plain", about="spec:todo-list plan:" + PLAN)
        self.item("by-stem", "By stem", source=PLAN)
        self.item("by-path", "By path", source="docs/plans/%s.md" % PLAN)
        self.item("by-increment", "By increment", source="docs/plans/%s.md#B, after review" % PLAN)
        self.item("by-first-word", "By first word", source="%s#C deferred" % PLAN)
        self.item("by-spec", "By spec", source="docs/specs/todo-list.md")
        self.item("by-decision", "By decision", source="docs/decisions/2026-10-19-rule.md")
        self.item("beta", "Beta", source=PLAN + "-beta")
        self.item("prefix", "Prefix", source="2026-11-01-alp")
        self.item("free", "Free", source="owner idea 2026-12-15")
        self.item("untracked", "Untracked", source="2026-11-02-untracked")
        self.item("none", "No source")

    def ids(self, *argv):
        return sorted(line.rsplit("[", 1)[1].split("]")[0] for line in self.lines("list", *argv) if "[" in line)

    def test_list_about_a_plan_lists_its_items_and_its_increments_inferred_included_and_not_a_longer_stem(self):
        expected = ["by-first-word", "by-increment", "by-path", "by-stem", "recorded", "recorded-plain"]
        self.assertEqual(expected, self.ids("--about", "plan:" + PLAN))
        self.assertEqual(expected, self.ids("--about", "docs/plans/%s.md" % PLAN))
        self.assertEqual(["beta"], self.ids("--about", "plan:%s-beta" % PLAN))

    def test_list_about_an_increment_lists_only_that_label(self):
        self.assertEqual(["recorded"], self.ids("--about", "plan:%s#A" % PLAN))
        self.assertEqual(["by-increment"], self.ids("--about", PLAN + "#B"))

    def test_a_spec_or_decision_path_infers_that_document(self):
        self.assertEqual(["by-spec", "recorded-plain"], self.ids("--about", "spec:todo-list"))
        self.assertEqual(["by-decision"], self.ids("--about", "decision:2026-10-19-rule"))

    def test_list_unlinked_lists_the_items_with_no_reference(self):
        self.assertEqual(["free", "none", "prefix", "untracked"], self.ids("--unlinked"))

    def test_the_filters_combine_with_the_existing_ones(self):
        self.item("old", "Old one", added="2026-10-01", source=PLAN)
        self.assertEqual(["old"], self.ids("--about", "plan:" + PLAN, "--older-than", "60"))
        self.assertEqual(["free", "none", "prefix", "untracked"], self.ids("--unlinked", "--older-than", "40"))

    def test_a_match_that_finds_nothing_says_so(self):
        self.assertEqual(["no item matches"], self.lines("list", "--about", "path:nothing.py"))

    def test_a_reference_that_is_not_a_reference_is_refused_and_wrong_forms_are_usage(self):
        self.assertIn("about", self.refused("list", "--about", "path:../x"))
        for argv in (["list", "--about"], ["list", "--about", "spec:a", "--about", "spec:b"], ["list", "--unlinked", "--unlinked"],
                     ["list", "--about", "spec:a", "--unlinked"]):
            with self.subTest(argv=argv):
                code, out, err = self.call(*argv)
                self.assertEqual((2, ""), (code, out))
                self.assertIn("usage: todo", err)

    def test_a_plain_list_runs_no_git(self):
        with unittest.mock.patch.object(todo, "run_git", side_effect=AssertionError("git ran")):
            self.assertEqual(13, len(self.lines("list")))
            self.lines("show", "free")


class FakeGit(Documents):
    """A ``git`` first on the PATH that records its arguments and environment and then runs the real one."""

    def setUp(self):
        super().setUp()
        self.record = os.path.join(self.outside, "calls.jsonl")
        bin_dir = os.path.join(self.outside, "bin")
        os.mkdir(bin_dir)
        script = os.path.join(bin_dir, "git")
        with open(script, "w", encoding="utf-8") as handle:
            handle.write("#!%s\nimport json, os, sys\nwith open(%r, 'a') as h:\n    h.write(json.dumps({'argv': sys.argv[1:], 'env': dict(os.environ),"
                         " 'cwd': os.getcwd()}) + '\\n')\nos.execv(%r, [%r] + sys.argv[1:])\n" % (sys.executable, self.record, REAL_GIT, REAL_GIT))
        os.chmod(script, 0o755)
        inherited = {"PATH": bin_dir + os.pathsep + os.environ.get("PATH", ""), "GIT_DIR": os.path.join(self.outside, "elsewhere"),
                     "GIT_WORK_TREE": self.outside, "GIT_CONFIG_PARAMETERS": "'core.pager'='less'", "GIT_EXTERNAL_DIFF": "/bin/false"}
        environment = unittest.mock.patch.dict(os.environ, inherited)
        environment.start()
        self.addCleanup(environment.stop)

    def calls(self):
        if not os.path.exists(self.record):
            return []
        with open(self.record, encoding="utf-8") as handle:
            return [json.loads(line) for line in handle]

    def check_calls(self, calls):
        self.assertTrue(calls)
        expected = {"GIT_NO_REPLACE_OBJECTS": "1", "GIT_TERMINAL_PROMPT": "0", "GIT_EDITOR": "true", "GIT_PAGER": "cat", "GIT_LITERAL_PATHSPECS": "1",
                    "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0", "GIT_CONFIG_COUNT": "3", "GIT_CONFIG_KEY_0": "core.fsmonitor",
                    "GIT_CONFIG_VALUE_0": "false", "GIT_CONFIG_KEY_1": "maintenance.auto", "GIT_CONFIG_VALUE_1": "false", "GIT_CONFIG_KEY_2": "gc.auto",
                    "GIT_CONFIG_VALUE_2": "0", "GIT_ALLOW_PROTOCOL": "/"}   # the last: plan 2026-12-21-todo-triage, increment B
        for call in calls:
            with self.subTest(argv=call["argv"]):
                git_vars = {key: value for key, value in call["env"].items() if key.startswith("GIT_")}
                self.assertEqual(expected, git_vars)
                self.assertEqual(os.path.realpath(self.root), os.path.realpath(call["cwd"]))
                self.assertTrue(all(os.path.isabs(entry) for entry in call["env"]["PATH"].split(os.pathsep)))
                self.assertFalse(call["argv"][0].startswith("-"), "a global option before the command")
                self.assertNotIn("-p", call["argv"])
                if call["argv"][0] == "log":
                    for flag in ("--no-show-signature", "--no-ext-diff", "--no-textconv"):
                        self.assertIn(flag, call["argv"])
                kept = set(call["env"]) - set(expected) - {"PATH", "__CF_USER_TEXT_ENCODING"}   # the last is added by macOS when a program starts
                self.assertLessEqual(kept, set(todo.KEPT) | {name for name in call["env"] if name.startswith("LC_")})

    def test_every_git_call_of_add_and_list_has_the_fixed_environment_and_no_inherited_git_variable(self):
        self.assertEqual(0, self.call("add", "--title", "Item", "--about", "plan:" + PLAN, "--about", "roadmap:v1#cand-one")[0])
        self.assertIn("anchor: " + self.head, self.read("item"))
        self.lines("list", "--about", "plan:" + PLAN)
        self.check_calls(self.calls())

    def test_git_is_not_taken_from_a_path_entry_inside_the_project(self):
        inside = os.path.join(self.root, "bin")
        os.mkdir(inside)
        trap = os.path.join(inside, "git")
        with open(trap, "w", encoding="utf-8") as handle:
            handle.write("#!/bin/sh\necho trapped > %s\nexit 1\n" % os.path.join(self.outside, "trapped"))
        os.chmod(trap, 0o755)
        with unittest.mock.patch.dict(os.environ, {"PATH": inside + os.pathsep + os.environ["PATH"]}):
            self.assertEqual(0, self.call("add", "--title", "Item")[0])
        self.assertFalse(os.path.exists(os.path.join(self.outside, "trapped")))
        self.assertIn("anchor: " + self.head, self.read("item"))


class ReviewFindings(Documents):
    """Fixes from the review of increment A."""

    def test_a_linked_worktree_is_a_repository(self):
        tree = os.path.join(self.base, "linked")
        self.git("worktree", "add", "-q", tree)
        os.makedirs(os.path.join(tree, ".workbench"))
        with open(os.path.join(tree, ".workbench", "manifest.json"), "w", encoding="utf-8") as handle:
            handle.write(json.dumps({"seed": "seed-one"}))
        self.assertTrue(os.path.isfile(os.path.join(tree, ".git")))
        repository = todo.Repository(tree)
        self.assertTrue(repository.ok)
        self.assertEqual(self.head, repository.head)
        self.assertTrue(repository.tracked_file("docs/specs/todo-list.md"))

    def test_a_folder_inside_an_outer_repository_is_not_one(self):
        inner = os.path.join(self.root, "sub")
        os.makedirs(inner)
        self.assertFalse(todo.Repository(inner).ok)

    def test_a_recorded_reference_whose_target_is_not_tracked_is_not_used_by_the_filters(self):
        self.item("ghost", "Ghost plan", about="plan:2026-11-02-untracked")
        self.item("gone-candidate", "Gone candidate", about="roadmap:v1#cand-three")
        self.item("real", "Real", about="plan:" + PLAN)
        listed = lambda *argv: sorted(line.rsplit("[", 1)[1].split("]")[0] for line in self.lines("list", *argv) if "[" in line)
        self.assertEqual(["no item matches"], self.lines("list", "--about", "plan:2026-11-02-untracked"))
        self.assertEqual(["ghost", "gone-candidate"], listed("--unlinked"))
        self.assertEqual(["real"], listed("--about", "plan:" + PLAN))

    def test_a_path_with_a_trailing_slash_is_refused(self):
        self.assertIn("about", self.refused("add", "--title", "Slash", "--about", "path:a/"))
        self.assertIsNone(todo.parse_reference("path:a/"))

    def test_git_output_beyond_the_bound_is_not_read_whole(self):
        with unittest.mock.patch.object(todo, "GIT_OUTPUT", 100):
            self.assertIsNone(todo.run_git(self.root, ["ls-files", "-z", "--stage"]))
            self.assertEqual(self.head, todo.run_git(self.root, ["rev-parse", "HEAD"]).decode("ascii").strip())

    def test_the_capped_reader_stops_the_program_at_the_bound(self):
        """A fake git that prints without end: the reader stops at the bound and does not wait for it."""
        bin_dir = os.path.join(self.outside, "bin")
        os.mkdir(bin_dir)
        with open(os.path.join(bin_dir, "git"), "w", encoding="utf-8") as handle:
            handle.write("#!%s\nimport sys\nwhile True:\n    sys.stdout.write('x' * 65536)\n" % sys.executable)
        os.chmod(os.path.join(bin_dir, "git"), 0o755)
        with unittest.mock.patch.dict(os.environ, {"PATH": bin_dir + os.pathsep + os.environ["PATH"]}), \
                unittest.mock.patch.object(todo, "GIT_OUTPUT", 1 << 20), unittest.mock.patch.object(todo, "GIT_TIMEOUT", 8):
            started = time.monotonic()
            self.assertIsNone(todo.run_git(self.root, ["log"]))
            self.assertLess(time.monotonic() - started, 4)   # stopped at the bound, not at the timeout

    def test_a_program_that_never_reads_its_input_is_stopped_at_the_deadline(self):
        """A fake git that neither reads its input nor prints: writing a large input must not block past the deadline."""
        bin_dir = os.path.join(self.outside, "bin")
        os.mkdir(bin_dir)
        with open(os.path.join(bin_dir, "git"), "w", encoding="utf-8") as handle:
            handle.write("#!%s\nimport time\ntime.sleep(30)\n" % sys.executable)
        os.chmod(os.path.join(bin_dir, "git"), 0o755)
        real_write, blocking = os.write, []

        def recording_write(descriptor, data):
            blocking.append(os.get_blocking(descriptor))
            return real_write(descriptor, data)

        with unittest.mock.patch.dict(os.environ, {"PATH": bin_dir + os.pathsep + os.environ["PATH"]}), \
                unittest.mock.patch.object(todo, "GIT_TIMEOUT", 2), unittest.mock.patch.object(todo.os, "write", recording_write):
            started = time.monotonic()
            self.assertIsNone(todo.run_git(self.root, ["cat-file", "--batch-check"], stdin=b"x" * (4 << 20)))
            self.assertLess(time.monotonic() - started, 8)
        # a blocking write of a full chunk can wait for ever where the pipe takes less (Linux), so every write is non-blocking
        self.assertTrue(blocking)
        self.assertEqual({False}, set(blocking))

    def test_references_beyond_eight_in_a_hand_edited_about_count_as_unused(self):
        about = " ".join("path:f%d.py" % number for number in range(10))
        references, unused = todo.references_of({"about": about}, todo.Repository(self.outside))
        self.assertEqual(8, len(references))
        self.assertEqual(2, unused)

    def test_large_input_and_output_together_do_not_block(self):
        hashes = [self.head] * 3000 + ["%040x" % number for number in range(3000)]
        found = todo.Repository(self.root).commits(hashes)
        self.assertTrue(found[self.head])
        self.assertFalse(found["0" * 40])


class NoRepositoryInference(Base):
    def test_outside_a_repository_nothing_is_inferred_from_a_source(self):
        self.item("stem", "Stem", source="2026-11-01-alpha")
        self.item("path", "Path", source="docs/plans/2026-11-01-alpha.md")
        self.item("recorded", "Recorded", about="plan:2026-11-01-alpha")
        listed = sorted(line.rsplit("[", 1)[1].split("]")[0] for line in self.lines("list", "--unlinked") if "[" in line)
        self.assertEqual(["path", "stem"], listed)


class TrackedFiles(Documents):
    def test_a_tracked_document_that_is_now_a_link_is_not_read(self):
        os.remove(os.path.join(self.root, "docs", "roadmaps", "v1.md"))
        with open(os.path.join(self.outside, "v1.md"), "w", encoding="utf-8") as handle:
            handle.write("# v1\n\n### cand-one: The first\n")
        os.symlink(os.path.join(self.outside, "v1.md"), os.path.join(self.root, "docs", "roadmaps", "v1.md"))
        self.assertIn("about", self.refused("add", "--title", "Linked", "--about", "roadmap:v1#cand-one"))

    def test_only_the_first_64_kib_of_a_roadmap_is_read(self):
        self.commit("Grow the roadmap", {"docs/roadmaps/v1.md": "# v1\n\n" + "x" * 70000 + "\n\n### late: Late\n"})
        self.assertIn("about", self.refused("add", "--title", "Late", "--about", "roadmap:v1#late"))


if __name__ == "__main__":
    unittest.main()
