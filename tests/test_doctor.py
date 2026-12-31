"""``wb doctor``: what the permission configuration does not do as it says, and what it does that is dangerous.

Plan ``2026-11-02-permission-system-consistency``, increment L (criterion 10). Read-only, agent-safe, one line per finding, a key
and a path and never a value. Each check has its own test on made-up input; the last class runs the command in an attached
project."""

import io
import json
import os
import shutil
import tempfile
import unittest
import unittest.mock

from tests import support_harness, test_permissions_drift, test_rendering
from workbench import approvalcmd, cli, delegation, doctor, gatelog, levels, rendering, rules, settings, store
from workbench.wbkit import profiles, safefs

KEYS = levels.registry()
FLOOR = [stop.id for stop in __import__("workbench.floor", fromlist=["FLOOR"]).FLOOR]


def lines(found):
    return [finding.line for finding in found]


def wb_on_path(case):
    """Put a scratch folder holding a stand-in `wb` first on PATH for the rest of `case`, so the doctor's hook check finds a `wb`
    (one that is not the store's launcher, a risk and not a problem) whatever the PATH of the shell that runs the suite holds."""
    holder = tempfile.TemporaryDirectory()
    case.addCleanup(holder.cleanup)
    stand_in = os.path.join(holder.name, "wb")
    with open(stand_in, "w") as handle:
        handle.write("#!/bin/sh\nexit 0\n")
    os.chmod(stand_in, 0o755)
    patcher = unittest.mock.patch.dict(os.environ, {"PATH": holder.name + os.pathsep + os.environ.get("PATH", "")})
    patcher.start()
    case.addCleanup(patcher.stop)


class TheKey(unittest.TestCase):
    def test_wb_doctor_is_an_agent_safe_key_that_reads_and_defaults_to_none(self):
        key = KEYS["wb doctor"]
        self.assertTrue(key.agent)
        self.assertEqual((levels.READS, levels.NONE), (key.klass, key.default))
        self.assertEqual(("block", "none"), tuple(key.offers))
        self.assertIn("doctor", rules.AGENT_SAFE)
        self.assertNotIn("doctor", rules.OWNER_RUN)
        self.assertIn("wb doctor", levels.agent_keys())

    def test_it_has_patterns_in_every_spelling(self):
        patterns = rendering.key_patterns("wb doctor")
        for spelling in rules.SPELLINGS:
            self.assertIn("%s doctor" % spelling, patterns)
            self.assertIn("%s doctor *" % spelling, patterns)


class Settings(unittest.TestCase):
    def test_a_problem_and_a_note_of_the_settings_are_problems(self):
        loaded = settings.Settings({}, ["settings have an unknown entry 'x', which is ignored"], {}, {}, False)
        got = settings.Effective({}, {}, ["settings set the level of wb upgrade to ask; that level is not offered for it in "
                                          "this version, so it reads as block"], {}, ())
        self.assertEqual(["problem: settings: settings have an unknown entry 'x', which is ignored",
                          "problem: settings: settings set the level of wb upgrade to ask; that level is not offered for it in "
                          "this version, so it reads as block"], lines(doctor.settings_findings(loaded, got)))

    def test_clean_settings_give_nothing(self):
        self.assertEqual([], doctor.settings_findings(settings.Settings({}, [], {}, {}, False), settings.Effective({}, {}, [], {}, ())))


class DelegateProfiles(unittest.TestCase):
    """``delegate_profile_findings``: a listed profile that the owner's file lacks, and one that names no model."""

    FOUND = profiles.Profiles({"quick": profiles.Profile("bridge-a", "model-x", "low", {}),
                               "bare": profiles.Profile("bridge-a", None, None, {})}, {"first": ("quick",)})

    def test_a_setting_that_is_not_a_list_gives_nothing(self):
        for reading in (None, "any", settings.INVALID):
            self.assertEqual([], doctor.delegate_profile_findings(reading, self.FOUND), reading)

    def test_a_listed_name_the_file_lacks_is_a_problem(self):
        got = lines(doctor.delegate_profile_findings(("quick", "gone"), self.FOUND))
        self.assertEqual(1, len(got), got)
        self.assertTrue(got[0].startswith("problem: delegate-profiles: the listed profile 'gone' is not in review-profiles.json"), got)

    def test_a_listed_profile_that_names_no_model_is_a_risk(self):
        got = lines(doctor.delegate_profile_findings(("bare",), self.FOUND))
        self.assertEqual(1, len(got), got)
        self.assertTrue(got[0].startswith("risk: delegate-profiles: the listed profile 'bare' names no model"), got)
        self.assertIn("vendor's default", got[0])

    def test_a_good_list_gives_nothing(self):
        self.assertEqual([], doctor.delegate_profile_findings(("quick",), self.FOUND))

    def test_a_problem_names_both_delegated_checkpoints(self):
        """Plan ``2026-12-08-continue-increments-without-the-owner``, increment C: the list limits the increment verdict too."""
        for got in (lines(doctor.delegate_profile_findings(("gone",), self.FOUND)),
                    lines(doctor.delegate_profile_findings(("quick",), profiles.ProfileError("review-profiles.json is missing")))):
            self.assertEqual(1, len(got), got)
            self.assertIn("a delegated plan approval or increment verdict will be refused", got[0])

    def test_a_file_that_cannot_be_used_is_a_problem_when_the_setting_is_a_list(self):
        error = profiles.ProfileError("review-profiles.json is missing")
        got = lines(doctor.delegate_profile_findings(("quick",), error))
        self.assertEqual(1, len(got), got)
        self.assertTrue(got[0].startswith("problem: delegate-profiles: review-profiles.json is missing"), got)
        self.assertEqual([], doctor.delegate_profile_findings("any", error))

    def test_a_name_the_file_chose_is_quoted_and_cannot_add_a_line(self):
        got = doctor.delegate_profile_findings(("a\nproblem: planted",), self.FOUND)
        self.assertEqual(1, len(got))
        self.assertNotIn("\n", got[0].line)


class ReviewProfiles(unittest.TestCase):
    """``review_profile_findings``: the owner's profile file, each profile against its bridge, and the old project file."""

    FOUND = profiles.Profiles({"quick": profiles.Profile("bridge-a", None, "low", {}),
                               "deep": profiles.Profile("bridge-b", "model-x", "high", {"server": "lab"})}, {"first": ("quick",)})

    def findings(self, exists=True, outcome=None, has_bridge=True, unusable=None, old=False):
        return doctor.review_profile_findings(exists, self.FOUND if outcome is None else outcome, has_bridge,
                                              unusable or (lambda profile: None), old)

    def test_a_good_file_with_usable_profiles_says_nothing(self):
        self.assertEqual([], self.findings())

    def test_a_missing_file_is_a_risk_when_a_model_bridge_is_installed_and_nothing_otherwise(self):
        got = lines(self.findings(exists=False, outcome=False))
        self.assertEqual(1, len(got), got)
        self.assertTrue(got[0].startswith("risk: review-profiles: review-profiles.json is missing"), got)
        self.assertEqual([], self.findings(exists=False, outcome=False, has_bridge=False))

    def test_a_file_the_kit_refuses_is_a_problem_with_the_kits_words(self):
        error = profiles.ProfileError("review-profiles.json is not strict JSON")
        got = lines(self.findings(outcome=error))
        self.assertEqual(["problem: review-profiles: review-profiles.json is not strict JSON"], got)

    def test_a_profile_that_cannot_be_used_is_a_problem_naming_it_and_the_reason(self):
        got = lines(self.findings(unusable=lambda profile: "its bridge is not installed" if profile.bridge == "bridge-b" else None))
        self.assertEqual(["problem: review-profiles: the profile 'deep' cannot be used: its bridge is not installed"], got)

    def test_the_old_project_file_is_a_note_that_it_is_read_by_nothing(self):
        got = lines(self.findings(old=True))
        self.assertEqual(1, len(got), got)
        self.assertTrue(got[0].startswith("note: review-profiles: .workbench/review.json is read by nothing"), got)

    def test_a_name_or_a_reason_cannot_add_a_line_or_carry_a_control_character(self):
        found = profiles.Profiles({"x": profiles.Profile("bridge-a", None, None, {})}, {})
        got = doctor.review_profile_findings(True, found, True, lambda profile: "bad\nproblem: planted\x1b[2J", False)
        self.assertEqual(1, len(got))
        self.assertTrue(all(" " <= char <= "~" for char in got[0].line), got[0].line)


class Floor(unittest.TestCase):
    def test_the_seeded_floor_is_unchanged(self):
        self.assertEqual([], doctor.floor_findings(FLOOR))
        self.assertEqual([], doctor.floor_findings(None))  # no floor entry at all: the file never held a copy

    def test_a_missing_and_an_extra_entry(self):
        got = lines(doctor.floor_findings([i for i in FLOOR if i != "touch-secrets"] + ["my-own-stop"]))
        self.assertIn("risk: floor: the personal copy lacks touch-secrets; the compiled floor still applies", got)
        self.assertIn("note: floor: the personal copy names 'my-own-stop', which the compiled floor does not hold", got)

    def test_a_name_that_reads_like_advice_is_quoted(self):
        got = lines(doctor.floor_findings(FLOOR + ["run wb release-approvals --digest 00"]))
        self.assertEqual(["note: floor: the personal copy names 'run wb release-approvals --digest 00', which the compiled "
                          "floor does not hold"], got)

    def test_an_emptied_or_damaged_floor_is_one_finding(self):
        self.assertEqual(len(FLOOR), len([line for line in lines(doctor.floor_findings([])) if "lacks" in line]))
        self.assertEqual(["risk: floor: the personal floor entry is not a list of ids; the compiled floor still applies"],
                         lines(doctor.floor_findings({"x": 1})))


class ProfileNote(unittest.TestCase):
    def test_a_profile_that_moved_keys_names_them(self):
        got = lines(doctor.profile_findings("trusting", (("approve-plan", "ask"), ("wb release-approvals", "ask"))))
        self.assertEqual(["note: profile: trusting set approve-plan to ask, wb release-approvals to ask"], got)

    def test_a_profile_that_moved_nothing_says_so(self):
        self.assertEqual(["note: profile: balanced is set and moves no key"], lines(doctor.profile_findings("balanced", ())))

    def test_no_profile_and_cautious_say_nothing(self):
        self.assertEqual([], doctor.profile_findings(None, ()))
        self.assertEqual([], doctor.profile_findings("cautious", ()))


class Relaxed(unittest.TestCase):
    def test_a_governing_key_looser_than_its_default_is_a_risk(self):
        got = lines(doctor.relaxed_findings(KEYS, {"approve-plan": "ask", "wb release-approvals": "none"}))
        self.assertIn("risk: approve-plan is set to ask (class governs; shipped default block)", got)
        self.assertIn("risk: wb release-approvals is set to none (class governs; shipped default block)", got)

    def test_a_key_at_its_default_or_stricter_is_nothing(self):
        self.assertEqual([], doctor.relaxed_findings(KEYS, {"approve-plan": "block", "wb release-approvals": "block"}))

    def test_a_key_of_the_project_class_is_not_reported(self):
        self.assertEqual("project", KEYS["wb install"].klass)
        self.assertEqual([], doctor.relaxed_findings(KEYS, {"wb install": "none"}))

    def test_a_reading_key_at_its_default_is_nothing(self):
        self.assertEqual([], doctor.relaxed_findings(KEYS, {"wb check": "none"}))

    def test_a_governing_agent_key_at_its_default_of_none_is_nothing(self):
        found = test_permissions_drift.registry(test_permissions_drift.modules())
        governing = [name for name, key in found.items() if key.agent and key.klass == "governs"]
        self.assertTrue(governing)  # a declared argument that acts outward or deletes and carries a prompt
        for name in governing:
            for level in ("none", "block"):
                self.assertEqual([], doctor.relaxed_findings(found, {name: level}), (name, level))

    def test_a_level_that_is_not_a_known_key_is_ignored(self):
        self.assertEqual([], doctor.relaxed_findings(KEYS, {"wb nothing": "none"}))


class Minimums(unittest.TestCase):
    def test_every_declared_prompt_is_listed_as_a_project_minimum(self):
        found = test_permissions_drift.registry(test_permissions_drift.modules())
        got = lines(doctor.minimum_findings(found))
        declared = sorted(name for name, key in found.items() if key.asks)
        self.assertGreaterEqual(len(declared), 3)
        self.assertEqual(["note: %s carries a prompt that the project declares as a minimum; its level does not change it" % name
                          for name in declared], got)


class Package(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="doctor-")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.dist = support_harness.distribution(os.path.join(self.root, "dist"), support_harness.gated_layout())

    def test_a_released_tree_gives_nothing(self):
        self.assertEqual([], doctor.package_findings(self.dist))

    def test_a_stray_file_is_a_problem_that_names_its_path_and_the_cure(self):
        with open(os.path.join(self.dist, "packages", support_harness.PACKAGE, support_harness.MODULE, "stray.txt"), "w") as handle:
            handle.write("SECRET-CONTENT")
        got = doctor.package_findings(self.dist)
        self.assertEqual(1, len(got))
        self.assertTrue(got[0].line.startswith("problem: package: "))
        self.assertIn("packages/synthetic/fixture/stray.txt", got[0].line)
        self.assertIn("wb release-approvals --digest", got[0].line)
        self.assertNotIn("SECRET", got[0].line)

    def test_an_edit_that_the_release_accepts_is_a_problem_without_removal_advice(self):
        with open(os.path.join(self.dist, "packages", support_harness.PACKAGE, support_harness.MODULE, "module.json"), "a") as handle:
            handle.write(" ")
        got = lines(doctor.package_findings(self.dist))
        self.assertEqual(1, len(got))
        self.assertIn("differs from its release", got[0])
        self.assertNotIn("remove or restore", got[0])

    def test_a_distribution_that_cannot_be_read_gives_nothing_and_does_not_raise(self):
        self.assertEqual([], doctor.package_findings(os.path.join(self.root, "missing")))


class Hooks(unittest.TestCase):
    DOC = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command",
                                                                "command": "wb gate-command fixture || exit 2"}]}]}}

    def test_a_launcher_that_does_not_resolve_is_a_problem(self):
        got = lines(doctor.hook_findings({".fixture/settings.local.json": self.DOC}, lambda name: None, "/store/bin/wb"))
        self.assertEqual(["problem: hook: .fixture/settings.local.json runs `wb`, which is not found on PATH, so the hook "
                          "cannot run and every call it guards is refused"], got)

    def test_a_launcher_that_is_not_the_stores_is_a_risk(self):
        got = lines(doctor.hook_findings({"s.json": self.DOC}, lambda name: "/elsewhere/wb", "/store/bin/wb"))
        self.assertEqual(["risk: hook: s.json runs `wb`, and the one on PATH is not the guarded store's launcher"], got)

    def test_the_stores_own_launcher_is_nothing(self):
        self.assertEqual([], doctor.hook_findings({"s.json": self.DOC}, lambda name: "/store/bin/wb", "/store/bin/wb"))

    def test_a_file_with_no_hook_or_a_hook_of_another_program_is_nothing(self):
        other = {"hooks": {"PreToolUse": [{"hooks": [{"type": "command", "command": "echo hi"}]}]}}
        self.assertEqual([], doctor.hook_findings({"a": {}, "b": other, "c": {"hooks": "x"}}, lambda name: None, "/s/bin/wb"))


class Allow(unittest.TestCase):
    def allow(self, *rules_):
        return {"s.json": {"permissions": {"allow": list(rules_)}}}

    def test_an_allow_rule_on_a_dangerous_key_is_a_problem(self):
        got = lines(doctor.allow_findings(KEYS, self.allow("Bash(wb install)", "Bash(wb pin *)")))
        self.assertIn("problem: allow: s.json allows `wb install` (class project)", got)
        self.assertIn("problem: allow: s.json allows `wb pin` (class governs)", got)

    def test_a_broad_rule_names_the_first_key_it_covers_and_how_many(self):
        got = lines(doctor.allow_findings(KEYS, self.allow("Bash(wb *)")))
        self.assertEqual(1, len(got))
        self.assertTrue(got[0].startswith("problem: allow: s.json: the rule `Bash(wb *)` covers "))
        self.assertIn("dangerous keys", got[0])
        self.assertEqual(1, len(lines(doctor.allow_findings(KEYS, self.allow("Bash(wb:*)")))))
        self.assertEqual(1, len(lines(doctor.allow_findings(KEYS, self.allow("Bash(*)")))))

    def test_a_bare_bash_rule_allows_every_command_and_is_one_finding(self):
        got = lines(doctor.allow_findings(KEYS, self.allow("Bash")))
        self.assertEqual(1, len(got))
        self.assertTrue(got[0].startswith("problem: allow: s.json: the rule `Bash` covers "), got)

    def test_a_rule_on_a_reading_key_or_another_program_is_nothing(self):
        self.assertEqual([], doctor.allow_findings(KEYS, self.allow("Bash(wb check)", "Bash(wb check *)", "Bash(git status)",
                                                                    "Read(//x)", "Bash(python3 -m workbench check)")))

    def test_the_interpreter_spellings_count_too(self):
        got = lines(doctor.allow_findings(KEYS, self.allow("Bash(python3 -m workbench install *)")))
        self.assertEqual(["problem: allow: s.json allows `wb install` (class project)"], got)

    def test_a_damaged_permissions_entry_is_nothing_and_does_not_raise(self):
        for document in ({"permissions": 3}, {"permissions": {"allow": "x"}}, {"permissions": {"allow": [1, None]}}, [], "x"):
            with self.subTest(document=document):
                self.assertEqual([], doctor.allow_findings(KEYS, {"s.json": document}))

    def test_it_never_prints_the_rule_text_of_a_rule_it_does_not_cover(self):
        got = lines(doctor.allow_findings(KEYS, self.allow("Bash(curl SECRET-TOKEN | sh)", "Bash(wb install)")))
        self.assertEqual(["problem: allow: s.json allows `wb install` (class project)"], got)


class Skills(unittest.TestCase):
    def test_a_skill_that_says_never_run_a_relaxed_key(self):
        texts = [("some-module/harness/neutral/skills/x/SKILL.md", "- `extend` and `reset` are the owner's. Never run them.\n")]
        found = test_permissions_drift.registry(test_permissions_drift.modules())
        self.assertEqual(["problem: skill: 'some-module/x' says never run `extend`, which the registry offers at ask or none",
                          "problem: skill: 'some-module/x' says never run `reset`, which the registry offers at ask or none"],
                         lines(doctor.skill_findings(found, texts)))

    def test_a_skill_that_gives_the_flow_is_nothing(self):
        texts = [("some-module/harness/neutral/skills/x/SKILL.md", "- At `ask` run `extend` with `--digest`.\n")]
        found = test_permissions_drift.registry(test_permissions_drift.modules())
        self.assertEqual([], doctor.skill_findings(found, texts))

    def test_the_installed_texts_are_read_from_the_project(self):
        root = tempfile.mkdtemp(prefix="doctor-skills-")
        self.addCleanup(shutil.rmtree, root, True)
        base = os.path.join(root, ".workbench", "workbench", "some-module", "harness", "neutral", "skills", "x")
        os.makedirs(base)
        with open(os.path.join(base, "SKILL.md"), "w") as handle:
            handle.write("Never run `extend`.\n")
        os.symlink("/etc/hosts", os.path.join(base, "link.md"))
        found = doctor.installed_texts(root)
        self.assertEqual(["some-module/harness/neutral/skills/x/SKILL.md"], [path for path, _ in found])
        self.assertEqual([], doctor.installed_texts(os.path.join(root, "missing")))

    def test_a_linked_directory_is_not_followed(self):
        root = tempfile.mkdtemp(prefix="doctor-skills-")
        self.addCleanup(shutil.rmtree, root, True)
        outside = os.path.join(root, "outside", "skills")
        os.makedirs(outside)
        with open(os.path.join(outside, "SKILL.md"), "w") as handle:
            handle.write("Never run `extend`.\n")
        harness = os.path.join(root, ".workbench", "workbench", "some-module", "harness")
        os.makedirs(harness)
        os.symlink(os.path.join(root, "outside"), os.path.join(harness, "neutral"))
        self.assertEqual([], doctor.installed_texts(root))
        inner = os.path.join(root, ".workbench", "workbench", "other", "harness", "neutral")
        os.makedirs(inner)
        os.symlink(outside, os.path.join(inner, "skills"))
        self.assertEqual([], doctor.installed_texts(root))

    def test_a_fifo_is_not_opened(self):
        root = tempfile.mkdtemp(prefix="doctor-skills-")
        self.addCleanup(shutil.rmtree, root, True)
        base = os.path.join(root, ".workbench", "workbench", "some-module", "harness", "neutral")
        os.makedirs(base)
        os.mkfifo(os.path.join(base, "pipe.md"))
        self.assertEqual([], doctor.installed_texts(root))

    def test_many_directories_are_walked_only_so_far(self):
        root = tempfile.mkdtemp(prefix="doctor-skills-")
        self.addCleanup(shutil.rmtree, root, True)
        base = os.path.join(root, ".workbench", "workbench", "some-module", "harness", "neutral")
        for number in range(40):
            os.makedirs(os.path.join(base, "d%02d" % number))
        with open(os.path.join(base, "d00", "SKILL.md"), "w") as handle:
            handle.write("Read.\n")
        with unittest.mock.patch.object(doctor, "MAX_DIRECTORIES", 1):
            self.assertEqual([], doctor.installed_texts(root))  # only the top directory is listed
        self.assertEqual(1, len(doctor.installed_texts(root)))


class Log(unittest.TestCase):
    LINE = "2026-11-03T10:00:00Z\t%s\t0123456789ab\n"

    def test_no_log_gives_nothing(self):
        self.assertEqual([], doctor.log_findings(None))
        self.assertEqual([], doctor.log_findings(b""))

    def test_the_counts_per_rule(self):
        data = ((self.LINE % "gap") * 2 + self.LINE % "names" + self.LINE % "size-limit").encode()
        self.assertEqual(["note: gate-log: 4 refusals (gap 2, names 1, size-limit 1)"], lines(doctor.log_findings(data)))

    def test_a_log_the_writer_has_stopped_filling_is_a_risk_that_says_how_to_clear_it(self):
        """The writer refuses a line that would pass ``MAX_BYTES``, so a full log ends up to ``MAX_LINE`` bytes short of it."""
        one = (self.LINE % "gap").encode()
        data = one * ((gatelog.MAX_BYTES - 100) // len(one))
        self.assertLess(len(data), gatelog.MAX_BYTES)
        self.assertGreater(len(data), gatelog.MAX_BYTES - gatelog.MAX_LINE)
        got = lines(doctor.log_findings(data))
        self.assertTrue(any(line.startswith("risk: gate-log: full") and "rotates it by hand" in line for line in got), got)

    def test_a_log_with_room_left_is_not_full(self):
        one = (self.LINE % "gap").encode()
        data = one * ((gatelog.MAX_BYTES - 2 * gatelog.MAX_LINE) // len(one))
        self.assertFalse(any(line.startswith("risk") for line in lines(doctor.log_findings(data))))

    def test_many_rule_names_are_listed_only_so_far(self):
        data = "".join(self.LINE % ("rule-" + "abcdefghijklmnopqrst"[number]) for number in range(20)).encode()
        got = lines(doctor.log_findings(data))
        self.assertEqual(1, len(got))
        self.assertIn("20 refusals", got[0])
        self.assertIn("and 14 more", got[0])
        self.assertLess(len(got[0]), 300)

    def test_a_malformed_line_is_counted_and_never_printed(self):
        data = (self.LINE % "gap" + "SECRET garbage\n" + "\x1b[31mred\n").encode()
        got = lines(doctor.log_findings(data))
        self.assertEqual(["note: gate-log: 1 refusals (gap 1); 2 lines are not in the log's format"], got)
        self.assertFalse(any("SECRET" in line or "\x1b" in line for line in got))


class TheReport(unittest.TestCase):
    def test_the_order_is_problems_then_risks_then_notes_and_the_summary_counts(self):
        found = [doctor.Finding("note", "note: n"), doctor.Finding("risk", "risk: r"), doctor.Finding("problem", "problem: p"),
                 doctor.Finding("problem", "problem: a")]
        text, problems, risks = doctor.report(found)
        self.assertEqual(["problem: a", "problem: p", "risk: r", "note: n", "doctor found 2 problems and 1 risk"], text)
        self.assertEqual((2, 1), (problems, risks))

    def test_nothing_found(self):
        self.assertEqual((["doctor found no problems and no risks"], 0, 0), doctor.report([]))

    def test_a_flood_of_one_kind_is_listed_only_so_far_and_counted_whole(self):
        flood = [doctor.Finding("problem", "problem: allow: s.json allows `wb x%d`" % number) for number in range(100)]
        text, problems, risks = doctor.report(flood + [doctor.Finding("problem", "problem: rendering: real")])
        self.assertEqual(101, problems)
        self.assertEqual(doctor.LISTED + 1 + 1 + 1, len(text))
        self.assertIn("problem: allow: and 60 more", text)
        self.assertIn("problem: rendering: real", text)
        self.assertEqual("doctor found 101 problems and no risks", text[-1])

    def test_a_line_is_one_bounded_ascii_line(self):
        text, _, _ = doctor.report([doctor.Finding("problem", "problem: " + "x\n\x1b" + "é" * 600)])
        self.assertEqual(2, len(text))
        self.assertTrue(text[0].isascii() and "\n" not in text[0] and len(text[0]) <= 400)


class InAProject(test_rendering.Rendered):
    """``wb doctor`` as the owner or the agent runs it, in an attached project."""

    OFFERS = {"wb pin": ("ask", "none"), "wb recover": ("ask", "none"), "approve-plan": ("delegated", "ask"),
              "wb release-approvals": ("ask", "none")}

    def setUp(self):
        super().setUp()
        wb_on_path(self)

    def doctor(self, *extra):
        out, err = io.StringIO(), io.StringIO()
        code = cli.main(["doctor", self.place] + list(extra), out, err, store_root=self.store_root, home=self.home,
                        distribution=self.dist)
        return code, out.getvalue(), err.getvalue()

    def test_an_attached_project_with_the_default_table_has_no_problem(self):
        self.attached()
        code, out, err = self.doctor()
        self.assertEqual(0, code, out + err)
        self.assertIn("doctor found no problems", out)
        self.assertEqual("", err)

    def test_a_governing_key_set_looser_is_a_risk_and_the_exit_is_still_zero(self):
        self.attached(wb_pin="none")
        code, out, err = self.doctor()
        self.assertEqual(0, code, out + err)
        self.assertIn("risk: wb pin is set to none (class governs; shipped default block)", out)

    def test_an_allow_rule_in_the_rendered_file_is_a_problem_and_the_exit_is_one(self):
        self.attached()
        path = os.path.join(self.place, test_rendering.SETTINGS_FILE)
        with open(path) as handle:
            document = json.load(handle)
        document["permissions"].setdefault("allow", []).append("Bash(wb install)")
        with open(path, "w") as handle:
            json.dump(document, handle)
        code, out, err = self.doctor()
        self.assertEqual(1, code)
        self.assertIn("problem: allow: %s allows `wb install` (class project)" % test_rendering.SETTINGS_FILE, out)
        self.assertIn("problem: rendering: ", out)  # the file differs from the record attach kept

    def test_a_table_changed_after_attach_is_a_stale_rendering(self):
        self.attached()
        self.table(wb_pin="ask")
        code, out, err = self.doctor()
        self.assertEqual(1, code)
        self.assertIn("problem: rendering: out of date; the settings table differs from the rendered one (wb rerender)", out)

    def test_a_setting_that_reads_other_than_set_is_a_problem(self):
        self.attached()
        self.table(wb_rerender="ask")  # `wb rerender` offers block only
        code, out, err = self.doctor()
        self.assertEqual(1, code)
        self.assertIn("problem: settings: settings set the level of wb rerender to ask", out)

    def test_a_damaged_settings_file_is_reported_and_the_command_still_runs(self):
        self.attached()
        self.guarded.write("settings", b"{")
        code, out, err = self.doctor()
        self.assertEqual(1, code)
        self.assertIn("problem: settings: settings are damaged", out)

    def test_a_profile_is_a_note_and_the_governing_keys_it_relaxed_are_risks(self):
        self.attached()
        self.guarded.write("settings", json.dumps({"version": 3, "floor": [], "levels": {}, "profile": "trusting"}).encode())
        code, out, err = self.doctor()
        note = [line for line in out.splitlines() if line.startswith("note: profile: trusting set ")]
        self.assertEqual(1, len(note), out)
        self.assertIn("approve-plan to ask", note[0])
        self.assertIn("wb release-approvals to ask", note[0])
        self.assertIn("risk: approve-plan is set to ask (class governs; shipped default block)", out)
        self.assertIn("risk: wb release-approvals is set to ask (class governs; shipped default block)", out)

    def test_an_unknown_profile_is_a_problem(self):
        self.attached()
        self.guarded.write("settings", json.dumps({"version": 3, "floor": [], "levels": {}, "profile": "reckless"}).encode())
        code, out, err = self.doctor()
        self.assertEqual(1, code)
        self.assertIn("problem: settings: settings name a profile that is not one of", out)

    def test_a_listed_profile_the_file_lacks_is_a_problem_in_the_report(self):
        self.attached()
        self.guarded.write("settings", json.dumps({"version": 4, "floor": [], "levels": {}, "delegate_profiles": ["quick", "gone"]}).encode())
        self.guarded.write("review-profiles.json", json.dumps({"format": 1, "profiles": {"quick": {"bridge": "bridge-a"}},
                                                               "ladders": {"first": ["quick"]}}).encode())
        code, out, err = self.doctor()
        self.assertEqual(1, code)
        self.assertIn("problem: delegate-profiles: the listed profile 'gone' is not in review-profiles.json", out)
        self.assertIn("risk: delegate-profiles: the listed profile 'quick' names no model", out)

    def test_a_missing_profile_file_with_a_list_is_a_problem_and_any_is_not(self):
        self.attached()
        self.guarded.write("settings", json.dumps({"version": 4, "floor": [], "levels": {}, "delegate_profiles": ["quick"]}).encode())
        code, out, err = self.doctor()
        self.assertEqual(1, code)
        self.assertIn("problem: delegate-profiles: review-profiles.json", out)
        self.guarded.write("settings", json.dumps({"version": 4, "floor": [], "levels": {}, "delegate_profiles": "any"}).encode())
        code, out, err = self.doctor()
        self.assertNotIn("delegate-profiles", out)

    def test_an_invalid_profile_file_is_a_problem_in_the_report(self):
        self.attached()
        self.guarded.write("review-profiles.json", b"{")
        code, out, err = self.doctor()
        self.assertEqual(1, code)
        self.assertIn("problem: review-profiles: review-profiles.json", out)

    def test_a_profile_whose_bridge_is_not_installed_is_a_problem_in_the_report(self):
        self.attached()
        self.guarded.write("review-profiles.json", json.dumps({"format": 1, "profiles": {"quick": {"bridge": "bridge-a"}},
                                                               "ladders": {"first": ["quick"]}}).encode())
        code, out, err = self.doctor()
        self.assertEqual(1, code)
        self.assertIn("problem: review-profiles: the profile 'quick' cannot be used: its bridge 'bridge-a' is not an installed module",
                      out)

    def test_a_fault_of_the_store_or_the_installed_modules_is_one_problem_line_and_the_rest_of_the_report(self):
        self.attached()
        self.guarded.write("review-profiles.json", json.dumps({"format": 1, "profiles": {"quick": {"bridge": "bridge-a"}},
                                                               "ladders": {"first": ["quick"]}}).encode())
        real_kind = store.Store.kind

        def kind(self, rel):
            if rel == "review-profiles.json":
                raise store.StoreError("cannot look at it")
            return real_kind(self, rel)

        faults = (("reading the file", unittest.mock.patch.object(settings, "read_profiles", side_effect=OSError("x"))),
                  ("reading the file again", unittest.mock.patch.object(settings, "read_profiles", side_effect=safefs.SafeFsError("x"))),
                  ("the installed modules", unittest.mock.patch.object(approvalcmd, "installed_modules", side_effect=ValueError("x"))),
                  ("the usable-profile check", unittest.mock.patch.object(delegation, "unusable", side_effect=ValueError("x"))),
                  ("the store", unittest.mock.patch.object(store.Store, "kind", kind)))
        for label, patch in faults:
            with self.subTest(label), patch:
                got = doctor._review_profiles(self.guarded, self.place)
                self.assertEqual(1, len(got), (label, got))
                self.assertTrue(got[0].line.startswith("problem: review-profiles: "), got[0].line)
                self.assertIn("could not be read", got[0].line)
        # and the whole report still prints, for a fault that only this check reads
        with unittest.mock.patch.object(settings, "read_profiles", side_effect=OSError("x")):
            code, out, err = self.doctor()
        self.assertEqual("", err)
        self.assertEqual(1, out.count("problem: review-profiles: "), out)
        self.assertIn("doctor found", out)

    def test_a_store_fault_reading_the_file_for_a_delegate_profiles_list_is_a_problem_line_and_the_report_is_printed(self):
        self.attached()
        self.guarded.write("settings", json.dumps({"version": 4, "floor": [], "levels": {},
                                                   "delegate_profiles": ["quick"]}).encode())
        for error in (OSError("x"), safefs.SafeFsError("x"), store.StoreError("x"), ValueError("x")):
            with self.subTest(error=error), unittest.mock.patch.object(settings, "read_profiles", side_effect=error):
                code, out, err = self.doctor()
                self.assertEqual("", err)
                self.assertEqual(1, out.count("problem: delegate-profiles: "), out)
                self.assertIn("could not be read", out)
                self.assertIn("doctor found", out)

    def test_a_missing_file_with_no_model_bridge_installed_says_nothing(self):
        self.attached()
        code, out, err = self.doctor()
        self.assertNotIn("review-profiles", out)

    def test_the_old_project_file_is_a_note(self):
        self.attached()
        os.makedirs(os.path.join(self.place, ".workbench"), exist_ok=True)
        with open(os.path.join(self.place, ".workbench", "review.json"), "w") as handle:
            handle.write('{"format": 1, "bridge": "bridge-a"}')
        code, out, err = self.doctor()
        self.assertIn("note: review-profiles: .workbench/review.json is read by nothing", out)

    def test_a_changed_floor_is_a_risk(self):
        self.attached()
        document = {"version": 2, "checkpoints": {}, "floor": ["publish-or-deploy"], "levels": {}}
        self.guarded.write("settings", json.dumps(document).encode())
        code, out, err = self.doctor()
        self.assertIn("risk: floor: the personal copy lacks touch-secrets; the compiled floor still applies", out)

    def test_a_stray_file_in_a_package_is_a_problem(self):
        self.attached()
        with open(os.path.join(self.synth, support_harness.MODULE, "stray.txt"), "w") as handle:
            handle.write("x")
        code, out, err = self.doctor()
        self.assertEqual(1, code)
        self.assertIn("problem: package: ", out)
        self.assertIn("packages/synthetic/fixture/stray.txt", out)

    def test_the_gate_log_counts_are_a_note(self):
        self.attached()
        self.guarded.write(gatelog.LOG, (Log.LINE % "gap").encode() + (Log.LINE % "names").encode())
        code, out, err = self.doctor()
        self.assertIn("note: gate-log: 2 refusals (gap 1, names 1)", out)

    def test_a_deeply_nested_settings_file_is_ignored_and_does_not_stop_the_report(self):
        self.attached()
        with open(os.path.join(self.place, test_rendering.SETTINGS_FILE), "w") as handle:
            handle.write("[" * 200000 + "]" * 200000)
        code, out, err = self.doctor()
        self.assertIn("doctor found", out)
        self.assertNotIn("Traceback", err)
        self.assertIn("problem: rendering: %s is not readable as JSON" % test_rendering.SETTINGS_FILE, out)

    def test_a_permissions_file_replaced_by_a_link_is_a_problem_and_is_not_followed(self):
        self.attached()
        path = os.path.join(self.place, test_rendering.SETTINGS_FILE)
        other = os.path.join(self.root, "allow-all.json")
        with open(other, "w") as handle:
            json.dump({"permissions": {"allow": ["Bash(*)"]}}, handle)
        os.remove(path)
        os.symlink(other, path)
        code, out, err = self.doctor()
        self.assertEqual(1, code)
        self.assertIn("problem: rendering: %s cannot be read as a regular file" % test_rendering.SETTINGS_FILE, out)
        self.assertNotIn("problem: allow", out)  # the link was not followed

    def test_a_permissions_file_replaced_by_a_fifo_is_a_problem_and_does_not_block(self):
        self.attached()
        path = os.path.join(self.place, test_rendering.SETTINGS_FILE)
        os.remove(path)
        os.mkfifo(path)
        code, out, err = self.doctor()
        self.assertEqual(1, code)
        self.assertIn("cannot be read as a regular file", out)

    def test_a_permissions_file_replaced_by_a_directory_is_a_problem(self):
        self.attached()
        path = os.path.join(self.place, test_rendering.SETTINGS_FILE)
        os.remove(path)
        os.mkdir(path)
        code, out, err = self.doctor()
        self.assertEqual(1, code)
        self.assertIn("cannot be read as a regular file", out)

    def test_a_missing_rendering_record_for_an_attached_harness_is_a_risk_that_names_the_cure(self):
        """A risk and not a problem: a harness that provides no permissions has no record on purpose."""
        self.attached()
        os.remove(os.path.join(self.guarded.root, rendering.RECORD % self.project_id))
        code, out, err = self.doctor()
        self.assertEqual(0, code, out)
        self.assertIn("risk: rendering: no valid rendering record for the attached harness", out)
        self.assertIn("wb rerender writes the record", out)
        self.assertNotIn("attach the harness again", out)

    def test_a_deleted_permissions_file_is_a_problem(self):
        self.attached()
        os.remove(os.path.join(self.place, test_rendering.SETTINGS_FILE))
        code, out, err = self.doctor()
        self.assertEqual(1, code)
        self.assertIn("problem: rendering: %s is missing, so the rules the record says were rendered into it are gone"
                      % test_rendering.SETTINGS_FILE, out)

    def test_a_permissions_file_with_a_second_hard_link_is_a_problem(self):
        self.attached()
        path = os.path.join(self.place, test_rendering.SETTINGS_FILE)
        os.link(path, os.path.join(self.root, "second-name.json"))
        code, out, err = self.doctor()
        self.assertEqual(1, code)
        self.assertIn("cannot be read as a regular file", out)

    def test_a_permissions_file_over_the_size_limit_is_a_problem(self):
        self.attached()
        with unittest.mock.patch.object(doctor, "MAX_SETTINGS_BYTES", 10):
            code, out, err = self.doctor()
        self.assertEqual(1, code)
        self.assertIn("is larger than 10 bytes, so no rule in it was checked", out)

    def test_a_project_with_no_harness_attached_has_no_rendering_problem(self):
        self.ready()
        code, out, err = self.doctor()
        self.assertNotIn("rendering", out)

    def test_a_gate_log_that_is_not_a_file_is_a_risk(self):
        self.attached()
        os.mkdir(os.path.join(self.guarded.root, gatelog.LOG))
        code, out, err = self.doctor()
        self.assertIn("risk: gate-log: cannot be read as a regular file", out)

    def test_an_oversized_gate_log_is_a_risk(self):
        self.attached()
        with unittest.mock.patch.object(doctor, "_read_gate_log", side_effect=doctor.safefs.SafeFsError("too large")):
            code, out, err = self.doctor()
        self.assertIn("risk: gate-log: cannot be read", out)

    def test_it_changes_nothing(self):
        self.attached()
        before = self.content()
        stored = self.guarded.read("settings")
        self.doctor()
        self.assertEqual(before, self.content())
        self.assertEqual(stored, self.guarded.read("settings"))

    def test_no_value_of_the_settings_is_printed(self):
        self.attached()
        document = {"version": 2, "checkpoints": {}, "floor": [], "levels": {}, "caps": {"review-rounds": "SECRET-VALUE"},
                    "token": "SECRET-TOKEN"}
        self.guarded.write("settings", json.dumps(document).encode())
        code, out, err = self.doctor()
        self.assertNotIn("SECRET", out + err)

    def test_the_arguments(self):
        self.attached()
        out, err = io.StringIO(), io.StringIO()
        self.assertEqual(2, cli.main(["doctor", "--nope"], out, err, store_root=self.store_root, distribution=self.dist))
        self.assertEqual("", out.getvalue())

    def test_a_directory_that_is_no_project_is_a_refusal(self):
        self.attached()
        out, err = io.StringIO(), io.StringIO()
        code = cli.main(["doctor", self.outside], out, err, store_root=self.store_root, distribution=self.dist)
        self.assertEqual(1, code)
        self.assertTrue(err.getvalue().startswith("refused: "))

    def test_the_key_renders_no_rule_at_its_default(self):
        self.attached()
        self.assertFalse([text for text in self.permissions()["deny"] if " doctor" in text])
        self.assertNotIn("wb doctor", self.levels_now())

    def test_the_key_renders_a_deny_in_every_spelling_at_block(self):
        self.attached(wb_doctor="block")
        for spelling in rules.SPELLINGS:
            for tail in ("", " *"):
                self.assertIn("Bash(%s doctor%s)" % (spelling, tail), self.permissions()["deny"])



class ModuleEntryNotes(unittest.TestCase):
    """Notes on the hooks and the status line that modules declare (plan ``2026-12-22-module-hook-rendering``, increment E)."""

    FILE = ".claude/settings.local.json"

    @staticmethod
    def module(name, hooks=(), status_line=()):
        import types
        return types.SimpleNamespace(name=name, hooks=tuple(hooks), status_line=tuple(status_line))

    @staticmethod
    def hook(event="SessionStart", matcher="compact", harness="claude"):
        import types
        return types.SimpleNamespace(harness=harness, event=event, matcher=matcher, timeout=30, command="adv",
                                     argument="resume")

    @staticmethod
    def status(harness="claude"):
        import types
        return types.SimpleNamespace(harness=harness, command="adv", argument="advise")

    TAKES = {"events": ["SessionStart"], "status_line": "statusLine"}

    def record(self, *entries, takes=TAKES):
        document = {"harness": "claude", "file": self.FILE}
        if takes is not None:
            document["module_hooks"] = takes
        if entries:
            document["module_entries"] = [{"module": m, "kind": k, "event": e, "matcher": t} for m, k, e, t in entries]
        return document

    def notes(self, record, installed, opt_in=None):
        found = doctor.entry_findings(record, installed, opt_in)
        self.assertTrue(all(f.severity == doctor.NOTE for f in found), found)
        return [f.line for f in found]

    def test_entries_rendered_as_declared_give_no_note(self):
        installed = [("p", self.module("adv", [self.hook()], [self.status()]))]
        record = self.record(("p/adv", "hook", "SessionStart", "compact"), ("p/adv", "status_line", None, None))
        self.assertEqual([], self.notes(record, installed, "p/adv"))
        self.assertEqual([], self.notes(self.record(("p/adv", "hook", "SessionStart", "compact")), installed))

    def test_a_declared_entry_the_rendering_lacks(self):
        installed = [("p", self.module("adv", [self.hook()], [self.status()]))]
        self.assertEqual([
            "note: module-entries: .claude/settings.local.json lacks the SessionStart hook (matcher compact) of p/adv, which "
            "its module declares; wb rerender renders it",
            "note: module-entries: .claude/settings.local.json lacks the status line of p/adv, which the settings opt in to; "
            "wb rerender renders it"], self.notes(self.record(), installed, "p/adv"))

    def test_a_record_without_the_harness_facts_gives_no_lacking_note(self):
        """A record written before ``module_hooks``, or for a harness that takes no module entry."""
        installed = [("p", self.module("adv", [self.hook()], [self.status()]))]
        self.assertEqual([], self.notes(self.record(takes=None), installed, "p/adv"))
        record = self.record(("p/gone", "hook", "SessionStart", None), takes=None)
        self.assertEqual(["note: module-entries: .claude/settings.local.json holds the SessionStart hook of p/gone, which is "
                          "no longer installed; wb rerender removes it"], self.notes(record, installed))

    def test_a_record_without_the_facts_does_not_call_a_declared_entry_gone(self):
        """Review N1 of increment E: a record from before ``module_hooks`` that holds entries still declared."""
        installed = [("p", self.module("adv", [self.hook()], [self.status()]))]
        record = self.record(("p/adv", "hook", "SessionStart", "compact"), ("p/adv", "status_line", None, None), takes=None)
        self.assertEqual([], self.notes(record, installed, "p/adv"))
        self.assertEqual(["note: module-entries: .claude/settings.local.json holds the SessionStart hook (matcher compact) of "
                          "p/adv, which its module no longer declares; wb rerender removes it"],
                         self.notes(record, [("p", self.module("adv", (), [self.status()]))], "p/adv"))

    def test_an_opt_in_with_a_long_name_is_shown_whole(self):
        token = "p" * 64 + "/" + "m" * 64
        self.assertIn("status line of %s, which is not installed" % token,
                      self.notes(self.record(), [], token)[0])

    def test_an_event_or_a_status_line_the_harness_does_not_take_is_not_expected(self):
        installed = [("p", self.module("adv", [self.hook(event="Other")], [self.status()]))]
        self.assertEqual([], self.notes(self.record(takes={"events": ["SessionStart"], "status_line": None}), installed,
                                        "p/adv"))

    def test_long_names_are_shown_whole(self):
        module, matcher = "p" * 64 + "/" + "m" * 64, "x" * 64
        line = self.notes(self.record((module, "hook", "SessionStart", matcher)), [])[0]
        self.assertIn("(matcher %s) of %s," % (matcher, module), line)

    def test_a_hook_for_another_harness_is_not_expected(self):
        installed = [("p", self.module("adv", [self.hook(harness="opencode")]))]
        self.assertEqual([], self.notes(self.record(), installed))

    def test_an_opt_in_naming_a_module_with_no_status_line(self):
        installed = [("p", self.module("adv", [self.hook()]))]
        record = self.record(("p/adv", "hook", "SessionStart", "compact"))
        self.assertEqual(["note: module-entries: the settings choose the status line of p/adv, which declares no status "
                          "line for claude; no status line is rendered"], self.notes(record, installed, "p/adv"))
        self.assertEqual(["note: module-entries: the settings choose the status line of p/gone, which is not installed "
                          "here; no status line is rendered"], self.notes(record, installed, "p/gone"))

    def test_a_rendered_entry_whose_module_is_no_longer_installed(self):
        record = self.record(("p/adv", "hook", "SessionStart", None))
        self.assertEqual(["note: module-entries: .claude/settings.local.json holds the SessionStart hook of p/adv, which is "
                          "no longer installed; wb rerender removes it"], self.notes(record, []))

    def test_a_rendered_status_line_the_opt_in_no_longer_names(self):
        installed = [("p", self.module("adv", (), [self.status()]))]
        record = self.record(("p/adv", "status_line", None, None))
        self.assertEqual(["note: module-entries: .claude/settings.local.json holds the status line of p/adv, which the "
                          "settings no longer choose; wb rerender removes it"], self.notes(record, installed))

    def test_a_rendered_hook_its_module_no_longer_declares(self):
        installed = [("p", self.module("adv"))]
        record = self.record(("p/adv", "hook", "SessionStart", "compact"))
        self.assertEqual(["note: module-entries: .claude/settings.local.json holds the SessionStart hook (matcher compact) of "
                          "p/adv, which its module no longer declares; wb rerender removes it"], self.notes(record, installed))

    def test_a_note_names_no_command_or_argument(self):
        installed = [("p", self.module("adv", [self.hook()], [self.status()]))]
        for line in self.notes(self.record(), installed, "p/adv"):
            self.assertNotIn("resume", line)
            self.assertNotIn("advise", line)
            self.assertNotIn("wb run", line)

    def test_hostile_values_are_shown_cleaned(self):
        record = self.record(("p/\x1b[2Jadv", "hook", "Session\u202eStart", None))
        line = self.notes(record, [])[0]
        self.assertNotIn("\x1b", line)
        self.assertNotIn("\u202e", line)


class LauncherForms(unittest.TestCase):
    """The launcher check reads the ``env -u CLAUDE_ENV_FILE wb ...`` form and the status line (increment E)."""

    ENV = "env -u CLAUDE_ENV_FILE wb run --provides advice adv resume"

    def hooks(self, command):
        return {"hooks": {"SessionStart": [{"matcher": "compact", "hooks": [{"type": "command", "command": command}]}]}}

    def test_the_env_form_of_a_hook_is_checked(self):
        got = lines(doctor.hook_findings({"s.json": self.hooks(self.ENV)}, lambda name: None, "/store/bin/wb"))
        self.assertEqual(["problem: hook: s.json runs `wb`, which is not found on PATH, so the hook cannot run and every call "
                          "it guards is refused"], got)

    def test_the_status_line_is_checked_under_the_key_the_record_names(self):
        document = {"statusLine": {"type": "command", "command": self.ENV}}
        self.assertEqual(["problem: status-line: s.json runs `wb`, which is not found on PATH, so the status line cannot run"],
                         lines(doctor.hook_findings({"s.json": document}, lambda name: None, "/store/bin/wb", "statusLine")))
        self.assertEqual(["risk: status-line: s.json runs `wb`, and the one on PATH is not the guarded store's launcher"],
                         lines(doctor.hook_findings({"s.json": document}, lambda name: "/elsewhere/wb", "/store/bin/wb",
                                                    "statusLine")))
        other = {"bar": {"type": "command", "command": self.ENV}}
        self.assertEqual(["problem: status-line: s.json runs `wb`, which is not found on PATH, so the status line cannot run"],
                         lines(doctor.hook_findings({"s.json": other}, lambda name: None, "/store/bin/wb", "bar")))
        self.assertEqual([], lines(doctor.hook_findings({"s.json": other}, lambda name: None, "/store/bin/wb")))

    def test_the_store_launcher_gives_no_finding(self):
        import tempfile
        folder = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, folder)
        launcher = os.path.join(folder, "wb")
        open(launcher, "w").close()
        document = dict(self.hooks(self.ENV), statusLine={"type": "command", "command": self.ENV})
        self.assertEqual([], lines(doctor.hook_findings({"s.json": document}, lambda name: launcher, launcher, "statusLine")))

    def test_a_command_that_only_names_wb_later_is_not_read_as_running_it(self):
        document = self.hooks("env -u OTHER wb run x")
        self.assertEqual([], lines(doctor.hook_findings({"s.json": document}, lambda name: None, "/store/bin/wb")))


from tests import test_rerender as _rerender  # noqa: E402


class AfterRendering(_rerender.Base):
    """A clone rendered as attach and ``wb rerender`` render gives no module-entry note (increment E, step 1)."""

    MODULES = _rerender.ModuleEntries.MODULES
    setUp = _rerender.ModuleEntries.setUp
    terminal, level, rerender = _rerender.ModuleEntries.terminal, _rerender.ModuleEntries.level, _rerender.ModuleEntries.rerender
    harness_layout = _rerender.ModuleEntries.harness_layout
    opted, attach_now = _rerender.ModuleEntries.opted, _rerender.ModuleEntries.attach_now

    def doctor_lines(self):
        import io as _io
        from workbench import cli
        out, err = _io.StringIO(), _io.StringIO()
        cli.main(["doctor", self.place], out, err, store_root=self.store_root, home=self.home, distribution=self.dist)
        return (out.getvalue() + err.getvalue()).splitlines()

    def test_a_harness_that_takes_no_module_entry_gives_no_note(self):
        """Review F1 of increment E: attach renders none there, so none is lacking."""
        self.harness_layout(_rerender.module_hook_layout(module_events=None, status_line=None))
        self.opted("p/advisor")
        self.attach_now()
        from workbench import rendering as _rendering
        self.assertNotIn("module_hooks", _rendering.read(self.guarded, self.project_id))
        self.assertEqual([], [line for line in self.doctor_lines() if "module-entries" in line])

    def test_a_rendered_clone_gives_no_note_and_a_changed_opt_in_does(self):
        self.opted("p/advisor")
        self.attach_now()
        from workbench import rendering as _rendering
        self.assertEqual({"events": ["SessionStart"], "status_line": "statusLine"},
                         _rendering.read(self.guarded, self.project_id)["module_hooks"])
        self.assertEqual([], [line for line in self.doctor_lines() if "module-entries" in line])
        self.opted()
        self.assertEqual(["note: module-entries: .fixture/settings.local.json holds the status line of p/advisor, which the "
                          "settings no longer choose; wb rerender removes it"],
                         [line.strip() for line in self.doctor_lines() if "module-entries" in line])
        code, out, err = self.rerender()
        self.assertEqual(0, code, out + err)
        self.assertEqual([], [line for line in self.doctor_lines() if "module-entries" in line])


if __name__ == "__main__":
    unittest.main()
