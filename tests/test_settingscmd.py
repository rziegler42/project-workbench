"""``settings``: the checkpoint and cap values that apply to the project.

The project and its process module are synthetic: the module declares checkpoint and cap names the installer
under test knows nothing about, and the command only reads the declaration and the owner's settings."""

import hashlib
import io
import json
import os
import unittest
import unittest.mock

from tests import support_project
from tests.support_project import tool
from workbench import approvalcmd, cli, commands, levels, manifest, rules, settingscmd

CHECKPOINTS = ["approve-plan", "beta"]
CAPS = [{"name": "rounds", "default": 3, "ceiling": 5}, {"name": "tries", "default": 1, "ceiling": 2}]
CHECKPOINT_LINES = "checkpoint approve-plan: stop\ncheckpoint beta: stop\n"


# The class and the offered levels of the keys the installer names, pinned here and not computed from the code under test
# (plan ``2026-11-02-permission-system-consistency``, increment F: ``wb settings`` prints a `key` line for each key). A
# checkpoint the installer does not name is in the class that governs and offers ``block`` only; an agent-safe key reads.
KEY_FACTS = {
    "approve-plan": ("governs", "block,delegated,ask,none"),
    "wb install": ("project", "block,ask,none"), "wb adopt": ("project", "block,ask,none"),
    "wb upgrade": ("project", "block,ask,none"), "wb add": ("project", "block,ask,none"), "wb attach": ("project", "block,ask,none"), "wb recover": ("project", "block,ask,none"),
    "wb rerender": ("governs", "block"), "wb approve": ("governs", "block,ask,none"), "wb pin": ("governs", "block,ask,none"),
    "wb release-approvals": ("governs", "block,ask,none"),
}


def level_lines(declared, **levels):
    """The `level` lines: the declared checkpoints, then each owner-run command of the installer, all `block` unless
    `levels` (keyed with underscores for spaces and dashes) says otherwise; then the `key` line of each of those keys."""
    names = list(declared)
    for command in rules.OWNER_RUN:
        if command == "acknowledge":
            continue
        name = "approve-plan" if command == "approve-plan" else "wb " + command
        if name not in names:
            names.append(name)
    from workbench import levels as keyset
    agent = list(keyset.agent_keys()) + ["wb run tool check", "wb run tool report"]  # the default module's arguments
    every = names + agent
    return ("".join("level %s: %s\n" % (name, levels.get(name.replace(" ", "_").replace("-", "_"),
                                                          "none" if name in agent else "block"))
                    for name in every)
            + "".join("key %s: class=%s offers=%s\n" % ((name,) + (("reads", "block,none") if name in agent
                                                                    else KEY_FACTS.get(name, ("governs", "block"))))
                      for name in every))


def problem_lines(out):
    """How many `settings: <text>` problem lines `out` holds (the key `level wb settings: none` is not one)."""
    return sum(1 for line in out.splitlines() if line.startswith("settings: "))


DEFAULTS = CHECKPOINT_LINES + "cap rounds: 3\ncap tries: 1\n" + level_lines(CHECKPOINTS)


def process_module(**fields):
    module, files = tool()
    module.update(type="process", checkpoints=CHECKPOINTS, caps=CAPS)
    module.update(fields)
    return module, files


def snapshot(top):
    found = {}
    for base, dirs, files in os.walk(top):
        for name in dirs:
            found[os.path.relpath(os.path.join(base, name), top)] = "dir"
        for name in files:
            full = os.path.join(base, name)
            with open(full, "rb") as handle:
                found[os.path.relpath(full, top)] = (hashlib.sha256(handle.read()).hexdigest(),
                                                     os.stat(full).st_mtime_ns)
    return found


class Settings(support_project.Project):
    INSTALL = True

    def setUp(self):
        support_project.Project.setUp(self)
        if self.INSTALL:
            self.use()

    def use(self, **fields):
        """Install the project with a process module that declares the checkpoints and caps above, changed by `fields`."""
        self.MODULES = dict(support_project.Project.MODULES, tool=process_module(**fields))
        self.ready()

    def owner(self, document):
        self.guarded.write("settings", json.dumps(document).encode("utf-8"))

    def settings(self, *tokens, cwd=None):
        out, err = io.StringIO(), io.StringIO()
        code = settingscmd.run(self.guarded, list(tokens), out, err, cwd=cwd or self.real)
        return code, out.getvalue(), err.getvalue()

    def refused(self, contains, **kwargs):
        code, out, err = self.settings(**kwargs)
        self.assertEqual((1, ""), (code, out), err)
        self.assertTrue(err.startswith("refused: "), err)
        self.assertIn(contains, err)
        return err


class DelegateProfilesPrinted(Settings):
    def test_an_absent_entry_prints_nothing_and_reads_as_any(self):
        self.owner({"version": 4, "floor": []})
        code, out, err = self.settings()
        self.assertEqual((0, ""), (code, err))
        self.assertNotIn("delegate-profiles", out)

    def test_any_and_a_list_are_printed_beside_the_checkpoint(self):
        self.owner({"version": 4, "floor": [], "delegate_profiles": "any"})
        self.assertIn("delegate-profiles approve-plan: any\n", self.settings()[1])
        self.owner({"version": 4, "floor": [], "delegate_profiles": ["quick", "deep"]})
        code, out, err = self.settings()
        self.assertEqual((0, ""), (code, err))
        self.assertIn("delegate-profiles approve-plan: quick, deep\n", out)
        self.assertEqual(0, problem_lines(out), out)

    def test_an_invalid_entry_is_printed_as_invalid_with_one_problem(self):
        for value in ([], ["any"], ["a", "a"], "x", 5):
            self.owner({"version": 4, "floor": [], "delegate_profiles": value})
            code, out, err = self.settings()
            self.assertEqual((0, ""), (code, err))
            self.assertIn("delegate-profiles approve-plan: invalid\n", out, value)
            self.assertEqual(1, problem_lines(out), out)

    def test_the_entry_in_an_older_file_is_printed_as_invalid_with_one_problem(self):
        self.owner({"version": 3, "floor": [], "delegate_profiles": ["quick"]})
        out = self.settings()[1]
        self.assertIn("delegate-profiles approve-plan: invalid\n", out)
        self.assertEqual(1, problem_lines(out), out)

    def test_the_entry_is_not_printed_for_an_increment_verdict_the_module_does_not_declare(self):
        self.owner({"version": 4, "floor": [], "delegate_profiles": ["quick"]})
        self.assertNotIn("delegate-profiles increment-verdict", self.settings()[1])

    def test_a_name_that_was_chosen_by_the_file_cannot_add_a_line(self):
        self.owner({"version": 4, "floor": [], "delegate_profiles": ["a\nsettings: planted"]})
        code, out, err = self.settings()
        self.assertEqual(1, problem_lines(out), out)
        self.assertNotIn("planted", out)


class Printed(Settings):
    def test_the_defaults_print_with_every_checkpoint_stopping(self):
        self.assertEqual((0, DEFAULTS, ""), self.settings())

    def test_it_runs_from_a_directory_below_the_root(self):
        below = os.path.join(self.real, "docs", "deep")
        os.makedirs(below)
        self.assertEqual((0, DEFAULTS, ""), self.settings(cwd=below))

    def test_the_owners_values_apply(self):
        self.owner({"version": 1, "checkpoints": {"approve-plan": "delegate"}, "caps": {"rounds": 5, "tries": 2}})
        self.assertEqual((0, "checkpoint approve-plan: delegate\ncheckpoint beta: stop\ncap rounds: 5\ncap tries: 2\n"
                                + level_lines(CHECKPOINTS, approve_plan="delegated")
                                + "translated approve-plan: delegate read as delegated\n", ""),
                         self.settings())

    def test_a_checkpoint_word_is_translated_to_a_level_and_a_table_entry_overrides_it(self):
        self.owner({"version": 2, "checkpoints": {"approve-plan": "delegate", "beta": "stop"},
                    "levels": {"beta": "block"}})
        code, out, err = self.settings()
        self.assertEqual((0, ""), (code, err))
        self.assertIn("translated approve-plan: delegate read as delegated\n", out)
        self.assertNotIn("translated beta", out)  # the table names beta, so its checkpoint is not read
        self.assertEqual(0, problem_lines(out), out)

    def test_nothing_is_translated_when_the_file_sets_no_checkpoint(self):
        self.owner({"version": 1})
        code, out, err = self.settings()
        self.assertNotIn("translated", out)

    def test_delegate_takes_effect_for_approve_plan_only(self):
        self.owner({"version": 1, "checkpoints": {"beta": "delegate"}})
        code, out, err = self.settings()
        self.assertEqual((0, ""), (code, err))
        self.assertTrue(out.startswith("checkpoint approve-plan: stop\ncheckpoint beta: stop\n"), out)
        self.assertIn("settings: settings set the checkpoint beta to delegate; delegation has no effect for it, "
                      "so it stops\n", out)

    def test_anything_but_exactly_delegate_stops(self):
        self.owner({"version": 1, "checkpoints": {"approve-plan": "Delegate", "beta": "yes"}})
        code, out, _ = self.settings()
        self.assertEqual(0, code)
        self.assertTrue(out.startswith("checkpoint approve-plan: stop\ncheckpoint beta: stop\n"), out)
        self.assertEqual(2, problem_lines(out))

    def test_a_cap_outside_its_range_uses_the_default_and_says_so(self):
        for value in (0, -1, 6, 10 ** 30):
            with self.subTest(value):
                self.owner({"version": 1, "caps": {"rounds": value}})
                code, out, err = self.settings()
                self.assertEqual((0, ""), (code, err))
                self.assertIn("cap rounds: 3\n", out)
                self.assertEqual(1, problem_lines(out), out)

    def test_an_entry_the_module_does_not_declare_is_named_and_ignored(self):
        self.owner({"version": 1, "checkpoints": {"gamma": "delegate"}, "caps": {"other": 2}})
        code, out, _ = self.settings()
        self.assertEqual(0, code)
        self.assertTrue(out.startswith(DEFAULTS), out)
        self.assertIn("settings: settings set a checkpoint the process module does not declare: gamma", out)
        self.assertIn("settings: settings set a cap the process module does not declare: other", out)

    def test_a_damaged_file_prints_every_default_and_the_problem(self):
        for data in (b"{", b'{"version": 1, "caps": 2.5}', b'{"version": 5}', b"[]"):
            with self.subTest(data):
                self.guarded.write("settings", data)
                code, out, err = self.settings()
                self.assertEqual((0, ""), (code, err))
                # A damaged file reads every owner-run key as block and leaves the agent-safe keys at their default
                # `none`, so the agent can still run `wb settings` and `wb check` to report the damage.
                self.assertTrue(out.startswith(DEFAULTS), out)
                self.assertTrue(problem_lines(out), out)
                self.assertEqual(data, self.guarded.read("settings"))

    def test_a_cap_that_is_not_an_integer_is_a_problem_and_the_default_applies(self):
        self.owner({"version": 1, "caps": {"rounds": "4", "tries": True}})
        code, out, _ = self.settings()
        self.assertEqual(0, code)
        self.assertTrue(out.startswith(DEFAULTS), out)
        self.assertEqual(2, problem_lines(out), out)

    def test_a_level_line_is_printed_for_every_declared_key_after_the_caps(self):
        self.owner({"version": 2, "levels": {"approve-plan": "delegated"}})
        self.assertEqual((0, "checkpoint approve-plan: delegate\ncheckpoint beta: stop\ncap rounds: 3\ncap tries: 1\n"
                             + level_lines(CHECKPOINTS, approve_plan="delegated"), ""), self.settings())

    def test_the_checkpoint_lines_are_the_same_with_and_without_a_table(self):
        _, plain, _ = self.settings()
        self.owner({"version": 2, "levels": {"beta": "block"}})
        _, with_table, _ = self.settings()
        self.assertTrue(plain.startswith(CHECKPOINT_LINES) and with_table.startswith(CHECKPOINT_LINES))

    def test_a_key_in_both_takes_the_table_entry_and_says_so(self):
        self.owner({"version": 2, "checkpoints": {"approve-plan": "delegate"}, "levels": {"approve-plan": "block"}})
        code, out, err = self.settings()
        self.assertEqual((0, ""), (code, err))
        self.assertIn("level approve-plan: block\n", out)
        self.assertEqual(1, problem_lines(out), out)

    def test_a_profile_is_printed_with_the_keys_it_set(self):
        self.owner({"version": 3, "levels": {}, "profile": "trusting"})
        code, out, err = self.settings()
        self.assertEqual((0, ""), (code, err))
        self.assertIn("level approve-plan: ask\n", out)
        self.assertIn("level wb release-approvals: ask\n", out)
        self.assertIn("profile: trusting\nprofiled approve-plan: ask\nprofiled wb install: ask\nprofiled wb adopt: ask\n"
                      "profiled wb upgrade: ask\nprofiled wb add: ask\nprofiled wb attach: ask\nprofiled wb recover: ask\n"
                      "profiled wb approve: ask\nprofiled wb pin: ask\n"
                      "profiled wb release-approvals: ask\n", out)
        self.assertEqual(0, problem_lines(out), out)

    def test_the_profile_cautious_moves_no_key_and_prints_its_name_only(self):
        self.owner({"version": 3, "levels": {}, "profile": "cautious"})
        code, out, err = self.settings()
        self.assertEqual((0, ""), (code, err))
        self.assertIn("profile: cautious\n", out)
        self.assertNotIn("profiled ", out)

    def test_balanced_sets_the_project_commands_that_offer_ask(self):
        self.owner({"version": 3, "levels": {}, "profile": "balanced"})
        code, out, err = self.settings()
        self.assertEqual((0, ""), (code, err))
        self.assertIn("profile: balanced\nprofiled wb install: ask\nprofiled wb adopt: ask\nprofiled wb upgrade: ask\n"
                      "profiled wb add: ask\nprofiled wb attach: ask\nprofiled wb recover: ask\n", out)
        self.assertNotIn("profiled approve-plan", out)

    def test_a_key_entry_that_overrides_the_profile_is_not_listed_as_profiled(self):
        self.owner({"version": 3, "profile": "trusting", "levels": {"approve-plan": "block"}})
        code, out, err = self.settings()
        self.assertIn("level approve-plan: block\n", out)
        self.assertNotIn("profiled approve-plan", out)
        self.assertIn("profiled wb release-approvals: ask\n", out)

    def test_no_profile_prints_no_profile_line(self):
        self.owner({"version": 3, "levels": {}})
        code, out, err = self.settings()
        self.assertNotIn("profile", out)

    def test_an_unknown_profile_reads_every_key_as_block_and_says_so(self):
        self.owner({"version": 3, "levels": {}, "profile": "reckless"})
        code, out, err = self.settings()
        self.assertEqual((0, ""), (code, err))
        self.assertNotIn("profile:", out)
        self.assertIn("settings: settings name a profile that is not one of", out)
        self.assertIn("level approve-plan: block\n", out)

    def test_a_level_that_is_not_offered_yet_reads_as_block_and_says_so(self):
        self.owner({"version": 2, "levels": {"beta": "ask"}})
        code, out, err = self.settings()
        self.assertEqual((0, ""), (code, err))
        self.assertTrue(out.startswith(DEFAULTS), out)
        self.assertEqual(1, problem_lines(out), out)

    def test_a_damaged_levels_table_prints_block_and_the_problem(self):
        self.owner({"version": 2, "checkpoints": {"approve-plan": "delegate"}, "levels": ["x"]})
        code, out, err = self.settings()
        self.assertEqual((0, ""), (code, err))
        self.assertIn("checkpoint approve-plan: stop\n", out)
        self.assertIn("level approve-plan: block\n", out)
        self.assertTrue(problem_lines(out), out)

    def test_two_declarations_of_one_key_are_a_refusal(self):
        with unittest.mock.patch.object(levels, "registry", side_effect=levels.RegistryError("more than one")):
            self.refused("do not give each owner-run command one key")

    def test_a_version_1_file_prints_the_same_checkpoint_lines_as_before(self):
        self.owner({"version": 1, "checkpoints": {"approve-plan": "delegate"}})
        code, out, _ = self.settings()
        self.assertEqual(0, code)
        self.assertTrue(out.startswith("checkpoint approve-plan: delegate\ncheckpoint beta: stop\n"), out)


class OtherModules(Settings):
    INSTALL = False

    def test_accept_decision_is_printed_as_block_by_default_and_as_none_when_the_table_says_so(self):
        """The `draft-decision` skill looks for the exact line `level accept-decision: none`; a settings note starts with
        `settings:` and cannot be taken for it."""
        self.use(checkpoints=["approve-plan", "accept-decision"], caps=[])
        code, out, err = self.settings()
        self.assertEqual((0, ""), (code, err))
        self.assertIn("\nlevel accept-decision: block\n", "\n" + out)
        self.owner({"version": 2, "levels": {"accept-decision": "none"}})
        code, out, err = self.settings()
        self.assertEqual((0, ""), (code, err))
        self.assertIn("\nlevel accept-decision: none\n", "\n" + out)
        self.owner({"version": 2, "levels": {"accept-decision": "ask"}})
        code, out, err = self.settings()
        self.assertIn("\nlevel accept-decision: block\n", "\n" + out)
        self.assertNotIn("level accept-decision: none", out)
        self.assertTrue(any(line.startswith("settings: ") for line in out.splitlines()), out)

    def test_the_delegate_profiles_entry_is_printed_for_the_increment_verdict_when_the_module_declares_it(self):
        """Plan ``2026-12-08-continue-increments-without-the-owner``, increment C (decision
        ``2026-12-08-the-increment-verdict-is-a-checkpoint-the-owner-may-relax``, item 11)."""
        self.use(checkpoints=["approve-plan", "increment-verdict", "beta"])
        self.owner({"version": 4, "floor": [], "delegate_profiles": ["quick"]})
        code, out, err = self.settings()
        self.assertEqual((0, ""), (code, err))
        self.assertIn("delegate-profiles approve-plan: quick\ndelegate-profiles increment-verdict: quick\n", out)
        self.assertIn("key increment-verdict: class=governs offers=block,delegated,none\n", out)

    def test_an_owner_run_argument_of_an_installed_command_prints_as_a_key(self):
        commands = {"tool": {"helper": support_project.HELPER_PATH, "arguments": ["go", "look"], "owner": ["go"]}}
        self.use(commands=commands)
        code, out, err = self.settings()
        self.assertEqual((0, ""), (code, err))
        self.assertIn("level wb run tool go: block\n", out)
        self.assertIn("level wb run tool look: none\n", out)

    def test_the_declaration_order_is_kept(self):
        self.use(checkpoints=["zed", "ant"], caps=CAPS[::-1])
        self.assertEqual((0, "checkpoint zed: stop\ncheckpoint ant: stop\ncap tries: 1\ncap rounds: 3\n"
                          + level_lines(["zed", "ant"]), ""),
                         self.settings())

    def test_a_module_that_declares_none_prints_only_the_owner_run_commands_as_levels(self):
        self.use(checkpoints=[], caps=[])
        self.assertEqual((0, level_lines([]), ""), self.settings())

    def test_no_process_module(self):
        self.ready()
        self.refused("no installed module is a process module")


class Refused(Settings):
    def test_outside_a_project(self):
        self.refused("not inside a workbench project", cwd=self.outside)

    def test_two_process_modules(self):
        """The installer refuses a second process module, so the second is simulated: a project must
        still be refused if a hostile commit managed to record two."""
        real = commands.installed_module

        def installed(held, package, item):
            return real(held, package, dict(item, name="tool"))._replace(name=item["name"])

        document = manifest.parse(self.read(".workbench/manifest.json"))
        document["packages"][0]["modules"].append(dict(document["packages"][0]["modules"][-1], name="other"))
        with unittest.mock.patch.object(approvalcmd.manifest, "parse", return_value=document), \
                unittest.mock.patch.object(commands, "installed_module", installed), \
                unittest.mock.patch.object(commands, "is_installed", lambda *args: True):
            err = self.refused("more than one installed module is a process module")
        self.assertIn("p/other", err)
        self.assertIn("p/tool", err)

    def test_a_declaration_changed_since_install(self):
        path = ".workbench/p/tool/module.json"
        self.edit(path, lambda data: data.replace(b'"approve-plan"', b'"omega"'))
        self.refused("has changed since it was installed")

    def test_an_argument_is_a_usage_error(self):
        for tokens in (("x",), ("--help",), ("",)):
            with self.subTest(tokens):
                self.assertEqual((2, "", settingscmd.USAGE), self.settings(*tokens))


class Writes(Settings):
    def test_the_project_and_the_store_are_byte_identical_after_a_run(self):
        self.owner({"version": 1, "checkpoints": {"approve-plan": "delegate"}})
        before = snapshot(self.real), snapshot(self.store_root)
        self.assertEqual(0, self.settings()[0])
        self.assertEqual(before, (snapshot(self.real), snapshot(self.store_root)))

    def test_nothing_is_started(self):
        with unittest.mock.patch("subprocess.run", side_effect=AssertionError("ran")), \
                unittest.mock.patch("subprocess.Popen", side_effect=AssertionError("ran")):
            self.assertEqual(0, self.settings()[0])


class FromTheCommandLine(Settings):
    def run_cli(self, *argv, cwd=None):
        out, err = io.StringIO(), io.StringIO()
        before = os.getcwd()
        os.chdir(cwd or self.real)
        self.addCleanup(os.chdir, before)
        code = cli.main(list(argv), out, err, store_root=self.store_root, distribution=self.dist)
        return code, out.getvalue(), err.getvalue()

    def test_it_runs_from_the_command_line(self):
        self.assertEqual((0, DEFAULTS, ""), self.run_cli("settings"))

    def test_no_argument_and_no_option(self):
        for argv in (("settings", "x"), ("settings", "--help"), ("settings", "-x"), ("settings", "")):
            with self.subTest(argv):
                code, out, err = self.run_cli(*argv)
                self.assertEqual((2, ""), (code, out))
                self.assertIn("usage: wb settings", err)

    def test_a_store_with_no_settings_file_gains_only_the_seeded_one(self):
        self.run_cli("settings")  # the launcher is written for this distribution
        os.remove(os.path.join(self.store_root, "settings"))
        before, project = snapshot(self.store_root), snapshot(self.real)
        self.assertEqual((0, DEFAULTS, ""), self.run_cli("settings"))
        after = snapshot(self.store_root)
        self.assertEqual({"settings"}, set(after) - set(before))
        self.assertEqual(before, {key: after[key] for key in before})
        self.assertEqual(project, snapshot(self.real))

    def test_the_classification_lists_it_as_agent_safe(self):
        self.assertIn("settings", rules.AGENT_SAFE)
        self.assertNotIn("settings", rules.OWNER_RUN)


if __name__ == "__main__":
    unittest.main()
