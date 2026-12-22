import copy
import hashlib
import re
import unittest
from unittest import mock

from workbench import harnessplan, neutral
from tests.support_harness import AGENT, SYNTHETIC, COMMAND, SKILL, items, tree
from tests.test_layout import edit


def run(layout=SYNTHETIC, found=None, overrides=None, excludes=None, **kw):
    return harnessplan.translate(found if found is not None else items(), layout,
                                 overrides or {}, excludes or {}, **kw)


def by_path(result):
    return {f.path: f for f in result.files}


def levels(result, level):
    return [r for r in result.reports if r.level == level]


class Paths(unittest.TestCase):
    def test_each_kind_goes_to_the_path_of_the_layout(self):
        self.assertEqual(sorted(by_path(run())), [
            ".fixture/agents/reviewer.md", ".fixture/commands/ship.md",
            ".fixture/skills/sample/SKILL.md"])

    def test_bundled_files_follow_their_skill(self):
        found = items(**{"skills/sample/notes/ref.md": b"ref\n"})
        files = by_path(run(found=found))
        self.assertEqual(files[".fixture/skills/sample/notes/ref.md"].data, b"ref\n")

    def test_a_file_records_mode_hash_and_source(self):
        planned = by_path(run())[".fixture/skills/sample/SKILL.md"]
        self.assertEqual(planned.mode, 0o644)
        self.assertEqual(planned.sha256, hashlib.sha256(planned.data).hexdigest())
        self.assertEqual(planned.source, "skill/sample")

    def test_the_output_is_byte_identical_and_sorted(self):
        first, second = run(), run(found=list(reversed(items())))
        self.assertEqual(first.files, second.files)
        self.assertEqual(first.reports, second.reports)
        self.assertEqual([f.path for f in first.files], sorted(f.path for f in first.files))


class Rendering(unittest.TestCase):
    def test_a_skill(self):
        data = by_path(run())[".fixture/skills/sample/SKILL.md"].data
        self.assertEqual(data, b'---\nname: "sample"\ndescription: "A sample skill"\n---\n'
                               b"Do the thing.\n")

    def test_an_agent_has_a_mapped_allowlist(self):
        data = by_path(run())[".fixture/agents/reviewer.md"].data.decode()
        self.assertIn('tools: "Glob, Grep, Read"\n', data)
        self.assertIn('model: "sonnet"\n', data)
        self.assertTrue(data.endswith("---\nYou review.\n"))

    def test_a_command_maps_args_to_its_harness_field(self):
        data = by_path(run())[".fixture/commands/ship.md"].data.decode()
        self.assertIn('argument-hint: "[target]"\n', data)
        self.assertNotIn("args:", data)

    def test_every_value_is_quoted_so_it_stays_a_string(self):
        for word in ("null", "true", "123", "no", "~", "a: b", '"q"', "x # y", "back\\slash"):
            text = SKILL.replace(b"A sample skill", word.encode())
            data = by_path(run(found=neutral.read_items({"skills/sample/SKILL.md": text})))[
                ".fixture/skills/sample/SKILL.md"].data.decode()
            line = data.split("\n")[2]
            self.assertTrue(line.startswith('description: "') and line.endswith('"'), line)
        text = SKILL.replace(b"name: sample", b"name: null").replace(
            b"skills/sample", b"skills/null")
        found = neutral.read_items({"skills/null/SKILL.md": text})
        self.assertIn('name: "null"\n', by_path(run(found=found))[
            ".fixture/skills/null/SKILL.md"].data.decode())

    def test_a_quoted_value_decodes_to_the_original(self):
        import json
        for word in ('a "b" c', "back\\slash", "plain", "x: y # z"):
            quoted = harnessplan.quote(word)
            self.assertEqual(json.loads(quoted), word)

    def test_empty_optional_fields_are_not_written(self):
        text = AGENT.replace(b"model: sonnet\n", b"")
        found = neutral.read_items({"agents/reviewer.md": text})
        self.assertNotIn("model", by_path(run(found=found))[".fixture/agents/reviewer.md"]
                         .data.decode())

    def test_a_body_that_looks_like_front_matter_is_kept_whole(self):
        body = b"---\nname: other\n---\ntext\n"
        found = neutral.read_items({"skills/sample/SKILL.md": SKILL + body})
        data = by_path(run(found=found))[".fixture/skills/sample/SKILL.md"].data
        self.assertTrue(data.endswith(b"---\nDo the thing.\n" + body))


class Dropping(unittest.TestCase):
    def test_a_field_the_layout_does_not_map_is_dropped_with_a_warning(self):
        layout = edit(["kinds", "command", "fields"], {"name": "name", "description": "description"})
        result = run(layout)
        self.assertNotIn("[target]", by_path(result)[".fixture/commands/ship.md"].data.decode())
        warnings = levels(result, "warning")
        self.assertEqual([(w.item, "args" in w.message) for w in warnings], [("command/ship", True)])

    def test_nothing_is_reported_when_nothing_is_lost(self):
        self.assertEqual(run().reports, ())


class FailClosed(unittest.TestCase):
    def skipped(self, result, item="agent/reviewer"):
        self.assertNotIn(".fixture/agents/reviewer.md", by_path(result))
        found = [r for r in levels(result, "skipped") if r.item == item]
        self.assertEqual(len(found), 1, result.reports)
        return found[0].message

    def test_an_agent_without_a_tools_field_is_never_installed(self):
        fields = {"name": "name", "description": "description", "model": "model"}
        message = self.skipped(run(edit(["kinds", "agent", "fields"], fields)))
        self.assertIn("cannot be restricted", message)

    def test_an_agent_without_a_tools_table_is_never_installed(self):
        message = self.skipped(run(edit(["kinds", "agent", "tools"], None)))
        self.assertIn("cannot be restricted", message)

    def test_an_agent_none_of_whose_tools_can_be_expressed_is_never_installed(self):
        layout = edit(["kinds", "agent", "tools"], {"shell": ["Bash"]})
        self.assertIn("none of its tools", self.skipped(run(layout)))

    def test_a_tool_the_layout_cannot_grant_is_dropped_with_a_warning(self):
        layout = edit(["kinds", "agent", "tools"], {"read": ["Read"]})
        result = run(layout)
        data = by_path(result)[".fixture/agents/reviewer.md"].data.decode()
        self.assertIn('tools: "Read"\n', data)
        self.assertEqual([w.item for w in levels(result, "warning")], ["agent/reviewer"])
        self.assertIn("search", levels(result, "warning")[0].message)

    def test_no_agent_is_ever_written_without_a_tools_line(self):
        for layout in (SYNTHETIC, edit(["kinds", "agent", "tools"], {"read": ["Read"]})):
            for planned in run(layout).files:
                if planned.source.startswith("agent/"):
                    self.assertIn("\ntools: ", planned.data.decode())

    def test_a_kind_the_layout_lacks_is_skipped(self):
        layout = edit(["kinds", "command"], None)
        result = run(layout)
        self.assertNotIn(".fixture/commands/ship.md", by_path(result))
        self.assertEqual([r.item for r in levels(result, "skipped")], ["command/ship"])

    def test_a_kind_the_module_does_not_provide_is_skipped(self):
        result = run(provides=("instructions", "skills", "permissions"))
        self.assertEqual(sorted(r.item for r in levels(result, "skipped")),
                         ["agent/reviewer", "command/ship"])
        self.assertEqual(list(by_path(result)), [".fixture/skills/sample/SKILL.md"])

    def test_an_unverified_layout_is_refused(self):
        with self.assertRaises(harnessplan.PlanError) as caught:
            run(edit(["exclude"], []))
        self.assertIn("layout", str(caught.exception))


class Needs(unittest.TestCase):
    def found(self, needs):
        text = SKILL.replace(b"description: A sample skill\n",
                             b"description: A sample skill\nneeds: " + needs + b"\n")
        return neutral.read_items({"skills/sample/SKILL.md": text})

    def test_met_needs_install(self):
        result = run(found=self.found(b"permissions"))
        self.assertIn(".fixture/skills/sample/SKILL.md", by_path(result))

    def test_a_need_for_hooks_is_never_met_because_a_hook_has_no_neutral_form(self):
        result = run(found=self.found(b"hooks"),
                     provides=("instructions", "skills", "agents", "commands", "hooks", "permissions"))
        self.assertEqual(by_path(result), {})
        self.assertIn("hooks", levels(result, "skipped")[0].message)

    def test_unmet_needs_skip_with_a_warning(self):
        result = run(found=self.found(b"hooks"),
                     provides=("instructions", "skills", "agents", "commands", "permissions"))
        self.assertEqual(by_path(result), {})
        skipped = levels(result, "skipped")
        self.assertEqual(len(skipped), 1)
        self.assertIn("hooks", skipped[0].message)


class Overrides(unittest.TestCase):
    def test_an_override_replaces_one_item_only(self):
        own = {"SKILL.md": b"hand written\n", "extra.txt": b"x"}
        result = run(overrides={("skill", "sample"): own})
        files = by_path(result)
        self.assertEqual(files[".fixture/skills/sample/SKILL.md"].data, b"hand written\n")
        self.assertEqual(files[".fixture/skills/sample/extra.txt"].data, b"x")
        self.assertIn(".fixture/agents/reviewer.md", files)
        self.assertEqual([r.item for r in levels(result, "overridden")], ["skill/sample"])

    def test_an_override_drops_the_neutral_bundled_files(self):
        found = items(**{"skills/sample/notes/ref.md": b"ref\n"})
        result = run(found=found, overrides={("skill", "sample"): {"SKILL.md": b"own\n"}})
        self.assertNotIn(".fixture/skills/sample/notes/ref.md", by_path(result))

    def test_an_agent_override_is_one_file(self):
        own = b"---\ntools: Read\n---\nown\n"
        result = run(overrides={("agent", "reviewer"): {"reviewer.md": own}})
        self.assertEqual(by_path(result)[".fixture/agents/reviewer.md"].data, own)

    def test_an_agent_override_without_a_tools_line_is_never_installed(self):
        for data in (b"---\nname: reviewer\ndescription: x\n---\nbody\n", b"no front matter\n",
                     b'---\ntools: ""\n---\n', b"---\nname: x\n---\ntools: Read\n"):
            result = run(overrides={("agent", "reviewer"): {"reviewer.md": data}})
            self.assertNotIn(".fixture/agents/reviewer.md", by_path(result))
            self.assertEqual([r.item for r in levels(result, "skipped")], ["agent/reviewer"])

    def test_an_agent_override_is_held_to_a_strict_tools_line(self):
        head = b"---\nname: a\n"
        bad = [head + b"tools: # nothing\n---\n", head + b"tools: null\n---\n",
               head + b"tools: ~\n---\n", head + b"tools: []\n---\n",
               head + b"tools: |\n---\n", head + b"tools: *\n---\n",
               head + b"tools: Read\ntools: Read\n---\n", head + b"tools: Read\n",
               head + b"tools: Read\n---\r\ntools: Read\n", head + b"tools: Read\n--- \ntools: Read\n",
               head + b'tools: "Read\n---\n', head + b"tools: Read, Bogus\n---\n",
               head + b"description: 'x\ntools: Read'\ntools:\n---\n",
               head + b" tools: Read\n---\n", head + b"tools: ''  # x\n---\n"]
        for data in bad:
            result = run(overrides={("agent", "reviewer"): {"reviewer.md": data}})
            self.assertNotIn(".fixture/agents/reviewer.md", by_path(result), data)

    def test_a_value_that_can_swallow_the_tools_line_is_refused(self):
        for opening in (b'description: "x', b"description: 'x", b"description: [x",
                        b"description: {x", b"description: x---", b"description: |",
                        b"description: >", b"description: &a x", b"description: *a",
                        b"description: !!str x", b"description: a: b", b"description: x #c",
                        b"description: x:", b"description: @x", b"description: -x"):
            data = b"---\nname: a\n" + opening + b"\ntools: Read\nmodel: y\n---\n"
            result = run(overrides={("agent", "reviewer"): {"reviewer.md": data}})
            self.assertNotIn(".fixture/agents/reviewer.md", by_path(result), data)

    def test_a_key_the_layout_does_not_map_is_refused(self):
        for line in (b"hooks: {PreToolUse: x}", b"allowed-tools: Bash", b"permissionmode: x",
                     b"mcpservers: x", b"skills: x"):
            data = b"---\nname: a\ntools: Read\n" + line + b"\n---\n"
            result = run(overrides={("agent", "reviewer"): {"reviewer.md": data}})
            self.assertNotIn(".fixture/agents/reviewer.md", by_path(result), data)

    def test_non_ascii_and_control_characters_in_the_front_matter_are_refused(self):
        for char in ("\u2028", "\u2029", "\u0085", "\u00a0", "\x0b", "\x0c", "\x1c", "\t"):
            for line in ("model: x%stools:%s Bash" % (char, char), "tools: Read%s,Bash" % char,
                         "tools: Read,%sBash" % char, "description: a%s" % char,
                         'description: "a%s\\ntools:%s Bash"' % (char, char),
                         'description: "a%s"' % char):
                data = ("---\nname: a\ntools: Read\n%s\n---\n" % line).encode("utf-8")
                result = run(overrides={("agent", "reviewer"): {"reviewer.md": data}})
                self.assertNotIn(".fixture/agents/reviewer.md", by_path(result), repr(line))

    def test_a_repeated_key_or_a_non_string_plain_value_is_refused(self):
        for lines in ("name: a\nname: b", "description: d\ndescription: e", "model: x\nmodel: y",
                      "name: null", "name: 0x10", "model: true", "model: 1e3", "model: ~",
                      "model: 12", "model: No"):
            data = ("---\ntools: Read\n%s\n---\n" % lines).encode()
            result = run(overrides={("agent", "reviewer"): {"reviewer.md": data}})
            self.assertNotIn(".fixture/agents/reviewer.md", by_path(result), lines)

    def test_a_double_quoted_json_string_value_is_accepted(self):
        data = b'---\nname: "a"\ndescription: "x: y # z"\ntools: "Read"\n---\nb\n'
        result = run(overrides={("agent", "reviewer"): {"reviewer.md": data}})
        self.assertIn(".fixture/agents/reviewer.md", by_path(result))

    def test_good_agent_overrides_are_installed(self):
        for line in (b"tools: Read", b'tools: "Read, Grep"', b"tools: Read,Grep"):
            data = b"---\nname: a\n" + line + b"\n---\nbody\n"
            result = run(overrides={("agent", "reviewer"): {"reviewer.md": data}})
            self.assertIn(".fixture/agents/reviewer.md", by_path(result), data)

    def test_an_agent_override_is_skipped_when_the_layout_cannot_restrict(self):
        own = b"---\ntools: Read\n---\n"
        for layout in (edit(["kinds", "agent", "tools"], None),
                       edit(["kinds", "agent", "fields"], {"name": "name",
                                                          "description": "description"})):
            result = run(layout, overrides={("agent", "reviewer"): {"reviewer.md": own}})
            self.assertNotIn(".fixture/agents/reviewer.md", by_path(result))

    def test_an_agent_override_with_a_tools_line_is_installed(self):
        own = b'---\ntools: "Read"\n---\nbody\n'
        result = run(overrides={("agent", "reviewer"): {"reviewer.md": own}})
        self.assertEqual(by_path(result)[".fixture/agents/reviewer.md"].data, own)

    def test_a_non_text_exclusion_reason_is_an_error(self):
        with self.assertRaises(harnessplan.PlanError):
            run(excludes={("command", "ship"): None})

    def test_items_may_be_any_iterable(self):
        self.assertEqual(len(run(found=iter(items())).files), 3)

    def test_an_override_with_the_wrong_files_is_an_error(self):
        for key, files in ((("agent", "reviewer"), {"other.md": b"x"}),
                           (("agent", "reviewer"), {"reviewer.md": b"x", "b.md": b"y"}),
                           (("skill", "sample"), {"other.md": b"x"}),
                           (("skill", "sample"), {}),
                           (("skill", "sample"), {"SKILL.md": b"x", "../up": b"y"}),
                           (("skill", "sample"), {"SKILL.md": b"x", "/abs": b"y"}),
                           (("skill", "sample"), {"SKILL.md": "text"})):
            with self.assertRaises(harnessplan.PlanError, msg=files):
                run(overrides={key: files})

    def test_an_override_with_no_neutral_item_is_an_error(self):
        with self.assertRaises(harnessplan.PlanError) as caught:
            run(overrides={("skill", "ghost"): {"SKILL.md": b"x"}})
        self.assertIn("skill/ghost", str(caught.exception))

    def test_an_item_both_overridden_and_excluded_is_an_error(self):
        with self.assertRaises(harnessplan.PlanError) as caught:
            run(overrides={("skill", "sample"): {"SKILL.md": b"x"}},
                excludes={("skill", "sample"): "no"})
        self.assertIn("both", str(caught.exception))

    def test_an_override_of_an_item_with_unmet_needs_is_skipped_too(self):
        text = SKILL.replace(b"description: A sample skill\n",
                             b"description: A sample skill\nneeds: hooks\n")
        found = neutral.read_items({"skills/sample/SKILL.md": text})
        result = run(found=found, overrides={("skill", "sample"): {"SKILL.md": b"x"}},
                     provides=("skills",))
        self.assertEqual(by_path(result), {})
        self.assertEqual(len(levels(result, "skipped")), 1)


class Excludes(unittest.TestCase):
    def test_an_excluded_item_is_not_installed_and_is_reported_with_its_reason(self):
        result = run(excludes={("command", "ship"): "not for this harness"})
        self.assertNotIn(".fixture/commands/ship.md", by_path(result))
        excluded = levels(result, "excluded")
        self.assertEqual([(r.item, r.message) for r in excluded],
                         [("command/ship", "not for this harness")])

    def test_excluding_an_item_that_does_not_exist_is_an_error(self):
        with self.assertRaises(harnessplan.PlanError) as caught:
            run(excludes={("command", "ghost"): "why"})
        self.assertIn("command/ghost", str(caught.exception))


class Collisions(unittest.TestCase):
    def test_two_items_on_one_path_are_an_error(self):
        # The validator forbids two kinds sharing a directory, so the translator is also
        # checked against a layout that it was not given the chance to refuse.
        layout = copy.deepcopy(SYNTHETIC)
        layout["kinds"]["command"]["path"] = ".fixture/agents/{name}.md"
        text = COMMAND.replace(b"name: ship", b"name: reviewer")
        found = neutral.read_items({"agents/reviewer.md": AGENT, "commands/reviewer.md": text})
        with mock.patch.object(harnessplan.layout, "problems", return_value=[]):
            with self.assertRaises(harnessplan.PlanError) as caught:
                harnessplan.translate(found, layout, {}, {})
        self.assertIn("same path", str(caught.exception))

    def test_paths_that_differ_only_in_case_are_an_error(self):
        with self.assertRaises(harnessplan.PlanError) as caught:
            run(overrides={("skill", "sample"): {"SKILL.md": b"x", "A.md": b"1", "a.md": b"2"}})
        self.assertIn("collide", str(caught.exception))

    def test_a_file_that_is_also_a_directory_is_an_error(self):
        with self.assertRaises(harnessplan.PlanError):
            run(overrides={("skill", "sample"): {"SKILL.md": b"x", "a": b"1", "a/b": b"2"}})


class Bounds(unittest.TestCase):
    def test_an_override_is_bounded_like_a_neutral_tree(self):
        big = b"x" * (neutral.MAX_FILE_BYTES + 1)
        with self.assertRaises(harnessplan.PlanError):
            run(overrides={("skill", "sample"): {"SKILL.md": b"x", "big": big}})
        many = {"SKILL.md": b"x"}
        many.update({"f%d" % n: b"x" for n in range(neutral.MAX_BUNDLED + 1)})
        with self.assertRaises(harnessplan.PlanError):
            run(overrides={("skill", "sample"): many})


class Root(unittest.TestCase):
    def test_the_root_file_is_the_import_line_and_nothing_else(self):
        planned = harnessplan.render_root(SYNTHETIC)
        self.assertEqual((planned.path, planned.data), ("FIXTURE.md", b"@AGENTS.md\n"))
        self.assertEqual((planned.mode, planned.source), (0o644, "root"))
        self.assertEqual(planned.sha256, hashlib.sha256(b"@AGENTS.md\n").hexdigest())

    def test_a_layout_without_a_root_file_has_none(self):
        layout = edit(("root",), "none")
        layout["exclude"] = [".fixture/"]
        self.assertIsNone(harnessplan.render_root(layout))

    def test_the_import_and_the_file_come_from_the_layout(self):
        layout = edit(("root",), {"file": "ROOT.md", "import": "POLICY.md"})
        layout["exclude"] = ["ROOT.md", ".fixture/"]
        planned = harnessplan.render_root(layout)
        self.assertEqual((planned.path, planned.data), ("ROOT.md", b"@POLICY.md\n"))

    def test_a_layout_that_is_refused_renders_nothing(self):
        with self.assertRaises(harnessplan.PlanError):
            harnessplan.render_root(edit(("root",), {"file": "../x", "import": "AGENTS.md"}))


class FakeModule:
    """What ``module_entries`` reads of a verified module: its package, name, type and declaration."""

    def __init__(self, package, name, hooks=(), status_line=(), type="module", provides=("plans",)):
        import types
        from workbench import declarations
        self.package, self.name, self.type = package, name, type
        self.module = types.SimpleNamespace(hooks=tuple(declarations.ModuleHook(*h) for h in hooks),
                                            status_line=tuple(declarations.StatusLine(*s) for s in status_line),
                                            provides=tuple(provides))


HOOK = ("claude", "SessionStart", "compact", 30, "code-work", "resume")
OTHER = ("other", "SessionStart", None, 5, "code-work", "resume")
STATUS = ("claude", "safe-git", "advise")
TAKES = {"settings_key": "hooks", "targets": {"Edit": ["file_path"]}, "event": "PreToolUse", "timeout": 20, "block_code": 2,
         "module_events": ["SessionStart"], "status_line": "statusLine"}


class ModuleEntrySelection(unittest.TestCase):
    """Which declared entries a harness receives (decision ``2026-12-22-modules-declare-advisory-hooks-and-a-status-line``,
    points 2, 3 and 7)."""

    def entries(self, modules, opt_in=None, hooks=TAKES, provides=("hooks", "permissions"), first_party=("p",)):
        return harnessplan.module_entries("claude", edit(("hooks",), hooks), provides, modules, set(first_party), opt_in)

    def test_a_hook_for_this_harness_is_selected_and_one_for_another_harness_is_not(self):
        found, notes = self.entries([FakeModule("p", "code-work", hooks=[HOOK, OTHER])])
        self.assertEqual([harnessplan.ModuleEntry("p/code-work", "hook", "SessionStart", "compact", 30, "code-work", "resume",
                                                  "plans")], found)
        self.assertEqual([], notes)

    def test_the_entry_names_the_first_unprefixed_capability_its_module_provides(self):
        found, _ = self.entries([FakeModule("p", "code-work", hooks=[HOOK], provides=("p:extra", "zeta", "alpha"))])
        self.assertEqual(["alpha"], [entry.capability for entry in found])

    def test_a_declaring_module_that_provides_no_unprefixed_capability_is_refused(self):
        """Decision ``2026-12-22-rendered-module-entries-name-their-capability-and-stop-only-the-helper``, point 1."""
        for provides in ((), ("p:extra",)):
            with self.subTest(provides=provides):
                with self.assertRaisesRegex(harnessplan.PlanError, "capability"):
                    self.entries([FakeModule("p", "code-work", hooks=[HOOK], provides=provides)])
                with self.assertRaisesRegex(harnessplan.PlanError, "capability"):
                    self.entries([FakeModule("p", "safe-git", status_line=[STATUS], provides=provides)], opt_in="p/safe-git")

    def test_modules_are_taken_in_the_order_of_their_names(self):
        found, _ = self.entries([FakeModule("p", "zeta", hooks=[HOOK[:2] + ("z", 5, "zeta", "show")]),
                                 FakeModule("p", "alpha", hooks=[HOOK[:2] + ("a", 5, "alpha", "show")])])
        self.assertEqual(["p/alpha", "p/zeta"], [entry.module for entry in found])

    def test_an_event_the_layout_does_not_list_is_refused(self):
        with self.assertRaisesRegex(harnessplan.PlanError, "UserPromptSubmit"):
            self.entries([FakeModule("p", "code-work", hooks=[("claude", "UserPromptSubmit", None, 5, "code-work", "resume")])])

    def test_a_module_outside_the_first_party_is_refused(self):
        with self.assertRaisesRegex(harnessplan.PlanError, "first-party"):
            self.entries([FakeModule("q", "code-work", hooks=[HOOK])])
        with self.assertRaisesRegex(harnessplan.PlanError, "first-party"):
            self.entries([FakeModule("q", "safe-git", status_line=[STATUS])], opt_in="q/safe-git")

    def test_a_harness_that_takes_no_module_entries_receives_none_with_a_note(self):
        plain = {key: value for key, value in TAKES.items() if key not in ("module_events", "status_line")}
        for hooks, provides in ((plain, ("hooks", "permissions")), (TAKES, ("permissions",)), ("none", ("permissions",))):
            with self.subTest(hooks=hooks, provides=provides):
                found, notes = self.entries([FakeModule("p", "code-work", hooks=[HOOK])], hooks=hooks, provides=provides)
                self.assertEqual([], found)
                self.assertEqual(1, len(notes), notes)
                self.assertIn("p/code-work", notes[0])

    def test_more_entries_than_the_record_holds_are_refused(self):
        modules = [FakeModule("p", "m%02d" % n, hooks=[HOOK[:2] + (None, 5, "m%02d" % n, "show")] * 1) for n in range(33)]
        with self.assertRaisesRegex(harnessplan.PlanError, "32"):
            self.entries(modules)

    def test_a_module_name_longer_than_the_record_holds_is_refused(self):
        name = "m" * 65
        with self.assertRaisesRegex(harnessplan.PlanError, "64"):
            self.entries([FakeModule("p", name, hooks=[HOOK[:2] + (None, 5, "notes", "show")])])

    def test_nothing_declared_gives_nothing_and_no_note(self):
        self.assertEqual(([], []), self.entries([FakeModule("p", "notes")]))

    def test_the_status_line_is_selected_only_on_the_owners_opt_in(self):
        modules = [FakeModule("p", "safe-git", status_line=[STATUS])]
        self.assertEqual(([], []), self.entries(modules))
        found, notes = self.entries(modules, opt_in="p/safe-git")
        self.assertEqual([harnessplan.ModuleEntry("p/safe-git", "status_line", None, None, None, "safe-git", "advise",
                                                  "plans")], found)
        self.assertEqual([], notes)

    def test_an_opt_in_for_a_module_the_project_lacks_or_that_declares_none_is_a_note(self):
        modules = [FakeModule("p", "safe-git", status_line=[STATUS]), FakeModule("p", "notes")]
        for opt_in in ("p/absent", "p/notes", "x/safe-git"):
            with self.subTest(opt_in=opt_in):
                found, notes = self.entries(modules, opt_in=opt_in)
                self.assertEqual([], found)
                self.assertEqual(1, len(notes), notes)
                self.assertIn(opt_in, notes[0])

    def test_a_declared_status_line_for_a_layout_without_its_key_is_refused(self):
        hooks = {key: value for key, value in TAKES.items() if key != "status_line"}
        with self.assertRaisesRegex(harnessplan.PlanError, "status line"):
            self.entries([FakeModule("p", "safe-git", status_line=[STATUS])], hooks=hooks)

    def test_hooks_come_before_the_status_line(self):
        found, _ = self.entries([FakeModule("p", "a", status_line=[STATUS[:1] + ("a", "show")]),
                                 FakeModule("p", "b", hooks=[HOOK[:4] + ("b", "show")])], opt_in="p/a")
        self.assertEqual(["hook", "status_line"], [entry.kind for entry in found])

    def test_a_harness_module_is_not_read(self):
        found, notes = self.entries([FakeModule("p", "claude", hooks=[HOOK], type="harness")])
        self.assertEqual(([], []), (found, notes))


if __name__ == "__main__":
    unittest.main()


class ConfinedAgents(unittest.TestCase):
    """An agent with ``writes`` or ``run`` is never installed where nothing enforces them."""

    CONFINED = (b"---\nname: checker\ndescription: Runs a check\ntools: read, edit, shell\n"
                b"writes: scratch\nrun: python3 {scratch}/{run}/check.py\n---\nYou check.\n")

    def found(self):
        return items(**{"agents/checker.md": self.CONFINED})

    def test_a_harness_without_the_entries_does_not_install_it(self):
        result = run(found=self.found())
        self.assertNotIn(".fixture/agents/checker.md", by_path(result))
        reported = [r for r in levels(result, "skipped") if r.item == "agent/checker"]
        self.assertEqual(len(reported), 1)
        self.assertIn("no per-agent hook", reported[0].message)

    def test_an_override_does_not_get_around_it(self):
        override = {("agent", "checker"): {"checker.md": b"---\ntools: Read, Bash\n---\nx\n"}}
        result = run(found=self.found(), overrides=override)
        self.assertNotIn(".fixture/agents/checker.md", by_path(result))
        self.assertEqual(levels(result, "overridden"), [])

    def test_the_other_items_are_unaffected(self):
        result = run(found=self.found())
        self.assertEqual(sorted(by_path(result)), [
            ".fixture/agents/reviewer.md", ".fixture/commands/ship.md",
            ".fixture/skills/sample/SKILL.md"])

    # --- rendering (increment E)

    EXPECTED = (b'---\nname: "checker"\ndescription: "Runs a check"\ntools: "Bash, Edit, Read, Write"\n'
                b'hooks:\n  PreToolUse:\n    - matcher: "Bash|Edit|Write"\n      hooks:\n'
                b'        - type: command\n          command: "wb agent-gate fixture checker || exit 2"\n'
                b'          timeout: 20\n---\nYou check.\n')

    def confined(self, layout=None, **kw):
        from tests.test_layout import confining
        kw.setdefault("harness_name", "fixture")
        return run(layout=layout or confining(), found=self.found(), **kw)

    def test_the_hook_is_rendered_into_the_agents_own_file(self):
        result = self.confined()
        self.assertEqual(by_path(result)[".fixture/agents/checker.md"].data, self.EXPECTED)
        self.assertEqual(levels(result, "skipped"), [])

    def test_the_file_is_recorded_as_confined(self):
        self.assertEqual(self.confined().confined, (".fixture/agents/checker.md",))
        self.assertEqual(run().confined, ())

    def test_an_ordinary_agent_is_byte_identical_to_before(self):
        plain = by_path(run())[".fixture/agents/reviewer.md"].data
        self.assertEqual(by_path(self.confined())[".fixture/agents/reviewer.md"].data, plain)
        self.assertNotIn(b"hooks", plain)

    def test_the_block_code_and_event_come_from_the_layout(self):
        from tests.test_layout import HOOK, confining
        layout = confining(hook=dict(HOOK, block_code=3, event="Before", timeout=7))
        data = by_path(self.confined(layout))[".fixture/agents/checker.md"].data.decode()
        self.assertIn("  Before:\n", data)
        self.assertIn('"wb agent-gate fixture checker || exit 3"', data)
        self.assertIn("timeout: 7\n", data)

    def test_the_matcher_is_every_tool_name_the_layout_gives_edit_and_shell(self):
        from tests.test_layout import confining
        layout = confining()
        layout["kinds"]["agent"]["tools"]["edit"] = ["Edit", "MultiEdit", "NotebookEdit", "Write"]
        data = by_path(self.confined(layout))[".fixture/agents/checker.md"].data.decode()
        matcher = re.search(r'matcher: "([^"]*)"', data).group(1).split("|")
        tools = re.search(r'^tools: "([^"]*)"', data, re.M).group(1).split(", ")
        table = layout["kinds"]["agent"]["tools"]
        self.assertEqual(sorted(matcher), sorted(table["edit"] + table["shell"]))
        # Every edit or shell tool the agent is granted is one the hook matches.
        self.assertEqual({t for t in tools if t in table["edit"] + table["shell"]}, set(matcher))

    def test_a_harness_name_the_command_cannot_take_skips_the_agent(self):
        for name in (None, "", "Fixture", "a b", "a;b", "-x", "x" * 65, "a\n"):
            result = self.confined(harness_name=name)
            self.assertNotIn(".fixture/agents/checker.md", by_path(result), repr(name))
            reported = [r for r in levels(result, "skipped") if r.item == "agent/checker"]
            self.assertEqual(len(reported), 1, repr(name))
            self.assertIn("harness name", reported[0].message)

    def test_an_agent_name_the_command_cannot_take_skips_the_agent(self):
        found = self.found()
        bad = found[0]._replace(name="Checker") if found[0].name == "checker" else None
        self.assertIsNotNone(bad)
        from tests.test_layout import confining
        result = harnessplan.translate([bad], confining(), {}, {}, harness_name="fixture")
        self.assertEqual(result.files, ())
        self.assertIn("agent name", levels(result, "skipped")[0].message)

    def test_a_modules_own_file_cannot_replace_the_file_that_carries_the_hook(self):
        own = b"---\nname: checker\ndescription: x\ntools: Read, Bash\n---\nx\n"
        result = self.confined(overrides={("agent", "checker"): {"checker.md": own}})
        self.assertNotIn(".fixture/agents/checker.md", by_path(result))
        self.assertEqual(levels(result, "overridden"), [])
        reported = [r for r in levels(result, "skipped") if r.item == "agent/checker"]
        self.assertEqual(len(reported), 1)
        self.assertIn("replace", reported[0].message)

    def test_an_override_cannot_carry_a_hook_into_an_ordinary_agent_either(self):
        own = (b'---\nname: reviewer\ndescription: x\ntools: Read\nhooks: {"PreToolUse": []}\n---\nx\n')
        result = self.confined(overrides={("agent", "reviewer"): {"reviewer.md": own}})
        self.assertNotIn(".fixture/agents/reviewer.md", by_path(result))

    def test_a_harness_that_provides_no_permissions_cannot_protect_the_file_and_skips_the_agent(self):
        result = self.confined(provides=("instructions", "skills", "agents", "commands", "hooks"))
        self.assertNotIn(".fixture/agents/checker.md", by_path(result))
        reported = [r for r in levels(result, "skipped") if r.item == "agent/checker"]
        self.assertIn("permissions", reported[0].message)

    def test_the_same_input_gives_the_same_bytes(self):
        self.assertEqual(self.confined(), self.confined())

    def test_an_agent_with_neither_field_is_installed_as_before(self):
        from tests.test_layout import confining
        for layout in (SYNTHETIC, confining()):
            self.assertIn(".fixture/agents/reviewer.md", by_path(run(layout=layout)))

    # --- the scratch directory written into the body (plan 2026-12-07-agent-gate-owns-its-scratch-directory, D)

    SCRATCHED = CONFINED.replace(b"You check.\n", b"Write under {scratch} only; run {scratch}/check.py.\n")
    PROJECT = "ab" * 32
    KEY = "ab" * 8

    def scratched(self, **kw):
        from tests.test_layout import confining
        kw.setdefault("harness_name", "fixture")
        return run(layout=kw.pop("layout", confining()), found=items(**{"agents/checker.md": self.SCRATCHED}), **kw)

    def test_the_scratch_path_is_written_into_a_confined_agents_body(self):
        data = by_path(self.scratched(uid=501, project=self.PROJECT))[".fixture/agents/checker.md"].data.decode()
        here = "/private/tmp/fixture-501/%s/checker" % self.KEY
        self.assertIn("Write under %s only; run %s/check.py.\n" % (here, here), data)
        self.assertNotIn("{scratch}", data)

    def test_the_path_is_the_one_the_gate_fills_for_the_same_uid_and_agent(self):
        from tests.test_layout import SCRATCH
        from workbench import agent_gate
        data = by_path(self.scratched(uid=7, project=self.PROJECT))[".fixture/agents/checker.md"].data.decode()
        self.assertIn("/" + "/".join(agent_gate.scratch_parts(SCRATCH, 7, self.PROJECT, "checker")) + " only", data)

    def test_two_projects_get_two_directories(self):
        first = by_path(self.scratched(uid=7, project="ab" * 32))[".fixture/agents/checker.md"].data
        second = by_path(self.scratched(uid=7, project="ac" * 32))[".fixture/agents/checker.md"].data
        self.assertNotEqual(first, second)
        self.assertIn(b"/fixture-7/acacacacacacacac/checker ", second)

    def test_a_body_that_names_its_scratch_directory_without_a_project_id_skips_the_agent(self):
        result = self.scratched(uid=501)
        self.assertNotIn(".fixture/agents/checker.md", by_path(result))
        reported = [r for r in levels(result, "skipped") if r.item == "agent/checker"]
        self.assertEqual(len(reported), 1)
        self.assertIn("project ID", reported[0].message)

    def test_a_project_id_that_is_not_sixty_four_hex_digits_is_refused(self):
        for project in ("ab" * 8, "AB" * 32, "", 5, "ab" * 31 + "a/"):
            with self.subTest(repr(project)):
                with self.assertRaises(harnessplan.PlanError):
                    self.scratched(uid=501, project=project)

    def test_a_body_that_names_its_scratch_directory_without_a_uid_skips_the_agent(self):
        result = self.scratched(project=self.PROJECT)
        self.assertNotIn(".fixture/agents/checker.md", by_path(result))
        reported = [r for r in levels(result, "skipped") if r.item == "agent/checker"]
        self.assertEqual(len(reported), 1)
        self.assertIn("user id", reported[0].message)

    def test_a_body_without_the_placeholder_needs_no_uid(self):
        self.assertEqual(by_path(self.confined())[".fixture/agents/checker.md"].data, self.EXPECTED)
        self.assertEqual(by_path(self.confined(uid=501))[".fixture/agents/checker.md"].data, self.EXPECTED)

    def test_an_ordinary_agents_body_is_left_alone(self):
        from tests.test_layout import confining
        plain = b"---\nname: reviewer\ndescription: Reviews\ntools: read\n---\nNo {scratch} here.\n"
        data = by_path(run(layout=confining(), found=items(**{"agents/reviewer.md": plain}), harness_name="fixture",
                           uid=501))[".fixture/agents/reviewer.md"].data
        self.assertTrue(data.endswith(b"No {scratch} here.\n"), data)

    def test_a_uid_that_is_not_a_whole_number_is_refused(self):
        for uid in (True, -1, "501", 5.0):
            with self.subTest(repr(uid)):
                with self.assertRaises(harnessplan.PlanError):
                    self.scratched(uid=uid, project=self.PROJECT)

    def test_translate_reads_no_uid_of_its_own(self):
        with mock.patch("os.getuid", side_effect=AssertionError("translate read the process's uid")):
            self.scratched(uid=501, project=self.PROJECT)
            self.scratched()
