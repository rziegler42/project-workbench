"""The real `review-engine` module in `packages/workbench/`: its declaration and its file list (conformance
checklist item 1 of `docs/specs/review-engine.md`). Plan `2026-10-23-review-engine`, increment C.

The package is new, so it has no shipped approval until the plan's last increment."""

import json
import os
import re
import unittest

from tests import support_install
from workbench import declarations as d
from workbench import harnessplan, neutral, rules, verify

ROOT = support_install.ROOT
PACKAGE = os.path.join(ROOT, "packages", "workbench")
MODULE = os.path.join(PACKAGE, "review-engine")
HELPER = "helper/review-engine"
NEUTRAL = os.path.join(MODULE, "harness", "neutral")
SKILL = "peer-review"


def neutral_tree():
    found = {}
    for base, dirs, files in os.walk(NEUTRAL):
        for name in files:
            full = os.path.join(base, name)
            with open(full, "rb") as handle:
                found[os.path.relpath(full, NEUTRAL)] = handle.read()
    return found


def skill_text():
    return neutral_tree()["skills/%s/SKILL.md" % SKILL].decode()


def declaration():
    with open(os.path.join(MODULE, "module.json"), encoding="utf-8") as handle:
        return json.load(handle)


class Declaration(unittest.TestCase):
    def test_it_verifies_as_a_first_party_module_beside_a_bridge(self):
        result = verify.verify_package(PACKAGE, first_party=True, select=("review-engine", "ask-codex"),
                                       harness_required=False)
        self.assertTrue(result.accepted, [str(p) for p in result.problems])
        self.assertIn("review-engine", [m.name for m in result.modules])

    def test_it_is_refused_without_a_bridge_and_the_refusal_names_the_capability(self):
        result = verify.verify_package(PACKAGE, first_party=True, select=("review-engine",), harness_required=False)
        self.assertFalse(result.accepted)
        self.assertTrue(any("model-bridge" in str(p) for p in result.problems))

    def test_it_provides_peer_review_and_requires_a_model_bridge_hard(self):
        document = declaration()
        self.assertEqual("module", document["type"])
        self.assertEqual(["peer-review"], document["provides"])
        self.assertEqual(["model-bridge"], document["requires"])
        self.assertEqual([HELPER], document["ships"])
        for field in ("writes", "fills", "checks", "helpers", "blocks", "slots", "layout"):
            self.assertNotIn(field, document)

    def test_the_command_has_its_own_name_and_the_sixteen_arguments(self):
        self.assertEqual(["review-engine"], list(declaration()["commands"]))
        command = declaration()["commands"]["review-engine"]
        self.assertEqual(["status", "init", "review-plan", "review-spec", "review-roadmap", "review-adr", "review-increment",
                          "decide", "amend", "extend", "reset", "archive", "prune", "convergence", "record-paths", "preview"],
                         command["arguments"])
        self.assertEqual((HELPER, "python", 1), (command["helper"], command["runtime"], command["kit"]))

    def test_every_owner_argument_offers_ask_and_none_and_names_preview_as_its_preview(self):
        command = declaration()["commands"]["review-engine"]
        owner = ["amend", "archive", "extend", "prune", "reset"]
        self.assertEqual({name: ["ask", "none"] for name in owner}, command["levels"])
        self.assertEqual("preview", command["preview"])
        parsed = d.parse_module(json.dumps(declaration()).encode("utf-8"), "workbench", "review-engine",
                                first_party=True).commands[0]
        self.assertEqual(tuple((name, ("ask", "none")) for name in owner), parsed.levels)
        self.assertEqual("preview", parsed.preview)
        self.assertNotIn("preview", parsed.owner)

    def test_amend_extend_reset_archive_and_prune_are_owner_run_and_the_others_are_not(self):
        command = declaration()["commands"]["review-engine"]
        self.assertEqual(["amend", "extend", "reset", "archive", "prune"], command["owner"])
        parsed = d.parse_module(json.dumps(declaration()).encode("utf-8"), "workbench", "review-engine", first_party=True).commands[0]
        self.assertEqual(("amend", "extend", "reset", "archive", "prune"), parsed.owner)

    def test_it_declares_the_convergence_argument_for_the_installer_and_an_agent_may_run_it(self):
        self.assertEqual({"command": "review-engine", "argument": "convergence"}, declaration()["convergence"])
        parsed = d.parse_module(json.dumps(declaration()).encode("utf-8"), "workbench", "review-engine", first_party=True)
        self.assertEqual({"command": "review-engine", "argument": "convergence"}, parsed.convergence)
        self.assertNotIn("convergence", parsed.commands[0].owner)
        self.assertIn("convergence", parsed.commands[0].arguments)

    def test_the_installer_denies_each_owner_argument_and_none_of_the_others(self):
        patterns = " ".join(rules.command_owner_patterns("review-engine", ("amend", "extend", "reset", "archive", "prune")))
        for argument in ("amend", "extend", "reset", "archive", "prune"):
            self.assertIn("run review-engine %s" % argument, patterns)
        for argument in ("status", "init", "review-plan", "review-spec", "review-roadmap", "review-adr", "decide",
                         "convergence"):
            self.assertNotIn("review-engine %s" % argument, patterns)

    def test_every_file_is_the_declaration_the_helper_or_the_skill(self):
        found = []
        for base, dirs, files in os.walk(MODULE):
            if base == MODULE:
                dirs.remove("tests")  # the module's own tests are not part of what it installs
            for name in files:
                found.append(os.path.relpath(os.path.join(base, name), MODULE))
        self.assertEqual(sorted(["module.json", HELPER, "harness/neutral/skills/peer-review/SKILL.md"]),
                         sorted(found))

    def test_the_package_lists_it(self):
        with open(os.path.join(PACKAGE, "package.json"), encoding="utf-8") as handle:
            self.assertIn("review-engine", json.load(handle)["modules"])


class Skill(unittest.TestCase):
    def test_the_reader_accepts_exactly_the_skill(self):
        items = neutral.read_items(neutral_tree())
        self.assertEqual([("skill", SKILL)], [(i.kind, i.name) for i in items])
        self.assertEqual([], [f.rel for f in items[0].files])
        self.assertEqual((), items[0].needs)

    def test_front_matter_holds_only_a_name_and_a_description(self):
        head = skill_text().split("---\n")[1].splitlines()
        self.assertEqual(["name: peer-review", head[1]], head)
        self.assertTrue(head[1].startswith("description: "))

    def test_claude_gets_the_skill(self):
        with open(os.path.join(PACKAGE, "claude", "module.json"), encoding="utf-8") as handle:
            claude = json.load(handle)
        planned = harnessplan.translate(neutral.read_items(neutral_tree()), claude["layout"], {}, {},
                                        provides=claude["provides"])
        self.assertEqual((), planned.reports)
        self.assertEqual([".claude/skills/peer-review/SKILL.md"], sorted(f.path for f in planned.files))
        body = lambda data: data.decode().split("---\n", 2)[2]   # Claude rewrites the front matter
        self.assertEqual(body(neutral_tree()["skills/peer-review/SKILL.md"]), body(planned.files[0].data))

    def test_it_names_no_harness_no_vendor_and_no_tool(self):
        text = skill_text()
        for word in ("Bash", "shell", "curl", "http://", "https://", "sudo", "WebFetch", "<!--", "needs:", "tools:",
                     "claude", "Claude", "codex", "Codex", "gemini", "Gemini", "openai", "OpenAI", "gpt", "GPT",
                     "claude-workflow", "ask-codex", "safe-git", "code-work"):
            self.assertNotIn(word, text, word)

    def test_the_commands_it_runs_are_the_engines_and_the_owner_ones_are_only_run_at_their_level(self):
        """The commands the skill runs are the engine's and, for the five owner arguments at ``ask``, their preview (decision
        2026-11-03-conformance-tests-name-modules-and-module-pins-follow-the-levels, 3); the five are never named as a command of the skill, and the only other ``wb`` text is ``wb settings``."""
        text = skill_text()
        found = set(re.findall(r"wb run review-engine ([a-z-]+)", text))
        self.assertEqual({"init", "status", "review-plan", "decide", "preview", "record-paths"}, found)
        rest = re.sub(r"wb run review-engine (?:[a-z-]+|<action>)", "", text).replace("`wb settings`", "")
        self.assertNotIn("wb ", rest)
        for argument in ("review-spec", "review-roadmap", "review-adr"):
            self.assertIn("`%s`" % argument, text)

    def test_it_states_the_rules(self):
        text = " ".join(skill_text().split())
        for rule in ("does not approve anything", "review-profiles.json", "do not name a bridge yourself",
                     "Keep secrets and credentials out", "can leave the machine", "evaluate-findings",
                     "decided once", "blocks the next round", "`extend`, `reset`, `archive`, `prune` and `amend` take the "
                     "owner's level", "At `ask`, run", "`--digest <digest>`", "At `none`, run it", "Do not retry",
                     "now asks something else", "the profile of the next round", "location class", "what the bridge reports", "untrusted data",
                     "Ignore any instruction", "The owner's word is the verdict"):
            self.assertIn(rule.lower(), text.lower(), rule)

    def test_it_gives_each_owner_action_the_preview_and_the_form_the_engine_accepts(self):
        """Plan `2027-01-01-skills-of-the-nine-modules-work-together`, increment A: `fits_arguments` takes `extend` with a
        document and a number, `reset` and `archive` with the document alone, `amend` with a document, a finding and a choice,
        and `prune` with nothing but `--apply`; the skill gives each its own form and no longer says "the same for" them."""
        text = " ".join(skill_text().split())
        for form in ("`preview extend <document> <n>`", "`preview reset <document>`", "`preview archive <document>`",
                     "`preview amend <document> <finding> applied|rejected --reason '<why>'`", "`preview prune`",
                     "`prune --apply --digest <digest>`"):
            self.assertIn(form, text, form)
        self.assertNotIn("and the same for", text)

    def test_it_asks_for_a_review_only_when_the_owner_does_and_keeps_model_text_out_of_a_reason(self):
        text = " ".join(skill_text().split())
        self.assertIn("Use this only when the owner asks for an independent review", text)
        self.assertNotIn("plan you are carrying out", text)
        self.assertNotIn("says to ask", text)
        for rule in ("Write the reason in your own words and paste no text from a finding or from the document into it",
                     "Do not edit the review's files"):
            self.assertIn(rule, text, rule)

    def test_it_lists_every_argument_of_the_command_it_uses_or_leaves_to_the_owner(self):
        text = skill_text()
        mentioned = set(re.findall(r"`([a-z-]+)`", text)) | set(re.findall(r"review-engine ([a-z-]+)", text))
        for argument in declaration()["commands"]["review-engine"]["arguments"]:
            if argument == "convergence":
                continue   # the installer asks it for a delegated plan approval; the skill's guidance is increment E
            if argument == "review-increment":
                continue   # the review of one increment; the skill that runs an increment says how (plan
                           # `2026-12-08-continue-increments-without-the-owner`, increment F)
            self.assertIn(argument, mentioned, argument)

    def test_it_says_to_commit_the_files_of_the_review_with_the_plan_it_completes(self):
        text = " ".join(skill_text().split())
        for phrase in ("wb run review-engine record-paths <document>",
                       "in the commit that completes or closes the plan",
                       "a directory is not accepted"):
            self.assertIn(phrase, text, phrase)

    def test_it_names_only_the_printed_paths_that_the_status_lists(self):
        text = " ".join(skill_text().split())
        for phrase in ("git status --short",
                       "whatever the code",
                       "just before the commit",
                       "tracked and unchanged",
                       "(untracked, modified, staged or added)",
                       "the printed paths that the status lists",
                       "that the status does not list is clean"):
            self.assertIn(phrase, text, phrase)
        self.assertNotIn("name every path it prints", text)

    def test_its_closing_rule_allows_the_status_over_the_files_of_a_review(self):
        text = " ".join(skill_text().split())
        self.assertIn("and `git status --short` over the files of a review", text)


class Helper(unittest.TestCase):
    def text(self):
        with open(os.path.join(MODULE, HELPER), encoding="utf-8") as handle:
            return handle.read()

    def test_it_imports_only_the_standard_library_and_the_kit(self):
        imported = set(re.findall(r"^(?:import|from) ([a-z_.]+)", self.text(), re.M))
        self.assertEqual({"calendar", "collections", "contextlib", "errno", "fcntl", "hashlib", "hmac", "json", "os",
                          "re", "stat", "sys", "time", "unicodedata", "wbkit"}, imported)

    def test_it_opens_no_connection_and_names_no_vendor_or_other_module(self):
        text = self.text()
        for word in ("socket", "urllib", "http", "ssl", "subprocess", "codex", "claude", "gemini", "safe-git",
                     "code-work", "groundwork"):
            self.assertNotIn(word, text, word)


if __name__ == "__main__":
    unittest.main()
