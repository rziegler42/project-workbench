"""The real `freecad` module in `packages/workbench/`: its declaration, its file list and its neutral skills
(criteria 1 to 3 of plan `2026-10-28-freecad-module`). The package tree hash changes with this module, so the shipped
approvals are stale until the last increment of that plan. The tests prove structure and scope; the skills' technical
advice is checked by running FreeCAD where a plan says so, and recorded in that plan, not tested here: on 1.1.4 for the
first two plans, and on 26.3 with `run_examples.py` for every skill (plan `2026-12-08-freecad-26-refresh`)."""

import ast
import hashlib
import json
import os
import re
import shutil
import contextlib
import io
import tempfile
import unittest
from unittest import mock

import run_examples
from tests import support_install
from workbench import neutral, verify

ROOT = support_install.ROOT
PACKAGE = os.path.join(ROOT, "packages", "workbench")
MODULE = os.path.join(PACKAGE, "freecad")
NEUTRAL = os.path.join(MODULE, "harness", "neutral")
SKILLS = ("freecad-python", "freecad-part", "freecad-sketcher", "freecad-partdesign",
          "freecad-parameters", "freecad-mesh", "freecad-reverse-engineering",
          "freecad-image-to-model", "freecad-measure-and-inspection", "freecad-import-export",
          "freecad-assembly", "freecad-fem", "freecad-curves", "freecad-curved-shapes",
          "freecad-gui-and-workbenches", "freecad-macros", "freecad-mcp", "freecad-draft", "freecad-surface", "freecad-techdraw")
BUNDLED = {"freecad-reverse-engineering": ("scripts/mesh_report.py",)}  # files below a skill besides SKILL.md and reference.md
SCRIPT = os.path.join(NEUTRAL, "skills", "freecad-reverse-engineering", "scripts", "mesh_report.py")
# The sha-256 of the owner's script as read on 2026-10-28 (plan 2026-10-28-freecad-module, Assumptions).
SCRIPT_SHA256 = "4f7930f406d4ef099bedc5c577fb7cbbb539f2fdc28edb5929f3e9206f362667"
SCRIPT_IMPORTS = {"json", "os", "math", "sys", "FreeCAD", "Mesh", "numpy", "Part"}


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


def declaration():
    return json.loads(read(MODULE, "module.json"))


def skill_text(name):
    return read(NEUTRAL, "skills", name, "SKILL.md")


def reference_text(name):
    return read(NEUTRAL, "skills", name, "reference.md")


def description(name):
    match = re.match(r"---\nname: %s\ndescription: ([^\n]+)\n---\n" % re.escape(name), skill_text(name))
    return match.group(1) if match else None


class Declaration(unittest.TestCase):
    def test_it_verifies_as_a_first_party_module(self):
        result = verify.verify_package(PACKAGE, first_party=True, select=("freecad",), harness_required=False)
        self.assertTrue(result.accepted, [str(p) for p in result.problems])
        self.assertIn("freecad", [m.name for m in result.modules])

    def test_the_description_names_freecad_26_3_and_no_older_version(self):
        text = declaration()["description"]
        self.assertIn("FreeCAD 26.3", text)
        self.assertNotIn("1.1", text)

    def test_it_provides_nothing_and_ships_no_program(self):
        document = declaration()
        self.assertEqual("module", document["type"])
        for field in ("provides", "requires", "helpers", "ships", "commands", "checks", "fills", "writes", "blocks",
                      "slots", "layout", "approval"):
            self.assertNotIn(field, document)

    def test_the_package_lists_it(self):
        self.assertIn("freecad", json.loads(read(PACKAGE, "package.json"))["modules"])

    def test_it_ships_exactly_the_planned_skills(self):
        self.assertEqual(sorted(SKILLS), sorted(os.listdir(os.path.join(NEUTRAL, "skills"))))

    def test_every_file_is_the_declaration_or_a_skill_file(self):
        expected = ["module.json"]
        for name in SKILLS:
            expected += ["harness/neutral/skills/%s/%s" % (name, leaf)
                         for leaf in ("SKILL.md", "reference.md") + tuple(BUNDLED.get(name, ()))]
        found = []
        for base, dirs, files in os.walk(MODULE):
            if base == MODULE:
                dirs.remove("tests")  # the module's own tests are not part of what it installs
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for name in files:
                found.append(os.path.relpath(os.path.join(base, name), MODULE))
        self.assertEqual(sorted(expected), sorted(found))

    def test_the_reader_takes_each_skill_with_its_bundled_files(self):
        files = {}
        for name in SKILLS:
            for leaf in ("SKILL.md", "reference.md") + tuple(BUNDLED.get(name, ())):
                with open(os.path.join(NEUTRAL, "skills", name, leaf), "rb") as handle:
                    files["skills/%s/%s" % (name, leaf)] = handle.read()
        items = neutral.read_items(files)
        self.assertEqual(sorted(SKILLS), sorted(item.name for item in items))
        for item in items:
            self.assertEqual(sorted(("reference.md",) + tuple(BUNDLED.get(item.name, ()))),
                             sorted(bundled.rel for bundled in item.files))

    def test_a_script_bundled_in_a_skill_is_accepted_by_the_reader_and_the_verifier(self):
        """Choice 2 of the plan: the mesh script ships beside a SKILL.md as a plain file, not as a pinned helper."""
        with tempfile.TemporaryDirectory() as tmp:
            package = os.path.join(tmp, "pkg")
            os.makedirs(package)
            with open(os.path.join(package, "package.json"), "w", encoding="utf-8") as handle:
                json.dump({"name": "workbench", "version": "0.1.0", "contract": 1, "modules": ["freecad"]}, handle)
            shutil.copytree(MODULE, os.path.join(package, "freecad"), ignore=shutil.ignore_patterns("tests", "__pycache__"))
            scripts = os.path.join(package, "freecad", "harness", "neutral", "skills", SKILLS[0], "scripts")
            os.makedirs(scripts)
            with open(os.path.join(scripts, "probe.py"), "w", encoding="utf-8") as handle:
                handle.write("print('probe')\n")
            result = verify.verify_package(package, first_party=True, select=("freecad",), harness_required=False)
            self.assertTrue(result.accepted, [str(p) for p in result.problems])
            files = {}
            neutral_dir = os.path.join(package, "freecad", "harness", "neutral")
            for base, _dirs, names in os.walk(neutral_dir):
                for leaf in names:
                    path = os.path.join(base, leaf)
                    with open(path, "rb") as handle:
                        files[os.path.relpath(path, neutral_dir).replace(os.sep, "/")] = handle.read()
            item = [i for i in neutral.read_items(files) if i.name == SKILLS[0]][0]
            self.assertIn("scripts/probe.py", [bundled.rel for bundled in item.files])


class Skills(unittest.TestCase):
    def test_each_has_its_name_and_a_one_line_description(self):
        for name in SKILLS:
            text = description(name)
            self.assertIsNotNone(text, name)
            self.assertGreater(len(text), 40, name)
            self.assertLessEqual(len(text), neutral.MAX_DESCRIPTION_CHARS, name)
            self.assertTrue(text.startswith("Use when "), name)

    def test_the_descriptions_differ(self):
        texts = [description(name) for name in SKILLS]
        self.assertEqual(len(texts), len(set(texts)))

    def test_each_begins_with_its_scope(self):
        for name in SKILLS:
            body = skill_text(name).split("\n---\n", 1)[1]
            opening = body.strip().split("\n\n")[1]  # the paragraph after the heading
            for phrase in ("FreeCAD 26.3", "stop and tell the owner"):
                self.assertIn(phrase, opening, "%s: %s" % (name, phrase))

    def test_each_points_to_its_reference_file(self):
        for name in SKILLS:
            self.assertIn("reference.md", skill_text(name), name)

    def test_the_text_names_no_vendor_harness_or_personal_path(self):
        for name in SKILLS:
            for text in (skill_text(name), reference_text(name)):
                lowered = text.lower()
                for word in ("claude", "codex", "anthropic", "openai", "~/", "/users/", "/home/", ".claude",
                             "superpowers", "global_config", "/opt/"):
                    self.assertNotIn(word, lowered, "%s: %s" % (name, word))

    def test_the_text_sends_the_reader_nowhere_outside_the_project(self):
        for name in SKILLS:
            for text in (skill_text(name), reference_text(name)):
                for word in ("http://", "https://", "curl ", "wget ", "pip install", "npm install", "apt install",
                             "apt-get", "brew install", "sudo ", "download"):
                    self.assertNotIn(word, text.lower(), "%s: %s" % (name, word))

    def test_the_text_does_not_tell_the_agent_to_install_a_program(self):
        for name in SKILLS:
            for text in (skill_text(name), reference_text(name)):
                self.assertIsNone(re.search(r"\binstall(ing)?\b", text, re.IGNORECASE), name)


class Examples(unittest.TestCase):
    """Every python block of a checked skill says how it is run, and a block run headless checks its own result."""

    def test_the_runner_puts_the_skill_folder_where_a_block_names_it(self):
        code = 'sys.path.insert(0, "<skill folder>/scripts")\n'
        self.assertEqual('sys.path.insert(0, "/a/skill/scripts")\n', run_examples.with_folder(code, "/a/skill"))
        self.assertEqual("assert 1\n", run_examples.with_folder("assert 1\n", "/a/skill"))
        for folder in ('/a/"skill', "/a/\\skill", "/a/'skill", "/a/\nskill"):
            with self.assertRaises(ValueError, msg=folder):
                run_examples.with_folder(code, folder)

    def test_the_parser_reads_each_block_with_its_marker(self):
        text = ("intro\n```python\n# run: headless\nassert 1\n```\n"
                "```python\nx = 1\n```\n```bash\nls\n```\n```python\n# run: live\nprint(1)\n```\n")
        self.assertEqual([("headless", "# run: headless\nassert 1\n"), (None, "x = 1\n"),
                          ("live", "# run: live\nprint(1)\n")], run_examples.blocks(text))

    def test_the_checker_names_an_unmarked_block_and_a_headless_block_with_no_assert(self):
        text = ("```python\nx = 1\n```\n```python\n# run: headless\nprint(1)\n```\n"
                "```python\n# run: fragment\nx\n```\n```python\n# run: headless\nif x:\n    assert x\n```\n")
        self.assertEqual(["block 1 has no run marker", "block 2 runs headless but asserts nothing"],
                         run_examples.problems(text))

    def test_an_unknown_marker_is_a_problem(self):
        self.assertEqual(["block 1 has no run marker"], run_examples.problems("```python\n# run: maybe\nassert 1\n```\n"))

    def test_an_assert_that_never_runs_does_not_count(self):
        for body in ("def check():\n    assert 1\n", "class C:\n    assert 1\n", 'NOTE = """\nassert 1\n"""\n',
                     "    assert 1\n"):
            self.assertEqual(["block 1 runs headless but asserts nothing"],
                             run_examples.problems("```python\n# run: headless\n" + body + "```\n"), body)

    def test_a_python_fence_the_parser_cannot_read_is_a_problem(self):
        for fence in ("```py\n", "  ```python\n", "~~~python\n", "```Python\n"):
            text = "```python\n# run: fragment\nx\n```\n" + fence + "x = 1\n```\n"
            self.assertEqual(["2 python fences but 1 blocks read"], run_examples.problems(text), fence)

    def test_every_block_of_a_skill_is_marked_and_a_headless_one_asserts(self):
        for name in SKILLS:
            for leaf in ("SKILL.md", "reference.md"):
                self.assertEqual([], run_examples.problems(read(NEUTRAL, "skills", name, leaf)), "%s/%s" % (name, leaf))

    def test_the_runner_is_not_collected_as_a_test_and_starts_only_freecadcmd_and_git(self):
        with open(run_examples.__file__, encoding="utf-8") as handle:
            text = handle.read()
        self.assertFalse(os.path.basename(run_examples.__file__).startswith("test"))
        for word in ("shell=True", "os.system", "os.popen", "urllib", "socket", "eval("):
            self.assertNotIn(word, text, word)
        tree = ast.parse(text)
        programs = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) and func.value.id == "subprocess":
                self.assertEqual("Popen", func.attr)  # the one place a program starts, inside run()
            if isinstance(func, ast.Name) and func.id == "run":
                first = node.args[0]
                self.assertIsInstance(first, ast.List)
                head = first.elts[0]
                programs.append(head.id if isinstance(head, ast.Name) else head.value)
        self.assertEqual({"command", "git"}, set(programs))
        self.assertIn('shutil.which("freecadcmd")', text)  # `command` is freecadcmd found on the path


class Script(unittest.TestCase):
    """The one script the module ships. It runs only under FreeCAD's own interpreter, so these tests read it as text."""

    def source(self):
        with open(SCRIPT, "rb") as handle:
            return handle.read()

    def test_it_is_byte_identical_to_the_script_that_was_read(self):
        self.assertEqual(SCRIPT_SHA256, hashlib.sha256(self.source()).hexdigest())

    def test_it_is_the_only_script_in_the_module(self):
        found = []
        for base, dirs, files in os.walk(MODULE):
            if base == MODULE:
                dirs.remove("tests")
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            found += [os.path.relpath(os.path.join(base, n), MODULE) for n in files if not n.endswith(".md") and n != "module.json"]
        self.assertEqual(["harness/neutral/skills/freecad-reverse-engineering/scripts/mesh_report.py"], found)

    def test_it_imports_only_what_it_needs(self):
        tree = ast.parse(self.source().decode("utf-8"))
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported |= {alias.name.split(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom):
                imported.add((node.module or "").split(".")[0])
        self.assertEqual(set(), imported - SCRIPT_IMPORTS)

    def test_it_starts_no_program_and_uses_no_network_or_evaluation(self):
        text = self.source().decode("utf-8")
        for word in ("subprocess", "socket", "urllib", "ftplib", "shutil", "http", "os.system", "os.popen",
                     "exec(", "eval(", "__import__"):
            self.assertNotIn(word, text, word)

    def test_it_keeps_its_guard_on_the_json_target(self):
        text = self.source().decode("utf-8")
        for fragment in ("refusing --json target", "os.path.islink(target)", "os.path.abspath(path)", '!= ".json"'):
            self.assertIn(fragment, text, fragment)


class Corrections(unittest.TestCase):
    """What increment H-A of the plan added to earlier skills, after runs in FreeCAD 1.1.4 found it missing or wrong."""

    def test_part_says_a_boolean_returns_a_compound_that_has_no_centre_of_mass(self):
        lines = skill_text("freecad-part").splitlines()
        self.assertTrue(any("Compound" in line and "CenterOfMass" in line for line in lines))

    def test_part_has_a_mirror_and_an_array_section_in_its_reference(self):
        text = reference_text("freecad-part")
        for heading in ("## Mirror a shape", "## Arrays of a shape"):
            self.assertIn(heading, text)

    def test_part_warns_that_a_compound_of_overlapping_copies_is_not_merged(self):
        text = skill_text("freecad-part")
        self.assertIn("does not merge", text)

    def test_the_gmsh_row_of_the_removed_api_table_is_no_longer_marked_read(self):
        rows = [line for line in skill_text("freecad-python").splitlines() if "Gmsh" in line]
        self.assertEqual(1, len(rows))
        self.assertNotIn("(read)", rows[0])


class Corrections26(unittest.TestCase):
    """What plan 2026-12-08-freecad-26-refresh corrected after use in projects and runs on FreeCAD 26.3."""

    def test_macros_end_with_a_plain_main_call_and_say_why_the_guard_fails_for_a_py_file(self):
        text = skill_text("freecad-macros")
        self.assertIn("plain call to `main()`", text)
        self.assertIn("saved as `.py`", text)
        self.assertNotIn('so that the file can also be imported', text)
        self.assertNotIn("a guarded main", description("freecad-macros"))
        macro = re.search(r"MACRO = '''(.*?)'''", reference_text("freecad-macros"), re.DOTALL).group(1)
        self.assertNotIn("__name__", macro)                                # the example macro has no guard
        self.assertEqual("RESULT = main()", macro.strip().splitlines()[-1])  # and ends in a plain call

    def test_python_says_a_script_file_reports_failure_with_exit_status_0(self):
        bullets = {line.split("`")[1]: line for line in skill_text("freecad-python").splitlines()
                   if line.startswith("- `freecadcmd")}
        self.assertIn("exits 0", bullets["freecadcmd script.py"])
        self.assertIn("no traceback", bullets["freecadcmd script.py"])
        self.assertIn("exits 1", bullets["freecadcmd -c \"exec(open('script.py').read())\""])

    def test_python_warns_that_a_script_named_like_a_module_does_not_run(self):
        self.assertIn("does not run at all", skill_text("freecad-python"))

    def test_python_explains_the_year_and_release_version_numbers(self):
        self.assertIn("`YY.N`", skill_text("freecad-python"))

    def test_python_names_the_snap_command_and_its_confinement(self):
        text = skill_text("freecad-python")
        self.assertIn("`freecad.cmd`", text)
        self.assertIn("hidden folder", text)

    def test_mcp_says_a_timed_out_task_can_still_be_read(self):
        for text in (skill_text("freecad-mcp"), reference_text("freecad-mcp")):
            self.assertNotIn("result is lost", text)
            self.assertIn("`get_task_status`", text)

    def test_mcp_describes_the_server_as_run(self):
        text = skill_text("freecad-mcp")
        self.assertIn("was run against server and addon 0.1.33", text)
        self.assertNotIn("was not run for this module", text)
        self.assertNotIn("read from the server's source", text)
        self.assertIn("rollback", text)
        sections = re.findall(r"^## (.*)$", text, re.MULTILINE)
        for section in ("Choose the tool", "The namespace persists", "Timeouts and get_task_status", "Rollback", "Views"):
            self.assertIn(section, sections)                  # run, so not marked (read)
        self.assertNotIn("# (read)", reference_text("freecad-mcp"))   # no block left unrun

    def test_partdesign_says_removing_the_tip_feature_leaves_the_tip_none(self):
        text = skill_text("freecad-partdesign")
        self.assertIn("`body.Tip` as `None`", text)
        self.assertIn("`body.removeObject(feature)`", text)
        self.assertIn("assert body.Tip is None", reference_text("freecad-partdesign"))

    def test_partdesign_warns_that_a_fillet_breaks_when_its_edge_is_cut_and_the_body_hides_it(self):
        text = skill_text("freecad-partdesign")
        self.assertIn("Invalid edge link", text)
        self.assertIn("A change that cuts through a filleted edge breaks it", text)
        self.assertIn("the Body keeps its last good shape", text)
        self.assertIn("a round drawn as an arc in the sketch", text)
        reference = reference_text("freecad-partdesign")
        self.assertIn('assert "Invalid" in fillet.State', reference)
        self.assertIn("assert body.Shape.Volume == before", reference)

    def test_part_says_a_bodys_shape_is_also_a_compound_without_center_of_mass(self):
        text = skill_text("freecad-part")
        self.assertIn("the shape of a PartDesign Body", text)
        self.assertIn("no `CenterOfMass`", text)
        self.assertIn('assert shape.ShapeType == "Compound"', reference_text("freecad-part"))

    def test_parameters_says_a_failed_feature_leaves_the_body_shape_stale(self):
        text = skill_text("freecad-parameters")
        self.assertIn("last good shape", text)
        self.assertIn("`Invalid`", text)
        self.assertIn('assert "Invalid" in', reference_text("freecad-parameters"))

    def test_inspection_says_check_true_can_fail_where_is_valid_passes(self):
        text = skill_text("freecad-measure-and-inspection")
        self.assertIn("call it beside `isValid()`", text)
        self.assertIn("overshoot", text)
        self.assertIn("round(flush_top, 3) == 375.0", reference_text("freecad-measure-and-inspection"))
        reference = reference_text("freecad-measure-and-inspection")
        self.assertIn(".check(True)", reference)
        self.assertIn("isValid()", reference)

    def test_inspection_says_how_scripts_reach_mass_properties(self):
        self.assertIn("no scripting entry point", skill_text("freecad-measure-and-inspection"))
        self.assertIn('PrincipalProperties["Moments"]', reference_text("freecad-measure-and-inspection"))

    def test_mesh_says_cross_sections_of_an_unrepaired_mesh_break_up(self):
        text = skill_text("freecad-mesh")
        self.assertIn("`crossSections` on an unrepaired mesh returns fragments", text)
        self.assertIn("one closed polyline", text)
        self.assertIn(".crossSections(", reference_text("freecad-mesh"))

    def test_mesh_gives_the_shape_of_self_intersections(self):
        text = skill_text("freecad-mesh")
        self.assertIn("`getSelfIntersections()`", text)
        self.assertIn("two facet indices", text)
        self.assertIn(".getSelfIntersections()", reference_text("freecad-mesh"))

    def test_fem_says_how_the_solver_options_and_hexahedra_are_set(self):
        text = skill_text("freecad-fem")
        self.assertIn("`GeometricalNonlinearity = False`", text)
        self.assertIn('`SubdivisionAlgorithm = "All Hexahedra"`', text)
        self.assertIn("`run_fem_solver`", text)
        self.assertIn("Fem::FemPostPipeline", text)
        reference = reference_text("freecad-fem")
        self.assertIn('SubdivisionAlgorithm = "All Hexahedra"', reference)
        self.assertIn("run_fem_solver(", reference)

    def test_assembly_says_how_a_rigid_group_is_made_and_what_a_solve_returns(self):
        text = skill_text("freecad-assembly")
        self.assertIn("`JointObject.RigidGroupJoint`", text)
        self.assertIn("Placement1", text)
        reference = reference_text("freecad-assembly")
        self.assertIn("JointObject.RigidGroupJoint(", reference)
        self.assertIn("ObjectsToRigidGroup", reference)

    def test_draft_says_the_camel_case_names_are_deprecated_and_how_to_fuse_array_copies(self):
        text = skill_text("freecad-draft")
        self.assertIn("deprecated since FreeCAD 26.3", text)
        self.assertIn("28.3", text)
        self.assertIn("`fuse([...])`", text)
        self.assertNotIn("same function objects", text)
        reference = reference_text("freecad-draft")
        self.assertIn("DeprecationWarning", reference)
        self.assertIn("axis=V(0, 1, 0)", reference)

    def test_the_addon_skills_name_the_versions_they_were_run_with_and_the_position_keyword(self):
        curves = skill_text("freecad-curves")
        self.assertIn("Curves 0.7.1", curves)
        self.assertIn("FreeCAD MCP server", curves)
        shapes = skill_text("freecad-curved-shapes")
        self.assertIn("Curved Shapes 1.00.15", shapes)
        self.assertIn("`Position=[0.0 ... 1.0]`", shapes)
        self.assertIn("Position=[0.0, 0.5, 1.0]", reference_text("freecad-curved-shapes"))

    def test_the_gui_skill_says_how_to_keep_a_zoom_and_which_examples_ran_live(self):
        text = skill_text("freecad-gui-and-workbenches")
        self.assertIn('`saveImage(path, width, height, "Current")`', text)
        self.assertIn("`get_view` with `focus_object`", text)
        reference = reference_text("freecad-gui-and-workbenches")
        self.assertIn("# run: live", reference)
        self.assertIn("FreeCADGui.removeWorkbench", reference)


class Routing(unittest.TestCase):
    def table(self):
        text = skill_text("freecad-python")
        match = re.search(r"^## Which skill to load\n(.*?)(?=^## )", text, re.S | re.M)
        self.assertIsNotNone(match, "freecad-python has no 'Which skill to load' section")
        return match.group(1)

    def test_the_routing_table_names_every_other_skill_exactly_once(self):
        section = self.table()
        rows = [line for line in section.splitlines() if line.startswith("|") and not line.startswith("|---")][1:]
        named = []
        for row in rows:
            named.extend(re.findall(r"`(freecad-[a-z-]+)`", row.split("|")[2]))
        self.assertEqual(sorted(name for name in SKILLS if name != "freecad-python"), sorted(named))
        for row in rows:
            self.assertGreaterEqual(len(row.split("|")[1].strip()), 15, row)       # a task, not an empty cell

    def test_the_table_row_of_the_headless_test_and_of_a_plain_fillet_are_there(self):
        rows = {re.findall(r"`(freecad-[a-z-]+)`", r.split("|")[2])[0]: r for r in self.table().splitlines()
                if r.startswith("| ") and "`freecad-" in r}
        self.assertIn("headless", rows["freecad-mcp"])
        self.assertIn("fillet", rows["freecad-part"])
        self.assertIn("fillet", rows["freecad-partdesign"])
        self.assertIn("cross-sections", rows["freecad-mesh"])

    def test_the_section_says_to_load_the_skill_before_the_first_freecad_call(self):
        self.assertIn("before the first FreeCAD call", self.table())

    def test_the_python_skill_is_the_one_a_start_of_any_freecad_script_loads(self):
        text = description("freecad-python")
        self.assertIn("any FreeCAD", text)
        self.assertIn("headless", text)
        self.assertIn("table", text)

    def test_descriptions_carry_the_words_a_request_uses(self):
        self.assertIn("attach", description("freecad-sketcher"))
        self.assertIn("plane", description("freecad-sketcher"))
        self.assertIn("fillet", description("freecad-part"))
        self.assertIn("fillet", description("freecad-partdesign"))
        self.assertIn("live", description("freecad-mcp"))
        self.assertIn("headless", description("freecad-mcp"))
        self.assertIn("cross-section", description("freecad-mesh"))
        self.assertNotIn("section", description("freecad-reverse-engineering"))     # it teaches none; the mesh skill does

    def opening(self, name):
        body = skill_text(name).split("\n---\n", 1)[1]
        return body.strip().split("\n\n")[1]

    def test_the_skills_a_trial_loaded_say_to_load_the_python_skill_first(self):
        for name in ("freecad-mcp", "freecad-partdesign"):
            opening = self.opening(name)
            self.assertTrue(opening.startswith("Before the first FreeCAD call, load `freecad-python`"), name)
            self.assertIn("`freecad-sketcher`", opening, name)
        self.assertIn("`freecad-sketcher` and `freecad-partdesign`", self.opening("freecad-mcp"))
        self.assertIn("a Pad, Pocket or other sketch-based feature", self.opening("freecad-partdesign"))

    def test_the_partdesign_opening_names_the_mcp_skill_for_a_live_run(self):
        self.assertIn("`freecad-mcp`", self.opening("freecad-partdesign"))



class RunnerCopy(unittest.TestCase):
    """The runner runs every block against a temporary copy of the skills (plan `2026-12-09-freecad-runner-writes-no-bytecode`)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.source = os.path.join(self.tmp.name, "skills")
        skill = os.path.join(self.source, "freecad-demo")
        os.makedirs(os.path.join(skill, "scripts", "__pycache__"))
        with open(os.path.join(skill, "reference.md"), "w", encoding="utf-8") as handle:
            handle.write("# Demo\n\n```python\n# run: headless\nfolder = \"<skill folder>\"\n```\n")
        with open(os.path.join(skill, "scripts", "helper.py"), "w", encoding="utf-8") as handle:
            handle.write("X = 1\n")
        with open(os.path.join(skill, "scripts", "__pycache__", "helper.cpython-313.pyc"), "wb") as handle:
            handle.write(b"x")
        os.symlink("helper.py", os.path.join(skill, "scripts", "link.py"))

    def run_main(self, recorder, which="/bin/freecadcmd", argv=None):
        out = io.StringIO()
        with mock.patch("shutil.which", return_value=which), \
                mock.patch.object(run_examples, "provenance", return_value=[]), \
                mock.patch.object(run_examples, "run_block", recorder), \
                mock.patch.object(tempfile, "TemporaryDirectory", wraps=tempfile.TemporaryDirectory) as made, \
                contextlib.redirect_stdout(out):
            try:
                code = run_examples.main(argv if argv is not None else ["--skills-dir", self.source, "freecad-demo"])
            finally:
                self.made = made
                self.out = out.getvalue()
        return code

    def recorder(self, seen, raises=False):
        def record(command, code, timeout):
            folder = re.search(r'folder = "(.*)"', code).group(1)
            skill = os.path.join(folder, "scripts")
            seen.append({
                "folder": folder,
                "files": sorted(os.listdir(skill)),
                "link": os.path.islink(os.path.join(skill, "link.py")),
                "cache": os.path.exists(os.path.join(skill, "__pycache__")),
            })
            with open(os.path.join(skill, "written.txt"), "w", encoding="utf-8") as handle:
                handle.write("from a block\n")
            if raises:
                raise RuntimeError("a block failed hard")
            return True, ""
        return record

    def test_a_block_is_run_in_a_copy_that_is_gone_afterwards_and_what_it_writes_stays_in_it(self):
        seen = []
        self.assertEqual(0, self.run_main(self.recorder(seen)))
        self.made.assert_called_once()
        folder = seen[0]["folder"]
        self.assertNotEqual(os.path.join(self.source, "freecad-demo"), folder)
        self.assertEqual(["helper.py", "link.py"], seen[0]["files"])
        self.assertFalse(os.path.exists(folder))
        self.assertEqual(["__pycache__", "helper.py", "link.py"], sorted(os.listdir(os.path.join(self.source, "freecad-demo", "scripts"))))

    def test_the_copy_leaves_out_a_cache_and_keeps_a_link_as_a_link(self):
        seen = []
        self.run_main(self.recorder(seen))
        self.assertFalse(seen[0]["cache"])
        self.assertTrue(seen[0]["link"])

    def test_the_copy_is_gone_when_a_block_raises(self):
        seen = []
        with self.assertRaises(RuntimeError):
            self.run_main(self.recorder(seen, raises=True))
        self.assertFalse(os.path.exists(seen[0]["folder"]))

    def test_without_freecadcmd_no_copy_is_made(self):
        seen = []
        self.assertEqual(2, self.run_main(self.recorder(seen), which=None))
        self.assertEqual([], seen)
        self.made.assert_not_called()

    def test_an_unknown_skill_exits_before_any_copy(self):
        seen = []
        with self.assertRaises(SystemExit):
            with contextlib.redirect_stderr(io.StringIO()):
                self.run_main(self.recorder(seen), argv=["--skills-dir", self.source, "nope"])
        self.made.assert_not_called()

    def test_the_note_names_the_folder_the_skills_were_copied_from(self):
        self.run_main(self.recorder([]))
        self.assertIn(self.source, self.out)
        self.assertIn("temporary copy", self.out)


class Claims(unittest.TestCase):
    """What increment A of plan `2026-12-09-freecad-unverified-claims` found by running FreeCAD 26.3 on claims left unchecked."""

    def reference(self, name):
        return read(NEUTRAL, "skills", name, "reference.md")

    def test_twist_is_one_total_angle_and_twists_a_list_with_one_angle_per_rib(self):
        text = skill_text("freecad-curved-shapes")
        for phrase in ("`Twist` is one angle", "`Twists` is a list of one angle per rib", "`Twists` is used and `Twist` is ignored"):
            self.assertIn(phrase, text, phrase)
        reference = self.reference("freecad-curved-shapes")
        self.assertIn("Twists=[", reference)
        self.assertIn("def rotated(", reference)

    def test_the_defaults_of_make_array_are_asserted_in_the_reference(self):
        reference = self.reference("freecad-draft")
        for text in ('inspect.signature(Draft.makeArray)', '"arg4": None', '"name": "Array"', '"use_link": False'):
            self.assertIn(text, reference, text)

    def test_a_workbench_folder_is_loaded_through_the_user_data_variable_and_the_gui_half_is_marked(self):
        skill = skill_text("freecad-gui-and-workbenches")
        self.assertIn("FREECAD_USER_DATA", skill)
        self.assertRegex(skill, r"`InitGui\.py`[^.\n]*was not checked")
        reference = self.reference("freecad-gui-and-workbenches")
        self.assertIn("FREECAD_USER_DATA", reference)
        self.assertIn("subprocess.run", reference)
        self.assertNotIn("which was not run", skill)
        self.assertIn("segmentation fault", skill)
        self.assertIn('not os.path.exists(os.path.join(empty, "Mod"))', reference)


class LiveClaims(unittest.TestCase):
    """The claims that were checked in a GUI session: the text says what was seen and the reference holds the live block."""

    def gui(self):
        return (read(NEUTRAL, "skills", "freecad-gui-and-workbenches", "SKILL.md"),
                read(NEUTRAL, "skills", "freecad-gui-and-workbenches", "reference.md"))

    def test_a_ui_file_is_loaded_in_a_gui_session_and_the_block_is_live(self):
        skill, reference = self.gui()
        self.assertNotIn("that it loads there was not checked", skill)
        self.assertIn("segmentation fault", skill)
        self.assertIn("QtUiTools", reference)
        self.assertIn("QUiLoader().load(", reference)

    def test_children_are_claimed_into_the_tree_after_the_event_loop_has_run(self):
        skill, reference = self.gui()
        self.assertIn("`claimChildren` returns the objects to nest", skill)
        self.assertIn("even after `processEvents`", skill)
        self.assertIn("a shorter wait was not tried", skill)
        self.assertIn("QEventLoop", reference)
        self.assertIn("def claimChildren(self)", reference)

    def test_the_colour_properties_are_read_back_and_diffuse_color_is_not_called_removed(self):
        skill, reference = self.gui()
        self.assertNotIn("the removed `DiffuseColor`", skill)
        self.assertIn("`ShapeColor` is not in `PropertiesList`", skill)
        self.assertIn("is a percent that is clamped to 0 to 100", skill)
        self.assertIn("vo.DiffuseColor = ", reference)
        for text in ("vo.ShapeColor = ", "vo.ShapeAppearance", "vo.Transparency = 150", "vo.Transparency = -5"):
            self.assertIn(text, reference)

    def test_the_camera_is_read_changed_and_put_back_in_a_live_block(self):
        skill, reference = self.gui()
        self.assertIn("`getCamera` returns Open Inventor text", skill)
        self.assertIn("view.setCamera(", reference)
        self.assertIn("view.setCamera(original)", reference)

    def test_the_default_solver_setting_decides_what_a_new_analysis_gets_and_each_solver_command_makes_its_own(self):
        skill = read(NEUTRAL, "skills", "freecad-fem", "SKILL.md")
        reference = read(NEUTRAL, "skills", "freecad-fem", "reference.md")
        for gone in ("has no scripting entry point", "with the default preferences", "The GUI makes no solver by default",
                     "one of them opened a dialog"):
            self.assertNotIn(gone, skill)
        for text in ("`DefaultSolver`", "Mod/Fem/General", "`get_default_solver()`", '`FreeCADGui.runCommand("FEM_Analysis")`',
                     "an empty `Group`", "`SolverCalculiX`, `SolverElmer`, `SolverMystran` and `SolverZ88`",
                     "other values were not run", "`FreeCADGui.Control.closeDialog()`", "showed no message box",
                     "was not reproduced", "FEM_SolverControl", "FEM_SolverRun", "while the setting was unset",
                     "removing it when it was unset", "made no difference at 0", "empty when listed later",
                     "which of the two made it was not checked", "added no object", "ran without a hang"):
            self.assertIn(text, skill)
        self.assertIn("Every example in `reference.md` was run headless on FreeCAD 26.3.0 and asserts its result, including the "
                      "solver, except the last two blocks, which were run in a GUI session", skill)
        self.assertIn("The last two blocks start", reference)
        self.assertIn("# run: live", reference)
        self.assertIn("Selection.getSelection()", reference)
        self.assertIn("get_default_solver() is None", reference)          # the solvers block needs the setting unset
        for command in ("FEM_Analysis", "FEM_SolverCalculiX", "FEM_SolverCalculiXCcxTools", "FEM_SolverElmer",
                        "FEM_SolverMystran", "FEM_SolverZ88"):
            self.assertIn(command, reference)
        self.assertNotIn('"FEM_SolverRun"', reference)                      # the run that can hold the GUI is not in a block
        self.assertNotIn('"FEM_SolverControl"', reference)

    def test_the_block_that_sets_the_default_solver_reads_it_first_and_puts_it_back_in_a_finally(self):
        reference = read(NEUTRAL, "skills", "freecad-fem", "reference.md")
        block = reference[reference.index("## The default solver setting"):]
        self.assertLess(block.index('GetInt("DefaultSolver", 0)'), block.index('SetInt("DefaultSolver"'))
        self.assertIn("finally:", block)
        self.assertGreater(block.index('RemInt("DefaultSolver")'), block.index("finally:"))
        for text in ("settings.get_default_solver()", "makeMeshGmsh", "# run: live", "disposable document",
                      "assert not doc.Objects", 'assert "DefaultSolver" in list(group.GetInts())',
                      '1: ("CalculiX", ["SolverCalculiX"])', '2: ("Elmer", ["SolverElmer"])',
                      '3: ("Mystran", ["SolverMystran"])', '4: ("Z88", ["SolverZ88"])', "0: (None, [])"):
            self.assertIn(text, block)
        self.assertNotIn("FEM_SolverRun", block)
        self.assertNotIn("FEM_SolverControl", block)


if __name__ == "__main__":
    unittest.main()
