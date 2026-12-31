"""The ``todo`` helper of ``groundwork``: the ``review`` report.

Plan ``2026-12-21-todo-triage``, Increment B (``docs/specs/todo-triage.md``). Each test runs ``review`` on a throwaway repository made by the
test, with fixed dates, a fixed author and the owner's git configuration kept out (``test_todo_about.RepoBase``)."""

import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock

from test_todo_about import Base, RepoBase, REAL_GIT, todo

GITHUB = "gh" + "p_" + "A" * 36
ALPHA, BETA, OLD, NEW, PROMO = "2026-09-20-alpha", "2026-09-21-beta", "2026-09-03-old", "2026-09-04-new", "2026-09-22-promo"
GAMMA, DELTA, EPSILON, GHOST = "2026-10-10-gamma", "2026-10-11-delta", "2026-10-13-epsilon", "2026-10-15-ghost"
FILLERS = ["2026-09-%02d-filler" % day for day in range(5, 17)]   # twelve plans, so that a file most plans change is shared
D = datetime.date


TEMPLATE = {}   # the history is made once, in the first test that needs it, and copied for each test after


def tearDownModule():
    if "holder" in TEMPLATE:
        TEMPLATE["holder"].cleanup()


class History(RepoBase):
    """Documents, twelve filler plans that all change ``AGENTS.md``, the plans ``alpha`` and ``promo``, then the anchor ``X``, then later work."""

    NAMES = ("x", "gamma", "delta", "tidy", "epsilon", "removed", "ghost")

    def make_git(self):
        if "root" not in TEMPLATE:
            return super().make_git()
        shutil.copytree(TEMPLATE["root"], self.root, symlinks=True, dirs_exist_ok=True)
        self.when = TEMPLATE["when"]

    def setUp(self):
        super().setUp()
        if "root" in TEMPLATE:
            for name in self.NAMES:
                setattr(self, name, TEMPLATE[name])
            return
        self.build()
        holder = tempfile.TemporaryDirectory()
        TEMPLATE.update({"holder": holder, "root": os.path.join(holder.name, "proj"), "when": self.when})
        shutil.copytree(self.root, TEMPLATE["root"], symlinks=True)
        TEMPLATE.update({name: getattr(self, name) for name in self.NAMES})

    def build(self):
        plan = self.plan_text
        self.commit("Add the documents", {
            "docs/plans/%s.md" % ALPHA: plan("Completed"), "docs/plans/%s.md" % BETA: plan("Approved"),
            "docs/plans/%s.md" % OLD: plan("Superseded by %s" % NEW), "docs/plans/%s.md" % NEW: plan("Proposed"),
            "docs/plans/%s.md" % PROMO: plan("Completed", candidate="v1#cand-two"), "docs/plans/%s.md" % GAMMA: plan("Completed"),
            "docs/plans/%s.md" % DELTA: plan("In Progress"), "docs/plans/%s.md" % EPSILON: plan("Completed"),
            "docs/plans/2026-09-01-odd.md": plan("Paused for now"), "docs/plans/2026-09-02-secret.md": plan("Completed " + GITHUB),
            "docs/plans/2026-09-02-chatty.md": plan("Completed. Approved by Zanzibarword"),
            "docs/specs/current-spec.md": "# s\n\nStatus: Current. Approved by the owner.\n", "docs/specs/draft-spec.md": "# s\n\nStatus: Draft. Written.\n",
            "docs/specs/super-spec.md": "# s\n\nStatus: Superseded by newer-spec\n", "docs/specs/changed-spec.md": "# s\n\nStatus: Current\n",
            "docs/decisions/2026-09-01-accepted.md": "# d\n\nStatus: Accepted by the owner\n",
            "docs/decisions/2026-09-02-part.md": "# d\n\nStatus: Accepted by the owner on 2026-09-02; decision 2 superseded in part by 2026-09-03-other\n",
            "docs/decisions/2026-09-04-rejected.md": "# d\n\nStatus: Rejected\n", "docs/decisions/2026-09-05-proposed.md": "# d\n\nStatus: Proposed\n",
            "docs/decisions/2026-09-06-superseded.md": "# d\n\nStatus: Superseded by 2026-09-07-later\n",
            "docs/decisions/2026-09-07-later.md": "# d\n\nStatus: Accepted\n", "docs/specs/newer-spec.md": "# s\n\nStatus: Current\n",
            "docs/decisions/2026-09-08-part-start.md": "# d\n\nStatus: Superseded in part by 2026-09-07-later\n",
            "docs/decisions/2026-09-09-clause.md": "# d\n\nStatus: Accepted by the owner on 2026-10-23; decision 6 superseded by 2026-09-07-later\n",
            "docs/specs/case-spec.md": "# s\n\nStatus: Superseded by NEWER-SPEC\n",
            "docs/roadmaps/v1.md": "# v1\n\nStatus: Current\n\n### cand-one: First\n\nText.\n\n### cand-two \u2014 Second\n\nText.\n",
            "src/alpha.py": "a\n", "src/doomed.py": "d\n", "src/promo.py": "p\n", "AGENTS.md": "agents\n",
        }, when=D(2026, 9, 1))
        for number, stem in enumerate(FILLERS):
            self.commit("Filler\n\nPlan: %s#A" % stem, {"src/filler-%d.py" % number: "f\n", "AGENTS.md": "agents %d\n" % number}, when=D(2026, 9, 5 + number))
        self.commit("Alpha A\n\nPlan: %s#A" % ALPHA, {"src/alpha.py": "a1\n", "AGENTS.md": "agents alpha\n"}, when=D(2026, 9, 20))
        self.commit("Alpha B\n\nPlan: %s#B" % ALPHA, {"src/alpha-b.py": "b\n"}, when=D(2026, 9, 21))
        self.x = self.commit("Promo A\n\nPlan: %s#A" % PROMO, {"src/promo-impl.py": "p\n"}, when=D(2026, 9, 22))
        self.gamma = self.commit("Gamma\n\nPlan: %s#A" % GAMMA, {"src/alpha.py": "a2\n"}, when=D(2026, 10, 10))
        self.delta = self.commit("Delta\n\nPlan: %s#A" % DELTA, {"src/alpha.py": "a3\n", "src/promo.py": "p2\n"}, when=D(2026, 10, 11))
        self.tidy = self.commit("Tidy with no plan", {"src/alpha.py": "a4\n"}, when=D(2026, 10, 12))
        self.epsilon = self.commit("Epsilon\n\nPlan: %s#A" % EPSILON, {"AGENTS.md": "agents epsilon\n"}, when=D(2026, 10, 13))
        self.removed = self.commit("Remove the doomed file", remove=["src/doomed.py"], when=D(2026, 10, 14))
        self.ghost = self.commit("Ghost\n\nPlan: %s#A" % GHOST, {"src/alpha.py": "a5\n"}, when=D(2026, 10, 15))

    def anchored(self, identifier, title, about, added="2026-09-22", **more):
        self.item(identifier, title, added=added, about=about, anchor=self.x, **more)

    def review(self, *argv):
        return self.lines("review", *argv)

    def groups(self, lines):
        """The reference of each group header, in order."""
        names = [line[3:] for line in lines if line.startswith("== ")]
        return [name.split(":  ")[0] if ":  " in name else name.split("  (")[0] for name in names]

    def line_of(self, lines, identifier):
        found = [line for line in lines if line.startswith("  [%s]" % identifier)]
        self.assertEqual(1, len(found), "\n".join(lines))
        return found[0]

    def header_of(self, lines, reference):
        found = [line for line in lines if line.startswith("== %s:  " % reference) or line.startswith("== %s  (" % reference)]
        self.assertEqual(1, len(found), "\n".join(lines))
        return found[0]


class States(History):
    def test_the_first_line_says_every_line_is_a_hint_and_not_a_verdict(self):
        self.anchored("a", "A", "plan:" + ALPHA)
        first = self.review()[0]
        self.assertIn("hint", first)
        self.assertIn("not a verdict", first)

    def test_each_kind_reads_its_states_from_the_fixed_set(self):
        cases = (("plan:" + ALPHA, "completed"), ("plan:" + BETA, "approved"), ("plan:" + DELTA, "in-progress"), ("plan:" + NEW, "proposed"),
                 ("plan:" + OLD, "superseded by " + NEW), ("plan:2026-09-01-odd", "unknown"),
                 ("spec:current-spec", "current"), ("spec:draft-spec", "draft"), ("spec:super-spec", "superseded by newer-spec"),
                 ("decision:2026-09-01-accepted", "accepted"), ("decision:2026-09-02-part", "superseded-in-part"),
                 ("decision:2026-09-08-part-start", "superseded-in-part by 2026-09-07-later"),
                 ("decision:2026-09-09-clause", "superseded-in-part by 2026-09-07-later"), ("spec:case-spec", "superseded"),
                 ("decision:2026-09-04-rejected", "rejected"), ("decision:2026-09-05-proposed", "proposed"),
                 ("decision:2026-09-06-superseded", "superseded by 2026-09-07-later"),
                 ("plan:2026-08-01-missing", "missing"), ("spec:nothing", "missing"), ("decision:nothing", "missing"),
                 ("roadmap:v1#cand-gone", "missing"),
                 ("roadmap:v1#cand-one", "listed"), ("roadmap:v1#cand-two", "promoted by plan:%s (completed)" % PROMO),
                 ("path:src/promo.py", "exists"), ("path:src/doomed.py", "gone"), ("path:src/future.py", "not-yet"), ("path:src", "exists"))
        for number, (reference, _) in enumerate(cases):
            self.anchored("i%02d" % number, "Item %d" % number, reference)
        self.item("absent", "Absent", about="path:src/future-two.py")
        lines = self.review()
        for reference, state in cases:
            with self.subTest(reference=reference):
                self.assertEqual("== %s:  %s  (1 item)" % (reference, state), self.header_of(lines, reference))
        self.assertEqual("== path:src/future-two.py:  absent  (1 item)", self.header_of(lines, "path:src/future-two.py"))

    def test_a_recorded_reference_whose_target_is_not_tracked_is_grouped_as_missing(self):
        references = ("plan:2026-08-01-missing", "spec:nothing", "decision:nothing", "roadmap:v1#cand-gone")
        for number, reference in enumerate(references):
            self.anchored("u%d" % number, "Untracked %d" % number, reference)
        lines = self.review()
        self.assertEqual(sorted(references), sorted(self.groups(lines)))
        for number, reference in enumerate(references):
            self.assertEqual("== %s:  missing  (1 item)" % reference, self.header_of(lines, reference))
            self.assertNotIn("not used", self.line_of(lines, "u%d" % number))
        # the filters of list still leave such a reference out (increment A)
        self.assertEqual(4, len([line for line in self.lines("list", "--unlinked") if line.startswith(" ")]))

    def test_nothing_else_from_a_status_line_is_printed_and_a_credential_shaped_one_is_named_only(self):
        self.anchored("chatty", "Chatty", "plan:2026-09-02-chatty")
        self.anchored("secret", "Secret", "plan:2026-09-02-secret")
        lines = self.review()
        text = "\n".join(lines)
        self.assertNotIn("Zanzibarword", text)
        self.assertNotIn("Approved by", text)
        self.assertIn("completed", self.header_of(lines, "plan:2026-09-02-chatty"))
        self.assertNotIn(GITHUB, text)
        self.assertIn("[status not shown: credential-shaped text (github-token)]", self.header_of(lines, "plan:2026-09-02-secret"))

    def test_a_plan_stem_that_is_credential_shaped_is_not_printed_as_the_plan_that_promoted_a_candidate(self):
        stem = "sk-" + "a" * 24
        self.commit("A plan with a strange name", {"docs/plans/%s.md" % stem: self.plan_text("Completed", candidate="v1#cand-one")}, when=D(2026, 10, 16))
        self.anchored("c", "C", "roadmap:v1#cand-one")
        lines = self.review()
        self.assertNotIn(stem, "\n".join(lines))
        self.assertEqual("== roadmap:v1#cand-one:  listed  (1 item)", self.header_of(lines, "roadmap:v1#cand-one"))

    def test_a_tracked_document_that_is_now_a_link_is_not_read(self):
        path = os.path.join(self.root, "docs", "plans", BETA + ".md")
        os.remove(path)
        with open(os.path.join(self.outside, "beta.md"), "w", encoding="utf-8") as handle:
            handle.write(self.plan_text("Superseded by " + NEW))
        os.symlink(os.path.join(self.outside, "beta.md"), path)
        self.anchored("b", "B", "plan:" + BETA)
        self.assertEqual("== plan:%s:  unknown  (1 item)" % BETA, self.header_of(self.review(), "plan:" + BETA))

    def test_an_item_with_no_about_is_grouped_by_its_inferred_source_and_marked(self):
        self.item("inferred", "Inferred", added="2026-09-22", source="docs/plans/%s.md#A" % ALPHA, anchor=self.x)
        self.item("loose", "Loose", added="2026-09-22", source="owner idea")
        lines = self.review()
        self.assertIn("inferred from source", self.line_of(lines, "inferred"))
        self.assertEqual("== plan:%s:  completed  (1 item)" % ALPHA, self.header_of(lines, "plan:" + ALPHA))
        self.assertEqual("== no target  (1 item)", self.header_of(lines, "no target"))


class LaterWork(History):
    def test_later_work_counts_other_plans_after_the_start_leaving_out_a_shared_file_and_counts_commits_with_no_plan_apart(self):
        self.anchored("alpha-item", "Alpha item", "plan:%s#A" % ALPHA)
        line = self.line_of(self.review(), "alpha-item")
        # gamma, delta and ghost changed src/alpha.py after X; epsilon changed only AGENTS.md, which most plans change; Tidy has no trailer
        self.assertIn("later work: 3 plans, 1 commit with no plan", line)
        self.assertNotIn(GHOST, line)   # the newest is a trailer whose plan git does not track, so no name is printed

    def test_the_newest_plan_is_named_when_it_is_a_tracked_plan(self):
        self.anchored("promo-path", "Promo path", "path:src/promo.py")
        self.assertIn("later work: 1 plan (newest %s), 0 commits with no plan" % DELTA, self.line_of(self.review(), "promo-path"))

    def test_a_shared_file_still_counts_for_a_path_reference(self):
        self.anchored("agents", "Agents", "path:AGENTS.md")
        self.assertIn("later work: 1 plan (newest %s)" % EPSILON, self.line_of(self.review(), "agents"))

    def test_an_item_with_no_anchor_is_measured_from_after_its_added_day(self):
        self.item("no-anchor", "No anchor", added="2026-10-10", about="plan:" + ALPHA)
        line = self.line_of(self.review(), "no-anchor")
        self.assertIn("later work: 2 plans, 1 commit with no plan", line)   # delta and ghost; not gamma, of the added day
        self.assertIn("measured from after 2026-10-10", line)

    def test_an_anchor_that_is_not_a_hash_or_not_a_commit_is_not_used(self):
        self.item("bad", "Bad anchor", added="2026-10-10", about="plan:" + ALPHA, anchor="--output=/tmp/x")
        self.item("nocommit", "No commit", added="2026-10-10", about="plan:" + ALPHA, anchor="0" * 40)
        lines = self.review()
        for identifier in ("bad", "nocommit"):
            line = self.line_of(lines, identifier)
            self.assertIn("anchor not used", line)
            self.assertIn("later work: 2 plans, 1 commit with no plan", line)

    def test_a_path_starting_with_a_dash_is_not_used(self):
        self.item("dash", "Dash", added="2026-10-10", about="path:-rf")
        lines = self.review()
        self.assertIn("1 about reference not used", self.line_of(lines, "dash"))
        self.assertEqual("== no target  (1 item)", self.header_of(lines, "no target"))

    def test_with_a_low_walk_bound_a_start_before_the_walk_counts_at_least_and_a_plan_outside_it_is_unknown(self):
        self.anchored("old-anchor", "Old anchor", "path:src/alpha.py")
        self.item("old-day", "Old day", added="2026-10-01", about="path:src/alpha.py")
        self.anchored("old-plan", "Old plan", "plan:" + ALPHA)
        with unittest.mock.patch.object(todo, "WALK_LIMIT", 3):
            lines = self.review()
        self.assertIn("later work: at least 1 plan, at least 0 commits with no plan", self.line_of(lines, "old-anchor"))   # an ancestor of HEAD
        self.assertIn("later work: at least 1 plan, at least 0 commits with no plan", self.line_of(lines, "old-day"))
        self.assertIn("later work: unknown", self.line_of(lines, "old-plan"))


class Order(History):
    def test_a_missing_gone_or_superseded_target_comes_first_then_superseded_in_part_then_later_work_then_age_then_no_target(self):
        self.anchored("alpha-item", "Alpha item", "plan:%s#A" % ALPHA)
        self.anchored("promo-path", "Promo path", "path:src/promo.py")
        self.item("beta", "Beta oldest", added="2026-09-01", about="plan:" + BETA, anchor=self.x)
        self.item("spec", "Spec newer", added="2026-09-10", about="spec:current-spec", anchor=self.x)
        self.item("loose", "Loose and oldest", added="2026-08-01", source="owner idea")
        self.anchored("part", "Part", "decision:2026-09-02-part")
        self.anchored("superseded", "Superseded spec", "spec:super-spec")
        self.anchored("missing", "Missing", "plan:2026-08-01-missing")
        self.anchored("gone", "Gone", "path:src/doomed.py")
        self.anchored("old", "Old", "plan:" + OLD)
        groups = self.groups(self.review())
        self.assertEqual(set(groups[:4]), {"plan:2026-08-01-missing", "spec:super-spec", "path:src/doomed.py", "plan:" + OLD})
        self.assertEqual(["decision:2026-09-02-part", "plan:" + ALPHA, "path:src/promo.py", "plan:" + BETA, "spec:current-spec", "no target"], groups[4:])

    def test_a_completed_plan_ranks_as_an_approved_one(self):
        self.item("completed", "Completed", added="2026-09-10", about="plan:" + ALPHA, anchor=self.ghost)
        self.item("approved", "Approved", added="2026-09-05", about="plan:" + BETA, anchor=self.ghost)
        self.assertEqual(["plan:" + BETA, "plan:" + ALPHA], self.groups(self.review()))
        self.item("approved", "Approved", added="2026-09-15", about="plan:" + BETA, anchor=self.ghost)
        self.assertEqual(["plan:" + ALPHA, "plan:" + BETA], self.groups(self.review()))

    def test_a_confirmed_item_goes_to_the_end_of_its_group_and_its_later_work_counts_from_the_confirmed_commit(self):
        self.anchored("first", "Confirmed", "plan:%s#A" % ALPHA, confirmed="2026-12-21 " + self.tidy)
        self.anchored("second", "Not confirmed", "plan:%s#A" % ALPHA, added="2026-10-01")
        lines = self.review()
        items = [line.split("]")[0][3:] for line in lines if line.startswith("  [")]
        self.assertEqual(["second", "first"], items)
        line = self.line_of(lines, "first")
        self.assertIn("later work: 1 plan, 0 commits with no plan", line)   # only ghost after Tidy
        self.assertIn("confirmed 2026-12-21", line)

    def test_a_group_whose_items_are_all_confirmed_goes_last_unless_its_target_changed_after(self):
        head = self.git("rev-parse", "HEAD")
        self.item("missing", "Missing kept", added="2026-09-22", about="spec:super-spec", confirmed="2026-12-21 " + head)
        self.anchored("beta", "Beta", "plan:" + BETA)
        self.item("changed", "Changed", added="2026-09-01", about="spec:changed-spec", confirmed="2026-12-01 " + head)
        # both confirmed groups go last, in their own order (a missing plan first); the unconfirmed one keeps the top
        self.assertEqual(["plan:" + BETA, "spec:super-spec", "spec:changed-spec"], self.groups(self.review()))
        self.commit("Change the spec", {"docs/specs/changed-spec.md": "# s\n\nStatus: Current. Changed.\n"}, when=D(2026, 12, 15))
        # the spec changed after its confirmed commit: its group keeps its place above (it is older and has later work now)
        self.assertEqual(["spec:changed-spec", "plan:" + BETA, "spec:super-spec"], self.groups(self.review()))

    def test_a_group_confirmed_more_than_60_days_ago_is_not_kept_last(self):
        self.item("missing", "Missing kept", added="2026-09-22", about="spec:super-spec", confirmed="2026-10-01 " + self.x)
        self.anchored("beta", "Beta", "plan:" + BETA)
        self.assertEqual(["spec:super-spec", "plan:" + BETA], self.groups(self.review()))

    def test_a_confirmed_that_is_not_right_is_not_used_and_the_report_says_so(self):
        self.anchored("odd", "Odd", "plan:" + BETA, confirmed="2026-13-01 " + self.x)
        self.anchored("other", "Other", "spec:super-spec", confirmed="2026-12-20 " + "0" * 40)
        lines = self.review()
        self.assertIn("confirmed not used", self.line_of(lines, "odd"))
        self.assertIn("confirmed not used", self.line_of(lines, "other"))
        self.assertEqual("spec:super-spec", self.groups(lines)[0])

    def test_a_confirmed_date_alone_counts_from_the_first_commit_after_that_day(self):
        self.anchored("dated", "Dated", "plan:%s#A" % ALPHA, confirmed="2026-10-12")
        self.assertIn("later work: 1 plan, 0 commits with no plan", self.line_of(self.review(), "dated"))


class Forms(History):
    def test_review_group_prints_one_group_in_full_with_step_and_body(self):
        self.anchored("a", "Alpha one", "plan:%s#A" % ALPHA, step="Read the file", body="Line one\nLine two\n")
        self.anchored("b", "Beta one", "plan:" + BETA)
        lines = self.lines("review", "--group", "plan:" + ALPHA)
        self.assertIn("hint", lines[0])
        self.assertEqual(["plan:" + ALPHA], self.groups(lines))
        self.assertIn("      step: Read the file", lines)
        self.assertIn("      | Line one", lines)
        self.assertIn("      | Line two", lines)
        self.assertFalse(any("[b]" in line for line in lines))

    def test_review_touched_by_lists_the_items_whose_files_the_plan_changed_and_not_its_own(self):
        self.anchored("alpha-item", "Alpha item", "plan:%s#A" % ALPHA)
        self.anchored("promo-path", "Promo path", "path:src/promo.py")
        self.anchored("delta-own", "Delta own", "plan:" + DELTA)
        self.anchored("untouched", "Untouched", "path:src/filler-1.py")
        self.anchored("after", "Confirmed after", "path:src/promo.py", confirmed="2026-12-21 " + self.tidy)
        lines = self.lines("review", "--touched-by", "plan:" + DELTA)
        self.assertIn("hint", lines[0])
        listed = sorted(line.split("]")[0][3:] for line in lines if line.startswith("  ["))
        self.assertEqual(["alpha-item", "promo-path"], listed)

    def test_review_touched_by_takes_a_plan_reference_only(self):
        self.assertIn("plan", self.refused("review", "--touched-by", "spec:current-spec"))

    def test_wrong_forms_are_usage_errors(self):
        for argv in (["review", "extra"], ["review", "--group"], ["review", "--group", "spec:a", "--touched-by", "plan:" + ALPHA],
                     ["review", "--touched-by"]):
            with self.subTest(argv=argv):
                code, out, err = self.call(*argv)
                self.assertEqual((2, ""), (code, out))
                self.assertIn("usage: todo", err)

    def test_an_empty_list_says_so(self):
        self.assertEqual("the list is empty", self.review()[-1])


def fake_git(folder, script):
    """A program called ``git`` in a new folder `folder`, running the Python `script`; the folder, for the front of the PATH."""
    os.mkdir(folder)
    with open(os.path.join(folder, "git"), "w", encoding="utf-8") as handle:
        handle.write("#!%s\n%s" % (sys.executable, script))
    os.chmod(os.path.join(folder, "git"), 0o755)
    return folder


class Findings(History):
    """Fixes from the reviews of increment B."""

    def test_the_environment_allows_no_transport(self):
        self.assertEqual("/", todo.git_environment([])["GIT_ALLOW_PROTOCOL"])

    def test_a_git_older_than_2_31_is_not_used_and_one_note_says_so(self):
        folder = fake_git(os.path.join(self.outside, "old"), "import os, sys\nif sys.argv[1:] == ['version']:\n    print('git version 2.30.9')\n"
                          "    sys.exit(0)\nos.execv(%r, [%r] + sys.argv[1:])\n" % (REAL_GIT, REAL_GIT))
        self.anchored("a", "Alpha", "plan:" + ALPHA)
        with unittest.mock.patch.dict(os.environ, {"PATH": folder + os.pathsep + os.environ["PATH"]}):
            code, out, err = self.call("review")
            add = self.call("add", "--title", "New one")
        self.assertEqual(0, code)
        self.assertIn("== plan:%s:  unknown  (1 item)" % ALPHA, out.split("\n"))
        self.assertEqual(1, err.count("note: "), err)
        self.assertIn("2.31", err)
        self.assertNotIn("anchor", self.read("new-one"))
        self.assertEqual(0, add[0])

    def test_a_commit_message_holding_the_old_separator_and_a_fake_record_is_one_commit(self):
        fake = "f" * 40
        self.commit("Forged\n\n\x1e\x1d%s 2026-12-01T00:00:00+00:00\nForged body\n\nNot a trailer" % fake, {"src/alpha.py": "forged\n"},
                    when=D(2026, 10, 20))
        self.anchored("a", "Alpha", "path:src/alpha.py")
        code, out, err = self.call("review")
        self.assertEqual((0, ""), (code, err))
        line = self.line_of(out.split("\n"), "a")
        self.assertNotIn("later work: unknown", line)
        self.assertIn("2 commits with no plan", line)   # the removal before, and this one

    def test_a_successor_is_printed_only_when_it_is_a_tracked_document_of_its_kind(self):
        self.anchored("a", "Part", "decision:2026-09-02-part")
        self.anchored("b", "Case", "spec:case-spec")
        lines = self.review()
        self.assertEqual("== decision:2026-09-02-part:  superseded-in-part  (1 item)", self.header_of(lines, "decision:2026-09-02-part"))
        self.assertEqual("== spec:case-spec:  superseded  (1 item)", self.header_of(lines, "spec:case-spec"))

    def test_an_anchor_is_not_used_when_it_cannot_be_checked(self):
        self.item("a", "Alpha", added="2026-10-10", about="plan:" + ALPHA, anchor=self.x)
        with unittest.mock.patch.object(todo.Repository, "commits", lambda repository, hashes: {value: False for value in hashes}):
            line = self.line_of(self.review(), "a")
        self.assertIn("anchor not used", line)
        self.assertIn("measured from after 2026-10-10", line)

    def test_a_tracked_document_with_a_second_hard_link_is_not_read(self):
        path = os.path.join(self.root, "docs", "plans", BETA + ".md")
        os.link(path, os.path.join(self.outside, "beta-link.md"))
        self.anchored("b", "B", "plan:" + BETA)
        self.assertEqual("== plan:%s:  unknown  (1 item)" % BETA, self.header_of(self.review(), "plan:" + BETA))

    def test_past_the_deadline_counts_and_states_show_unknown_and_the_report_says_so(self):
        self.anchored("a", "Alpha", "plan:" + ALPHA)
        with unittest.mock.patch.object(todo, "REVIEW_DEADLINE", 0):
            lines = self.review()
        self.assertIn("== plan:%s:  unknown  (1 item)" % ALPHA, lines)
        self.assertIn("later work: unknown", self.line_of(lines, "a"))
        self.assertTrue(any(line.startswith("note: the review passed its time bound") for line in lines), lines)

    def test_an_item_appears_in_the_group_of_each_of_its_references(self):
        self.anchored("two", "Two references", "plan:%s plan:2026-08-01-missing" % ALPHA)
        lines = self.review()
        self.assertEqual(["plan:2026-08-01-missing", "plan:" + ALPHA], self.groups(lines))
        self.assertEqual(2, len([line for line in lines if line.startswith("  [two]")]))

    def test_a_start_that_cannot_be_placed_makes_the_start_unknown_and_a_confirmed_group_keep_its_place(self):
        self.git("checkout", "-q", "-b", "side")
        side = self.commit("On a side branch", {"side.txt": "s\n"}, when=D(2026, 10, 16))
        self.git("checkout", "-q", "main")
        self.anchored("kept", "Kept", "spec:current-spec", added="2026-08-01", confirmed="2026-12-20 " + side)
        self.anchored("beta", "Beta", "plan:" + BETA)
        lines = self.review()
        self.assertIn("later work: unknown", self.line_of(lines, "kept"))
        self.assertEqual(["spec:current-spec", "plan:" + BETA], self.groups(lines))   # the older kept group keeps its place, not last

    def test_a_plan_with_no_commits_in_an_uncut_walk_says_so(self):
        self.anchored("b", "Beta", "plan:" + BETA)
        self.assertIn("no commits of the plan", self.line_of(self.review(), "b"))


def expires_after(calls):
    """A stand-in for ``todo.expired`` that says the time bound has passed from call number `calls` + 1 on."""
    state = {"count": 0}

    def fake():
        state["count"] += 1
        if state["count"] > calls:
            todo.RUN["passed"] = True
        return todo.RUN["passed"]
    return fake


class Security(History):
    """Fixes from the security review of increment B."""

    def test_the_allowed_protocol_cannot_name_a_helper_program_and_git_refuses_a_transport(self):
        env = todo.git_environment([os.path.dirname(REAL_GIT)])
        self.assertEqual("/", env["GIT_ALLOW_PROTOCOL"])
        result = subprocess.run([REAL_GIT, "ls-remote", "file://" + self.root], cwd=self.outside, env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        self.assertNotEqual(0, result.returncode)
        self.assertIn(b"not allowed", result.stderr)

    def check_not_readable(self):
        self.anchored("a", "Alpha", "plan:" + ALPHA)
        code, out, err = self.call("review")
        self.assertEqual(0, code)
        self.assertIn("== plan:%s:  unknown  (1 item)" % ALPHA, out.split("\n"))
        self.assertEqual(1, err.count("note: "), err)
        self.assertIn("promisor", err)

    def test_a_repository_with_a_promisor_remote_is_not_read(self):
        self.git("config", "remote.origin.url", "file:///nowhere")
        self.git("config", "remote.origin.promisor", "true")
        self.check_not_readable()

    def test_a_repository_set_for_a_partial_clone_is_not_read(self):
        self.git("config", "extensions.partialClone", "origin")
        self.check_not_readable()

    def test_a_promisor_remote_set_false_is_read(self):
        self.git("config", "remote.origin.promisor", "false")
        self.anchored("a", "Alpha", "plan:" + ALPHA)
        self.assertIn("== plan:%s:  completed  (1 item)" % ALPHA, self.review())

    def log_changed_by(self, change):
        """A git that runs the real one and, for ``log``, passes its output through `change` (Python source of an expression in ``out``)."""
        return fake_git(os.path.join(self.outside, "logfake"), "import subprocess, sys\nresult = subprocess.run([%r] + sys.argv[1:], "
                        "stdout=subprocess.PIPE)\nout = result.stdout\nif sys.argv[1:2] == ['log']:\n    out = %s\nsys.stdout.buffer.write(out)\n"
                        "sys.exit(result.returncode)\n" % (REAL_GIT, change))

    def check_walk_unavailable(self, folder):
        self.anchored("a", "Alpha", "path:src/alpha.py")
        with unittest.mock.patch.dict(os.environ, {"PATH": folder + os.pathsep + os.environ["PATH"]}):
            code, out, err = self.call("review")
        self.assertEqual(0, code)
        self.assertIn("later work: unknown", self.line_of(out.split("\n"), "a"))
        self.assertIn("note: the history", err)

    def test_a_record_that_does_not_parse_makes_the_walk_unavailable(self):
        self.check_walk_unavailable(self.log_changed_by(r"out + b'\0\0not a record at all\n'"))

    def test_a_duplicated_record_makes_the_walk_unavailable(self):
        self.check_walk_unavailable(self.log_changed_by("out + out"))

    def test_the_log_is_read_as_utf_8(self):
        self.assertIn("--encoding=UTF-8", todo.LOG_OPTIONS)

    def test_a_deadline_passed_inside_the_walk_of_commits_shows_unknown(self):
        self.anchored("a", "Alpha", "path:src/alpha.py")
        with unittest.mock.patch.object(todo, "expired", expires_after(1)):
            lines = self.review()
        self.assertIn("later work: unknown", self.line_of(lines, "a"))
        self.assertTrue(any(line.startswith("note: the review passed its time bound") for line in lines), lines)

    def test_a_deadline_passed_inside_touched_by_stops_the_list(self):
        self.anchored("a", "Alpha", "path:src/alpha.py")
        with unittest.mock.patch.object(todo, "expired", expires_after(1)):
            lines = self.review("--touched-by", "plan:" + GHOST)
        self.assertFalse(any(line.startswith("  [a]") for line in lines), lines)
        self.assertTrue(any(line.startswith("note: the review passed its time bound") for line in lines), lines)

    def test_past_the_cap_on_plan_files_a_promoted_candidate_reads_unknown(self):
        self.anchored("c", "C", "roadmap:v1#cand-two")
        with unittest.mock.patch.object(todo, "PROMOTED_FILES", 1):
            lines = self.review()
        self.assertEqual("== roadmap:v1#cand-two:  unknown  (1 item)", self.header_of(lines, "roadmap:v1#cand-two"))

    def test_the_plans_read_for_candidates_are_not_kept(self):
        self.anchored("c", "C", "roadmap:v1#cand-two")
        kept = []
        real = todo.Context.promoted

        def spy(context):
            found = real(context)
            kept.append(sorted(context.repository._read))
            return found
        with unittest.mock.patch.object(todo.Context, "promoted", spy):
            self.review()
        self.assertTrue(kept)
        self.assertNotIn("docs/plans/%s.md" % BETA, kept[-1])

    def test_an_anchor_outside_the_history_of_head_is_not_used_for_gone(self):
        self.git("checkout", "-q", "-b", "side")
        side = self.commit("Side only", {"src/side-only.py": "s\n"}, when=D(2026, 10, 16))
        self.git("checkout", "-q", "main")
        self.git("branch", "-q", "-D", "side")
        self.item("s", "Side", added="2026-10-16", about="path:src/side-only.py", anchor=side)
        lines = self.review()
        self.assertEqual("== path:src/side-only.py:  unknown  (1 item)", self.header_of(lines, "path:src/side-only.py"))
        self.assertIn("later work: unknown", self.line_of(lines, "s"))


class LowFindings(History):
    """Six low findings of the second security review of increment B."""

    def test_a_partial_clone_filter_on_a_remote_makes_the_repository_not_read(self):
        self.git("config", "remote.origin.partialclonefilter", "blob:none")
        self.anchored("a", "Alpha", "plan:" + ALPHA)
        code, out, err = self.call("review")
        self.assertIn("== plan:%s:  unknown  (1 item)" % ALPHA, out.split("\n"))
        self.assertEqual(1, err.count("note: "), err)
        self.assertIn("promisor", err)

    def test_the_time_bound_holds_for_many_references_of_one_plan(self):
        for number in range(20):
            self.anchored("i%02d" % number, "Item %d" % number, " ".join("plan:%s#%s" % (ALPHA, label) for label in "ABCDEFGH"))
        real = todo.Walk.__init__

        def long_walk(walk, repository):
            real(walk, repository)
            walk.commits = walk.commits * 200000   # some millions of commits, without a million commits in the repository
        import time
        with unittest.mock.patch.object(todo.Walk, "__init__", long_walk), unittest.mock.patch.object(todo, "REVIEW_DEADLINE", 0.5):
            started = time.monotonic()
            lines = self.review()
            spent = time.monotonic() - started
        self.assertLess(spent, 2.0)
        self.assertIn("later work: unknown", self.line_of(lines, "i19"))
        self.assertTrue(any(line.startswith("note: the review passed its time bound") for line in lines), lines)

    def test_a_plan_s_files_are_found_once_for_each_increment(self):
        for number in range(5):
            self.anchored("i%d" % number, "Item %d" % number, "plan:%s#A plan:%s#B" % (ALPHA, ALPHA))
        passes = []

        class Counted(list):
            def __iter__(self):
                passes.append(1)
                return super().__iter__()
        real = todo.Walk.__init__

        def counted_walk(walk, repository):
            real(walk, repository)
            walk.commits = Counted(walk.commits)
        with unittest.mock.patch.object(todo.Walk, "__init__", counted_walk):
            self.review()
        self.assertLessEqual(len(passes), 3, passes)   # once for each (stem, label), not once for each item

    def test_when_ls_files_fails_targets_read_unknown_not_missing(self):
        folder = fake_git(os.path.join(self.outside, "nols"), "import os, sys\nif sys.argv[1:2] == ['ls-files']:\n    sys.exit(1)\n"
                          "os.execv(%r, [%r] + sys.argv[1:])\n" % (REAL_GIT, REAL_GIT))
        self.anchored("p", "P", "plan:2026-08-01-missing")
        self.anchored("s", "S", "spec:nothing")
        self.anchored("f", "F", "path:src/nothing.py")
        with unittest.mock.patch.dict(os.environ, {"PATH": folder + os.pathsep + os.environ["PATH"]}):
            lines = self.call("review")[1].split("\n")
        for reference in ("plan:2026-08-01-missing", "spec:nothing", "path:src/nothing.py"):
            self.assertEqual("== %s:  unknown  (1 item)" % reference, self.header_of(lines, reference))

    def test_a_backdated_commit_at_head_does_not_hide_later_work(self):
        self.commit("Backdated", {"src/alpha.py": "back\n"}, when=D(2026, 10, 1))
        self.item("b", "Back", added="2026-10-10", about="path:src/alpha.py")
        line = self.line_of(self.review(), "b")
        self.assertIn("later work: unknown", line)
        self.assertIn("commit dates out of order", line)

    def test_in_order_dates_still_count_exactly(self):
        self.item("b", "Back", added="2026-10-10", about="path:src/alpha.py")
        line = self.line_of(self.review(), "b")
        self.assertNotIn("unknown", line)
        self.assertNotIn("out of order", line)

    def test_invisible_fillers_and_stacked_marks_are_escaped_in_every_output(self):
        title = "Fill\u115fer\u3164here"
        self.item("odd", title, body="a\u0301\u0301\u0301 body\nsecond line\n", step="step\u3164one", about="plan:" + ALPHA, anchor=self.x)
        self.item("plain", "Caf\u00e9 plain title", about="plan:" + ALPHA, anchor=self.x)
        outputs = [self.call("show", "odd")[1], self.call("list")[1], self.call("review")[1], self.call("review", "--group", "plan:" + ALPHA)[1]]
        for out in outputs:
            with self.subTest(out=out):
                self.assertNotIn("\u115f", out)
                self.assertNotIn("\u3164", out)
                self.assertNotIn("\u0301", out)
                self.assertIn("Fill\\u115fer\\u3164here", out)
        for out in outputs[1:]:
            self.assertIn("Caf\u00e9 plain title", out)   # ordinary text, a precomposed letter included, is unchanged
        self.assertIn("second line", outputs[0])
        self.assertIn("a\\u0301\\u0301\\u0301 body\nsecond line", outputs[0])
        dropped = self.call("drop", "odd")[1]
        self.assertNotIn("\u115f", dropped)
        self.assertIn("Fill\\u115fer\\u3164here", dropped)


class CutWalk(History):
    """A cut walk: a hash outside it is older than the walk when it is an ancestor of HEAD, and off HEAD otherwise."""

    def cut(self, limit):
        return unittest.mock.patch.object(todo, "WALK_LIMIT", limit)

    def test_an_item_anchored_before_the_walk_and_confirmed_inside_it_is_counted_and_its_group_can_go_last(self):
        self.anchored("kept", "Kept", "spec:current-spec", added="2026-08-01", confirmed="2026-12-20 " + self.ghost)
        self.anchored("beta", "Beta", "plan:" + BETA)
        with self.cut(3):
            lines = self.review()
        line = self.line_of(lines, "kept")
        self.assertIn("later work: 0 plans, 0 commits with no plan", line)
        self.assertEqual(["plan:" + BETA, "spec:current-spec"], self.groups(lines))   # the older kept group goes last

    def test_a_start_older_than_the_walk_counts_at_least_the_whole_walk(self):
        self.anchored("a", "Alpha", "path:src/alpha.py")
        with self.cut(3):
            line = self.line_of(self.review(), "a")
        self.assertIn("later work: at least 1 plan", line)   # ghost changed it; removed and epsilon did not
        self.assertIn("at least 0 commits with no plan", line)

    def test_a_deleted_path_with_an_anchor_older_than_the_walk_reads_gone(self):
        self.anchored("d", "Doomed", "path:src/doomed.py")
        with self.cut(1):
            lines = self.review()
        self.assertEqual("== path:src/doomed.py:  gone  (1 item)", self.header_of(lines, "path:src/doomed.py"))

    def test_an_anchor_off_head_still_reads_unknown_in_a_cut_walk(self):
        self.git("checkout", "-q", "-b", "side")
        side = self.commit("Side only", {"src/side-only.py": "s\n"}, when=D(2026, 10, 16))
        self.git("checkout", "-q", "main")
        self.git("branch", "-q", "-D", "side")
        self.item("s", "Side", added="2026-10-16", about="path:src/side-only.py", anchor=side)
        with self.cut(2):
            lines = self.review()
        self.assertEqual("== path:src/side-only.py:  unknown  (1 item)", self.header_of(lines, "path:src/side-only.py"))
        self.assertIn("later work: unknown (its anchor or confirmed commit is not in the history of HEAD)", self.line_of(lines, "s"))

    def test_a_confirmed_commit_older_than_the_walk_is_before_every_commit_of_the_walk(self):
        self.anchored("kept", "Kept", "path:src/alpha.py", added="2026-08-01", confirmed="2026-12-20 " + self.x)
        self.anchored("beta", "Beta", "plan:" + BETA)
        with self.cut(3):
            lines = self.review()
        self.assertEqual(["path:src/alpha.py", "plan:" + BETA], self.groups(lines))   # ghost changed src/alpha.py after it: not last

    def test_the_reason_for_unknown_is_the_plan_s_commits_outside_the_walk(self):
        self.anchored("a", "Alpha", "plan:" + ALPHA)
        with self.cut(1):
            line = self.line_of(self.review(), "a")
        self.assertIn("later work: unknown (its plan's commits are not among the last 1 commits of the history of HEAD)", line)

    def test_the_reason_for_unknown_is_the_time_bound_when_it_cut_the_walk(self):
        self.anchored("a", "Alpha", "plan:" + ALPHA)
        with unittest.mock.patch.object(todo, "REVIEW_DEADLINE", 0):
            line = self.line_of(self.review(), "a")
        self.assertIn("later work: unknown (the time bound of the review was passed)", line)

    def test_each_hash_is_placed_by_one_fixed_call_and_an_uncut_walk_needs_none(self):
        self.anchored("a", "A", "path:src/doomed.py")
        self.anchored("b", "B", "path:src/alpha.py")
        calls = []
        real = todo.run_git

        def counted(root, args, *rest, **more):
            calls.append(list(args))
            return real(root, args, *rest, **more)
        with unittest.mock.patch.object(todo, "run_git", counted):
            with self.cut(1):
                self.review()
            placed = [call for call in calls if call[:1] == ["merge-base"]]
            self.assertEqual([["merge-base", "--is-ancestor", self.x, "HEAD"]], placed)
            del calls[:]
            self.review()
            self.assertEqual([], [call for call in calls if call[:1] == ["merge-base"]])

    def test_the_reason_for_unknown_says_git_could_not_place_a_commit_when_the_ancestor_check_fails(self):
        self.anchored("a", "Alpha", "path:src/alpha.py")
        real = todo.run_git

        def failing(root, args, *rest, **more):
            return None if args[:1] == ["merge-base"] else real(root, args, *rest, **more)
        with unittest.mock.patch.object(todo, "run_git", failing):
            with self.cut(1):
                line = self.line_of(self.review(), "a")
        self.assertIn("later work: unknown (git could not place its anchor or confirmed commit)", line)

    def test_the_reason_for_unknown_is_dates_out_of_order(self):
        self.commit("Backdated", {"src/alpha.py": "back\n"}, when=D(2026, 10, 1))
        self.item("b", "Back", added="2026-10-10", about="path:src/alpha.py")
        self.assertIn("later work: unknown (commit dates out of order)", self.line_of(self.review(), "b"))


class WritesNothing(History):
    def snapshot(self):
        found = {}
        for top, folders, names in os.walk(self.root):
            for name in folders + names:
                path = os.path.join(top, name)
                info = os.lstat(path)
                data = None
                if os.path.isfile(path) and not os.path.islink(path):
                    with open(path, "rb") as handle:
                        data = handle.read()
                found[path] = (info.st_mode, info.st_mtime_ns, data)
        return found

    def test_review_list_and_show_write_nothing(self):
        self.anchored("a", "Alpha item", "plan:%s#A" % ALPHA)
        self.item("b", "Inferred", source=ALPHA)
        before = self.snapshot()
        for argv in (["review"], ["review", "--group", "plan:" + ALPHA], ["review", "--touched-by", "plan:" + DELTA], ["list"],
                     ["list", "--about", "plan:" + ALPHA], ["list", "--unlinked"], ["show", "a"]):
            self.lines(*argv)
        self.assertEqual(before, self.snapshot())

    def test_every_git_call_of_review_has_the_fixed_options_and_environment(self):
        self.anchored("a", "Alpha item", "plan:%s#A" % ALPHA)
        self.anchored("p", "A path", "path:src/doomed.py")
        self.item("c", "Dated", about="roadmap:v1#cand-two", confirmed="2026-12-01 " + self.x)
        record = os.path.join(self.outside, "calls.jsonl")
        bin_dir = os.path.join(self.outside, "bin")
        os.mkdir(bin_dir)
        with open(os.path.join(bin_dir, "git"), "w", encoding="utf-8") as handle:
            handle.write("#!%s\nimport json, os, sys\nwith open(%r, 'a') as h:\n    h.write(json.dumps({'argv': sys.argv[1:], 'env': dict(os.environ)})"
                         " + '\\n')\nos.execv(%r, [%r] + sys.argv[1:])\n" % (sys.executable, record, REAL_GIT, REAL_GIT))
        os.chmod(os.path.join(bin_dir, "git"), 0o755)
        with unittest.mock.patch.dict(os.environ, {"PATH": bin_dir + os.pathsep + os.environ["PATH"], "GIT_DIR": self.outside,
                                                   "GIT_INDEX_FILE": os.path.join(self.outside, "index")}):
            lines = self.review()
            self.lines("review", "--touched-by", "plan:" + DELTA)
        self.assertEqual("== path:src/doomed.py:  gone  (1 item)", self.header_of(lines, "path:src/doomed.py"))
        with open(record, encoding="utf-8") as handle:
            calls = [json.loads(line) for line in handle]
        logs = [call for call in calls if call["argv"][0] == "log"]
        self.assertEqual(2, len(logs))   # one walk for each run
        for call in calls:
            with self.subTest(argv=call["argv"]):
                argv = call["argv"]
                self.assertFalse(any(name.startswith("GIT_") and name not in todo.git_environment([]) for name in call["env"]))
                self.assertEqual("1", call["env"]["GIT_LITERAL_PATHSPECS"])
                self.assertNotIn("-p", argv)
                self.assertNotIn("--patch", argv)
                if argv[0] == "log":
                    for flag in ("--no-show-signature", "--no-ext-diff", "--no-textconv", "--name-only"):
                        self.assertIn(flag, argv)
                    self.assertEqual("--", argv[-1])
                if argv[0] == "ls-tree":
                    self.assertEqual("--", argv[-2])
                    self.assertFalse(argv[-1].startswith("-"))


class NoRepository(Base):
    def test_review_outside_a_repository_prints_the_groups_with_ages_and_unknown_states(self):
        self.item("a", "Planned", added="2026-12-01", about="plan:2026-09-20-alpha")
        self.item("b", "A path", added="2026-11-01", about="path:src/x.py")
        self.item("c", "Loose", added="2026-11-01", source="owner idea")
        self.item("d", "Inferable", added="2026-11-01", source="2026-09-20-alpha")
        lines = self.lines("review")
        self.assertIn("hint", lines[0])
        self.assertIn("== path:src/x.py:  unknown  (1 item)", lines)
        # a recorded reference is kept with its target unchecked; nothing is inferred from a source with no repository
        self.assertIn("== plan:2026-09-20-alpha:  unknown  (1 item)", lines)
        self.assertIn("== no target  (2 items)", lines)
        self.assertTrue(any(line.startswith("  [a] 20d") and "later work: unknown" in line for line in lines), lines)

    def test_a_credential_shaped_source_infers_nothing_and_is_not_printed(self):
        secret = "sk-" + "a" * 24
        self.item("a", "Secret source", source="plan:" + secret)
        lines = self.lines("review")
        self.assertNotIn(secret, "\n".join(lines))
        self.assertIn("== no target  (1 item)", lines)


class Caps(Base):
    def test_at_most_40_groups_and_200_item_lines_are_printed(self):
        for number in range(45):
            self.item("g%02d" % number, "Group %d" % number, about="path:g%02d.py" % number)
        lines = self.lines("review")
        self.assertEqual(40, len([line for line in lines if line.startswith("== ")]))
        self.assertIn("... 5 more groups and 5 more items are not shown; review --group <reference> shows one group", lines)

    def test_at_most_200_item_lines(self):
        for number in range(205):
            self.item("i%03d" % number, "Item %d" % number, about="path:one.py")
        lines = self.lines("review")
        self.assertEqual(200, len([line for line in lines if line.startswith("  [")]))
        self.assertIn("... 0 more groups and 5 more items are not shown; review --group <reference> shows one group", lines)

    def test_review_group_prints_at_most_20_items(self):
        for number in range(25):
            self.item("i%03d" % number, "Item %d" % number, about="path:one.py")
        lines = self.lines("review", "--group", "path:one.py")
        self.assertEqual(20, len([line for line in lines if line.startswith("  [")]))
        self.assertIn("... 5 more items in this group are not shown", lines)


class TouchedByCap(History):
    def test_review_touched_by_prints_at_most_20_items(self):
        for number in range(25):
            self.anchored("i%03d" % number, "Item %d" % number, "path:src/promo.py")
        lines = self.lines("review", "--touched-by", "plan:" + DELTA)
        self.assertEqual(20, len([line for line in lines if line.startswith("  [")]))
        self.assertIn("... 5 more items are not shown", lines)

    def test_the_cap_counts_the_items_with_an_unknown_start_too(self):
        side = self.side_commit()
        for number in range(15):
            self.anchored("k%03d" % number, "Known %d" % number, "path:src/promo.py")
        for number in range(10):
            self.item("u%03d" % number, "Unknown %d" % number, added="2026-09-22", about="path:src/promo.py", anchor=side)
        lines = self.lines("review", "--touched-by", "plan:" + DELTA)
        self.assertEqual(20, len([line for line in lines if line.startswith("  [")]))
        self.assertIn("start unknown, not checked: 10", lines)
        self.assertIn("... 5 more items are not shown", lines)

    def side_commit(self):
        """A commit that is not in the history of HEAD."""
        self.git("checkout", "-q", "-b", "side")
        side = self.commit("Side only", {"side.txt": "s\n"}, when=D(2026, 10, 16))
        self.git("checkout", "-q", "main")
        self.git("branch", "-q", "-D", "side")
        return side

    def check_start_unknown(self, identifier):
        lines = self.lines("review", "--touched-by", "plan:" + DELTA)
        self.assertIn("start unknown, not checked: 1", lines)
        part = lines.index("start unknown, not checked: 1")
        found = [index for index, line in enumerate(lines) if line.startswith("  [%s]" % identifier)]
        self.assertEqual(1, len(found), lines)
        self.assertGreater(found[0], part)   # after the touched items, under the heading of those not checked
        self.assertTrue(any(line.startswith("  [known]") for line in lines[:part]), lines)

    def test_an_item_with_an_off_head_anchor_is_not_listed_as_touched(self):
        side = self.side_commit()
        self.anchored("known", "Known", "path:src/promo.py")
        self.item("off", "Off", added="2026-09-22", about="path:src/promo.py", anchor=side)
        self.check_start_unknown("off")

    def test_an_item_whose_start_is_unknown_from_commit_dates_out_of_order_is_not_listed_as_touched(self):
        self.anchored("known", "Known", "path:src/promo.py")
        self.commit("Backdated", {"src/backdated.py": "back\n"}, when=D(2026, 9, 1))
        self.item("odd", "Odd", added="2026-09-22", about="path:src/promo.py")
        self.check_start_unknown("odd")

    def test_an_item_with_an_off_head_confirmed_commit_is_not_listed_as_touched(self):
        side = self.side_commit()
        self.anchored("known", "Known", "path:src/promo.py")
        self.anchored("off", "Off", "path:src/promo.py", confirmed="2026-12-20 " + side)
        self.check_start_unknown("off")


if __name__ == "__main__":
    unittest.main()
