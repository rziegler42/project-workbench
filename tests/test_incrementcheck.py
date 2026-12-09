"""``increment-check``: a read-only check of one increment's review, run just before its commit.

Plan `2026-12-08-continue-increments-without-the-owner`, increment E. The project, its process module, its `peer-review`
provider and its model bridge are synthetic, as in `test_delegation.py`: the provider prints the report a control file in the
project holds, and only for the argument the control file names. The installer under test knows no kind of review beyond the
report's `kind`; it runs the declared, pinned command, validates what it prints and reads the project's files and HEAD."""

import hashlib
import io
import json
import os
import unittest
import unittest.mock

from tests.support_project import HELPER_PATH, tool
from tests.test_delegation import PLAN, TEXT, Delegated, bridge_module, cli_run
from workbench import __version__, approvalcmd, delegation, reviewrecords, incrementcheck, levels, planapprovals, settings

WORD = "increment" + "-check"
TARGET = PLAN + "#D"
REVIEW = "increment-0123456789abcdef"
OTHER_REVIEW = "increment-fedcba9876543210"
FOLDER = reviewrecords.FOLDER
HEAD_A = "a" * 40
HEAD_B = "b" * 40
A, B = b"print('a')\n", b"print('b')\n"
QUICK = {"bridge": "bridge-one", "model": "model-one", "effort": "low", "options": {"server": "lab"}}

REPORTER = b'''#!/usr/bin/env python3
import json, sys
control = json.load(open("report.json"))
if sys.argv[1:] != control["argv"]:
    sys.stderr.write("asked for %r\\n" % (sys.argv[1:],))
    raise SystemExit(1)
sys.stdout.write(control["stdout"])
'''


def sha(data):
    return hashlib.sha256(data).hexdigest()


def reporter_module(**fields):
    module, files = tool({"converge": {"helper": HELPER_PATH, "arguments": ["convergence", "status"]}}, helper=REPORTER)
    module.update(provides=["peer-review"], convergence={"command": "converge", "argument": "convergence"})
    module.update(fields)
    return module, files


class Base(Delegated):
    """A project on the branch `main` at `HEAD_A`, with two files the last round of the review of `PLAN#D` read."""

    MODULES = dict(Delegated.MODULES, review=reporter_module(), bridge=bridge_module())
    SETTING = False

    def setUp(self):
        Delegated.setUp(self)
        self.git("HEAD", "ref: refs/heads/main\n")
        self.git("refs/heads/main", HEAD_A + "\n")
        self.put("src/a.py", A)
        self.put("src/b.py", B)
        self.report()

    def git(self, rel, data):
        full = os.path.join(self.real, ".git", *rel.split("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as handle:
            handle.write(data.encode() if isinstance(data, str) else data)

    def body(self, **changes):
        found = {"format": 2, "kind": "increment", "converged": True, "document_sha256": sha(TEXT), "rounds_used": 1,
                 "bound": 3, "bridge": "bridge-one", "model": None, "review": REVIEW, "closed": False,
                 "last_requested": dict(QUICK, profile="quick"), "plan": PLAN, "label": "D", "head": HEAD_A,
                 "paths": [{"path": "src/a.py", "sha256": sha(A)}, {"path": "src/b.py", "sha256": sha(B)}]}
        found.update(changes)
        return found

    def report(self, drop=(), **changes):
        found = self.body(**changes)
        for key in drop:
            found.pop(key)
        self.raw(json.dumps(found) + "\n")

    def raw(self, stdout, argv=None):
        self.put("report.json", json.dumps({"argv": argv or ["convergence", TARGET], "stdout": stdout}))

    def check(self, *paths, target=TARGET, head=HEAD_A):
        out, err = io.StringIO(), io.StringIO()
        code = cli_run(self, [WORD, target, "--head", head, "--"] + list(paths or ("src/a.py", "src/b.py")), out, err, None)
        return code, out.getvalue(), err.getvalue()

    def passes(self, *paths, head=HEAD_A):
        code, out, err = self.check(*paths, head=head)
        self.assertEqual((0, ""), (code, err), out)
        self.assertEqual("ok: %s head %s, %d paths\n" % (TARGET, head, len(paths or (1, 2))), out)

    def refused(self, contains, *paths, target=TARGET, head=HEAD_A):
        code, out, err = self.check(*paths, target=target, head=head)
        self.assertEqual((1, ""), (code, out), err)
        self.assertTrue(err.startswith("refused: ") and err.count("\n") == 1, err)
        self.assertIn(contains, err)
        return err

    def listing(self, value, version=4, checkpoints=None):
        self.guarded.write("settings", json.dumps({"checkpoints": checkpoints or {}, "delegate_profiles": value, "floor": [],
                                                  "version": version}).encode())

    def profile_file(self, profiles=None):
        profiles = profiles or {"quick": dict(QUICK)}
        body = {"format": 1, "profiles": profiles, "ladders": {"default": [next(iter(profiles))]}}
        self.guarded.write("review-profiles.json", json.dumps(body).encode())

    def record_approval(self):
        process = approvalcmd.resolve(self.guarded, self.real)
        region = approvalcmd.region(self.guarded, process, PLAN)
        planapprovals.add(self.guarded, self.project_id, planapprovals.Approval(
            PLAN, region.region_hash, process.declaration, process.helper_sha256, self.who.text, "2026-12-08T00:00:00Z",
            __version__, None, planapprovals.TERMINAL))


class Passes(Base):
    def test_a_converged_review_of_the_committed_files_at_the_current_head_passes(self):
        self.passes()

    def test_the_order_of_the_committed_list_does_not_matter(self):
        self.passes("src/b.py", "src/a.py")

    def test_a_path_the_round_read_as_absent_and_still_absent_is_a_deletion_that_passes(self):
        self.report(paths=[{"path": "src/a.py", "sha256": sha(A)}, {"path": "src/gone.py", "sha256": None}])
        self.passes("src/a.py", "src/gone.py")

    def test_the_plan_passes_while_its_approval_holds(self):
        self.record_approval()
        self.passes("src/a.py", "src/b.py", PLAN)

    def test_a_record_file_of_this_review_passes(self):
        for name in ("state.json", "ledger.md", "schema.json", "round-1.json"):
            self.put("%s/%s/%s" % (FOLDER, REVIEW, name), b"{}")
        self.passes("src/a.py", "src/b.py", *("%s/%s/%s" % (FOLDER, REVIEW, name)
                                               for name in ("state.json", "ledger.md", "schema.json", "round-1.json")))

    def test_a_detached_head_is_read(self):
        self.git("HEAD", HEAD_A + "\n")
        self.passes()

    def test_a_branch_only_in_packed_refs_is_read_past_the_header_and_peeled_lines(self):
        os.remove(os.path.join(self.real, ".git", "refs", "heads", "main"))
        self.git("packed-refs", "# pack-refs with: peeled fully-peeled sorted \n%s refs/heads/other\n%s refs/heads/main\n^%s\n"
                 % (HEAD_B, HEAD_A, "c" * 40))
        self.passes()

    def test_a_loose_ref_is_read_before_packed_refs(self):
        self.git("packed-refs", "%s refs/heads/main\n" % HEAD_B)
        self.passes()

    def test_the_level_of_approve_plan_is_not_read(self):
        self.listing(["quick"], checkpoints={"approve-plan": "stop"})
        self.profile_file()
        self.passes()
        self.listing(["quick"], checkpoints={"approve-plan": "delegate"})
        self.passes()

    def test_any_or_no_entry_needs_no_profile_file_and_no_known_request(self):
        self.report(last_requested=None)
        self.listing("any")
        self.passes()
        self.guarded.write("settings", json.dumps({"checkpoints": {}, "floor": [], "version": 1}).encode())
        self.passes()

    def test_a_listed_profile_equal_to_the_request_passes(self):
        self.listing(["quick"])
        self.profile_file()
        self.passes()

    def test_nothing_is_written_in_the_project_or_the_store(self):
        self.record_approval()
        for name in ("state.json", "round-1.json"):
            self.put("%s/%s/%s" % (FOLDER, REVIEW, name), b"{}")
        self.listing(["quick"])
        self.profile_file()
        paths = ("src/a.py", "src/b.py", PLAN, "%s/%s/state.json" % (FOLDER, REVIEW))
        self.check(*paths)  # the store's own files settle on the first open, as they do for any command
        before = snapshot(self.real), snapshot(self.store_root)
        code, out, _ = self.check(*paths)
        self.assertEqual(0, code, out)
        after = snapshot(self.real), snapshot(self.store_root)
        # The process module's synthetic helper logs each call it gets; that is the helper writing, not the check.
        self.assertEqual(drop_log(before), drop_log(after))


def snapshot(top):
    found = {}
    for here, dirs, files in os.walk(top):
        for name in dirs + files:
            full = os.path.join(here, name)
            info = os.lstat(full)
            data = None
            if os.path.isfile(full) and not os.path.islink(full):
                with open(full, "rb") as handle:
                    data = sha(handle.read())
            found[os.path.relpath(full, top)] = (info.st_mode, data)
    return found


def drop_log(pair):
    return tuple({key: value for key, value in side.items() if key != "calls.log"} for side in pair)


class TheReport(Base):
    def test_a_report_of_a_plan_is_refused(self):
        self.raw(json.dumps({"format": 2, "kind": "plan", "converged": True, "document_sha256": sha(TEXT), "rounds_used": 1,
                             "bound": 3, "bridge": "bridge-one", "model": None, "review": "plan-0123456789abcdef",
                             "closed": False, "last_requested": None}) + "\n")
        self.refused("must hold exactly")
        self.report(kind="plan")
        self.refused("is not of an increment")
        self.report(review="plan-0123456789abcdef")
        self.refused("review is not increment-")

    def test_a_review_that_has_not_converged_or_is_past_its_bound_is_refused(self):
        self.report(converged=False, rounds_used=3)
        self.refused("has not converged (3 of 3 rounds)")
        self.report(rounds_used=3, bound=2)
        self.refused("more than its bound of 2")

    def test_a_report_of_another_increment_or_plan_is_refused(self):
        self.report(label="C")
        self.refused("is not of the increment")
        self.report(plan="docs/plans/b.md")
        self.refused("is not of the increment")

    def test_the_provider_is_asked_for_exactly_the_plan_and_the_label(self):
        self.raw(json.dumps(self.body()) + "\n", argv=["convergence", PLAN + "#E"])
        self.refused("convergence command failed")

    def test_a_malformed_report_is_refused(self):
        good = self.body()
        cases = [
            ("not json\n", "not one JSON object"),
            (json.dumps(good), "not one line ending in a newline"),
            (json.dumps(good) + "\n\n", "not one line ending in a newline"),
            (json.dumps(dict(good, extra=1)) + "\n", "must hold exactly"),
            (json.dumps(dict(good, format=1)) + "\n", "format this workbench does not read for an increment"),
            (json.dumps(dict(good, format=True)) + "\n", "format this workbench does not read for an increment"),
            (json.dumps(dict(good, head="A" * 40)) + "\n", "head is not 40"),
            (json.dumps(dict(good, head="a" * 64)) + "\n", "head is not 40"),
            (json.dumps(dict(good, paths=[])) + "\n", "paths must be a list of 1 to 100"),
            (json.dumps(dict(good, paths=[{"path": "x", "sha256": None}] * 101)) + "\n", "paths must be a list of 1 to 100"),
            (json.dumps(dict(good, paths=[{"path": "src/a.py"}])) + "\n", "exactly path and sha256"),
            (json.dumps(dict(good, paths=[{"path": "src/../a.py", "sha256": None}])) + "\n", "passing the path rules"),
            (json.dumps(dict(good, paths=[{"path": "-a.py", "sha256": None}])) + "\n", "passing the path rules"),
            (json.dumps(dict(good, paths=[{"path": "src/a.py", "sha256": "x"}])) + "\n", "sha256 that is not null"),
            (json.dumps(dict(good, paths=[{"path": "src/a.py", "sha256": None}, {"path": "SRC/A.py", "sha256": None}])) + "\n",
             "name one path twice"),
            (json.dumps(dict(good, paths=[{"path": "src/\u00e9.py", "sha256": None}, {"path": "src/e\u0301.py", "sha256": None}]))
             + "\n", "name one path twice"),
            (json.dumps(dict(good, last_requested={"bridge": "bridge-one"})) + "\n", "last_requested"),
            (json.dumps(dict(good, review="increment-XYZ")) + "\n", "review is not increment-"),
        ]
        for stdout, contains in cases:
            with self.subTest(contains=contains, stdout=stdout[:60]):
                self.raw(stdout)
                self.refused(contains)

    def test_a_report_over_the_increment_bound_is_stopped(self):
        self.raw(json.dumps(self.body(model="m" * 70000)) + "\n")
        self.refused("printed more than 65536 bytes")

    def test_the_largest_report_the_engine_can_give_is_read(self):
        many = [{"path": "src/%s/%03d.py" % ("d" * 229, n), "sha256": "0" * 64} for n in range(100)]
        data = (json.dumps(self.body(paths=many, model="m" * 200, plan="docs/plans/" + "p" * 229)) + "\n").encode()
        self.assertLess(len(data), approvalcmd.MAX_INCREMENT_REPORT)
        found = approvalcmd.parse_increment_convergence(data, "docs/plans/" + "p" * 229, "D")
        self.assertEqual(100, len(found.paths))

    def test_a_plan_report_is_still_the_only_kind_delegated_approval_reads(self):
        data = (json.dumps(self.body()) + "\n").encode()
        with self.assertRaises(approvalcmd.ApprovalError) as caught:
            approvalcmd.parse_convergence(data)
        self.assertIn("must hold exactly", str(caught.exception))
        with self.assertRaises(approvalcmd.ApprovalError):
            approvalcmd.parse_convergence((json.dumps(dict(self.body(), kind="increment", review="plan-0123456789abcdef"))
                                           + "\n").encode())


class Heads(Base):
    def test_a_head_that_differs_from_the_rounds_is_refused(self):
        self.refused("reviewed the head %s, not %s" % (HEAD_A, HEAD_B), head=HEAD_B)

    def test_a_head_that_differs_from_the_projects_head_is_refused(self):
        self.report(head=HEAD_B)
        self.refused("the project's HEAD is %s, not the head %s" % (HEAD_A, HEAD_B), head=HEAD_B)

    def test_heads_that_cannot_be_read_are_refused(self):
        cases = [
            ("HEAD", "ref: refs/heads/main", "neither a commit nor a branch"),
            ("HEAD", "A" * 40 + "\n", "neither a commit nor a branch"),
            ("HEAD", "a" * 64 + "\n", "neither a commit nor a branch"),
            ("HEAD", "ref: refs/tags/v1\n", "neither a commit nor a branch"),
            ("HEAD", "ref: refs/heads/.invalid\n", "neither a commit nor a branch"),
            ("HEAD", "ref: refs/heads/a..b\n", "neither a commit nor a branch"),
            ("HEAD", "ref: refs/heads/x.lock\n", "neither a commit nor a branch"),
            ("HEAD", "ref: refs/heads/main\n\n", "neither a commit nor a branch"),
            ("HEAD", b"ref: refs/heads/m\xc3\xa4in\n", "not ASCII"),
            ("refs/heads/main", "ref: refs/heads/other\n", "does not hold one commit"),
            ("refs/heads/main", "a" * 64 + "\n", "does not hold one commit"),
        ]
        for rel, data, contains in cases:
            with self.subTest(rel=rel, data=data):
                self.git("HEAD", "ref: refs/heads/main\n")
                self.git("refs/heads/main", HEAD_A + "\n")
                self.git(rel, data)
                self.refused(contains)

    def test_a_branch_with_no_commit_is_refused(self):
        self.git("HEAD", "ref: refs/heads/unborn\n")
        self.refused("the branch refs/heads/unborn has no commit")
        self.git("packed-refs", "%s refs/heads/main\n" % HEAD_A)
        self.refused("has no commit in .git/packed-refs")

    def test_packed_refs_it_cannot_read_are_refused(self):
        os.remove(os.path.join(self.real, ".git", "refs", "heads", "main"))
        for data, contains in (("%s refs/heads/main\n%s refs/heads/main\n" % (HEAD_A, HEAD_A), "two entries"),
                               ("%s  refs/heads/main\n" % HEAD_A, "a line this check does not read"),
                               ("%s refs/heads/main\n" % ("a" * 64), "a line this check does not read")):
            with self.subTest(data=data):
                self.git("packed-refs", data)
                self.refused(contains)

    def test_a_link_where_head_or_a_ref_is_is_refused(self):
        for rel in ("HEAD", "refs/heads/main"):
            with self.subTest(rel=rel):
                self.git("HEAD", "ref: refs/heads/main\n")
                self.git("refs/heads/main", HEAD_A + "\n")
                full = os.path.join(self.real, ".git", *rel.split("/"))
                self.git("elsewhere", HEAD_A + "\n")
                os.remove(full)
                os.symlink(os.path.join(self.real, ".git", "elsewhere"), full)
                self.refused("cannot be read")

    def test_a_git_that_is_a_file_as_in_a_linked_worktree_is_refused(self):
        import tempfile
        with tempfile.TemporaryDirectory() as top:
            with open(os.path.join(top, ".git"), "w") as handle:
                handle.write("gitdir: /elsewhere/.git/worktrees/x\n")
            with self.assertRaises(incrementcheck.Refused):
                incrementcheck.read_head(top)

    def test_a_git_whose_refs_live_elsewhere_or_in_a_reftable_is_refused(self):
        self.git("commondir", "../other/.git\n")
        self.refused("has commondir")
        os.remove(os.path.join(self.real, ".git", "commondir"))
        os.mkdir(os.path.join(self.real, ".git", "reftable"))
        self.refused("cannot be read")
        os.rmdir(os.path.join(self.real, ".git", "reftable"))
        self.git("reftable", "x")
        self.refused("has reftable")

    def test_reading_the_head_runs_no_git(self):
        import subprocess
        with unittest.mock.patch.object(subprocess, "run", side_effect=AssertionError("ran a program")):
            self.assertEqual(HEAD_A, incrementcheck.read_head(self.real))


class Profiles(Base):
    def test_the_fail_closed_cases_of_the_profile_decision_are_refused(self):
        self.listing(["quick", "gone"])
        self.profile_file()
        self.refused("the listed profile 'gone' is not in review-profiles.json; the owner gives the verdict")
        self.listing(["quick"])
        self.guarded.write("review-profiles.json", b"{")
        self.refused("review-profiles.json")
        self.profile_file({"quick": dict(QUICK, thinking="on")})
        self.refused("review-profiles.json")
        self.profile_file()
        self.report(last_requested=None)
        self.refused("did not record the request of its last round")
        self.report(last_requested=dict(QUICK, profile="quick", effort="high"))
        self.refused("no listed profile asks for what the last round asked")
        self.listing([])
        self.refused("delegate_profiles setting is not valid")

    def test_a_profile_edited_since_the_round_is_refused(self):
        self.listing(["quick"])
        for change in ({"effort": "high"}, {"model": "model-two"}, {"options": {}}, {"options": {"server": "other"}}):
            with self.subTest(change=change):
                self.profile_file({"quick": dict(QUICK, **change)})
                self.refused("no listed profile asks for what the last round asked")

    def test_settings_that_cannot_be_used_are_refused_and_never_read_as_any(self):
        self.report(last_requested=None)
        for data in (b"{", b"", b"[]", b'{"version": 5}', b'{"version": true}'):
            with self.subTest(data=data):
                self.guarded.write("settings", data)
                with unittest.mock.patch.object(settings, "read_profiles", side_effect=AssertionError("looked at profiles")):
                    self.refused("the owner's settings cannot be used")

    def test_the_comparison_is_the_one_delegated_plan_approval_makes(self):
        self.listing(["quick"])
        self.profile_file()
        with unittest.mock.patch.object(delegation, "profile_check", wraps=delegation.profile_check) as compared:
            self.passes()
        self.assertEqual(1, compared.call_count)
        self.assertEqual(incrementcheck.OWNER, compared.call_args[0][4])


class Committed(Base):
    def test_a_path_added_missing_or_changed_since_the_round_is_refused(self):
        self.put("src/c.py", b"c")
        self.refused("src/c.py is not one the last round read", "src/a.py", "src/b.py", "src/c.py")
        self.refused("the last round read src/b.py, and the committed list leaves it out", "src/a.py")
        self.put("src/a.py", b"changed")
        self.refused("src/a.py changed since the last round")
        os.remove(os.path.join(self.real, "src", "a.py"))
        self.refused("src/a.py is absent since the last round")

    def test_a_path_the_round_read_as_absent_that_is_there_now_is_refused(self):
        self.report(paths=[{"path": "src/a.py", "sha256": None}])
        self.refused("src/a.py was added since the last round", "src/a.py")

    def test_a_link_a_path_outside_the_project_or_under_git_is_refused(self):
        os.symlink(os.path.join(self.real, "src", "b.py"), os.path.join(self.real, "src", "link.py"))
        self.report(paths=[{"path": "src/link.py", "sha256": sha(B)}])
        self.refused("cannot be read", "src/link.py")
        for path in ("../outside.py", "/etc/passwd", ".git/config", "src/.GIT/x", "src//a.py", "-a.py", "src/./a.py"):
            with self.subTest(path=path):
                self.refused("committed path", path)

    def test_a_path_named_twice_in_any_case_is_refused(self):
        self.refused("names src/a.py twice", "src/a.py", "src/b.py", "src/a.py")
        self.refused("twice", "src/a.py", "src/b.py", "SRC/A.py")

    def test_a_committed_list_that_is_too_long_is_refused(self):
        self.refused("1 to 256 paths", *("f%d" % n for n in range(257)))

    def test_the_plan_is_refused_when_its_approval_does_not_hold(self):
        self.refused("its approval does not hold now", "src/a.py", "src/b.py", PLAN)
        self.record_approval()
        self.put(PLAN, TEXT.replace(b"Do it", b"Do more"))
        self.refused("its approval does not hold now", "src/a.py", "src/b.py", PLAN)

    def test_another_plan_is_refused(self):
        self.put("docs/plans/b.md", TEXT)
        self.refused("docs/plans/b.md is not one the last round read", "src/a.py", "src/b.py", "docs/plans/b.md")

    def test_a_record_of_another_review_or_not_in_the_engines_spelling_is_refused(self):
        for path in ("%s/%s/state.json" % (FOLDER, OTHER_REVIEW), "%s/%s/notes.md" % (FOLDER, REVIEW),
                     "%s/%s/sub/state.json" % (FOLDER, REVIEW), ".workbench/other/%s/state.json" % REVIEW):
            with self.subTest(path=path):
                self.put(path, b"{}")
                self.refused("is not one the last round read", "src/a.py", "src/b.py", path)

    def test_a_project_that_cannot_be_read_gives_a_refusal_not_a_traceback(self):
        review = approvalcmd.parse_increment_convergence((json.dumps(self.body()) + "\n").encode(), PLAN, "D")
        with self.assertRaises(incrementcheck.Refused) as caught:
            incrementcheck.check_committed(self.guarded, self.real, os.path.join(self.real, "missing"), review, ["src/a.py"])
        self.assertIn("the project cannot be read", str(caught.exception))

    def test_a_record_of_this_review_that_is_not_there_is_refused(self):
        self.refused("is not there", "src/a.py", "src/b.py", "%s/%s/state.json" % (FOLDER, REVIEW))


class Usage(Base):
    def test_a_command_of_another_shape_is_a_usage_error(self):
        for tokens in ([], [TARGET], [TARGET, "--head", HEAD_A, "--"], [TARGET, "--head", HEAD_A, "src/a.py", "x"],
                       [TARGET, "--head", "abc", "--", "src/a.py"], [PLAN, "--head", HEAD_A, "--", "src/a.py"],
                       [PLAN + "#", "--head", HEAD_A, "--", "src/a.py"], [PLAN + "#D E", "--head", HEAD_A, "--", "x"],
                       ["-x#D", "--head", HEAD_A, "--", "x"], [TARGET, "--commit", HEAD_A, "--", "x"]):
            with self.subTest(tokens=tokens):
                out, err = io.StringIO(), io.StringIO()
                code = cli_run(self, [WORD] + tokens, out, err, None)
                self.assertEqual((2, "", incrementcheck.USAGE), (code, out.getvalue(), err.getvalue()))


class TheKey(unittest.TestCase):
    def test_it_is_an_agent_safe_key_that_reads_and_defaults_to_none(self):
        key = levels.registry()["wb " + WORD]
        self.assertEqual((levels.AGENT_SAFE_KIND, levels.READS, (levels.BLOCK, levels.NONE), levels.NONE, True),
                         (key.kind, key.klass, key.offers, key.default, key.agent))
        self.assertIn(WORD, levels.AGENT_SAFE)


if __name__ == "__main__":
    unittest.main()
