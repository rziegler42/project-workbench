"""The command gate: ``wb gate-command <harness>``, the Bash hook that stops a command naming a relaxed command unless it
is exactly the simple command the ``ask`` rule can fire on.

Plan ``2026-10-26-command-permission-levels``, increment J (``docs/decisions/2026-10-26-ask-level-command-gate.md``, with the
clarification note). The judging is text only; the cases come from the security review of the design."""

import io
import json
import unittest

from workbench import command_gate

STORE_BIN = "/home/owner/.config/project-workbench/bin/wb"
APPROVE = "approve-plan"
DIGEST = "0123456789abcdef0123456789abcdef"
BS = "\\"


def judge(command, keys=(APPROVE,)):
    return command_gate.judge(command, keys, STORE_BIN)


class Allowed(unittest.TestCase):
    def test_the_exact_forms_the_ask_rule_matches(self):
        for command in ("wb approve-plan docs/plans/2026-10-26-a.md",
                        "wb approve-plan docs/plans/2026-10-26-a.md --digest " + DIGEST,
                        "%s approve-plan docs/plans/a.md --digest %s" % (STORE_BIN, DIGEST)):
            with self.subTest(command=command):
                self.assertIsNone(judge(command))

    def test_a_command_with_no_guarded_word_is_allowed(self):
        for command in ("wb check", "wb plan-status docs/plans/a.md --digest " + DIGEST, "git status",
                        "echo hello", "python3 -m unittest tests.test_levels", "ls docs/plans", ""):
            with self.subTest(command=command):
                self.assertIsNone(judge(command))

    def test_the_delegated_command_is_not_the_guarded_one(self):
        self.assertIsNone(judge("wb delegate-approve-plan docs/plans/a.md"))
        self.assertIsNone(judge("wb delegate-approve-plan docs/plans/a.md --nothing"))

    def test_nothing_is_guarded_when_no_key_is_relaxed(self):
        self.assertIsNone(judge("bash -c 'wb approve-plan x'", keys=()))


class BlockedWhenTheWordIsContiguous(unittest.TestCase):
    def test_wrappers_and_control_syntax(self):
        for command in (
                "bash -c 'wb approve-plan docs/plans/a.md --digest %s'" % DIGEST,
                "sh -c 'wb approve-plan x'", "env wb approve-plan x", "eval \"wb approve-plan x\"",
                "exec wb approve-plan x", "nohup wb approve-plan x", "time wb approve-plan x",
                "command wb approve-plan x", "echo x | xargs wb approve-plan", "find . -exec wb approve-plan x {} ;",
                "$(echo wb) approve-plan x", "`echo wb` approve-plan x", "wb approve-plan x && wb check",
                "wb check; wb approve-plan x", "wb approve-plan x | cat", "wb approve-plan x > out",
                "cat <<EOF\nwb approve-plan x\nEOF", "FOO=1 wb approve-plan x", "/usr/local/bin/wb approve-plan x",
                "python3 -I -m workbench approve-plan x", "PYTHONPATH=/p python3 -m workbench approve-plan x",
                "wb approve-plan x --digest %s extra" % DIGEST, "wb approve-plan x y", "wb  approve-plan x",
                "wb approve-plan docs/plans/a.md\nwb check"):
            with self.subTest(command=command):
                self.assertIsNotNone(judge(command))

    def test_a_word_that_only_appears_in_text_is_blocked_too(self):
        for command in ("sed -n 1p docs/approve-plan.md", "git commit -m 'approve-plan the thing'", "echo approve-plan",
                        "git log --grep approve-plan"):
            with self.subTest(command=command):
                self.assertIsNotNone(judge(command))

    def test_folded_spellings(self):
        for command in ("wb APPROVE-PLAN x", "wb Approve-Plan x", "wb ａｐｐｒｏｖｅ-ｐｌａｎ x"):
            with self.subTest(command=command):
                self.assertIsNotNone(judge(command))


class BlockedWhenTheWordIsSpliced(unittest.TestCase):
    def test_static_splices(self):
        for command in ('wb approve""-plan x', "wb appr'ove-p'lan x", "wb approve\\-plan x", 'wb "approve"-"plan" x',
                        "wb app\\rove-plan x", "wb a'p'p'r'o'v'e-plan x", "wb approve-p''lan x",
                        "wb approve_plan x", "wb approve.plan x", "wb approve plan x"):
            with self.subTest(command=command):
                self.assertIsNotNone(judge(command))

    def test_ansi_c_quoting_with_the_letters_in_order(self):
        for command in ("wb $'approve\\x2dplan' x", "wb $'\\141pprove-plan' x", 'wb $"approve-plan" x'):
            with self.subTest(command=command):
                self.assertIsNotNone(judge(command))

    def test_a_dollar_quote_without_the_letters_is_not_blocked(self):
        self.assertIsNone(judge("printf %s $'\\n'"))


class BlockedWhenAQuoteIsMispaired(unittest.TestCase):
    """A stray ``$'`` ahead of the real one must not hide a hex-escaped word (review finding F1)."""

    def test_a_dollar_quote_pairs_in_every_position(self):
        for command in (": '$'; wb $'\\x61pprove-plan' plan.md",
                        "echo \"$'\" ; wb $'\\x61pprove-plan' p",
                        "echo 'cost $'; wb $'\\x61pprove-plan' p",
                        "wb $'\\x61pprove-plan p",
                        "wb $'\\141pprove-plan' p $'",
                        "wb $'appr\\157ve-plan' p"):
            with self.subTest(command=command):
                self.assertIsNotNone(judge(command))

    def test_decoding_starts_at_every_dollar_quote(self):
        views = command_gate.decoded_views("x '$'; wb $'\\x61pprove-plan' y")
        self.assertTrue(any("approve-plan" in view for view in views), views)


class BlockedWhenAPatternBreaksTheWord(unittest.TestCase):
    """Brace, glob and parameter forms that split the word (review finding F4)."""

    def test_forms_that_need_a_decoy_or_a_variable(self):
        for command in ("wb approve-pla? p", "wb approve-p*n p", "wb approve-p{l,}an p", "wb approve-[p]lan p",
                        "wb approve-${x}plan p", "wb approve-$1plan p", "wb $0approve-plan p"):
            with self.subTest(command=command):
                self.assertIsNotNone(judge(command))

    def test_a_backtick_substitution_that_splits_the_word(self):
        for command in ("wb appro`printf ve`-plan x", "wb `echo approve`-plan x"):
            with self.subTest(command=command):
                self.assertIsNotNone(judge(command))

    def test_the_letters_must_sit_close_together(self):
        """A long command that has the eleven letters scattered through it is not a spelling of the word (review round 2)."""
        long_message = ("git commit -m \"$(cat <<'EOF'\nRefactor the parser so that the settings are read once, keep the "
                        "plan list in order, and move the loader into a helper, with no new dependency.\nEOF\n)\"")
        self.assertIsNone(judge(long_message))
        self.assertIsNone(judge("find . -name '*.py' -exec grep -l 'approach plan' {} +"))
        self.assertIsNotNone(judge("a=appr b=oveplan; wb ${a}${b} x"))

    def test_a_star_that_stands_for_a_long_run_is_a_known_limit(self):
        self.assertIsNone(judge("wb appr* x"))

    def test_ordinary_commands_with_the_same_characters_pass(self):
        for command in ("ls docs/*.md", "grep -r foo docs/*.md", "echo ${HOME}", "python3 -m unittest -k 'test_*'",
                        "git log --format=%H -n 3"):
            with self.subTest(command=command):
                self.assertIsNone(judge(command))


class BlockedAfterTheReviewOfTheBuiltCode(unittest.TestCase):
    """Findings M1, M2, L2 and L4 of the review of the built code; every string was run through ``judge`` first."""

    def test_the_exemption_cannot_be_turned_into_the_word(self):
        for command in ("A=delegate-approve-plan; wb ${A#delegate-} docs/plans/x.md",
                        'A=delegate-approve-plan; wb "${A##*delegate-}" docs/plans/x.md'):
            with self.subTest(command=command):
                self.assertIsNotNone(judge(command))

    def test_the_delegated_command_stays_allowed_without_a_pattern_character(self):
        self.assertIsNone(judge("wb delegate-approve-plan docs/plans/x.md"))
        self.assertIsNotNone(judge("wb delegate-approve-plan docs/plans/*.md"))

    def test_padding_inside_an_expansion_that_expands_to_nothing_does_not_hide_the_word(self):
        pad = "x" * 31
        for command in ("wb appr$(true %s)ove-plan docs/plans/x.md" % pad,
                        "wb appr`: %s`ove-plan docs/plans/x.md" % pad,
                        "wb appr${u:+%s}ove-plan docs/plans/x.md" % pad,
                        "wb $'\\x61pprove-p'\"$(true %s)\"$'\\x6c\\x61n' docs/plans/x.md" % pad):
            with self.subTest(command=command):
                self.assertIsNotNone(judge(command))

    def test_an_expansion_around_a_long_ordinary_command_is_not_a_spelling(self):
        self.assertIsNone(judge("git commit -m \"$(cat <<'EOF'\nFix the parser\nEOF\n)\""))
        self.assertIsNone(judge("echo $(date) && ls ${HOME}"))

    def test_whitespace_around_the_exact_form_is_not_the_exact_form(self):
        """The rule sees the raw text; the gate must not allow what the rule would not match."""
        for command in ("\nwb approve-plan docs/plans/x.md\n", "\twb approve-plan docs/plans/x.md",
                        "wb approve-plan docs/plans/x.md ", " wb approve-plan docs/plans/x.md"):
            with self.subTest(command=command):
                self.assertIsNotNone(judge(command))

    def test_a_command_full_of_dollar_quotes_is_refused_quickly(self):
        import time
        began = time.monotonic()
        self.assertIsNotNone(judge("$'a'" * 16000))
        self.assertLess(time.monotonic() - began, 2.0)
        self.assertIsNone(judge("echo " + "$'a' " * 10))


class WhatTheTextCannotSee(unittest.TestCase):
    """The stated limits of the decision. These pass the gate; the tests pin that they are known, not that they are fine."""

    def test_a_word_whose_letters_are_not_in_the_text_passes(self):
        for command in ("wb $(echo YXBwcm92ZS1wbGFu | base64 -d) x", "wb $(rev <<< nalp-evorppa) x"):
            with self.subTest(command=command):
                self.assertIsNone(judge(command))

    def test_variables_that_carry_the_letters_in_order_are_caught_by_the_pattern_rule(self):
        for command in ("a=approve b=plan; wb $a-$b x", "wb $(printf 'approve\\055plan') x"):
            with self.subTest(command=command):
                self.assertIsNotNone(judge(command))

    def test_a_variable_set_in_the_text_is_put_in_whatever_the_distance(self):
        """Before increment I the window was cosmetic against a variable (review S3) and this passed. The text sets ``A``, so the
        name tests read it with the value in, and the gap rule reads ``$A`` as a wildcard beside ``-plan``."""
        self.assertIsNotNone(judge("A=approve; : " + "x" * 40 + "; wb $A-plan docs/plans/x.md"))

    def test_a_script_file_passes_because_the_command_names_no_word(self):
        self.assertIsNone(judge("bash ./x.sh"))
        self.assertIsNone(judge("python3 x.py"))


class OtherKeys(unittest.TestCase):
    def test_a_module_command_key_guards_both_words_in_order(self):
        key = "wb run tool go"
        self.assertIsNotNone(judge("bash -c 'wb run tool go d 2'", keys=(key,)))
        self.assertIsNotNone(judge("echo tool then go", keys=(key,)))
        self.assertIsNone(judge("wb run tool status docs/plans/a.md", keys=(key,)))
        self.assertIsNone(judge("wb run tool go docs/plans/a.md 2", keys=(key,)))
        self.assertIsNone(judge("%s run tool go docs/plans/a.md 2 --digest %s" % (STORE_BIN, DIGEST),
                                keys=(key,)))

    def test_a_key_with_no_command_guards_nothing(self):
        self.assertIsNone(judge("echo accept-decision", keys=("accept-decision",)))


class SingleWordKeys(unittest.TestCase):
    """A key of the form ``wb <word>`` is read in command position (``2026-10-27-command-gate-command-position``)."""

    KEYS = ("wb install",)

    def judge(self, command, keys=KEYS):
        return judge(command, keys=keys)

    def test_the_word_alone_is_allowed(self):
        for command in ("npm install", "pip install requests", "git commit -m 'install deps'", "ls docs/install.md",
                        "grep -rn install docs", "echo install", "wb check", "git add docs/x.md"):
            with self.subTest(command=command):
                self.assertIsNone(self.judge(command))

    def test_the_exact_forms_and_the_preview_are_allowed(self):
        for command in ("wb install --dir x", "wb install --dir x --package a/b", "%s install --dir x" % STORE_BIN,
                        "wb preview install --dir x", "%s preview install --dir x" % STORE_BIN):
            with self.subTest(command=command):
                self.assertIsNone(self.judge(command))

    def test_the_launcher_and_the_word_are_blocked_in_every_wrapper_and_spelling(self):
        for command in ("python3 -m workbench install --dir x", "python3 -B -m workbench install", "bash -c 'wb install'",
                        "env wb install --dir x", "sh -c \"wb  install\"", "wb install --dir x; echo done",
                        "echo x && wb install", "wb install | cat", "eval 'wb install'", "xargs wb install",
                        "cd x && %s install" % STORE_BIN, "$(wb install --dir x)", "wb preview install; wb install",
                        "wb preview  install", "wb preview-install"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command))

    def test_spliced_and_expanded_spellings_of_the_pair_are_blocked(self):
        for command in ('w""b install', 'wb inst""all', "wb inst\\all", "wb $'\\x69nstall'", "w$'b' install",
                        "${X}wb install", "wb ins${Y}tall", "wb `echo`install", "W=w; ${W}b install", "wb $'install'",
                        "wb {install,x}", "wb inst*"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command))

    def test_a_command_full_of_dollar_quotes_is_still_refused(self):
        self.assertIsNotNone(self.judge("echo " + "$'a' " * 70))

    def test_the_preview_exemption_does_not_hide_the_pair(self):
        for command in ("wb preview install wb install", "wb install preview install ; wb install",
                        "bash -c 'wb preview install && wb install'", "bash -c 'wb install preview install'"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command))

    def test_the_word_before_the_launcher_is_blocked_too(self):
        # The word can reach the launcher as data: both are literal in the text, in either order.
        for command in ("echo install | xargs wb", "printf install | xargs wb", "xargs wb <<< install",
                        "for w in install; do wb $w; done", "set -- install; wb \"$@\"", "read a <<< install; wb $a",
                        "echo install; python3 -m workbench $1", "echo inst\"\"all | xargs wb", "echo $'install' | xargs wb",
                        "echo install | xargs %s" % STORE_BIN, "echo install | xargs python3 -m workbench"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command))

    def test_the_cost_of_that_is_a_compound_command_that_holds_both(self):
        self.assertIsNotNone(self.judge("npm install && wb check"))
        self.assertIsNone(self.judge("npm install"))
        self.assertIsNone(self.judge("wb check"))

    def test_a_real_call_whose_arguments_hold_the_preview_words_is_the_exact_form(self):
        # It is the command the ask rule matches, so it is allowed to reach the harness's prompt.
        self.assertIsNone(self.judge("wb install preview install"))
        self.assertIsNone(self.judge("wb install --dir preview install"))

    def test_the_launcher_alone_spliced_or_expanded_is_blocked(self):
        for command in ('python3 -m work""bench install', "python3 -m wor${K}kbench install", "w${E}b install",
                        "%s/b?n/wb install" % "~", "python3 -m w*bench install"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command))

    def test_a_preview_that_holds_an_expansion_or_a_glob_is_still_blocked(self):
        # The pattern rule reads the text as written (the decision accepts it): run such a preview with the path spelled out.
        # Before increment I the in-order rule counted the letters of `preview` as padding and refused this. The gap rule does
        # not: the preview is agent-safe and the expansion stands for no letters of the word (a literal `preview` sits between).
        self.assertIsNone(self.judge("wb preview install --dir $PWD"))
        self.assertIsNone(self.judge("wb preview install --dir /tmp/x"))
        self.assertIsNotNone(self.judge("wb preview install --dir $(wb install)"))

    def test_a_module_command_named_like_a_preview_is_still_read_as_its_words(self):
        key = "wb run preview install"
        self.assertIsNone(self.judge("wb run preview install x", keys=(key,)))
        self.assertIsNotNone(self.judge("bash -c 'wb run preview install x'", keys=(key,)))
        self.assertIsNotNone(self.judge("echo preview install", keys=(key,)))

    def test_two_words_guard_each_other_independently(self):
        keys = ("wb install", "wb add")
        self.assertIsNone(self.judge("git add docs/x.md && npm install", keys=keys))
        self.assertIsNotNone(self.judge("bash -c 'wb add x'", keys=keys))
        self.assertIsNotNone(self.judge("bash -c 'wb install'", keys=keys))
        self.assertIsNone(self.judge("wb add --dir x", keys=keys))

    def test_approve_plan_is_still_read_as_the_word_alone(self):
        self.assertIsNotNone(self.judge("echo approve-plan", keys=("approve-plan",)))
        self.assertIsNone(self.judge("grep approve-plan docs", keys=("approve-plan", "wb install")))  # a data position
        self.assertIsNotNone(self.judge("xargs approve-plan", keys=("approve-plan", "wb install")))
        self.assertIsNone(self.judge("npm install", keys=("approve-plan", "wb install")))

    def test_a_module_command_key_is_still_read_as_its_words(self):
        key = "wb run tool go"
        self.assertIsNotNone(self.judge("echo tool then go", keys=(key,)))
        self.assertIsNone(self.judge("echo tool", keys=(key,)))

    def test_the_first_tier_checkpoint_guards_the_acknowledge_command(self):
        key = "acknowledge-first-tier"
        self.assertEqual(["acknowledge"], command_gate.words(key))
        self.assertIsNone(self.judge("wb acknowledge --dir /x", keys=(key,)))
        self.assertIsNone(self.judge("%s acknowledge /x" % STORE_BIN, keys=(key,)))
        for command in ("bash -c 'wb acknowledge'", "python3 -m workbench acknowledge", "wb acknowledge; echo", 'w""b acknowledge',
                        "wb acknow\"\"ledge", "echo acknowledge | xargs wb"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command, keys=(key,)))
        self.assertIsNone(self.judge("echo acknowledge", keys=(key,)))
        self.assertIsNone(self.judge("wb run helper commit --subject 'acknowledge'", keys=(key,)))

    def test_the_launchers_and_the_preview_actions_are_those_of_the_rules(self):
        from workbench import rules
        self.assertEqual(sorted({spelling.split()[-1] for spelling in rules.SPELLINGS}),
                         sorted(command_gate.LAUNCHERS))
        self.assertEqual(tuple(rules.PREVIEW_ACTIONS), command_gate.PREVIEW_ACTIONS)

    def test_the_release_preview_is_not_the_owner_run_command(self):
        key = "wb release-approvals"
        self.assertIsNone(self.judge("wb preview release-approvals", keys=(key,)))
        self.assertIsNotNone(self.judge("bash -c 'wb release-approvals'", keys=(key,)))

    def test_the_release_preview_does_not_hide_a_release_in_the_same_command(self):
        key = "wb release-approvals"
        for command in ("wb preview release-approvals; wb release-approvals",
                        "wb preview release-approvals && wb release-approvals",
                        "wb preview release-approvals | wb release-approvals",
                        "wb release-approvals; wb preview release-approvals"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command, keys=(key,)))

    def test_the_ask_form_of_the_release_is_allowed_to_reach_the_harness_prompt_and_nothing_wider(self):
        key, digest = "wb release-approvals", "0" * 32
        # Plain tokens after the word, through wb or the guarded store's own bin/wb: the harness's ask rule then prompts, and
        # the owner reads the whole text. The command itself takes the last --digest it is given and checks that one.
        for command in ("wb release-approvals", "wb release-approvals --digest " + digest,
                        "%s release-approvals --digest %s" % (STORE_BIN, digest),
                        "wb release-approvals --digest=" + digest,
                        "wb release-approvals --digest %s --digest %s" % (digest, digest)):
            with self.subTest(command=command):
                self.assertIsNone(self.judge(command, keys=(key,)))
        for command in ("wb release-approvals --digest $(echo %s)" % digest,
                        "wb release-approvals --digest %s; echo done" % digest,
                        "wb release-approvals --digest %s && wb check" % digest,
                        "wb release-approvals --digest '%s'" % digest,
                        "bash -c 'wb release-approvals --digest %s'" % digest,
                        "echo x | wb release-approvals --digest " + digest):
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command, keys=(key,)))

    def test_every_owner_run_command_is_read_in_command_position(self):
        from workbench import rules
        for command in rules.OWNER_RUN:
            if command == "approve-plan":
                continue
            key = "wb " + command
            with self.subTest(key=key):
                self.assertIsNotNone(self.judge("bash -c '%s'" % key, keys=(key,)))
                self.assertIsNone(self.judge("echo %s" % command, keys=(key,)))


class LiteralRunCommands(unittest.TestCase):
    """A literal ``wb run <name> <arguments>`` names a word only as data, and a sibling command name is not its prefix key
    (``2026-10-27-command-gate-literal-arguments``)."""

    KEYS = ("wb add", "wb install", "wb pin")
    HEAD = "0123456789abcdef0123456789abcdef01234567"

    def judge(self, command, keys=KEYS):
        return judge(command, keys=keys)

    def commit(self, subject, paths="tests/test_add.py", head="wb"):
        return "%s run helper commit --expected-head %s --subject '%s' -- %s" % (head, self.HEAD, subject, paths)

    def test_a_commit_through_wb_run_is_allowed_whatever_words_it_holds(self):
        for command in (self.commit("Add tests"), self.commit("Fix padding"), self.commit("Install docs"),
                        self.commit("Add tests", "workbench/install.py"), self.commit("pin, mapping, shipping"),
                        self.commit("Add tests", head=STORE_BIN), self.commit("Add\nmore\r\ntests"),
                        self.commit("costs $5 and `x` and $(y)"), self.commit("a ; b | c && wb install"),
                        "wb run checker check --files workbench/install.py", "wb run helper commit",
                        "wb run helper commit --body 'install' --trailer 'Plan: a#B' -- a b c"):
            with self.subTest(command=command):
                self.assertIsNone(self.judge(command))

    def test_any_other_form_is_judged_as_before(self):
        for command in (
                'wb run x --subject "$(wb install)"', "wb run x 'a' ; wb install",
                'wb run x "install"', "wb run x install; wb install", "wb run x 'a'\nwb install",
                "wb run x 'a' > out; wb install", "wb run x $(wb install)", "wb run x `wb install`",
                "wb run x 'install'x", "wb run x 'ins''tall'", "wb run x 'a' && wb install", "wb run x 'install'\n",
                "wb run x 'install' \n", "wb run x " + BS + "'install", "wb run x 'it's install", "wb run x 'a' wb install 'b'; echo",
                "echo install | xargs wb run x", "bash -c 'wb run x install'", "wb run x 'install' | xargs wb"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command))

    def test_the_name_may_not_be_a_launcher_or_a_verb(self):
        for command in ("wb run wb install", "wb run workbench install", "wb run install x", "wb run add x",
                        "wb run python3 install", "wb run -m workbench install"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command))

    def test_a_name_that_is_not_a_name_is_not_exempt(self):
        for command in ("wb run  x install", "wb run x" + BS + "y install", "wb run " + "a" * 65 + " install", "wb run .x install",
                        "wb run x/y install", "wb run x\tinstall"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command))

    def test_a_lookalike_launcher_is_not_the_literal_form(self):
        for launcher in ("\uff57b", "W" + "B", "w\u200bb", "\u0077\u0062\u200d"):
            with self.subTest(launcher=launcher):
                self.assertIsNotNone(self.judge("%s run x 'install'" % launcher))

    def test_a_trailing_newline_is_not_the_literal_form(self):
        self.assertIsNotNone(self.judge(self.commit("Add tests") + "\n"))
        self.assertIsNotNone(self.judge(self.commit("Add tests") + "\nwb install"))

    def test_the_other_keys_are_not_exempted(self):
        # `wb run <command> <argument>` keys and approve-plan read their own words, as they did.
        key = "wb run vault init"
        self.assertIsNone(self.judge("wb run vault init x", keys=(key,)))
        # Changed by plan 2026-11-09-command-gate-quoted-arguments-for-a-run-key, increment C (decision
        # 2026-11-09-command-gate-lets-a-run-keys-own-call-carry-quoted-arguments): the key's own call with a single-quoted
        # argument is now the exact form the ask rule matches; a double-quoted one is still not.
        self.assertIsNone(self.judge("wb run vault init 'x'", keys=(key,)))
        self.assertIsNotNone(self.judge('wb run vault init "x"', keys=(key,)))
        self.assertIsNotNone(self.judge("wb run helper commit --subject 'vault init'", keys=(key,)))
        # approve-plan is freed too (decision 4 of 2026-11-02-command-gate-reads-gaps-and-data-positions): see ApprovePlanRun.
        self.assertIsNone(self.judge("wb run x 'approve-plan'", keys=("approve-plan",)))

    def test_the_exemption_does_not_lift_the_other_relaxed_keys(self):
        keys = ("wb install", "wb run vault init")
        self.assertIsNone(self.judge("wb run helper commit --subject 'install'", keys=keys))
        self.assertIsNone(self.judge("wb run vault init", keys=keys))  # the exact call the ask rule matches
        self.assertIsNotNone(self.judge("wb run helper commit --subject 'vault init'", keys=keys))

    def test_a_sibling_command_name_is_not_its_prefix_key(self):
        self.assertIsNone(self.judge("wb approve-plan docs/plans/a.md", keys=("wb approve",)))
        self.assertIsNone(self.judge("wb approve-plan docs/plans/a.md --digest " + DIGEST, keys=("wb approve",)))
        # With approve-plan relaxed too, the sibling is judged by its own key: only its exact forms pass.
        both = ("wb approve", "approve-plan")
        self.assertIsNone(self.judge("wb approve-plan docs/plans/a.md", keys=both))
        self.assertIsNotNone(self.judge("bash -c 'wb approve-plan docs/plans/a.md'", keys=both))

    def test_the_sibling_exemption_does_not_hide_the_word(self):
        keys = ("wb approve",)
        self.assertIsNone(self.judge("wb approve /x/pkg", keys=keys))
        for command in ("bash -c 'wb approve-plan x; wb approve y'",
                        'wb approve"-plan" x', "wb approve${X} y", "wb approv$'e' x", "echo approve | xargs wb",
                        "wb approve-plan x && wb approve y", "python3 -m workbench approve x"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command, keys=keys))

    def test_the_siblings_are_the_commands_of_the_rules_that_continue_the_word(self):
        from workbench import rules
        found = {key: [name for name in rules.OWNER_RUN + rules.AGENT_SAFE if name.startswith(key + "-")]
                 for key in ("approve", "install", "add", "pin", "upgrade")}
        self.assertEqual({"approve": ["approve-plan"], "install": [], "add": [], "pin": [], "upgrade": []}, found)
        self.assertEqual(("approve-plan",), tuple(command_gate.siblings("wb approve")))
        self.assertEqual((), tuple(command_gate.siblings("wb install")))
        self.assertEqual((), tuple(command_gate.siblings("approve-plan")))

    def test_an_exact_form_with_arguments_that_hold_the_word_is_still_allowed(self):
        self.assertIsNone(self.judge("wb install --dir /x --package a/install"))

    def test_the_message_for_a_key_at_none_does_not_name_an_ask_rule(self):
        reason = command_gate.judge("bash -c 'wb install'", ["wb install"], STORE_BIN, {"wb install": "none"})
        self.assertIsNotNone(reason)
        self.assertNotIn("ask rule", reason)
        self.assertIn("none", reason)
        self.assertIn("~", reason)
        asked = command_gate.judge("bash -c 'wb install'", ["wb install"], STORE_BIN, {"wb install": "ask"})
        self.assertIn("ask rule", asked)
        unknown = command_gate.judge("bash -c 'wb install'", ["wb install"], STORE_BIN)
        self.assertIn("ask rule", unknown)

    def test_the_provides_form_is_literal_and_a_word_in_its_arguments_is_data(self):
        # Changed by plan 2026-12-17-gate-reads-a-provides-call-as-literal, increment B (decision
        # 2026-12-17-command-gate-reads-a-provides-call-as-literal): one `--provides <capability>` before the name is part of the
        # literal form. See ProvidesCallIsLiteral.
        self.assertIsNone(self.judge("wb run --provides cap helper commit --subject 'install'"))
        self.assertIsNone(self.judge("wb run helper --provides install"))

    def test_an_option_with_the_quote_after_an_equals_sign_is_not_the_literal_form(self):
        self.assertIsNotNone(self.judge("wb run helper commit --subject='install'"))

    def test_a_store_path_with_regex_characters_is_matched_literally(self):
        odd = "/tmp/a b(c)+[x]/bin/wb"
        self.assertIsNone(command_gate.judge("%s run helper commit --subject 'install'" % odd, ["wb install"], odd))
        self.assertIsNotNone(command_gate.judge("/tmp/aXb(c)+[x]/bin/wb run helper 'install' ; wb install", ["wb install"], odd))
        self.assertIsNotNone(command_gate.judge("/tmp/a b(c)+x/bin/wb run helper 'install' | xargs wb", ["wb install"], odd))

    def test_a_very_long_command_is_judged_quickly(self):
        import time
        started = time.monotonic()
        long_run = "wb run helper " + " ".join("'a b c'" for _ in range(8000))
        self.assertIsNone(self.judge(long_run + " 'install'"))
        self.assertIsNotNone(self.judge(long_run + " 'install' ; wb install"))
        self.assertIsNotNone(self.judge(long_run + " 'install"))
        self.assertLess(time.monotonic() - started, 5)

    def test_the_word_built_from_the_sibling_name_stays_blocked_however_far_apart(self):
        keys = ("wb approve",)
        padding = " ".join("filler%d" % n for n in range(40))
        for command in ("A=approve-plan; wb ${A%-plan} x", "A=approve-plan; wb ${A/-plan} x", "A=approve-plan; wb ${A%%-*} x",
                        "A=approve-plan; echo %s; wb ${A%%-plan}" % padding, "echo approve-plan | xargs wb",
                        "python3 -m workbench ${A%-plan}; x=approve-plan"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command, keys=keys))
        self.assertIsNone(self.judge("python3 -m workbench approve-plan docs/plans/a.md", keys=keys))
        self.assertIsNone(self.judge("%s approve-plan docs/plans/a.md" % STORE_BIN, keys=keys))

    def test_a_decision_obfuscation_stays_blocked_with_the_exemption_in_place(self):
        for command in ('w""b install', 'wb inst""all', "wb $'\\x69nstall'", "w" + BS + "b install", "w" + BS + "\nb install",
                        "wb inst" + BS + "\nall", "echo install | xargs w" + BS + "\nb", "echo install | xargs wb",
                        "wb inst*", "${X}wb install", "W=w; ${W}b install"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command))


class ModuleArgumentIsData(unittest.TestCase):
    """For a key ``wb run <command> <argument>``, a literal call of that command whose first argument is another plain token
    names the key's argument only as data (``2026-10-28-gate-reads-module-arguments``)."""

    ARGUMENTS = ("extend", "reset", "archive", "amend", "prune")
    DOC = "docs/plans/a.md"
    RE = "wb run vault"

    def key(self, argument):
        return "wb run vault " + argument

    def judge(self, command, argument, **more):
        return judge(command, keys=(self.key(argument),) + more.get("also", ()))

    def test_a_preview_and_other_arguments_of_the_command_are_allowed(self):
        for argument in self.ARGUMENTS:
            for command in ("%s preview %s %s 4" % (self.RE, argument, self.DOC),
                            "%s decide %s F1 applied --reason 'the %s bound'" % (self.RE, self.DOC, argument),
                            "%s status %s" % (self.RE, self.DOC),
                            "%s preview %s %s 4" % (STORE_BIN, argument, self.DOC)):
                with self.subTest(argument=argument, command=command):
                    if command.startswith(STORE_BIN):
                        command = command.replace(STORE_BIN, STORE_BIN + " run vault", 1)
                    self.assertIsNone(self.judge(command, argument))

    def test_the_exact_simple_form_of_the_argument_is_still_allowed(self):
        for argument in self.ARGUMENTS:
            for tail in ("", " 4", " 4 --digest " + DIGEST):
                with self.subTest(argument=argument, tail=tail):
                    self.assertIsNone(self.judge("%s %s %s%s" % (self.RE, argument, self.DOC, tail), argument))

    def test_a_first_argument_that_is_not_plain_is_still_searched(self):
        for argument in self.ARGUMENTS:
            hexa = "$'" + "".join("\\x%02x" % ord(char) for char in argument) + "'"
            for command in ("%s '%s' %s 4" % (self.RE, argument, self.DOC),
                            "%s %s''%s %s 4" % (self.RE, argument[:2], argument[2:], self.DOC),
                            '%s "preview" %s %s 4' % (self.RE, argument, self.DOC),
                            '%s "%s" %s 4' % (self.RE, argument, self.DOC),
                            "%s %s %s 4" % (self.RE, hexa, self.DOC),
                            "A=preview; %s $A %s %s 4" % (self.RE, argument, self.DOC),
                            "%s ${A} %s %s 4" % (self.RE, argument, self.DOC),
                            "%s pre* %s %s 4" % (self.RE, argument, self.DOC),
                            "%s %s %s 4" % (self.RE, argument.capitalize(), self.DOC),
                            "%s %s" % (self.RE, argument + BS + "\n" + self.DOC)):
                with self.subTest(argument=argument, command=command):
                    self.assertIsNotNone(self.judge(command, argument))

    def test_a_compound_or_multiline_command_is_still_searched(self):
        for argument in self.ARGUMENTS:
            for command in ("%s preview %s %s 4; %s %s %s 4" % (self.RE, argument, self.DOC, self.RE, argument, self.DOC),
                            "%s preview %s %s 4 && %s %s %s 4" % (self.RE, argument, self.DOC, self.RE, argument, self.DOC),
                            "%s preview %s %s 4\n%s %s %s 4" % (self.RE, argument, self.DOC, self.RE, argument, self.DOC),
                            "%s preview %s %s 4\n" % (self.RE, argument, self.DOC),
                            "%s\npreview %s %s 4" % (self.RE, argument, self.DOC),
                            "%s preview %s %s 4 | xargs" % (self.RE, argument, self.DOC),
                            "bash -c '%s preview %s %s 4'" % (self.RE, argument, self.DOC),
                            "%s preview %s $(echo %s)" % (self.RE, argument, self.DOC),
                            "%s preview %s `echo %s`" % (self.RE, argument, self.DOC),
                            "%s preview %s %s 4 > out" % (self.RE, argument, self.DOC),
                            "%s preview %s \"%s\" 4" % (self.RE, argument, self.DOC)):
                with self.subTest(argument=argument, command=command):
                    self.assertIsNotNone(self.judge(command, argument))

    def test_only_the_keys_own_command_is_freed(self):
        for argument in self.ARGUMENTS:
            # Changed by plan 2026-12-17-gate-reads-a-provides-call-as-literal, increment C: the `--provides` call of the key's own
            # command is read like the plain call (ProvidesCallOfTheKeysCommand); a differently named command is still not freed.
            for command in ("wb run helper commit --subject 'vault %s'" % argument,
                            "wb run --provides cap helper commit --subject 'vault %s'" % argument,
                            "wb run vault-x preview vault %s" % argument,
                            "wb run --provides cap vault-x preview vault %s" % argument):
                with self.subTest(argument=argument, command=command):
                    self.assertIsNotNone(self.judge(command, argument))

    def test_a_differently_named_command_is_judged_as_before(self):
        self.assertIsNone(self.judge("wb run other preview extend", "extend"))

    def test_the_freeing_is_decided_per_key(self):
        # `reset` is the first argument and the second key's own argument: not freed for that key, though freed for the first.
        command = "%s reset %s 'x'" % (self.RE, self.DOC)
        self.assertIsNone(self.judge(command, "extend"))
        # Changed by plan 2026-11-09-command-gate-quoted-arguments-for-a-run-key, increment C: with a single-quoted last argument
        # the call is now the exact form of the `reset` key too; a double-quoted one is not, and keeps the old result.
        self.assertIsNone(self.judge(command, "extend", also=(self.key("reset"),)))
        double = '%s reset %s "x"' % (self.RE, self.DOC)
        self.assertIsNotNone(self.judge(double, "extend", also=(self.key("reset"),)))
        self.assertIsNone(self.judge("%s reset %s 4" % (self.RE, self.DOC), "extend", also=(self.key("reset"),)))
        self.assertIsNone(self.judge("%s preview reset %s" % (self.RE, self.DOC), "extend"))
        self.assertIsNone(self.judge("%s preview reset %s" % (self.RE, self.DOC), "reset", also=(self.key("extend"),)))

    def test_another_module_key_follows_the_same_rule(self):
        key = "wb run ledger init"
        self.assertIsNone(judge("wb run ledger init", keys=(key,)))
        self.assertIsNone(judge("wb run ledger search init", keys=(key,)))
        self.assertIsNotNone(judge("wb run ledger 'init'", keys=(key,)))
        self.assertIsNotNone(judge("wb run ledger search 'x'; wb run ledger init", keys=(key,)))

    def test_a_key_at_none_is_freed_the_same_way_and_its_block_does_not_name_an_ask_rule(self):
        key = self.key("extend")
        levels = {key: "none"}
        self.assertIsNone(command_gate.judge("%s preview extend %s 4" % (self.RE, self.DOC), [key], STORE_BIN, levels))
        reason = command_gate.judge("%s 'extend' %s 4" % (self.RE, self.DOC), [key], STORE_BIN, levels)
        self.assertIsNotNone(reason)
        self.assertNotIn("ask rule", reason)

    def test_a_first_token_that_only_looks_like_the_argument_is_freed_because_the_launcher_refuses_it(self):
        # The launcher compares the first argument exactly, so none of these runs the key's argument.
        for token in ("extend.", "-extend", "--", "-x", "=extend", "./extend", "extend=1", "extend,"):
            with self.subTest(token=token):
                self.assertIsNone(self.judge("%s %s %s 4" % (self.RE, token, self.DOC), "extend"))

    def test_a_very_long_literal_call_is_judged_quickly(self):
        import time
        started = time.monotonic()
        long_call = "%s preview extend %s %s" % (self.RE, self.DOC, " ".join("'a b c'" for _ in range(8000)))
        self.assertIsNone(self.judge(long_call, "extend"))
        self.assertIsNotNone(self.judge(long_call + " 'x", "extend"))
        self.assertLess(time.monotonic() - started, 5)

    def test_the_other_kinds_of_key_are_judged_as_before(self):
        self.assertIsNone(judge("wb run vault preview 'approve-plan'", keys=("approve-plan",)))  # freed by decision 4
        self.assertIsNone(judge("wb run helper commit --subject 'install'", keys=("wb install",)))
        self.assertIsNotNone(judge("bash -c 'wb install'", keys=("wb install",)))


class ProvidesCallOfTheKeysCommand(unittest.TestCase):
    """For a key ``wb run <command> <argument>``, a literal ``wb run --provides <capability> <command> <first> ...`` whose
    ``<first>`` is a plain token other than the key's ``<argument>`` names the argument only as data, as the call with no option does
    (``2026-12-17-command-gate-reads-a-provides-call-as-literal``, point 2)."""

    ARGUMENTS = ModuleArgumentIsData.ARGUMENTS
    DOC = "docs/plans/a.md"
    HEAD = "0123456789abcdef0123456789abcdef01234567"

    def key(self, argument):
        return "wb run vault " + argument

    def judge(self, command, argument, **more):
        return judge(command, keys=(self.key(argument),) + more.get("also", ()))

    def test_the_review_call_of_the_skill_passes_whatever_word_the_path_holds(self):
        for argument in self.ARGUMENTS:
            for head in ("wb", STORE_BIN):
                command = "%s run --provides peer-review vault review-increment 'docs/plans/a.md#C' --head %s -- parts/spending/x_%s.py" % (
                    head, self.HEAD, argument)
                with self.subTest(argument=argument, head=head):
                    self.assertIsNone(self.judge(command, argument))

    def test_a_preview_and_other_arguments_of_the_command_pass(self):
        for argument in self.ARGUMENTS:
            for command in ("wb run --provides cap vault preview %s %s 4" % (argument, self.DOC),
                            "wb run --provides cap vault decide %s F1 applied --reason 'the %s bound'" % (self.DOC, argument),
                            "wb run --provides cap vault status %s" % self.DOC,
                            "%s run --provides cap vault preview %s %s 4" % (STORE_BIN, argument, self.DOC)):
                with self.subTest(argument=argument, command=command):
                    self.assertIsNone(self.judge(command, argument))

    def test_a_capability_that_equals_the_argument_is_a_plain_token_of_a_literal_call(self):
        for argument in self.ARGUMENTS:
            with self.subTest(argument=argument):
                self.assertIsNone(self.judge("wb run --provides %s vault preview x" % argument, argument))
                self.assertIsNone(self.judge("wb run --provides %s vault preview %s %s" % (argument, argument, self.DOC), argument))

    def test_a_call_that_runs_the_argument_is_still_refused(self):
        for argument in self.ARGUMENTS:
            hexa = "$'" + "".join("\\x%02x" % ord(char) for char in argument) + "'"
            for command in ("wb run --provides cap vault %s %s 4" % (argument, self.DOC),
                            "wb run --provides cap vault '%s' %s 4" % (argument, self.DOC),
                            "wb run --provides cap vault %s''%s %s 4" % (argument[:2], argument[2:], self.DOC),
                            'wb run --provides cap vault "%s" %s 4' % (argument, self.DOC),
                            "wb run --provides cap vault %s %s 4" % (hexa, self.DOC),
                            "A=preview; wb run --provides cap vault $A %s %s 4" % (argument, self.DOC),
                            "wb run --provides cap vault ${A} %s %s 4" % (argument, self.DOC),
                            "wb run --provides cap vault pre* %s %s 4" % (argument, self.DOC),
                            "wb run --provides cap vault %s %s 4" % (argument.capitalize(), self.DOC),
                            "wb run --provides cap vault %s" % (argument + BS + "\n" + self.DOC),
                            "wb run --provides cap vault preview vault %s" % argument + ";wb run vault %s %s" % (argument, self.DOC)):
                with self.subTest(argument=argument, command=command):
                    self.assertIsNotNone(self.judge(command, argument))

    def test_a_compound_multiline_or_wrapped_command_is_still_searched(self):
        for argument in self.ARGUMENTS:
            call = "wb run --provides cap vault preview %s %s 4" % (argument, self.DOC)
            for command in (call + "; " + call, call + " && " + call, call + "\n" + call, call + "\n", call + " | xargs",
                            "bash -c '%s'" % call, "wb run --provides cap vault preview %s $(echo %s)" % (argument, self.DOC),
                            "wb run --provides cap vault preview %s `echo %s`" % (argument, self.DOC), call + " > out",
                            'wb run --provides cap vault preview %s "%s" 4' % (argument, self.DOC),
                            "python3 -m workbench run --provides cap vault preview %s %s 4" % (argument, self.DOC),
                            "env " + call, "cd /x && " + call):
                with self.subTest(argument=argument, command=command):
                    self.assertIsNotNone(self.judge(command, argument))

    def test_the_capability_must_be_spelled_as_the_launcher_spells_it(self):
        for capability in ("", "-x", "CAP", "cap\n", "$C", "${C}", "$(c)", "`c`", "'cap'", '"cap"', "ca" + BS + "p", "cap;", "cap*",
                           "ｃap", "a" * 65):
            command = "wb run --provides %s vault preview extend %s" % (capability, self.DOC)
            with self.subTest(capability=capability):
                self.assertIsNotNone(self.judge(command, "extend"))

    def test_only_one_option_before_the_command(self):
        for command in ("wb run --provides a --provides b vault preview extend x", "wb run --provides cap -x vault preview extend x",
                        "wb run -x --provides cap vault preview extend x", "wb run --provides=cap vault preview extend x",
                        "wb run --provides  cap vault preview extend x", "wb run --provides cap  vault preview extend x"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command, "extend"))

    def test_a_differently_named_command_is_judged_as_before(self):
        self.assertIsNone(self.judge("wb run --provides cap other preview extend", "extend"))
        self.assertIsNotNone(self.judge("wb run --provides cap vault-x extend x", "extend"))

    def test_the_freeing_is_decided_per_key(self):
        command = "wb run --provides cap vault reset %s 'x'" % self.DOC
        self.assertIsNone(self.judge(command, "extend"))
        self.assertIsNotNone(self.judge(command, "extend", also=(self.key("reset"),)))
        self.assertIsNone(self.judge("wb run --provides cap vault preview reset %s" % self.DOC, "reset", also=(self.key("extend"),)))

    def test_it_holds_at_ask_and_at_none_and_the_none_reason_names_no_ask_rule(self):
        for level in ("ask", "none"):
            key = self.key("extend")
            call = "wb run --provides cap vault preview extend %s 4" % self.DOC
            with self.subTest(level=level):
                self.assertIsNone(command_gate.judge(call, [key], STORE_BIN, {key: level}))
                reason = command_gate.judge("wb run --provides cap vault 'extend' %s 4" % self.DOC, [key], STORE_BIN, {key: level})
                self.assertIsNotNone(reason)
                if level == "none":
                    self.assertNotIn("ask rule", reason)

    def test_the_single_word_keys_and_approve_plan_are_unchanged(self):
        self.assertIsNone(judge("wb run --provides cap helper x a/install.py", keys=("wb install",)))
        self.assertIsNotNone(judge("bash -c 'wb run --provides cap helper x a/install.py'", keys=("wb install",)))
        self.assertIsNone(judge("wb run --provides cap vault preview 'approve-plan'", keys=("approve-plan",)))

    def test_a_very_long_call_is_judged_quickly(self):
        import time
        started = time.monotonic()
        long_call = "wb run --provides cap vault preview extend %s %s" % (self.DOC, " ".join("'a b c'" for _ in range(8000)))
        self.assertIsNone(self.judge(long_call, "extend"))
        self.assertIsNotNone(self.judge(long_call + " 'x", "extend"))
        self.assertLess(time.monotonic() - started, 5)


class ProvidesCallIsLiteral(unittest.TestCase):
    """A literal ``wb run --provides <capability> <name> <arguments>`` names the word of a single-word key and of ``approve-plan``
    only as data, as the call with no option does (``2026-12-17-command-gate-reads-a-provides-call-as-literal``, points 1 and 3).
    The keys ``wb run <command> <argument>`` are not changed by this increment."""

    WORDS = ("upgrade", "install", "add", "pin", "approve")
    HEAD = "0123456789abcdef0123456789abcdef01234567"
    PLAN = "'docs/plans/2026-12-17-a.md#B'"

    def engine(self, path, launcher="wb", options=" --provides peer-review"):
        return "%s run%s review-engine review-increment %s --head %s -- %s" % (launcher, options, self.PLAN, self.HEAD, path)

    def test_the_review_call_of_the_skill_passes_whatever_word_the_path_holds(self):
        # The refusal reported from the sc2bot project on 2026-12-17: the word of `wb upgrade` inside a path.
        for word in self.WORDS:
            for launcher in ("wb", STORE_BIN):
                command = self.engine("parts/spending/spare_gas_to_%s.py" % word, launcher)
                with self.subTest(word=word, launcher=launcher):
                    self.assertIsNone(judge(command, keys=("wb " + word,)))

    def test_the_review_call_of_the_skill_passes_at_ask_and_at_none(self):
        for word in self.WORDS:
            key = "wb " + word
            command = self.engine("parts/spending/spare_gas_to_%s.py" % word)
            for level in ("ask", "none"):
                with self.subTest(word=word, level=level):
                    self.assertIsNone(command_gate.judge(command, [key], STORE_BIN, {key: level}))
                    plain = command_gate.judge(command.replace("--provides peer-review ", ""), [key], STORE_BIN, {key: level})
                    self.assertIsNone(plain)  # the plain call passes at both levels as well
                    bad = command_gate.judge(command + "; echo", [key], STORE_BIN, {key: level})
                    self.assertIsNotNone(bad)
                    if level == "none":
                        self.assertNotIn("ask rule", bad)

    def test_the_call_with_no_option_passes_already(self):
        for word in self.WORDS:
            with self.subTest(word=word):
                self.assertIsNone(judge(self.engine("a/spare_gas_to_%s.py" % word, options=""), keys=("wb " + word,)))

    def test_a_word_in_a_quoted_argument_passes_and_so_does_the_word_of_approve_plan(self):
        for word in self.WORDS:
            command = "wb run --provides peer-review review-engine decide %s R1-F1 applied --reason 'the %s step'" % (self.PLAN, word)
            with self.subTest(word=word):
                self.assertIsNone(judge(command, keys=("wb " + word,)))
        self.assertIsNone(judge("wb run --provides cap helper x 'approve-plan' docs/plans/approve-plan.md", keys=("approve-plan",)))

    def test_a_capability_that_equals_the_word_is_a_plain_token_of_a_literal_call(self):
        self.assertIsNone(judge("wb run --provides install helper x", keys=("wb install",)))
        self.assertIsNone(judge("wb run --provides approve helper x", keys=("wb approve",)))

    def test_the_longest_capability_the_launcher_accepts_passes_and_a_longer_one_does_not(self):
        self.assertIsNone(judge("wb run --provides a%s helper x a/install.py" % ("b" * 63), keys=("wb install",)))
        self.assertIsNotNone(judge("wb run --provides a%s helper x a/install.py" % ("b" * 64), keys=("wb install",)))
        self.assertIsNone(judge("wb run --provides a:b._c-1 helper x a/install.py", keys=("wb install",)))

    def test_any_other_form_is_judged_as_before(self):
        path = "a/install.py"
        for command in (
                "wb run --provides cap helper x %s; echo" % path, "wb run --provides cap helper x %s && echo" % path,
                "wb run --provides cap helper x %s | xargs" % path, "wb run --provides cap helper x %s > out" % path,
                "wb run --provides cap helper x $(echo %s)" % path, "wb run --provides cap helper x `echo %s`" % path,
                'wb run --provides cap helper x "%s"' % path, "wb run --provides cap helper x " + BS + path,
                "wb run --provides cap helper x %s\n" % path, "wb run --provides cap helper x %s\nwb install" % path,
                "wb run --provides cap helper x 'it's %s" % path, "cd /x && wb run --provides cap helper x %s" % path,
                "bash -c 'wb run --provides cap helper x %s'" % path, "echo %s | xargs wb run --provides cap helper" % path):
            with self.subTest(command=command):
                self.assertIsNotNone(judge(command, keys=("wb install",)))

    def test_the_capability_must_be_spelled_as_the_launcher_spells_it(self):
        path = "a/install.py"
        for capability in ("", "-x", "--", "CAP", "Cap", "cap\n", "cap\r", "$C", "${C}", "$(c)", "`c`", "'cap'", '"cap"', "ca" + BS + "p",
                           "ca$'p'", "cap*", "ca?", "_cap", ".cap", ":cap", "cap;", "cap|", "cap&", "cap<", "ca\tp",
                           "cap​", "ｃap"):
            command = "wb run --provides %s helper x %s" % (capability, path)
            with self.subTest(capability=capability):
                self.assertIsNotNone(judge(command, keys=("wb install",)))

    def test_only_one_option_and_only_before_the_name(self):
        path = "a/install.py"
        for command in ("wb run --provides a --provides b helper x %s" % path, "wb run --provides cap --provides helper x %s" % path,
                        "wb run --provides cap -x helper x %s" % path, "wb run -x --provides cap helper x %s" % path,
                        "wb run --provides=cap helper x %s" % path, "wb run --provides  cap helper x %s" % path,
                        "wb run  --provides cap helper x %s" % path, "wb run --provides cap  helper x %s" % path,
                        "wb run --provides install", "wb run --provides cap -- %s" % path):
            with self.subTest(command=command):
                self.assertIsNotNone(judge(command, keys=("wb install",)))

    def test_the_name_after_the_capability_may_not_be_a_launcher_or_a_verb(self):
        for name in ("wb", "workbench", "python", "python3", "install", "add", "pin", "approve", "upgrade", "approve-plan", "acknowledge",
                     "-m"):
            command = "wb run --provides cap %s x a/install.py" % name
            with self.subTest(name=name):
                self.assertIsNotNone(judge(command, keys=("wb install",)))

    def test_a_lookalike_launcher_or_another_launcher_spelling_is_not_the_form(self):
        for launcher in ("ｗb", "W" + "B", "w​b", "wb‍", "python3 -m workbench", "workbench"):
            command = "%s run --provides cap helper x a/install.py" % launcher
            with self.subTest(launcher=launcher):
                self.assertIsNotNone(judge(command, keys=("wb install",)))

    def test_the_freeing_is_decided_per_key(self):
        keys = ("wb install", "wb run vault init")
        self.assertIsNone(judge("wb run --provides cap helper commit --subject 'install'", keys=keys))
        self.assertIsNotNone(judge("wb run --provides cap helper commit --subject 'vault init'", keys=keys))
        # Changed by increment C: the run key's own command with another first argument is read as data with the option too
        # (class ProvidesCallOfTheKeysCommand); the key's own argument as the first argument is not.
        self.assertIsNone(judge("wb run --provides cap vault preview init x", keys=("wb run vault init",)))
        self.assertIsNotNone(judge("wb run --provides cap vault init x", keys=("wb run vault init",)))

    def test_a_very_long_call_is_judged_quickly(self):
        import time
        started = time.monotonic()
        long_call = "wb run --provides cap helper x " + " ".join("'a b c'" for _ in range(8000))
        self.assertIsNone(judge(long_call + " a/install.py", keys=("wb install",)))
        self.assertIsNotNone(judge(long_call + " a/install.py 'x", keys=("wb install",)))
        self.assertLess(time.monotonic() - started, 5)


KEYS = ("approve-plan", "wb install", "wb release-approvals", "wb run notary accept", "wb run ledger extend")


class DataPosition(unittest.TestCase):
    """A word is data when the whole command is a plain read (decision ``2026-11-02-command-gate-reads-gaps-and-data-positions``, 3)."""

    def test_the_closed_list_is_these_seven_programs(self):
        self.assertEqual(("cat", "diff", "grep", "head", "ls", "tail", "wc"), command_gate.DATA_PROGRAMS)

    def test_each_program_reads_a_word_as_data(self):
        for program in command_gate.DATA_PROGRAMS:
            for command in ("%s -n approve-plan docs/development.md" % program, "%s docs/x-approve-plan-y.md" % program,
                            "%s 'wb approve-plan docs/plans/x.md' notes.md" % program):
                with self.subTest(command=command):
                    self.assertIsNone(judge(command, keys=KEYS))

    def test_a_pipeline_of_them_is_data(self):
        for command in ("cat docs/x-approve-plan.md | head -20", "grep -n approve-plan docs/a.md | wc -l",
                        "grep -n wb docs/a.md 2>/dev/null | head -5 | tail -2", "ls docs 2>&1", "cat a.md | grep -n 'wb install' | head"):
            with self.subTest(command=command):
                self.assertIsNone(judge(command, keys=KEYS))

    def test_a_single_quoted_string_may_hold_what_bash_would_expand(self):
        for command in ("grep 'wb a?prove-plan' notes.md", "grep -n 'a$(wb install)b `wb install` ${X} *' notes.md",
                        "grep 'one\ntwo wb install\nthree' notes.md".replace("\\n", chr(10))):
            with self.subTest(command=command):
                self.assertIsNone(judge(command, keys=KEYS))

    def test_a_program_that_runs_its_arguments_is_not_on_the_list(self):
        for program in ("sed", "awk", "find", "xargs", "env", "tee", "sort", "git", "bash", "sh", "python3", "wb", "nohup", "time",
                        "exec", "eval", "command", "builtin", "xargs", "parallel", "less", "man", "watch", "timeout", "nice"):
            command = "%s -n approve-plan docs/development.md" % program
            with self.subTest(program=program):
                self.assertFalse(command_gate.reads_as_data(command))
                self.assertIsNotNone(judge(command, keys=KEYS))

    def test_anything_that_expands_chains_or_redirects_is_not_data(self):
        for command in ("grep -n approve-plan docs/*.md", "grep -n approve-plan docs/a?.md", "grep -n approve-plan docs/[ab].md",
                        'grep -n "approve-plan" docs/a.md', "grep -n approve-plan $HOME/a.md", "grep -n approve-plan ${H}/a.md",
                        "grep -n approve-plan `pwd`/a.md", "grep -n approve-plan $(pwd)/a.md", "grep -n approve-plan a.md; wb check",
                        "grep -n approve-plan a.md && wb check", "grep -n approve-plan a.md || wb check",
                        "grep -n approve-plan a.md\nwb check", "grep -n approve-plan a.md &", "grep -n approve-plan a.md > out.txt",
                        "grep -n approve-plan a.md >> out.txt", "grep -n approve-plan < a.md", "grep -n approve-plan a.md 2>out.txt",
                        "grep -n approve-plan a.md | sh", "grep -n approve-plan a.md | tee x", "(grep -n approve-plan a.md)",
                        "{ grep -n approve-plan a.md; }", "grep -n approve-plan ~/a.md", "grep -n approve-plan a\\ b.md",
                        "grep  -n approve-plan a.md", "grep -n approve-plan  a.md", " grep -n approve-plan a.md",
                        "grep -n approve-plan a.md ", "grep -n approve-plan a.md |head", "grep -n approve-plan a.md| head",
                        "grep -n app'rove-p'lan a.md", "grep -n 'approve-plan'a.md", "FOO=1 grep -n approve-plan a.md",
                        "/bin/grep -n approve-plan a.md", "./grep -n approve-plan a.md", "grep -n approve-plan a.md #",
                        "grep -n approve-plan <(wb check)", "grep $'approve-plan' a.md", "cat approve-plan.md |& head"):
            with self.subTest(command=command):
                self.assertFalse(command_gate.reads_as_data(command))
                self.assertIsNotNone(judge(command, keys=KEYS))

    def test_a_word_in_a_command_that_is_not_data_is_still_refused(self):
        for command in ("grep -n approve-plan docs/a.md | head && wb approve-plan docs/plans/x.md --digest " + DIGEST,
                        "cat docs/a.md; bash -c 'wb approve-plan x'"):
            with self.subTest(command=command):
                self.assertIsNotNone(judge(command, keys=KEYS))

    def test_a_long_command_is_judged_quickly(self):
        import time
        started = time.monotonic()
        command = "cat " + " ".join("'a b c'" for _ in range(8000)) + " | head -3"
        self.assertTrue(command_gate.reads_as_data(command))
        self.assertFalse(command_gate.reads_as_data(command + " 'x"))
        self.assertFalse(command_gate.reads_as_data("cat " + "a " * 30000 + "$"))
        self.assertLess(time.monotonic() - started, 5)


class ApprovePlanRun(unittest.TestCase):
    """A literal ``wb run <name> <arguments>`` frees ``approve-plan`` and no other ``wb run <command> <argument>`` key (decision 4)."""

    def test_a_literal_call_that_mentions_the_word_is_data(self):
        for command in ("wb run vault commit --subject 'Explain approve-plan in the guide' -- docs/development.md",
                        "wb run vault commit --subject 'x' --body 'run wb approve-plan docs/plans/x.md' -- docs/a.md",
                        "%s run vault commit --subject approve-plan -- a.md" % STORE_BIN):
            with self.subTest(command=command):
                self.assertIsNone(judge(command))

    def test_it_is_not_freed_when_anything_is_expanded_chained_or_double_quoted(self):
        for command in ('wb run vault commit --subject "approve-plan" -- a.md', "wb run vault commit --subject $X approve-plan",
                        "wb run vault commit --subject 'x' -- a.md && wb approve-plan x --digest " + DIGEST,
                        "wb run vault commit --subject 'x' -- a.md\nwb approve-plan x",
                        "wb run approve-plan x", "wb run wb approve-plan x", "wb run vault commit --subject approve-plan -- a.md ; ls"):
            with self.subTest(command=command):
                self.assertIsNotNone(judge(command))

    def test_an_argument_key_is_not_freed_by_it(self):
        key = "wb run ledger extend"
        self.assertIsNotNone(judge("wb run vault commit --subject 'x wb run ledger extend y' -- docs/a.md", keys=(key,)))


class GapRule(unittest.TestCase):
    """The letters of a key match only where nothing but wildcards separates them (decision 2)."""

    def test_unrelated_letters_do_not_add_up_to_a_key(self):
        for command in ("grep -rn \"checkpoint_of\" packages/workbench/*/module.json packages/workbench/*/*.json 2>/dev/null | head",
                        "printf '%s\\n' '- [Release approvals at ask](notes.md) -- preview' >> MEMORY.md",
                        "for f in docs/plans/2026-11-0*.md; do echo \"$f\"; head -3 \"$f\"; done",
                        'echo "$HOME/projects/x" "$PWD/docs" "$1"', "ls docs/*/groundnotes docs/*/workaccept-x",
                        "git log --format=%H -n 3", "find . -name '*.py' -exec grep -l 'approach plan' {} +"):
            with self.subTest(command=command):
                self.assertIsNone(judge(command, keys=KEYS))

    def test_a_wildcard_in_place_of_letters_is_a_spelling(self):
        for command in ("wb appr$1ove-plan docs/plans/x.md", "wb approve-$1plan p", "wb appro*-plan x", "wb app?ove-plan x",
                        "wb ???rove-plan x", "wb appr{ove-,junk}plan x", "wb {approve-,x}plan x", "wb a{p,q}p{r,s}ove-plan x",
                        "wb app$(echo r)ove-plan x", "wb a${X}p${Y}r${Z}ove-plan x", "wb appro${unset:+padding}ve-plan x",
                        "wb a$zz'p'$zz'p'$zz'r'$zz'o'$zz'v'$zz'e'-plan x", "wb ${A}-plan x", "wb $A-plan x",
                        "wb appr[a-z]ve-plan x", "wb app`echo r`ove-plan x", "W=w; Z=b; X=ove; $W$Z appr${X}-plan x"):
            with self.subTest(command=command):
                self.assertIsNotNone(judge(command))

    def test_another_literal_letter_between_two_letters_of_the_word_breaks_the_match(self):
        """The change decision B makes: letters of unrelated words do not count. No expansion here makes bash join them."""
        for command in ("wb appr?zove-plan x", "wb ap$(true)pzrove-plan x", "wb appr*z*ove-plan x", "wb approv?z-plan x"):
            with self.subTest(command=command):
                self.assertIsNone(judge(command))
        # A wildcard wide enough to stand for the rest of the word is a spelling, whatever follows it.
        self.assertIsNotNone(judge("wb appr${X}zove-plan x"))

    def test_padding_inside_an_expansion_is_still_a_spelling(self):
        """The reviewer's finding: letters written inside an expansion with padding the expansion strips are caught, as the old
        rule caught them. The padding that can be run lives inside the expansion."""
        for command, keys in (("wb $(printf 'inst%s' all) x", ("wb install",)),
                              ("A=xaxpxpxrxoxvxex-xpxlxaxn; wb ${A//x/} docs/plans/x.md", (APPROVE,)),
                              ("wb $(tr -d x <<< xaxpxpxrxoxvxex-xpxlxaxn)", (APPROVE,)),
                              ("wb `printf 'appr%s' ove-plan` x", (APPROVE,)),
                              ("wb app${X:-r}ove-plan x", (APPROVE,))):
            with self.subTest(command=command):
                self.assertIsNotNone(judge(command, keys=keys))

    def test_prose_inside_an_expansion_is_not_a_spelling_when_it_is_too_long(self):
        long_message = ("git commit -m \"$(cat <<'EOF'\nRefactor the parser so that the settings are read once, keep the "
                        "plan list in order, and move the loader into a helper, with no new dependency.\nEOF\n)\"")
        for key in (APPROVE, "wb install", "wb run notary accept", "wb release-approvals"):
            with self.subTest(key=key):
                self.assertIsNone(judge(long_message, keys=(key,)))

    def test_a_literal_letter_outside_an_expansion_still_breaks_the_match(self):
        self.assertIsNone(judge("wb apprq?ove-plan x"))  # the `q` is written outside any expansion and cannot be skipped

    def test_a_star_stands_for_at_most_three_letters(self):
        self.assertIsNotNone(judge("wb appro*-plan x"))
        self.assertIsNone(judge("wb appr* x"))

    def test_the_match_needs_a_third_of_the_letters_written_out(self):
        self.assertIsNone(judge("wb ${A}${B} x"))
        self.assertIsNone(judge("wb $A$B$C x"))

    def test_a_long_command_with_many_wildcards_is_judged_quickly(self):
        import time
        started = time.monotonic()
        self.assertIsNone(judge("ls " + "$X " * 20000, keys=KEYS))
        self.assertIsNone(judge("ls " + "*/a " * 15000, keys=KEYS))
        self.assertIsNone(judge("echo " + "a${X}" * 12000, keys=KEYS))
        self.assertLess(time.monotonic() - started, 8)

    def test_the_unit_reads_wildcards_and_literals(self):
        wild = command_gate._WILD
        self.assertTrue(command_gate._gap_match("xxabc" + wild + "efxx", "abcdef"))
        self.assertFalse(command_gate._gap_match("xxabcQ" + wild + "efxx", "abcdef"))
        self.assertTrue(command_gate._gap_match("ab" + wild * 4 + "ef", "abcdef"))  # four wildcards: two letters, with room
        self.assertFalse(command_gate._gap_match(wild * 6, "abcdef"))  # no letter written out
        self.assertFalse(command_gate._gap_match("ab" + wild + "f", "abcdef"))  # one wildcard for two letters
        self.assertTrue(command_gate._gap_match("zzabcdef", "abcdef"))


class VariablesSetInTheText(unittest.TestCase):
    def test_a_use_is_replaced_by_the_value_set_in_the_same_text(self):
        for text, want in (("a=approve b=plan; wb $a-$b x", "a=approve b=plan; wb approve-plan x"),
                           ("a=appr b=oveplan; wb ${a}${b} x", "a=appr b=oveplan; wb approveplan x"),
                           ("A='approve'; wb ${A}-plan", "A='approve'; wb approve-plan"),
                           ('A="approve"; wb $A-plan', 'A="approve"; wb approve-plan'),
                           ("A=x A=approve; wb $A-plan", "A=x A=approve; wb approve-plan")):
            with self.subTest(text=text):
                self.assertEqual(want, command_gate.substituted(text))

    def test_what_is_not_a_simple_assignment_is_left_alone(self):
        for text in ("wb $A-plan", "A=$B; wb $A", "A=$(x); wb $A", "A=`x`; wb $A", "echo A=1", "A=1; wb $B", "A=b$C; wb $A"):
            with self.subTest(text=text):
                self.assertEqual(text, command_gate.substituted(text))

    def test_it_is_bounded(self):
        text = " ".join("v%d=a" % number for number in range(100)) + "; echo $v0 $v99"
        self.assertTrue(command_gate.substituted(text).endswith("; echo a $v99"))

    def test_a_value_used_many_times_does_not_grow_the_text_past_the_cap(self):
        text = ("A=" + "x" * 4000 + "; " + "echo $A " * 6000)[:60000]
        self.assertEqual(text, command_gate.substituted(text))
        small = "A=" + "x" * 20 + "; echo $A $A"
        self.assertEqual("A=" + "x" * 20 + "; echo " + "x" * 20 + " " + "x" * 20, command_gate.substituted(small))

    def test_a_value_set_in_a_way_the_tracker_misses_is_still_read_through_a_parameter_operator(self):
        for text in ("eval 'x=approveQ-plan; wb ${x/Q/}' docs/plans/x.md",
                     "bash -c 'x=approveQ-plan;wb ${x/Q/}' docs/plans/x.md",
                     "for x in approveQ-plan; do wb ${x/Q/} docs/plans/x.md; done",
                     "x=approve; x+=Q-plan; wb ${x/Q/} docs/plans/x.md",
                     "printf -v x approveQ-plan; wb ${x/Q/} docs/plans/x.md",
                     "set -- approveQ-plan; wb ${1/Q/} docs/plans/x.md",
                     "a=(approveQ-plan); wb ${a[0]/Q/} docs/plans/x.md"):
            with self.subTest(text=text):
                self.assertEqual("gap", command_gate.verdict(text, (APPROVE,), STORE_BIN).rule)

    def test_a_parameter_operator_in_an_ordinary_command_is_not_read_as_a_spelling(self):
        for text in ("echo ${HOME#/} done", "ls ${DIR:-.}/docs", "x=${y:-fallback}; echo $x",
                     "git log --oneline -n 5 ${BRANCH:-main}"):
            with self.subTest(text=text):
                self.assertIsNone(command_gate.verdict(text, (APPROVE,), STORE_BIN))


class PythonHeredoc(unittest.TestCase):
    """A quoted python here-document is read for the words it holds and not for gaps (plan ``2026-11-08-python-heredoc-gate``,
    increment B; decision ``2026-11-03-a-python-script-in-a-quoted-heredoc-is-not-read-for-gaps``). The shape itself is tested by
    ``tests/test_gate_heredoc.py``; here is what ``verdict`` does with it."""

    KEYS = (APPROVE, "wb release-approvals")
    RST = ("def f(path):\n    \"\"\"Read ``path`` and return the ``rows`` of ``approvals`` for the ``plan``.\"\"\"\n    return None\n" * 12)
    SPELLED = "wb appr$(true)ove-pl$(true)an x"

    def verdict(self, command, keys=None):
        return command_gate.verdict(command, keys or self.KEYS, STORE_BIN, {key: "ask" for key in (keys or self.KEYS)})

    def rule(self, command, keys=None):
        found = self.verdict(command, keys)
        return found.rule if found else None

    @staticmethod
    def doc(body, head="python3 - <<'EOF'", tag="EOF"):
        return head + "\n" + body + tag

    def test_the_false_positive_passes_and_is_refused_without_the_shape(self):
        self.assertIsNone(self.verdict(self.doc(self.RST)))
        for head in ("bash <<'EOF'", "python3 - <<EOF", "python3 - <<-EOF", "python3 -S - <<'EOF'", "python3 - x <<'EOF'",
                     "cat <<'EOF'", "X=$(true) python3 - <<'EOF'"):
            with self.subTest(head=head):
                self.assertEqual("gap", self.rule(self.doc(self.RST, head=head)))

    def test_the_gap_rule_does_not_read_a_shaped_body(self):
        for body in (self.SPELLED + "\n", "x = '%s'\n" % self.SPELLED, "`wb appr${X}ove-plan`\n", "wb ap$1pr$2ove-$3plan\n",
                     "wb appro*-plan x\n", "wb ???rove-plan x\n", "wb a{p,q}p{r,s}ove-plan x\n", "${A#x} ${B/Q/} $'\\x61'\n",
                     "wb $(printf 'appr%s' ove)-plan x\n", "\\x61\\x70\\x70 [a-z] {1,2} * ? ` $ (\n"):
            with self.subTest(body=body):
                self.assertIsNone(self.verdict(self.doc(body)))

    def test_a_python_escape_in_a_shaped_body_is_a_stated_limit(self):
        """Outside the shape a ``\\x6f`` is a wildcard and a pattern character in the text makes the gap rule read it; in a
        shaped body python spells the letter, not the shell, and the gate no longer reads the body for gaps. The names test
        does not join ``appr\\x6fve``, so the command passes: the same limit as a script file (decision 4 of the record)."""
        body = 'import os\nos.system("wb appr\\x6fve-pl\\x61n x"); d = {}\n'
        self.assertIsNone(self.verdict(self.doc(body), keys=(APPROVE,)))
        self.assertEqual("gap", self.rule(body.rstrip("\n"), keys=(APPROVE,)))

    def test_the_same_text_outside_the_shape_is_refused_by_the_gap_rule(self):
        self.assertEqual("gap", self.rule(self.SPELLED))
        self.assertEqual("gap", self.rule("x = '%s'" % self.SPELLED))
        self.assertEqual("gap", self.rule(self.doc(self.SPELLED + "\n", head="cat <<'EOF'")))

    def test_a_shaped_command_is_never_refused_by_the_gap_rule(self):
        """Over many generated bodies, and with the gap rule switched off, the verdict does not change."""
        import random
        from unittest import mock
        rng = random.Random(20261108)
        alphabet = list("`$(){}[]*?\\'\"\n ") + list("wbapproveplanreleasevalsx-") + ["$(", "${", "$'", "\\x", "wb ", "approve-plan", "release-approvals"]
        for _ in range(300):
            body = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 80)))
            if body.endswith("\n") is False:
                body += "\n"
            tag = "EOF"
            text = self.doc("\n".join(line for line in body.split("\n") if line != tag) + "\n")
            if command_gate.python_heredoc(text) is None:
                continue
            with self.subTest(body=body):
                found = self.verdict(text)
                self.assertNotEqual("gap", found.rule if found else None)
                with mock.patch.object(command_gate, "_PATTERN_CHARS", ""):
                    off = self.verdict(text)
                self.assertEqual(off, found)

    def test_the_names_test_still_reads_the_body(self):
        for body in ("import os\nos.system('wb release-approvals')\n", "os.system('wb rel' 'ease-approvals')\n",
                     "os.system(\"wb rel\" \"ease-approvals\")\n", "# wb release-approvals\n", "x = 'wb  release  approvals'\n",
                     "os.system('wb release' + '-approvals')\n", "'wb' 'release' '-' 'approvals'\n"):
            with self.subTest(body=body):
                self.assertEqual("names", self.rule(self.doc(body)))
        for body in ("os.system('wb approve-plan x')\n", "os.system('wb appr' 'ove-plan x')\n", "# approve-plan\n"):
            with self.subTest(body=body):
                self.assertEqual("names", self.rule(self.doc(body), keys=(APPROVE,)))

    def test_the_names_test_reads_an_assignment_and_a_dollar_quote_in_the_body(self):
        self.assertEqual("names", self.rule(self.doc("a=approve b=plan\nwb $a-$b x\n"), keys=(APPROVE,)))
        self.assertEqual("names", self.rule(self.doc("wb $'\\x61pprove-plan' x\n"), keys=(APPROVE,)))

    def test_the_dollar_quote_limit_and_the_size_limit_still_apply(self):
        self.assertEqual("dollar-quote-limit", self.rule(self.doc("x = [" + ", ".join(["$'a'"] * 70) + "]\n")))
        self.assertIsNone(self.verdict(self.doc("x = [" + ", ".join(["$'a'"] * 60) + "]\n")))

    def test_the_first_line_is_read_by_every_rule(self):
        for head in ("X=$(true) python3 - <<'EOF'", "cd $HOME && python3 - <<'EOF'", "python3 -I -B $(true) - <<'EOF'",
                     "python3 - <<'EOF' > out", "python3 - <<'EOF'; ls", "ls\npython3 - <<'EOF'", "python3 - <<'EOF' $A"):
            with self.subTest(head=head):
                self.assertEqual("gap", self.rule(self.doc(self.RST, head=head)))
        self.assertEqual("names", self.rule(self.doc("print(1)\n", head="cd approve-plan && python3 - <<'EOF'"), keys=(APPROVE,)))
        self.assertEqual("names", self.rule(self.doc("print(1)\n", head="cd wb-release-approvals && python3 - <<'EOF'")))

    def test_text_after_the_terminator_is_judged_as_before(self):
        self.assertEqual("gap", self.rule("python3 - <<'EOF'\nprint(1)\nEOF\n" + self.SPELLED + "\n"))
        self.assertEqual("gap", self.rule("python3 - <<'EOF'\nprint(1)\nEOF\nEOF\n" + self.SPELLED))
        self.assertEqual("gap", self.rule(self.doc(self.RST, tag="EOF ")))
        self.assertEqual("gap", self.rule(self.doc(self.RST, tag="EOF\r")))

    def test_a_line_that_only_looks_like_the_tag_does_not_end_the_body_for_bash_or_for_the_gate(self):
        """``EOF `` and ``EOF\\x0b`` are body to bash; the last line is the terminator, so the whole text is one body."""
        for fake in ("EOF ", "EOF\x0b", "EOF\u2028", "eof", "\tEOF", "EOF\r"):
            with self.subTest(fake=repr(fake)):
                text = self.doc("print(1)\n" + fake + "\n" + self.SPELLED + "\n")
                self.assertIsNotNone(command_gate.python_heredoc(text))
                self.assertIsNone(self.verdict(text))

    def test_the_exact_forms_the_gate_allowed_before_are_allowed_still(self):
        for command in ("wb approve-plan docs/plans/a.md", "wb approve-plan docs/plans/a.md --digest " + DIGEST, "ls docs",
                        "python3 -I -B scratch/script.py"):
            with self.subTest(command=command):
                self.assertIsNone(self.verdict(command))

    def test_at_block_no_key_is_relaxed_and_the_shape_changes_nothing(self):
        self.assertIsNone(command_gate.verdict(self.doc(self.RST), (), STORE_BIN))

    def test_a_shaped_command_that_names_nothing_is_allowed_whatever_the_keys(self):
        keys = self.KEYS + ("wb run review-engine extend", "wb run groundwork accept")
        self.assertIsNone(self.verdict(self.doc(self.RST), keys=keys))


class TheRuleIsNamed(unittest.TestCase):
    def verdict(self, command, **extra):
        return command_gate.verdict(command, (APPROVE,), STORE_BIN, **extra)

    def test_each_refusal_names_the_rule_that_fired(self):
        self.assertEqual("names", self.verdict("bash -c 'wb approve-plan x'").rule)
        self.assertEqual("gap", self.verdict("wb appr$1ove-plan x").rule)
        self.assertEqual("dollar-quote-limit", self.verdict("wb check " + "$'a' " * 70).rule)
        self.assertIsNone(self.verdict("wb check"))

    def test_the_reason_ends_with_the_rule(self):
        for command, rule in (("bash -c 'wb approve-plan x'", "names"), ("wb appr$1ove-plan x", "gap"),
                              ("wb check " + "$'a' " * 70, "dollar-quote-limit")):
            with self.subTest(rule=rule):
                self.assertTrue(self.verdict(command).reason.endswith("(rule: %s)" % rule), self.verdict(command).reason)
                self.assertEqual(self.verdict(command).reason, judge(command))

    def test_the_reason_says_what_passes(self):
        self.assertIn("run it as `wb approve-plan ...` on its own", self.verdict("bash -c 'wb approve-plan x'").reason)
        self.assertIn("run it as `wb approve-plan ...` on its own", self.verdict("wb appr$1ove-plan x").reason)

    def test_the_reason_for_a_module_argument_says_wb_run_and_the_command(self):
        """Plan `2026-11-06-notes-live-run-fixes`, increment B: the hint dropped `run` for a module argument, and an agent followed it into a second refusal."""
        key = "wb run tool go"
        for command in ("bash -c 'wb run tool go x'", "echo wb run tool go"):
            with self.subTest(command=command):
                reason = command_gate.verdict(command, (key,), STORE_BIN, {key: "ask"}).reason
                self.assertIn("run it as `wb run tool go ...` on its own", reason)
                self.assertNotIn("`wb tool go", reason)
        reason = command_gate.verdict("bash -c 'wb run tool go x'", (key,), STORE_BIN, {key: "none"}).reason
        self.assertIn("run it as `wb run tool go ...` on its own, with the path spelled out", reason)

    def test_the_gap_reason_for_a_module_argument_says_wb_run_too(self):
        key = "wb run tool go"
        found = command_gate.verdict("wb run tool g$1o x", (key,), STORE_BIN, {key: "ask"})
        self.assertEqual("gap", found.rule)
        self.assertIn("run it as `wb run tool go ...` on its own, or write the word out", found.reason)

    def test_the_reason_for_a_launcher_key_still_says_wb_and_the_word(self):
        reason = command_gate.verdict("bash -c 'wb install x'", ("wb install",), STORE_BIN, {"wb install": "ask"}).reason
        self.assertIn("run it as `wb install ...` on its own", reason)
        self.assertNotIn("wb run", reason)

    # Plan 2026-12-17-gate-reads-a-provides-call-as-literal, increment D: a refused command that holds a `wb run` call says what
    # makes such a call pass, and does not send the agent to the owner-run command of the word.
    WRAPPED = "cd x && wb run safe-git commit --subject 'a' -- docs/install.md"

    def test_the_reason_for_a_wb_run_call_says_what_makes_it_pass(self):
        for key, command in (("wb install", self.WRAPPED), ("wb upgrade", self.WRAPPED.replace("install", "upgrade")),
                             ("approve-plan", self.WRAPPED.replace("install", "approve-plan")),
                             ("wb install", "wb run --provides peer-review review-engine review-increment 'p#A' -- a/install.py; echo"),
                             ("wb install", "%s run helper commit --subject \"a\" -- a/install.py" % STORE_BIN),
                             ("wb install", "bash -c 'wb run helper commit -- a/install.py'"),
                             ("wb install", "echo a | wb run helper commit -- a/install.py"),
                             ("wb install", "echo a\nwb run helper commit -- a/install.py"),
                             ("wb install", "wb install x || wb run helper commit -- a/install.py")):
            for level in ("ask", "none"):
                with self.subTest(key=key, command=command, level=level):
                    found = command_gate.verdict(command, (key,), STORE_BIN, {key: level})
                    self.assertEqual("names", found.rule)
                    self.assertTrue(found.reason.endswith("(rule: names)"), found.reason)
                    self.assertIn("`wb run [--provides <capability>] <command> <arguments>` call passes when", found.reason)
                    self.assertIn("plain token or a single-quoted string", found.reason)
                    self.assertNotIn("run it as `wb ", found.reason)
                    if level == "none":
                        self.assertNotIn("ask rule", found.reason)
                        self.assertIn("set to none here", found.reason)
                    else:
                        self.assertIn("set to ask or none here", found.reason)

    def test_a_refusal_with_no_wb_run_call_in_it_keeps_its_reason(self):
        # A `wb run` that is data, not in command position, does not choose the new advice.
        for command in ("bash -c 'wb install x'", "echo install | xargs wb", "git diff workbench/install.py", "xwb run x install; echo",
                        "echo 'wb run ' ; wb install x", "echo wb run x; wb install x", "git commit -m 'wb run x' -- a/install.py",
                        "echo wb run helper a/install.py"):
            with self.subTest(command=command):
                reason = command_gate.verdict(command, ("wb install",), STORE_BIN, {"wb install": "ask"})
                self.assertIn("run it as `wb install ...` on its own", reason.reason)
        reason = command_gate.verdict("bash -c 'wb install x'", ("wb install",), STORE_BIN, {"wb install": "none"}).reason
        self.assertIn("with the path spelled out", reason)

    def test_the_reason_for_a_run_key_is_not_changed_by_a_wb_run_call_in_it(self):
        key = "wb run tool go"
        reason = command_gate.verdict("cd x && wb run tool go x", (key,), STORE_BIN, {key: "ask"}).reason
        self.assertIn("run it as `wb run tool go ...` on its own", reason)

    def test_the_gap_reason_for_a_wb_run_call_says_what_makes_it_pass(self):
        found = command_gate.verdict("wb run helper commit --subject $1'a' -- a/inst$1all.py; wb inst$1all", ("wb install",), STORE_BIN,
                                     {"wb install": "ask"})
        self.assertEqual("gap", found.rule)
        self.assertIn("`wb run [--provides <capability>] <command> <arguments>` call passes when", found.reason)
        self.assertTrue(found.reason.endswith("(rule: gap)"), found.reason)

    def test_the_gap_reason_with_no_wb_run_call_in_it_is_unchanged(self):
        found = command_gate.verdict("wb inst$1all x", ("wb install",), STORE_BIN, {"wb install": "ask"})
        self.assertEqual("gap", found.rule)
        self.assertIn("run it as `wb install ...` on its own, or write the word out", found.reason)

    def test_the_size_limit_names_its_rule_through_run(self):
        code, err = run({"cwd": "/tmp", "tool_name": "Bash", "tool_input": {"command": "echo " + "x" * (command_gate.MAX_COMMAND + 1)}})
        self.assertEqual(2, code)
        self.assertTrue(err.rstrip().endswith("(rule: size-limit)"), err)


class TheRefusalLog(unittest.TestCase):
    PAYLOAD = {"cwd": "/tmp", "tool_name": "Bash", "tool_input": {"command": "bash -c 'wb approve-plan x'"}}

    def run_with(self, payload, log):
        def prepare(cwd):
            return "Bash", "command", {"approve-plan": "ask"}, STORE_BIN, log
        return run(payload, prepare)

    def test_a_refusal_is_logged_with_its_rule_and_the_command(self):
        seen = []
        code, err = self.run_with(self.PAYLOAD, lambda rule, command: seen.append((rule, command)))
        self.assertEqual(2, code)
        self.assertEqual([("names", "bash -c 'wb approve-plan x'")], seen)

    def test_an_allowed_command_is_not_logged(self):
        seen = []
        payload = {"cwd": "/tmp", "tool_name": "Bash", "tool_input": {"command": "wb check"}}
        self.assertEqual((0, ""), self.run_with(payload, lambda rule, command: seen.append(rule)))
        self.assertEqual([], seen)

    def test_a_data_position_command_is_not_logged(self):
        seen = []
        payload = {"cwd": "/tmp", "tool_name": "Bash", "tool_input": {"command": "grep -n approve-plan docs/a.md"}}
        self.assertEqual(0, self.run_with(payload, lambda rule, command: seen.append(rule))[0])
        self.assertEqual([], seen)

    def test_a_log_that_fails_changes_nothing(self):
        def broken(rule, command):
            raise OSError("the log is full")
        code, err = self.run_with(self.PAYLOAD, broken)
        self.assertEqual(2, code)
        self.assertTrue(err.startswith("refused: "), err)
        self.assertEqual(1, err.count("\n"))
        self.assertEqual((2, err), self.run_with(self.PAYLOAD, None))

    def test_the_size_limit_is_logged(self):
        seen = []
        payload = {"cwd": "/tmp", "tool_name": "Bash", "tool_input": {"command": "echo " + "x" * (command_gate.MAX_COMMAND + 1)}}
        self.assertEqual(2, self.run_with(payload, lambda rule, command: seen.append(rule))[0])
        self.assertEqual(["size-limit"], seen)

    def test_a_prepare_of_four_items_still_works(self):
        self.assertEqual(2, run(self.PAYLOAD)[0])


def run(payload, prepare=None):
    """The gate on `payload`; `prepare(cwd)` gives ``(tool, field, table, store bin path)``."""
    err = io.StringIO()
    text = payload if isinstance(payload, str) else json.dumps(payload)
    code = command_gate.run(io.StringIO(text), err, prepare or _prepare)
    return code, err.getvalue()


def _prepare(cwd):
    return "Bash", "command", {"approve-plan": "ask"}, STORE_BIN


class Constants(unittest.TestCase):
    def test_the_layouts_minimum_harness_timeout_follows_the_gates_deadline(self):
        from workbench import gate_hook, layout
        self.assertEqual(gate_hook.DEADLINE, layout.GATE_DEADLINE)


class Protocol(unittest.TestCase):
    def call(self, command, **extra):
        payload = {"cwd": "/tmp", "tool_name": "Bash", "tool_input": {"command": command}}
        payload.update(extra)
        return run(payload)

    def test_allow_prints_nothing_and_returns_0(self):
        self.assertEqual((0, ""), self.call("wb check"))
        self.assertEqual((0, ""), self.call("wb approve-plan docs/plans/a.md --digest " + DIGEST))

    def test_block_prints_one_refused_line_and_returns_2(self):
        code, err = self.call("bash -c 'wb approve-plan x'")
        self.assertEqual(2, code)
        self.assertTrue(err.startswith("refused: "), err)
        self.assertEqual(1, err.count("\n"), err)

    def test_every_malformed_input_is_a_block(self):
        for payload in ("", "not json", "[]", "null", json.dumps({"cwd": "/tmp"}),
                        json.dumps({"cwd": "/tmp", "tool_name": "Bash"}),
                        json.dumps({"cwd": "/tmp", "tool_name": "Bash", "tool_input": {}}),
                        json.dumps({"cwd": "/tmp", "tool_name": "Bash", "tool_input": {"command": 5}}),
                        json.dumps({"cwd": "/tmp", "tool_name": "Bash", "tool_input": {"command": None}}),
                        json.dumps({"cwd": 5, "tool_name": "Bash", "tool_input": {"command": "wb check"}}),
                        json.dumps({"cwd": "/tmp", "tool_name": "Write", "tool_input": {"command": "wb check"}})):
            with self.subTest(payload=payload[:40]):
                self.assertEqual(2, run(payload)[0])

    def test_an_oversize_command_is_a_block(self):
        code, err = self.call("echo " + "x" * (command_gate.MAX_COMMAND + 1))
        self.assertEqual(2, code)

    def test_the_tool_and_field_come_from_prepare_inside_the_guard(self):
        """Finding L3: the harness lookup runs under the deadline and the guard, so its failure is a block."""
        def broken(cwd):
            raise OSError("cannot hash the packages")
        payload = {"cwd": "/tmp", "tool_name": "Bash", "tool_input": {"command": "wb check"}}
        self.assertEqual(2, run(payload, broken)[0])
        self.assertEqual(2, run(payload, lambda cwd: ("Write", "command", {"approve-plan": "ask"}, STORE_BIN))[0])
        self.assertEqual(2, run(payload, lambda cwd: ("Bash", "cmd", {"approve-plan": "ask"}, STORE_BIN))[0])

    def test_a_failure_to_prepare_is_a_block(self):
        def broken(cwd):
            raise command_gate.gate_hook.Refusal("no project")
        payload = {"cwd": "/tmp", "tool_name": "Bash", "tool_input": {"command": "wb check"}}
        code, err = run(payload, broken)
        self.assertEqual(2, code)
        self.assertIn("no project", err)

    def test_a_crash_is_a_block(self):
        def crash(cwd):
            raise RuntimeError("boom")
        payload = {"cwd": "/tmp", "tool_name": "Bash", "tool_input": {"command": "wb check"}}
        self.assertEqual(2, run(payload, crash)[0])

    def test_no_relaxed_key_allows_everything(self):
        payload = {"cwd": "/tmp", "tool_name": "Bash", "tool_input": {"command": "bash -c 'wb approve-plan x'"}}
        self.assertEqual(0, run(payload, lambda cwd: ("Bash", "command", {"approve-plan": "block"}, STORE_BIN))[0])

    def test_relaxed_means_ask_or_none_in_the_table(self):
        payload = {"cwd": "/tmp", "tool_name": "Bash", "tool_input": {"command": "bash -c 'wb approve-plan x'"}}
        for level in ("ask", "none"):
            with self.subTest(level=level):
                self.assertEqual(2, run(payload, lambda cwd, level=level: (
                    "Bash", "command", {"approve-plan": level}, STORE_BIN))[0])


class AgentSafeCommandsTest(unittest.TestCase):
    """Increment C of plan 2026-10-27-a-level-for-every-command: the agent-safe keys never make the gate block a command."""

    COMMANDS = ("wb check", "wb verify docs", "wb settings", "wb launch p n --root r", "wb plan-status docs/plans/a.md",
                "wb preview install --dir x", "wb preview adopt --dir x", "wb run tool check")

    def test_no_agent_safe_command_is_blocked_when_no_key_is_relaxed(self):
        for command in self.COMMANDS:
            with self.subTest(command=command):
                self.assertIsNone(command_gate.judge(command, (), STORE_BIN))

    def test_no_agent_safe_command_is_blocked_by_a_relaxed_owner_run_key(self):
        for command in self.COMMANDS:
            with self.subTest(command=command):
                self.assertIsNone(command_gate.judge(command, ("wb pin",), STORE_BIN))
                self.assertIsNone(command_gate.judge(command, (APPROVE,), STORE_BIN))


class OwnCallOfARunKey(unittest.TestCase):
    """Plan ``2026-11-09-command-gate-quoted-arguments-for-a-run-key``, increment C (decision
    ``2026-11-09-command-gate-lets-a-run-keys-own-call-carry-quoted-arguments``). For a relaxed key ``wb run <command> <argument>``,
    the key's own call is the exact form the ``ask`` rule matches when every argument after the key is a plain token or one
    single-quoted string with no quote, newline or carriage return inside; every other form is judged as it was. Written before the
    code."""

    COMMIT = "wb run safe-git commit"
    HEAD = "0123456789abcdef0123456789abcdef01234567"
    FULL = ("%s --expected-head " + HEAD + " --state-digest " + "c" * 64 + " --subject 'Add the thing, with spaces' "
            "--trailer 'Plan: stem#C' -- docs/plans/a.md")
    OTHER = "wb run review-engine extend"

    def judge(self, command, *also):
        return command_gate.judge(command, (self.COMMIT,) + also, STORE_BIN)

    def test_the_commit_that_was_refused_on_2026_11_09_passes(self):
        self.assertIsNone(self.judge(self.FULL % self.COMMIT))
        self.assertIsNone(self.judge(self.FULL % (STORE_BIN + " run safe-git commit")))

    def test_plain_tokens_alone_still_pass_and_so_does_the_bare_key(self):
        for command in ("wb run safe-git commit", "wb run safe-git commit --expected-head " + self.HEAD + " -- a.txt",
                        "wb run safe-git commit --subject Add-it -- docs/plans/a.md"):
            with self.subTest(command=command):
                self.assertIsNone(self.judge(command))

    def test_a_single_quoted_argument_may_hold_spaces_a_hash_and_other_characters_bash_reads_literally(self):
        for text in ("A probe subject with spaces", "Plan: probe-stem#F", "", "a;b", "a && b", "a | b", "a > b", "a$b",
                     "a`b`", "a(b)", "a*b", "a\\b", 'a"b', "approve-plan docs"):
            with self.subTest(text=text):
                self.assertIsNone(self.judge("wb run safe-git commit --subject '%s' -- a.txt" % text))

    def test_a_quoted_argument_may_stand_before_a_plain_one_and_two_may_follow_each_other(self):
        self.assertIsNone(self.judge("wb run safe-git commit 'a b' c 'd e' -- f"))

    def test_a_double_quote_a_backslash_or_an_expansion_outside_quotes_is_refused(self):
        for command in ('wb run safe-git commit --subject "Add it" -- a.txt',
                        "wb run safe-git commit --subject Add" + BS + " it -- a.txt",
                        "wb run safe-git commit --subject $X -- a.txt", "wb run safe-git commit --subject ${X} -- a.txt",
                        "wb run safe-git commit --subject $(echo x) -- a.txt", "wb run safe-git commit --subject `echo x` -- a.txt",
                        "wb run safe-git commit --subject $'a' -- a.txt", "wb run safe-git commit --subject a*b -- a.txt",
                        "wb run safe-git commit --subject a?b -- a.txt", "wb run safe-git commit --subject {a,b} -- a.txt",
                        "wb run safe-git commit --subject ~ -- a.txt"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command))

    def test_a_compound_command_or_a_redirection_is_refused(self):
        for command in ("wb run safe-git commit --subject 'a' -- a.txt; wb check", "wb run safe-git commit --subject 'a' && ls",
                        "wb run safe-git commit --subject 'a' || ls", "wb run safe-git commit --subject 'a' | cat",
                        "wb run safe-git commit --subject 'a' > out", "wb run safe-git commit --subject 'a' 2>&1",
                        "wb run safe-git commit --subject 'a' &", "cd x && wb run safe-git commit --subject 'a'",
                        "echo 'x'; wb run safe-git commit --subject 'a'", "(wb run safe-git commit --subject 'a')"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command))

    def test_a_newline_a_carriage_return_or_an_unclosed_quote_is_refused(self):
        for command in ("wb run safe-git commit --subject 'a\nb' -- a.txt", "wb run safe-git commit --subject 'a\rb' -- a.txt",
                        "wb run safe-git commit --subject 'a' -- a.txt\n", "wb run safe-git commit --subject 'a' -- a.txt\nls",
                        "wb run safe-git commit\n--subject 'a'", "wb run safe-git commit --subject 'a -- a.txt",
                        "wb run safe-git commit --subject a' -- a.txt", "wb run safe-git commit --subject 'a''b' -- a.txt",
                        "wb run safe-git commit --subject 'a' ", " wb run safe-git commit --subject 'a'",
                        "wb run safe-git commit  --subject 'a'", "wb run safe-git commit --subject 'a\0b'"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command))

    def test_every_line_separator_python_knows_is_refused_inside_quotes_too(self):
        """The review of increment C: the harness's own matcher may split on a character that bash reads literally in quotes, so the
        margin of the newline is kept for each one `str.splitlines` splits on."""
        for char in ("\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", " ", " "):
            with self.subTest(char=hex(ord(char))):
                self.assertIsNotNone(self.judge("wb run safe-git commit --subject 'a%sb' -- a.txt" % char))

    def test_a_quote_stuck_to_a_token_or_after_an_equals_sign_is_not_the_form(self):
        for command in ("wb run safe-git commit --subject='a b' -- a.txt", "wb run safe-git commit --subject 'a b'x -- a.txt",
                        "wb run safe-git commit --subject x'a b' -- a.txt", "wb run safe-git commit 'a b''c'"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command))

    def test_another_launcher_spelling_a_lookalike_or_the_provides_form_is_not_the_form(self):
        # "The form" is the key's own call, the one the ask rule matches (`forms`); a `--provides` call is not it. Judged here with
        # the run key `wb run safe-git commit`, which stays read until Increment C of plan 2026-12-17-gate-reads-a-provides-call-as-literal;
        # for a single-word key the same call is a literal call and is data (class ProvidesCallIsLiteral).
        for command in ("/usr/local/bin/wb run safe-git commit --subject 'a'", "./wb run safe-git commit --subject 'a'",
                        "ｗb run safe-git commit --subject 'a'", "wb run --provides cap safe-git commit --subject 'a'",
                        "python3 -m workbench run safe-git commit --subject 'a'", "env wb run safe-git commit --subject 'a'",
                        "bash -c 'wb run safe-git commit --subject a'", "A=1 wb run safe-git commit --subject 'a'",
                        "WB run safe-git commit --subject 'a'", "wb  run safe-git commit --subject 'a'",
                        "wb run safe-git-x commit --subject 'a'"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command))

    def test_the_words_of_another_run_key_inside_a_quoted_argument_are_refused_before_and_after(self):
        text = "wb run safe-git commit --subject 'say review-engine extend' -- a.txt"
        self.assertIsNone(self.judge(text))  # that key is not relaxed
        self.assertIsNotNone(self.judge(text, self.OTHER))  # it is: judged on its own, not freed by the commit key's form
        self.assertIsNotNone(self.judge(text.replace("say ", ""), self.OTHER))

    def test_the_words_of_approve_plan_inside_a_quoted_argument_pass_as_the_existing_exemption_gives(self):
        text = "wb run safe-git commit --subject 'approve-plan docs' -- a.txt"
        self.assertIsNone(self.judge(text))
        self.assertIsNone(self.judge(text, APPROVE))

    def test_the_words_of_a_single_word_key_inside_a_quoted_argument_pass_as_the_existing_exemption_gives(self):
        self.assertIsNone(self.judge("wb run safe-git commit --subject 'install the thing' -- a.txt", "wb install"))

    def test_the_form_of_a_key_that_is_not_a_run_key_is_unchanged(self):
        self.assertIsNotNone(command_gate.judge("wb install 'x y'", ("wb install",), STORE_BIN))
        self.assertIsNone(command_gate.judge("wb install --dir x", ("wb install",), STORE_BIN))
        self.assertIsNotNone(command_gate.judge("wb approve-plan 'docs/plans/a.md'", (APPROVE,), STORE_BIN))

    def test_the_own_call_of_a_key_with_a_different_command_is_not_freed_by_the_commit_keys_form(self):
        self.assertIsNotNone(self.judge("wb run helper commit --subject 'safe-git commit'"))
        self.assertIsNotNone(self.judge("wb run helper commit --subject 'safe-git commit'", "wb install"))

    def test_the_other_rules_still_refuse_what_they_refused(self):
        payload = {"cwd": "/tmp", "tool_name": "Bash", "tool_input": {"command": "wb run safe-git commit --subject 'a\0b'"}}
        code, _ = run(payload, lambda cwd: ("Bash", "command", {self.COMMIT: "ask"}, STORE_BIN))
        self.assertEqual(2, code)  # `run` refuses a NUL byte before any form is read
        self.assertIsNotNone(self.judge("wb run safe-git comm\"\"it --subject 'a'"))
        self.assertIsNotNone(self.judge("wb run safe-git comm${X}it --subject 'a'"))

    def test_the_forms_are_the_run_form_with_the_own_argument_for_a_run_key_and_the_old_token_for_the_rest(self):
        patterns = [form.pattern for form in command_gate.forms(self.COMMIT, STORE_BIN)]
        self.assertEqual(2, len(patterns))
        for pattern in patterns:
            self.assertTrue(pattern.endswith("(?: %s)*" % command_gate._OWN_ARGUMENT), pattern)
        self.assertEqual(["wb install(?: %s)*" % command_gate._TOKEN, "%s install(?: %s)*" % (
            __import__("re").escape(STORE_BIN), command_gate._TOKEN)], [form.pattern for form in command_gate.forms("wb install", STORE_BIN)])

    def test_the_own_argument_is_a_plain_token_or_a_single_quoted_string_with_no_newline_return_or_quote(self):
        import re
        own = re.compile(command_gate._OWN_ARGUMENT)
        for word in ("a", "--", "docs/plans/a.md", "a@b,c+d", "'a b'", "''", "'a#b;c'", "'" + "x" * 2000 + "'"):
            with self.subTest(word=word):
                self.assertIsNotNone(own.fullmatch(word))
        for word in ("", " ", "'a\nb'", "'a\rb'", "'a'b'", "a b", '"a"', "a\\b", "$a", "'a", "a'", "a\nb"):
            with self.subTest(word=word):
                self.assertIsNone(own.fullmatch(word))


class AgentSafeCallIsLiteral(unittest.TestCase):
    """Increment B of plan ``2026-12-22-command-gate-reads-a-path-and-an-agent-safe-call`` (decision
    ``2026-12-22-command-gate-reads-a-literal-agent-safe-call-as-data``): exactly one literal call of an agent-safe verb names no
    relaxed key, whatever words its arguments hold; every other form is judged as before."""

    KEYS = ("wb upgrade", "wb acknowledge", "wb run groundwork accept", "wb run review-engine extend", APPROVE)
    HEAD = "0" * 40

    def verdict(self, command):
        return command_gate.verdict(command, self.KEYS, STORE_BIN)

    def test_the_increment_checks_the_gate_refused_pass(self):
        for command in (
                "wb increment-check 'docs/plans/x.md#A' --head %s -- workbench/acknowledge.py tests/test_acknowledge.py"
                % self.HEAD,
                "wb increment-check 'docs/plans/x.md#C' --head %s -- "
                "packages/workbench/groundwork/tests/test_decision_accept_helper.py" % self.HEAD):
            with self.subTest(command=command):
                self.assertIsNone(self.verdict(command))

    def test_each_verb_passes_with_a_relaxed_word_in_its_arguments(self):
        # Each command names a relaxed key in full, so each is refused without the rule (``wb settings`` takes no argument).
        for command in ("wb check tests/test_upgrade.py", "wb check --dir workbench/upgrade",
                        "wb verify packages/workbench/upgrade", "wb plan-status docs/plans/x-approve-plan.md",
                        "wb plan-status docs/plans/review-engine-extend.md --digest " + DIGEST,
                        "wb doctor --dir docs/acknowledge",
                        "wb increment-check 'docs/plans/review-engine-extend.md#A' --head %s -- a.py" % self.HEAD,
                        STORE_BIN + " check tests/test_upgrade.py",
                        "wb increment-check 'docs/plans/a b*.md#A' --head %s -- 'wb upgrade' x" % self.HEAD):
            with self.subTest(command=command):
                self.assertIsNotNone(command_gate.verdict(command.replace(" ", "  ", 1), self.KEYS, STORE_BIN))
                self.assertIsNone(self.verdict(command))

    def test_every_other_form_is_still_refused(self):
        for command in ("wb launch p groundwork --root r -- groundwork accept", "wb increment-check x; wb upgrade",
                        "wb increment-check x && wb upgrade", "wb increment-check $(echo x) upgrade",
                        'wb increment-check "upgrade"', "wb check\nwb upgrade", "wb check upgrade\n",
                        "python3 -m workbench check tests/test_upgrade.py", "wb checks upgrade", "wb 'check' upgrade",
                        "w''b check upgrade", "wb  check upgrade", "WB check upgrade", "wb check upgrade 2>&1",
                        "wb check tests/test_upgrade.py | sh", "wb check `echo upgrade`", "wb check \\upgrade",
                        "wb check upgrade &", "git diff workbench/upgrade.py", "wb preview check upgrade"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.verdict(command))

    def test_a_quoted_argument_that_holds_a_line_break_is_not_literal(self):
        """The security review of the increment, Low 2: the call takes the narrower quoted string of a run key's own call."""
        for brk in ("\n", "\r", "\x0b", "\x0c", "\x1c", "\x85", "\u2028", "\u2029"):
            with self.subTest(brk=repr(brk)):
                self.assertIsNotNone(self.verdict("wb check 'a%sb' upgrade" % brk))
                self.assertFalse(command_gate.literal_agent_call("wb check 'a%sb'" % brk, STORE_BIN))
        self.assertTrue(command_gate.literal_agent_call("wb check 'a b' x", STORE_BIN))

    def test_a_store_path_the_shell_would_split_is_not_a_head(self):
        """The security review of the increment, Low 1: a store path holding a space or a shell character is not matched as
        the launcher, so the shell cannot split the freed call; ``wb`` itself still is."""
        for store in ("/Users/a b/.config/project-workbench/bin/wb", "/x|y/bin/wb", "/x;y/bin/wb", "/x\ny/bin/wb",
                      "/x&y/bin/wb", "/x$y/bin/wb", "/x'y/bin/wb", "/x(y/bin/wb"):
            with self.subTest(store=store):
                self.assertFalse(command_gate.literal_agent_call(store + " check x", store))
                self.assertIsNotNone(command_gate.verdict(store + " check upgrade", self.KEYS, store))
                self.assertTrue(command_gate.literal_agent_call("wb check x", store))
        self.assertTrue(command_gate.literal_agent_call(STORE_BIN + " check x", STORE_BIN))

    def test_the_verbs_are_a_closed_subset_of_the_agent_safe_words(self):
        from workbench import rules
        self.assertEqual(("check", "verify", "plan-status", "settings", "doctor", "increment-check"),
                         command_gate.AGENT_CALL_VERBS)
        self.assertLessEqual(set(command_gate.AGENT_CALL_VERBS), set(rules.AGENT_SAFE))
        for left_out in ("launch", "run", "preview", "gate", "agent-gate", "gate-command", "delegate-approve-plan"):
            self.assertNotIn(left_out, command_gate.AGENT_CALL_VERBS)


if __name__ == "__main__":
    unittest.main()
