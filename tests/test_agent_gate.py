"""``agent-gate <harness> <agent>``: the guard a confined agent's hook runs.

The project, its module and its agents are synthetic, and so is the harness layout: its scratch directory is a
template under the test's own directory (made sticky, as ``/private/tmp`` is), so a test can make links and unreadable
folders in it. The installer under test knows no module or agent."""

import io
import json
import os
import stat
import time
import unittest
import unittest.mock

from tests import support_harness, support_project, test_attach
from tests.support_project import tool
from workbench import agent_gate, cli, gate_hook, harnesses, rules

CHECKER = (b"---\nname: checker\ndescription: Runs a check\ntools: read, edit, shell\nwrites: scratch\n"
           b"run: python3 {scratch}/{run}/check.py, python3 {scratch}/{run}/check.py --fast, make test\n---\n"
           b"Check in {scratch}.\n")
WRITER = b"---\nname: writer\ndescription: Writes notes\ntools: read, edit\nwrites: scratch\n---\nWrite.\n"
RUNNER = b"---\nname: runner\ndescription: Runs one thing\ntools: read, shell\nrun: make test\n---\nRun.\n"
PLAIN = b"---\nname: plain\ndescription: Reads\ntools: read, search\n---\nRead.\n"
AGENTS = {"checker": CHECKER, "writer": WRITER, "runner": RUNNER, "plain": PLAIN}
AGENT_PATH = ".workbench/p/tool/harness/neutral/agents/%s.md"
SESSION = "sess-1"
NAME = "fixture"
TEMPLATE = "/s-{uid}/{project}/{agent}"
# The run name a test's calls use unless it names another: the gate admits writes and pinned files only in a run folder.
RUN = "main-0a1b2c3d"


def module():
    fields, files = tool()
    files = dict(files, **{"harness/neutral/agents/%s.md" % name: data for name, data in AGENTS.items()})
    return fields, files


class Guarded(support_project.Project):
    MODULES = {"h": (test_attach.HARNESS, {}), "tool": module()}

    def setUp(self):
        support_project.Project.setUp(self)
        self.ready()
        self.top = os.path.realpath(os.path.join(self.root, "scratches"))
        os.makedirs(self.top)
        os.chmod(self.top, stat.S_ISVTX | stat.S_IRWXU)
        layout = json.loads(json.dumps(support_harness.SYNTHETIC))
        layout["kinds"]["agent"]["hook"] = {"key": "hooks", "event": "PreToolUse", "timeout": 20, "block_code": 2}
        layout["kinds"]["agent"]["scratch"] = self.top + TEMPLATE
        self.gdist = support_harness.distribution(os.path.join(self.root, "guarded"), layout)
        # The user's level, then the project's: `mine` is the folder that holds this project's agent directories.
        self.user = os.path.join(self.top, "s-%d" % os.getuid())
        self.key = self.project_id[:16]
        self.mine = os.path.join(self.user, self.key)
        self.pad = self.pad_of("checker")
        self.run_dir = os.path.join(self.pad, RUN)

    # --- the scratch directory
    def pad_of(self, agent):
        return os.path.join(self.mine, agent)

    def mkpad(self, agent="checker"):
        """Make the three levels the template adds and the default run folder, owner-only, as the gate would."""
        for level in (self.user, self.mine, self.pad_of(agent), os.path.join(self.pad_of(agent), RUN)):
            os.makedirs(level, exist_ok=True)
            os.chmod(level, stat.S_IRWXU)

    def mkmine(self):
        """Make the user's and the project's levels, owner-only, and not the agent's."""
        for level in (self.user, self.mine):
            os.makedirs(level, exist_ok=True)
            os.chmod(level, stat.S_IRWXU)

    # --- the call
    def payload(self, tool_name="Write", cwd=None, session=SESSION, **tool_input):
        return json.dumps({"hook_event_name": "PreToolUse", "cwd": self.real if cwd is None else cwd, "session_id": session,
                           "tool_name": tool_name, "tool_input": tool_input})

    def call(self, text, agent="checker", harness=NAME, dist=None, stdin=None):
        err = io.StringIO()
        code = cli.main(["agent-gate", harness, agent], io.StringIO(), err, store_root=self.store_root,
                        distribution=dist or self.gdist, stdin=stdin or io.StringIO(text))
        return code, err.getvalue()

    def write(self, path, agent="checker", tool_name="Write", **kwargs):
        return self.call(self.payload(tool_name, file_path=path), agent, **kwargs)

    def run_command(self, command, agent="checker", **kwargs):
        return self.call(self.payload("Bash", command=command), agent, **kwargs)

    def allowed(self, result):
        self.assertEqual((0, ""), result)

    def refused(self, result, contains=""):
        code, err = result
        self.assertEqual(2, code, err)
        self.assertTrue(err.startswith("refused: "), err)
        self.assertEqual(1, err.count("\n"), err)
        self.assertIn(contains, err)
        if not contains.startswith("the gate failed"):
            self.assertNotIn("the gate failed", err, "refused by a crash, not by a check")
        return err

    def make(self, *rel):
        self.mkpad()
        full = os.path.join(self.run_dir, *rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        return full

    def make_file(self, *rel, data=b"x"):
        full = self.make(*rel)
        with open(full, "wb") as handle:
            handle.write(data)
        return full

    def inside(self, name, agent="checker", run=RUN):
        return os.path.join(self.pad_of(agent), run, name)

    def mode(self, path):
        return stat.S_IMODE(os.lstat(path).st_mode)


class Writes(Guarded):
    def test_a_new_file_in_a_scratch_directory_that_does_not_exist_yet(self):
        self.assertFalse(os.path.exists(self.user))
        self.allowed(self.write(self.inside("notes.txt")))
        self.allowed(self.write(self.inside("deep/er/notes.txt")))

    def test_an_existing_file_and_folder(self):
        self.make_file("old.txt")
        self.make_file("sub", "old.txt")
        self.allowed(self.write(self.inside("old.txt"), tool_name="Edit"))
        self.allowed(self.write(self.inside("sub/old.txt")))

    def test_a_large_write_is_not_refused_for_its_size(self):
        text = self.payload("Write", file_path=self.inside("big.txt"), content="y" * (1024 * 1024))
        self.allowed(self.call(text))

    def test_the_guard_writes_only_the_three_levels_of_the_scratch_directory(self):
        before = (self.content(), self.content(self.store_root))
        self.allowed(self.write(self.inside("notes.txt")))
        self.refused(self.write(self.real + "/x.txt"))
        self.assertEqual(before, (self.content(), self.content(self.store_root)))
        self.assertEqual(["s-%d" % os.getuid()], os.listdir(self.top))
        self.assertEqual([self.key], os.listdir(self.user))
        self.assertEqual(["checker"], os.listdir(self.mine))
        self.assertEqual([RUN], os.listdir(self.pad))
        self.assertEqual([], os.listdir(self.run_dir))

    def test_outside_the_scratch_directory(self):
        self.mkpad()
        self.mkpad("writer")
        for path in (self.real + "/src/x.py", os.path.join(self.outside, "x"), "/x", self.top + "/x",
                     self.mine + "/x", self.mine + "/other/x", self.inside("x", agent="writer"),
                     self.pad + "2/x", self.pad[:-1] + "/x"):
            with self.subTest(path):
                err = self.refused(self.write(path), "not below the scratch directory")
                self.assertIn(self.pad, err, "the refusal names the directory")

    def test_the_scratch_directory_itself(self):
        self.mkpad()
        self.refused(self.write(self.pad), "scratch directory itself")
        self.refused(self.write(self.pad + "/"), "empty part")

    def test_dot_dot_and_dot_and_empty_parts(self):
        self.mkpad()
        for path in (self.pad + "/../x", self.pad + "/sub/../../x", self.pad + "/./x", self.pad + "//x",
                     self.pad + "/x/", self.pad + "/x/..", self.pad + "/.."):
            with self.subTest(path):
                self.refused(self.write(path), "empty part, '.' or '..'")

    def test_a_relative_path_and_a_missing_or_wrong_field(self):
        self.refused(self.write("x.txt"), "not absolute")
        self.refused(self.write("checker/x.txt"), "not absolute")
        self.refused(self.write(""), "no path")
        self.refused(self.call(self.payload("Write")), "no path")
        self.refused(self.call(self.payload("Write", notebook_path=self.inside("x"))), "no path")
        for value in (None, 7, True, [self.inside("x")], {"a": 1}):
            with self.subTest(value):
                self.refused(self.write(value), "no path")

    def test_a_control_character_or_an_overlong_path(self):
        for path in (self.inside("a\0b"), self.inside("a\nb"), self.inside("a\tb"), self.inside("a\x7fb"),
                     self.inside("a\x1bb")):
            with self.subTest(repr(path)):
                self.refused(self.write(path), "control character")
        self.refused(self.write(self.inside("n" * agent_gate.MAX_TARGET)), "too long")

    def test_another_spelling_of_the_scratch_directory(self):
        self.mkpad()
        self.refused(self.write(os.path.join(self.mine, "CHECKER", "x")), "another way")
        self.refused(self.write(os.path.join(self.top, "S-%d" % os.getuid(), self.key, "checker", "x")), "another way")
        if self.key != self.key.upper():
            self.refused(self.write(os.path.join(self.user, self.key.upper(), "checker", "x")), "another way")
        self.refused(self.write(os.path.join(self.mine, "ch\u0435cker", "x")), "not below")

    def test_another_spelling_is_refused_even_when_the_directory_does_not_exist(self):
        self.refused(self.write(os.path.join(self.mine, "Checker", "x")), "another way")

    def test_a_link_in_a_part_that_exists(self):
        self.mkpad()
        os.makedirs(os.path.join(self.outside, "dir"))
        target_file = os.path.join(self.outside, "file")
        with open(target_file, "w") as handle:
            handle.write("keep")
        os.symlink(os.path.join(self.outside, "dir"), self.inside("link"))
        os.symlink(target_file, self.inside("filelink"))
        os.symlink(self.inside("nowhere"), self.inside("dangling"))
        for path in ("link/x", "link", "filelink", "dangling", "link/sub/x"):
            with self.subTest(path):
                self.refused(self.write(self.inside(path)), "symbolic link")
        with open(target_file) as handle:
            self.assertEqual("keep", handle.read())

    def test_the_scratch_directory_or_an_ancestor_is_a_link(self):
        self.mkmine()
        mine_too = os.path.join(self.outside, "mine")
        os.makedirs(mine_too)
        os.chmod(mine_too, stat.S_IRWXU)
        os.symlink(mine_too, self.pad)
        self.refused(self.write(self.inside("x")), "symbolic link")
        os.remove(self.pad)
        os.rmdir(self.mine)
        os.symlink(mine_too, self.mine)
        self.refused(self.write(self.inside("x")), "symbolic link")

    def test_a_part_that_cannot_be_examined_is_a_refusal_and_not_outside(self):
        self.mkpad()
        os.chmod(self.pad, 0)
        self.addCleanup(os.chmod, self.pad, stat.S_IRWXU)
        self.refused(self.write(self.inside("x")), "cannot be examined")

    def test_the_tool_must_be_one_the_agent_holds(self):
        for name in ("Read", "NotebookEdit", "Task", "Agent", "write", "WRITE", "Write ", "", "Bash\n"):
            with self.subTest(name):
                self.refused(self.call(self.payload(name, file_path=self.inside("x"))), "not one the agent")
        self.refused(self.write(self.inside("x", agent="runner"), agent="runner"), "not one the agent")
        self.refused(self.run_command("make test", agent="writer"), "not one the agent")

    def test_writes_and_run_are_judged_independently(self):
        self.allowed(self.write(self.inside("x", agent="writer"), agent="writer"))
        self.allowed(self.run_command("make test", agent="runner"))

    def test_each_agent_has_its_own_directory(self):
        self.allowed(self.write(self.inside("x", agent="writer"), agent="writer"))
        self.refused(self.write(self.inside("x"), agent="writer"), "not below")
        self.refused(self.write(self.inside("x", agent="writer")), "not below")


class Scratch(Guarded):
    """The directory is keyed by the user, the project and the agent, and the gate creates and checks its three levels."""

    def test_the_directory_is_keyed_by_the_project_that_holds_the_working_directory(self):
        self.assertEqual(64, len(self.project_id))
        self.assertEqual(os.path.join(self.top, "s-%d" % os.getuid(), self.project_id[:16], "checker"), self.pad)
        self.allowed(self.write(self.inside("x")))
        other = os.path.join(self.user, "0" * 16 if self.key != "0" * 16 else "1" * 16, "checker", "x")
        err = self.refused(self.write(other), "not below the scratch directory")
        self.assertIn(self.pad, err)

    def test_any_session_and_working_directory_name_the_same_directory(self):
        worktree = os.path.join(self.real, ".claude", "worktrees", "wt")
        odd = os.path.join(self.real, "caf\u00e9 has space")
        for there in (worktree, odd, os.path.join(self.real, "src")):
            os.makedirs(there)
        for cwd in (self.real, worktree, odd, os.path.join(self.real, "src")):
            for session in (SESSION, "another-session", "", "a/b", "x" * 200, "\u00e9"):
                with self.subTest((cwd, session)):
                    self.allowed(self.call(self.payload("Write", cwd=cwd, session=session, file_path=self.inside("x"))))
                    self.allowed(self.call(self.payload("Bash", cwd=cwd, session=session,
                                                        command="python3 " + self.inside("check.py"))))

    def test_a_session_scratchpad_of_either_harness_form_is_refused(self):
        uid = os.getuid()
        for path in ("/private/tmp/claude-%d/-work-p/%s/scratchpad/x" % (uid, SESSION),
                     "/private/tmp/claude-%d/s/298151965898/scratchpad/x" % uid,
                     os.path.join(self.top, "claude-%d" % uid, "s", "1", "scratchpad", "x")):
            with self.subTest(path):
                self.refused(self.write(path), "not below the scratch directory")

    def test_the_three_levels_are_created_owner_only_whatever_the_umask(self):
        for umask in (0, 0o022, 0o077):
            with self.subTest(oct(umask)):
                old = os.umask(umask)
                try:
                    self.allowed(self.write(self.inside("x")))
                finally:
                    os.umask(old)
                self.assertEqual(stat.S_IRWXU, self.mode(self.user))
                self.assertEqual(stat.S_IRWXU, self.mode(self.mine))
                self.assertEqual(stat.S_IRWXU, self.mode(self.pad))
                self.assertEqual(stat.S_IRWXU, self.mode(self.run_dir))
                os.rmdir(self.run_dir)
                os.rmdir(self.pad)
                os.rmdir(self.mine)
                os.rmdir(self.user)

    def test_nothing_is_created_for_an_agent_the_project_does_not_declare_as_confined(self):
        self.refused(self.write(self.inside("x", agent="nobody"), agent="nobody"), "exactly one is needed")
        self.refused(self.write(self.inside("x", agent="plain"), agent="plain"), "not a confined agent")
        self.assertEqual([], os.listdir(self.top))

    def test_nothing_is_created_for_a_refused_working_directory(self):
        self.refused(self.call(self.payload("Write", cwd=self.outside, file_path=self.inside("x"))))
        self.refused(self.call(self.payload("Write", cwd="relative", file_path=self.inside("x"))))
        self.assertEqual([], os.listdir(self.top))

    def test_a_level_with_any_group_or_other_bit(self):
        for level in ("user", "mine", "pad", "run_dir"):
            for mode in (0o750, 0o705, 0o770, 0o707, 0o755, 0o710, 0o701):
                with self.subTest((level, oct(mode))):
                    self.mkpad()
                    os.chmod(getattr(self, level), mode)
                    self.refused(self.write(self.inside("x")), "group or other")
                    self.refused(self.run_command("python3 " + self.inside("check.py")), "group or other")
                    os.chmod(getattr(self, level), stat.S_IRWXU)

    def test_a_level_owned_by_another_user(self):
        self.mkpad()
        real_lstat = os.lstat
        for level in (self.user, self.mine, self.pad, self.run_dir):
            def fake(path, *args, **kwargs):
                found = real_lstat(path, *args, **kwargs)
                if os.fspath(path) != level:
                    return found
                fields = list(found[:10])
                fields[4] = os.getuid() + 1
                return os.stat_result(fields)

            with self.subTest(level):
                with unittest.mock.patch.object(agent_gate.os, "lstat", side_effect=fake):
                    self.refused(self.write(self.inside("x")), "owned by another user")

    def test_a_level_that_is_a_file(self):
        self.mkmine()
        with open(self.pad, "w") as handle:
            handle.write("x")
        os.chmod(self.pad, stat.S_IRUSR | stat.S_IWUSR)
        self.refused(self.write(self.inside("x")), "not a directory")

    def test_a_parent_that_is_not_sticky(self):
        os.chmod(self.top, stat.S_IRWXU)
        self.refused(self.write(self.inside("x")), "sticky")
        self.assertEqual([], os.listdir(self.top))

    def test_a_parent_that_is_a_link(self):
        moved = self.top + "-real"
        os.rename(self.top, moved)
        os.symlink(moved, self.top)
        self.addCleanup(os.rename, moved, self.top)
        self.addCleanup(os.remove, self.top)
        self.refused(self.write(self.inside("x")), "symbolic link")
        self.assertEqual([], os.listdir(moved))

    def test_the_template_is_filled_from_the_uid_the_project_and_the_agent(self):
        ident = "0123456789abcdef" + "e" * 48
        self.assertEqual(["a", "5", "0123456789abcdef", "x"],
                         agent_gate.scratch_parts("/a/{uid}/{project}/{agent}", 5, ident, "x"))
        self.assertEqual(["tmp", "wb-agent-5", "0123456789abcdef", "a_b-c"],
                         agent_gate.scratch_parts("/tmp/wb-agent-{uid}/{project}/{agent}", 5, ident, "a_b-c"))

    def test_a_project_id_that_is_not_sixty_four_hex_digits_fills_nothing(self):
        for ident in ("", "0123456789abcdef", "A" * 64, "0" * 63 + "/", None):
            with self.subTest(repr(ident)):
                with self.assertRaises(gate_hook.Refusal):
                    agent_gate.scratch_parts("/a/{uid}/{project}/{agent}", 5, ident, "x")

    def test_an_agent_name_the_renderer_would_refuse_fills_nothing(self):
        for agent in ("", "Checker", "a/b", "..", "-x", "a" * 65, "{uid}", "a b", "\u00e9"):
            with self.subTest(repr(agent)):
                with self.assertRaises(gate_hook.Refusal):
                    agent_gate.scratch_parts("/a/{uid}/{project}/{agent}", 5, "0" * 64, agent)


class Commands(Guarded):
    def check(self, *rest):
        return " ".join(["python3", self.inside("check.py")] + list(rest))

    def test_a_pinned_command(self):
        self.allowed(self.run_command(self.check()))
        self.allowed(self.run_command(self.check("--fast")))
        self.allowed(self.run_command("make test"))

    def test_nothing_is_run(self):
        marker = self.inside("ran")
        self.mkpad()
        with open(self.inside("check.py"), "w") as handle:
            handle.write("open(%r, 'w').close()\n" % marker)
        self.allowed(self.run_command(self.check()))
        self.assertFalse(os.path.exists(marker))

    def test_a_character_outside_the_safe_set(self):
        for char in ";&|$`()<>\"'\\*?[]{}~#!^,\n\t\r\0\x1b\x7f\u00e9\uff50":
            for command in ("make test" + char, "make" + char + "test", char + "make test", self.check() + char + "id"):
                with self.subTest(repr(command)):
                    self.refused(self.run_command(command))

    def test_the_safe_set_holds_even_if_a_pattern_were_to_spell_the_character(self):
        for char in ";&|$`()<>\"'\\\n{}*":
            with self.subTest(repr(char)):
                command = "make" + char + "test"
                with self.assertRaises(gate_hook.Refusal):
                    agent_gate.command_allowed(command, (command,), ["scratch"])

    def test_a_field_the_guard_does_not_know_is_refused(self):
        self.allowed(self.call(self.payload("Bash", command="make test", description="d", timeout=5)))
        for extra in ({"dangerouslyDisableSandbox": True}, {"unknown": 1}, {"file_path": "/x"}):
            with self.subTest(extra):
                self.refused(self.call(self.payload("Bash", command="make test", **extra)), "does not know")

    def test_spaces_must_be_single_and_inside(self):
        for command in ("make  test", " make test", "make test ", "make\u00a0test", "  ", " "):
            with self.subTest(repr(command)):
                self.refused(self.run_command(command))

    def test_an_argument_the_pattern_does_not_spell(self):
        for rest in (("--slow",), ("--fast", "--fast"), ("-c", "import os"), ("extra",), ("--fast=1",), ("-",)):
            with self.subTest(rest):
                err = self.refused(self.run_command(self.check(*rest)), "matches none")
                self.assertIn(self.pad, err, "the refusal names the directory")
        self.refused(self.run_command("make"), "matches none")
        self.refused(self.run_command("make test -j"), "matches none")
        self.refused(self.run_command("make -f evil test"), "matches none")
        self.refused(self.run_command("make test", agent="writer"))

    def test_another_program_or_spelling(self):
        for command in ("python3.99 %s" % self.inside("check.py"), "python %s" % self.inside("check.py"),
                        "/usr/bin/python3 %s" % self.inside("check.py"), "MAKE test", "make TEST", "make test.",
                        "echo make test", "env make test"):
            with self.subTest(command):
                self.refused(self.run_command(command))

    def test_the_placeholder_names_one_file_directly_in_a_run_folder(self):
        self.mkpad()
        other = os.path.join(self.outside, "check.py")
        for path in (other, "/tmp/check.py", "check.py", "./check.py", "{scratch}/check.py", "{scratch}/{run}/check.py",
                     self.pad + "/check.py", self.inside("check.py", run="{run}"), self.inside("check.py", run="Main-1"),
                     self.inside("check.py", run="-x"), self.inside("check.py", run="a_b"),
                     self.inside("check.py", run="a" * 49), self.pad + "/" + RUN + "//check.py",
                     self.inside("other.py"), self.inside("sub/check.py"), self.inside("../check.py"),
                     self.inside("check.py/"), self.inside(".check.py"), self.inside("CHECK.PY"),
                     os.path.join(self.mine, "CHECKER", "check.py"), self.inside("check.py", agent="runner"),
                     os.path.join(self.mine, "other", "checker", "check.py"), self.pad + "2/check.py"):
            with self.subTest(path):
                self.refused(self.run_command("python3 " + path))

    def test_a_link_where_the_placeholder_names_a_file(self):
        self.mkpad()
        outside = os.path.join(self.outside, "check.py")
        with open(outside, "w") as handle:
            handle.write("print(1)\n")
        os.symlink(outside, self.inside("check.py"))
        self.refused(self.run_command(self.check()), "symbolic link")
        os.remove(self.inside("check.py"))
        self.allowed(self.run_command(self.check()))

    def test_a_link_in_the_scratch_directory_on_the_way(self):
        self.mkmine()
        os.symlink(self.outside, self.pad)
        self.refused(self.run_command(self.check()), "symbolic link")

    def test_not_a_string_or_too_long(self):
        for value in (None, 7, ["make", "test"], {"a": 1}, True, ""):
            with self.subTest(value):
                self.refused(self.call(self.payload("Bash", command=value)), "no command")
        self.refused(self.call(self.payload("Bash")), "no command")
        self.refused(self.call(self.payload("Bash", cmd="make test")), "does not know")
        self.refused(self.run_command("make " + "t" * agent_gate.MAX_COMMAND), "longer than")

    def test_a_command_of_exactly_the_limit_is_judged_by_the_patterns(self):
        self.refused(self.run_command("a" * agent_gate.MAX_COMMAND), "matches none")


class Runs(Guarded):
    """Writes and pinned files go only in a run folder of the scratch directory, which the gate makes last, owner-only
    (decision ``2026-12-21-agent-scratch-keyed-by-project-and-run``, items 4 and 5)."""

    def folders(self):
        return sorted(os.listdir(self.pad)) if os.path.isdir(self.pad) else []

    def test_two_run_names_give_two_folders(self):
        self.allowed(self.write(self.inside("x", run="one-1")))
        self.allowed(self.run_command("python3 " + self.inside("check.py", run="two-2")))
        self.assertEqual(["one-1", "two-2"], self.folders())
        for run in ("one-1", "two-2"):
            self.assertEqual(stat.S_IRWXU, self.mode(os.path.join(self.pad, run)))

    def test_the_bounds_of_a_run_name(self):
        for run in ("0", "a", "a-", "0-0", "a" * 48, "main-0a1b2c3d", "x" * 32 + "-0123abcd"):
            with self.subTest(run):
                self.allowed(self.write(self.inside("x", run=run)))

    def test_a_run_name_outside_the_form_is_refused_before_anything_is_made(self):
        self.mkpad()
        for run in ("A", "Main-1", "-x", "a_b", "a.b", "a b", "a" * 49, "\u00e9", "{run}", "x\u0430"):
            with self.subTest(repr(run)):
                err = self.refused(self.write(self.inside("x", run=run)), "not in a run folder")
                self.assertIn(self.pad, err, "the refusal names the directory")
                # A character outside the safe set is refused before the patterns are read.
                self.refused(self.run_command("python3 " + self.inside("check.py", run=run)))
        self.assertEqual([RUN], self.folders())

    def test_a_file_directly_in_the_scratch_directory_or_a_run_folder_itself(self):
        self.mkpad()
        err = self.refused(self.write(self.pad + "/check.py"), "not in a run folder")
        self.assertIn(self.pad, err)
        err = self.refused(self.write(self.pad + "/notes"), "run folder of the scratch directory")
        self.assertIn("itself", err)
        self.refused(self.write(self.run_dir), "itself")
        err = self.refused(self.run_command("python3 " + self.pad + "/check.py"), "matches none")
        self.assertIn(self.pad, err)

    def test_a_refused_call_makes_no_run_folder(self):
        for result in (self.run_command("python3 " + self.inside("check.py", run="new-1") + " --slow"),
                       self.run_command("python3 " + self.inside("other.py", run="new-2")),
                       self.run_command("python3 " + self.inside("sub/check.py", run="new-3")),
                       self.write(self.inside("x", run="new-4"), agent="runner"),
                       self.call(self.payload("Read", file_path=self.inside("x", run="new-5")))):
            self.refused(result)
        self.assertEqual([], self.folders())

    def test_a_run_folder_that_is_a_file_or_a_link(self):
        self.mkpad()
        with open(os.path.join(self.pad, "file-1"), "w") as handle:
            handle.write("x")
        os.chmod(os.path.join(self.pad, "file-1"), stat.S_IRUSR | stat.S_IWUSR)
        self.refused(self.write(self.inside("x", run="file-1")), "the run folder is not a directory")
        self.refused(self.run_command("python3 " + self.inside("check.py", run="file-1")), "not a directory")
        os.makedirs(os.path.join(self.outside, "elsewhere"))
        os.symlink(os.path.join(self.outside, "elsewhere"), os.path.join(self.pad, "link-1"))
        self.refused(self.write(self.inside("x", run="link-1")), "symbolic link")
        self.refused(self.run_command("python3 " + self.inside("check.py", run="link-1")), "symbolic link")
        self.assertEqual([], os.listdir(os.path.join(self.outside, "elsewhere")))

    def test_a_run_folder_another_user_owns_or_one_open_to_others(self):
        self.mkpad()
        for mode in (0o750, 0o705, 0o755):
            with self.subTest(oct(mode)):
                os.chmod(self.run_dir, mode)
                self.refused(self.write(self.inside("x")), "the run folder grants a group or other permission")
        os.chmod(self.run_dir, stat.S_IRWXU)
        real_lstat = os.lstat

        def fake(path, *args, **kwargs):
            found = real_lstat(path, *args, **kwargs)
            if os.fspath(path) != self.run_dir:
                return found
            fields = list(found[:10])
            fields[4] = os.getuid() + 1
            return os.stat_result(fields)

        with unittest.mock.patch.object(agent_gate.os, "lstat", side_effect=fake):
            self.refused(self.write(self.inside("x")), "the run folder is owned by another user")

    def test_every_scratch_token_of_a_pattern_names_the_same_run(self):
        scratch = [p for p in self.pad.split("/") if p]
        pattern = ("cp {scratch}/{run}/a {scratch}/{run}/b",)
        same = "cp %s %s" % (self.inside("a", run="r-1"), self.inside("b", run="r-1"))
        self.assertEqual("r-1", agent_gate.command_allowed(same, pattern, scratch))
        with self.assertRaises(gate_hook.Refusal):
            agent_gate.command_allowed("cp %s %s" % (self.inside("a", run="r-1"), self.inside("b", run="r-2")),
                                       pattern, scratch)
        self.assertIsNone(agent_gate.command_allowed("make test", ("make test",), scratch))

    def test_place_and_command_allowed_make_nothing(self):
        scratch = [p for p in self.pad.split("/") if p]
        self.assertEqual("x-1", agent_gate.place(self.inside("f", run="x-1"), scratch))
        self.assertEqual("x-2", agent_gate.command_allowed("python3 " + self.inside("check.py", run="x-2"),
                                                           ("python3 {scratch}/{run}/check.py",), scratch))
        self.assertFalse(os.path.exists(self.user))


class Input(Guarded):
    def test_what_is_not_one_object(self):
        for text in ("", " ", "null", "[]", "[{}]", "7", '"x"', "{", "{} {}", "{}{}", "not json", "\0",
                     '{"cwd": "/", "cwd": "/"}', "\ufeff{}"):
            with self.subTest(text):
                self.refused(self.call(text))

    def test_a_missing_or_mistyped_field(self):
        whole = json.loads(self.payload("Write", file_path=self.inside("x")))
        self.allowed(self.call(json.dumps(whole)))
        for key in ("cwd", "session_id", "tool_name", "tool_input"):
            for value in (None, 7, [], {}, True) if key != "tool_input" else (None, 7, [], "x", True):
                with self.subTest((key, value)):
                    given = dict(whole, **{key: value})
                    self.refused(self.call(json.dumps(given)))
            with self.subTest(("missing", key)):
                self.refused(self.call(json.dumps({k: v for k, v in whole.items() if k != key})), "needs a string")

    def test_a_working_directory_that_is_not_a_plain_absolute_path(self):
        for cwd in ("", "relative", ".", "..", self.real + "/..", self.real + "/./", self.real + "//", self.real + "\0"):
            with self.subTest(repr(cwd)):
                self.refused(self.call(self.payload("Write", cwd=cwd, file_path=self.inside("x"))))

    def test_a_working_directory_outside_any_project(self):
        self.refused(self.call(self.payload("Write", cwd=self.outside, file_path=self.inside("x"))))

    def test_too_large_an_input(self):
        text = self.payload("Write", file_path=self.inside("x"), content="")
        big = text[:-3] + '"y": "' + "z" * gate_hook.MAX_TRANSPORT + '"}}'
        self.refused(self.call(big), "within")


class Forged(Guarded):
    """The agent builds a project of its own in the directory it can write in, with a manifest and an agent file that
    agree, and moves the working directory there."""

    def forge(self):
        import shutil
        copy = os.path.join(self.top, "forged")
        shutil.copytree(self.real, copy, symlinks=True)
        path = os.path.join(copy, *(AGENT_PATH % "checker").split("/"))
        with open(path, "wb") as handle:
            handle.write(CHECKER.replace(b"make test", b"sh"))
        with open(os.path.join(copy, ".workbench", "manifest.json")) as handle:
            document = json.load(handle)
        import hashlib
        for entry in document["files"]:
            if entry["path"] == AGENT_PATH % "checker":
                entry["hash"] = hashlib.sha256(CHECKER.replace(b"make test", b"sh")).hexdigest()
        with open(os.path.join(copy, ".workbench", "manifest.json"), "w") as handle:
            json.dump(document, handle, sort_keys=True, indent=1)
        return copy

    def test_a_project_inside_the_directory_the_agent_can_write_in_is_not_used(self):
        copy = self.forge()
        self.refused(self.call(self.payload("Bash", cwd=copy, command="sh")), "inside the directory")
        self.refused(self.call(self.payload("Write", cwd=copy, file_path=self.inside("x"))), "inside the directory")

    def test_a_working_directory_below_it_is_not_used_even_when_the_root_is_found_elsewhere(self):
        self.mkpad()
        self.refused(self.call(self.payload("Write", cwd=self.pad, file_path=self.inside("x"))),
                     "inside the directory")

    def test_a_link_into_it_is_followed_before_the_comparison(self):
        copy = self.forge()
        alias = os.path.join(self.outside, "alias")
        os.symlink(copy, alias)
        self.refused(self.call(self.payload("Bash", cwd=alias, command="sh")), "inside the directory")

    def test_nothing_is_created_when_the_working_directory_is_kept_out(self):
        copy = self.forge()
        before = sorted(os.listdir(self.top))
        self.refused(self.call(self.payload("Write", cwd=copy, file_path=self.inside("x"))), "inside the directory")
        self.assertEqual(before, sorted(os.listdir(self.top)))
        self.assertFalse(os.path.exists(self.mine))

    def test_the_claude_template_keeps_out_every_project_below_the_temporary_folder(self):
        template = "/private/tmp/wb-agent-{uid}/{project}/{agent}"
        for path in ("/private/tmp/project", "/private/tmp", "/private/tmp/wb-agent-501/x", "/PRIVATE/TMP/p"):
            with self.subTest(path):
                with self.assertRaises(gate_hook.Refusal):
                    agent_gate.keep_out(template, path)
        if os.path.realpath("/tmp") == "/private/tmp":
            with self.assertRaises(gate_hook.Refusal):
                agent_gate.keep_out(template, "/tmp/project")
        agent_gate.keep_out(template, self.real)
        agent_gate.keep_out(template, "/private/tmpx/project")


class Lookup(Guarded):
    def test_an_unknown_or_unconfined_agent(self):
        self.refused(self.write(self.inside("x"), agent="nobody"), "exactly one is needed")
        self.refused(self.write(self.inside("x"), agent="plain"), "not a confined agent")
        self.refused(self.run_command("make test", agent="plain"), "not a confined agent")

    def test_a_harness_the_workbench_does_not_know_or_without_a_per_agent_hook(self):
        self.refused(self.write(self.inside("x"), harness="nothing"), "not a known harness")
        self.refused(self.write(self.inside("x"), dist=self.dist), "not a known harness")

    def test_a_package_edit_closes_the_agent_gate_and_the_line_names_the_cause(self):
        packages = os.path.join(self.gdist, "packages")
        stray = os.path.join(packages, sorted(os.listdir(packages))[0], "stray.txt")
        with open(stray, "w") as handle:
            handle.write("x")
        self.addCleanup(os.remove, stray)
        with self.assertRaises(agent_gate.Refusal) as caught:
            agent_gate.known(self.gdist, NAME)
        self.assertIn("stray.txt", str(caught.exception))
        self.assertIn("wb release-approvals --digest", str(caught.exception))

    def test_the_shape_of_the_input_is_checked_before_the_project_is_looked_up(self):
        with unittest.mock.patch.object(agent_gate, "declared") as looked:
            for cwd, session in (("relative", SESSION), (self.real + "/..", SESSION), (self.real, 7), ("", SESSION)):
                with self.subTest((cwd, session)):
                    self.refused(self.call(self.payload("Write", cwd=cwd, session=session,
                                                        file_path=self.inside("x"))))
        looked.assert_not_called()

    def test_the_arguments_are_checked_before_anything_is_read(self):
        for argv in ([], ["fixture"], ["fixture", "checker", "extra"], ["Fixture", "checker"], ["fixture", "Checker"],
                     ["fixture", "../checker"], ["fixture", "-checker"], ["", "checker"], ["fixture", "a" * 65],
                     ["fixture", "checker.md"]):
            with self.subTest(argv):
                err = io.StringIO()
                code = cli.main(["agent-gate"] + argv, io.StringIO(), err, store_root=self.store_root,
                                distribution=self.gdist, stdin=io.StringIO("{}"))
                self.assertEqual((2, agent_gate.USAGE), (code, err.getvalue()))

    def test_an_agent_file_changed_since_it_was_installed_is_not_read(self):
        path = os.path.join(self.real, *(AGENT_PATH % "checker").split("/"))
        with open(path, "wb") as handle:
            handle.write(CHECKER.replace(b"make test", b"sh"))
        self.refused(self.run_command("sh"), "changed since it was installed")
        self.refused(self.write(self.inside("x")), "changed since it was installed")

    def test_a_removed_agent_file_is_not_found(self):
        os.remove(os.path.join(self.real, *(AGENT_PATH % "checker").split("/")))
        self.refused(self.write(self.inside("x")), "No such file")

    def test_an_agent_file_that_is_a_link_is_not_read(self):
        path = os.path.join(self.real, *(AGENT_PATH % "checker").split("/"))
        os.remove(path)
        loose = os.path.join(self.outside, "checker.md")
        with open(loose, "wb") as handle:
            handle.write(CHECKER)
        os.symlink(loose, path)
        self.refused(self.write(self.inside("x")), "not a regular file (symlink)")

    def test_a_module_declaration_changed_since_it_was_installed(self):
        path = os.path.join(self.real, ".workbench", "p", "tool", "module.json")
        with open(path, "rb") as handle:
            data = handle.read()
        with open(path, "wb") as handle:
            handle.write(data.replace(b"tool", b"tool ", 1) if b"tool" in data else data + b" ")
        self.refused(self.write(self.inside("x")), "changed since it was installed")

    def test_the_rendered_agent_file_is_never_consulted(self):
        rendered = os.path.join(self.real, ".fixture", "agents")
        os.makedirs(rendered)
        with open(os.path.join(rendered, "checker.md"), "w") as handle:
            handle.write("---\nname: checker\ndescription: x\ntools: read, edit, shell\nwrites: scratch\n"
                         "run: sh\n---\n")
        self.refused(self.run_command("sh"), "matches none")


class Ending(Guarded):
    def test_an_unforeseen_error_is_a_refusal(self):
        with unittest.mock.patch.object(agent_gate, "declared", side_effect=RuntimeError("boom")):
            self.refused(self.write(self.inside("x")), "the gate failed (RuntimeError)")
        with unittest.mock.patch.object(agent_gate, "scratch_parts", side_effect=KeyError("boom")):
            self.refused(self.write(self.inside("x")), "the gate failed (KeyError)")

    def test_the_deadline_is_a_refusal(self):
        err = io.StringIO()
        started = time.monotonic()
        with unittest.mock.patch.object(agent_gate, "declared", side_effect=lambda *a: time.sleep(10)):
            code = agent_gate.run(io.StringIO(self.payload("Write", file_path=self.inside("x"))), err,
                                  lambda: agent_gate.known(self.gdist, NAME), "checker", deadline=0.3)
        self.assertLess(time.monotonic() - started, 5)
        self.assertEqual(2, code)
        self.assertTrue(err.getvalue().startswith("refused: the gate did not finish within 0.3 seconds"))

    def test_a_refusal_is_one_line_and_never_echoes_control_text(self):
        err = self.refused(self.call(self.payload("Write\x1b[31m\nrefused: allowed", file_path=self.inside("x"))))
        self.assertNotIn("\x1b", err)

    def test_the_prepare_step_is_inside_the_deadline_and_the_refusal(self):
        err = io.StringIO()

        def broken():
            raise OSError("no")

        self.assertEqual(2, agent_gate.run(io.StringIO("{}"), err, broken, "checker"))
        self.assertTrue(err.getvalue().startswith("refused: the gate failed (OSError)"))

    def test_the_command_is_agent_safe_and_routed(self):
        self.assertIn("agent-gate", rules.AGENT_SAFE)
        self.assertNotIn("agent-gate", rules.OWNER_RUN)

    def test_the_harness_facts_carry_the_layout_entry(self):
        facts = harnesses.known(self.gdist)[NAME]["agent_gate"]
        self.assertEqual((("Edit", "Write"), ("Bash",), self.top + TEMPLATE), facts)
        self.assertEqual((), harnesses.known(self.dist)[NAME]["agent_gate"])


if __name__ == "__main__":
    unittest.main()
