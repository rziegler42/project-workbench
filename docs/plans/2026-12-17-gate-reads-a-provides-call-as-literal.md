# The command gate reads a `--provides` call as a literal `wb run` call

Status: Completed
Created: 2026-12-17
Candidate: none (a correction that follows from a finding: a refusal reported from the sc2bot project on 2026-12-17)
Specs: command-permissions

## Goal

A call of the form `wb run --provides <capability> <command> <arguments>` with literal arguments is treated by the command gate
as the plain `wb run <command> <arguments>` call is: a word of a relaxed command inside its arguments (a path such as
`parts/spending/spare_gas_to_upgrade.py`, a commit subject, a plan name) is data. When the plan is done, the engine calls that the
`run-increment` skill gives (`wb run --provides peer-review review-engine review-increment '<plan>#<label>' --head <hash> -- <path>...`)
pass with `upgrade`, `install`, `add`, `pin` or `approve` at `ask` or `none`, whatever words the paths hold. The refusal text of a
`wb run` call that still fails says why, instead of telling the agent to run an owner-run command that it may not run.

## Scope

- `literal_run` in `workbench/command_gate.py` accepts one optional `--provides <capability>` after `run`, the capability spelled as
  `commands.py` accepts it, and still refuses a launcher or a verb as the command name that follows.
- The same for the keys of the form `wb run <command> <argument>` (`reads_argument_as_data`): a literal `--provides` call of the
  key's command whose first argument is a plain token other than the key's argument is not searched for the key's words.
- The reason a refusal prints for a command that begins with a launcher and `run` says what makes a `wb run` call pass.
- The spec `command-permissions` says what is now true, in the two places that say `--provides` is not exempted.
- A decision record that refines `2026-10-27-command-gate-literal-arguments` and `2026-10-28-gate-reads-module-arguments`
  (Increment A), unless the owner chooses a spec-only change (Choice 1).

## Non-goals

- No change to the folding, the skeleton, the gap rule, the data programs, the python here-document shape or the limits on size
  and `$'` strings.
- No change to which commands are owner-run, to the deny patterns that `rules.command_owner_patterns` renders (they already read
  `run --provides *`), or to any level.
- No change to the `review-engine` helper or to `run-increment`: the skill's call form is right, and the gate is what is narrow.
- The refusal of a path with a restricted word in a command that is not a literal `wb run` call (`git diff workbench/install.py`)
  stays as it is: the spec lists it as the cost of the rule.
- No upgrade of any other project. A project gets the change when its installer is updated, which is the owner's act.

## Assumptions and constraints

- The refusal reported from sc2bot came from a `--provides` call, which `run-increment` step 7 prescribes. That project's exact
  command was not seen. Increment B begins with a test that reproduces the refusal on the unchanged gate, and a plain
  `wb run review-engine ...` call must pass already; if either does not hold, stop and report.
- `wb run` takes `--provides <capability>` only as the first option and then dispatches on the command name, refusing a command
  whose module does not provide the capability (`commands.py`, `parse` and `resolve`). So a `--provides` call reaches the same
  declared module commands as the plain call and never an owner-run verb, which is the ground of the accepted decision. This is
  read from the code and is checked again in Increment B by a test that the command name after the capability may not be a launcher
  or a verb.
- The gate is a speed bump, not a boundary (`command_gate.py`, its docstring). A widening of what it frees is still reviewed as a
  change to a security-relevant parser of untrusted text.
- The change is to `workbench/*.py`, which every hook imports: each edit is written whole so the module stays importable.

## Completion criteria

1. With `upgrade`, `install`, `add`, `pin` and `approve` relaxed in turn, the `--provides` review-engine call from `run-increment`
   with a path or a reason that holds the word passes the gate, and the same call with a `;`, `&&`, a pipe, a redirect, a
   substitution, a double quote, an escape or a launcher as the command name is still judged as before.
2. A `--provides` call of a run key's own command whose first argument is the key's argument (`reset`, `extend`) is still refused,
   and one whose first argument is another plain token passes.
3. A refusal of a `wb run` call that is not literal says that a `wb run` call passes when its arguments are plain tokens or
   single-quoted strings, and no refusal tells an agent to run an owner-run command of a different name.
4. The spec says what the gate does, in both places, and a decision record (or the owner's choice of none) is in place.
5. `tests/test_command_gate.py` and the neighbouring gate tests pass.

## Choices (made by me, for the owner to accept or overturn)

1. **A decision record first (Increment A), then the code.** The accepted decisions state the freed form as `wb run <name> ...`
   and the spec says `--provides` is not exempted, so this widens an accepted rule. The alternative is a spec-only change, which
   is smaller and skips an acceptance step. I recommend the record, as `2026-11-09-command-gate-lets-a-run-keys-own-call-carry-quoted-arguments`
   did for the last widening. Overturn: drop Increment A and say so in the spec edit.
2. **Both kinds of key, not only the single-word ones.** The report is about `upgrade`, a single-word key, but with `extend` or
   `reset` at `ask` the same engine call with a path or reason that holds the word is refused the same way. I recommend freeing
   both in one plan (Increments B and C), because the rule for the second kind is the first kind's rule with the same dispatch.
   Overturn: drop Increment C.
3. **Only `--provides <capability>`, nothing else.** No other option is accepted before the command name, as `commands.py` does.
   The capability is matched with the same pattern the launcher uses, so a lookalike or an expansion is not the form.
4. **A new reason, not a new rule.** The refusal rule stays `names`; only the text changes, and only for a command that begins
   with a launcher and `run`. The text for every other refusal is as it is.
5. **A security review is the owner's to ask for** (Risks). I recommend one for Increment B, because it widens a freed form of a
   parser of untrusted text.

## Increments

### Increment A — The decision record

**Outcome:** a decision record `docs/decisions/2026-12-17-command-gate-reads-a-provides-call-as-literal.md`, `Proposed`, that
refines the two accepted decisions: the literal `wb run` form and the first-argument rule also hold with one `--provides
<capability>` before the command name, and why that is as safe as the plain form. The owner accepts it by the route that
`wb settings` gives for `accept-decision`.
**Dependencies:** none.
**Affected areas:** `docs/decisions/` and its index `docs/decisions/README.md`.
**Steps:**
1. Read `docs/decisions/README.md` and the two accepted records, and draft the record from the template of `draft-decision`,
   with the alternatives (spec-only change; free the whole `--provides` option set; leave it as it is and have agents use the
   plain form) and the consequences, the bad ones included.
2. Add its row to the index as `Proposed`.
3. Stop for the owner's acceptance. Increment B does not begin before the record is `Accepted`, or the owner has chosen the
   spec-only route in Choice 1.
**Verification:** `wb check` reports no problem for the record and the index.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-17-gate-reads-a-provides-call-as-literal#A`.

### Increment B — A literal `--provides` call is data, for single-word keys and `approve-plan`

**Outcome:** `literal_run` accepts `wb run --provides <capability> <name> <arguments>` and the gate lets such a call through for
a single-word key and for `approve-plan`.
**Dependencies:** A (accepted, or Choice 1 overturned).
**Affected areas:** `workbench/command_gate.py` (`literal_run`, `_RUN_NAME` use, a capability pattern shared with `commands.py` if
one is exported, the docstring), `tests/test_command_gate.py`, `docs/specs/command-permissions.md` (the paragraph at "For these
keys two more forms").
**Steps:**
1. Write the tests first and see them fail for the right reason: a `--provides peer-review review-engine review-increment` call
   with a path holding `upgrade` passes at `ask` and `none`; likewise for `install`, `add`, `pin` and `approve`.
   Also a test that the plain call already passes (it must not fail).
2. Write the refusal tests that must keep failing: `;`, `&&`, a pipe, a redirect, a substitution, a double-quoted or escaped
   argument, a trailing newline, a fullwidth `ｗb`, a lookalike launcher, a capability that is empty, starts with `-` or holds
   an expansion, a second `--provides`, `--provides` after the command name, a launcher or a verb as the command name after the
   capability (`wb run --provides cap approve ...`), `python`/`python3` as that name, and `--provides` with no command.
3. Change `literal_run` so the pattern is `run (?:--provides <capability> )?<name>(?: <argument>)*`, the name group still the
   check against `RESERVED_NAMES`. Change the existing test `test_the_provides_form_is_not_exempt_and_a_word_in_its_arguments_is`
   and the `--provides` entry of `test_another_launcher_spelling_a_lookalike_or_the_provides_form_is_not_the_form` only where they
   assert what this plan reverses, and say so in the Result.
4. Edit the spec paragraph, in place, to say what is true now.
**Verification:** `python3 -I -B tests/test_command_gate.py`, `tests/test_gate_corpus.py`, `tests/test_gate_heredoc.py`,
`tests/test_gate_hook.py`, `tests/test_gatelog.py` and `tests/test_agent_gate.py`, each run alone. The new freeing tests fail on the
unchanged gate and pass after. No wider run; the change reaches nothing outside the gate's verdict.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-17-gate-reads-a-provides-call-as-literal#B`.

### Increment C — The same for a run key's own command

**Outcome:** a literal `wb run --provides <capability> <command> <first> ...` call, whose `<command>` is a run key's command and
whose `<first>` is a plain token other than the key's `<argument>`, is not searched for that key's words.
**Dependencies:** B.
**Affected areas:** `workbench/command_gate.py` (`reads_argument_as_data`), `tests/test_command_gate.py`,
`docs/specs/command-permissions.md` (the paragraph "A key `wb run <command> <argument>`", which names `wb run --provides` as
judged as before).
**Steps:**
1. Write the tests first: with `extend` at `ask`, the `--provides peer-review review-engine review-increment` call with a path
   holding `extend` passes; `--provides peer-review review-engine extend <document> 1` is still refused; the quoted, escaped and
   expanded first tokens, a differently named command and a compound command are still refused; the freeing is decided per key.
   Change `test_only_the_keys_own_command_is_freed` only where it asserts what this plan reverses.
2. Change `reads_argument_as_data` so its call pattern takes the optional `--provides <capability>` and compares the command and the
   first argument as it does now.
3. Edit the spec paragraph in place.
**Verification:** the same files as B, each run alone, plus `tests/test_review_options.py` if the call form is read there.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-17-gate-reads-a-provides-call-as-literal#C`.

### Increment D — The refusal says why a `wb run` call failed

**Outcome:** a refusal of a command that begins with a launcher and `run` ends its advice with what makes a `wb run` call pass
(arguments that are plain tokens or single-quoted strings, one command, no operator, substitution or double quote), and never
tells the agent to run an owner-run command of a different name.
**Dependencies:** B.
**Affected areas:** `workbench/command_gate.py` (`_reason`, `_hint_command`), `tests/test_command_gate.py`.
**Steps:**
1. Write the tests first: the reason for `cd x && wb run safe-git commit --subject 'a' -- docs/install.md` with `wb install` at
   `ask` names `wb run` and the argument form and does not say to run `wb install ...`; the reasons for the other commands, and
   the `none` text, are unchanged; each reason still ends `(rule: names)` or `(rule: gap)`.
2. Change `_reason` (and the gap reason where it shares the hint) for that case only.
**Verification:** `python3 -I -B tests/test_command_gate.py`, `tests/test_gatelog.py` and `tests/test_gate_hook.py`, each alone.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-17-gate-reads-a-provides-call-as-literal#D`.

## Verification for the plan as a whole

Each increment's recorded verification stands unless a later increment changed its inputs. C and D change `command_gate.py` after
B, so the files B ran are rerun once after D. Then `wb check` is run once, because the spec and the decision index changed. No
full suite: the change is confined to one module's verdict, and the tests that import it are the ones named.

## Risks and sensitive actions

- **A security-relevant parser of untrusted text is widened.** What it frees grows by one option form. The risk is a spelling of
  the option or the capability that bash reads differently from the gate (a quote, an escape, an expansion, a lookalike
  character), which would let a command that names a relaxed word pass. The pattern is matched on the raw text as the plain form
  is, with the same token and quote rules, so nothing new is read by a shell parser. I recommend a security review of Increment B
  with an installed module that provides `security-review`; it runs only when the owner asks. This is asked once for this surface.
- **The fix reaches a project only when its installer is updated.** sc2bot keeps the refusal until the owner upgrades it; that is
  the owner's act and is not part of this plan.
- **A hook imports the module being edited.** Each edit to `workbench/command_gate.py` is written whole (the project's
  rule for the installer's files), and the importable check is the first test run.

## Review record

Increment A (the decision record), reviewed by the `reviewer` agent (two passes) and by the review engine (bridge `ask-codex`, model
`gpt-5.6-terra`, 3 rounds of the bound 3; converged on round 3 with no findings).

- Reviewer agent, pass 1: no blocking findings. Applied: F1 (cite line 30 of `2026-10-28-gate-reads-module-arguments` and drop
  "twice"), F2 (name Increment D), F3 (two garbled Alternatives rewritten, and the claim about the skills' rationale removed),
  F4 (what happens if the reproduction fails; a tool-version line), F5 (two cases pinned: a capability equal to a key's word,
  and the `python3 -m workbench run` spelling).
- Engine round 1, R1-F1 (add an index row): rejected, `docs/decisions/README.md` holds no list of records. Round 2, R2-F1
  (provenance of the check line): applied. Round 3: no findings.
- Reviewer agent, pass 2: no blocking findings. Its F2 is the engine's R1-F1 (moot). Its F1 (the plan's Increment B steps do not
  list the two pinned cases) is not applied here, because the plan's region is approved and the record was converged; it is an
  instruction to Increment B, recorded in the Result.
- Left for the owner: accepting the decision (a checkpoint at `ask`). Done on 2026-12-17 (commit `adac1e2`).

Increment B (the literal `--provides` call for single-word keys and `approve-plan`), reviewed by the `reviewer` agent (two
passes), the `security-reviewer` agent (the owner's recommended security review) and the review engine (bridge `ask-codex`, model
`gpt-5.6-terra`, 3 rounds of the bound 3; converged on round 3 with no findings).

- Reviewer agent, pass 1: no blocking findings. N1 (a test name that reads as misleading): applied as a comment, the test
  is unchanged. N2 (the plan's step 2 lists "`--provides` after the command name" as a form that must keep failing, which cannot
  hold): not applied to the plan, recorded in the Result. N3 (an unclear spec parenthetical): applied. Pass 2: no blocking findings;
  its one finding (the spec sentence could be read as listing an option after the name among the refused forms) applied by
  changing "one after the name" to "before the name".
- Security review: no Critical, High or Medium finding; two Low and informational notes, neither a defect of this increment (the
  run keys' own regex waits for Increment C; the gate is a text speed bump). Nothing to reject or apply.
- Engine: round 1 no findings; round 2 R2-F1 (the `none` level was not pinned by a test): applied, a test with a levels mapping;
  R2-F2 (the Result lacked Increment B): applied. Round 3: no findings. The reviewer agents did not see the new test of R2-F1;
  the engine reviewed the final files.

Increment C (the same for a run key's own command), reviewed by the `reviewer` agent and the review engine (bridge `ask-codex`,
model `gpt-5.6-terra`, 1 round of the bound 3). Both found nothing, so no fix followed a finding. The reviewer agent checked that the
option group is not captured, that a capability equal to the key's argument cannot be taken for the first argument, and that the
spec is true as written. No second security review was run for C (see the Result).

Increment D (the refusal says why a `wb run` call failed), reviewed by the `reviewer` agent (two passes) and the review engine
(bridge `ask-codex`, model `gpt-5.6-terra`, 2 rounds of the bound 3; converged on both rounds with only minor findings, none
meaningful).

- Reviewer agent, pass 1: no blocking findings. Note 1 (the plan's wording differs from the code): recorded in the Result, the plan
  cannot be changed after approval. Note 2 (the first matcher fired on any `wb run ` in the text): applied by narrowing it to command
  position. Note 3 (the spec omits that `python3 -m workbench run` is not matched): moot, the spec edit was removed.
- Engine round 1: R1-F1 (the matcher is too broad): applied, as above. R1-F2 (the spec edit is outside D's affected areas): applied,
  the spec passage was removed and a todo item holds it. Round 2: R2-F1 (`-c` as data selects the new advice): rejected, a text gate
  cannot tell quoted from unquoted, only the advice text is affected, and the limit is in the Result.
- Reviewer agent, pass 2: no blocking findings; four notes on edge forms where the older advice stays (`env`, `bash -lc`, a tab after
  `run`) or the new advice shows for quoted text: accepted as the same known limits, none changes a verdict.

## Deferred work

- The refusal text could name the key that fired for a `wb run` call at every level of detail; left to the owner's judgement
  after Increment D shows what agents do with it.
- Whether the `python3 -m workbench run --provides ...` spelling is freed like the `wb` one follows from how the gate reads
  launchers; Increment B's tests show which, and its Result records it. No separate widening is planned.

## Result

**Increment A.** Wrote `docs/decisions/2026-12-17-command-gate-reads-a-provides-call-as-literal.md` as `Proposed` (from the template of
`draft-decision`, with the Context, the four-point Decision, five Alternatives, the Consequences and the Evidence). Verification
run: `wb check` ("check found no problems", workbench 0.1.0, Python 3.15.0, working tree at `d833d7e` plus the record) before the
review edits; not rerun after them, since only prose changed and `wb check` is run again before the commit. Not run: any probe of
the gate (an attempt was stopped by the auto-mode check, so no cause is confirmed by execution yet).

Not done: the plan's step 2 (an index row), because `docs/decisions/README.md` has no per-record index. Acceptance of the record is
the owner's, at `ask`: `wb run groundwork preview <record>`, then `accept` with the digest, confirmed by the owner. Increment B
does not begin before that.

**Increment B.** `literal_run` in `workbench/command_gate.py` now takes one optional `--provides <capability>` after `run`
(`_RUN_CAPABILITY`, the pattern of `commands._CAPABILITY`), matched in full on the raw text; the name check against
`RESERVED_NAMES` is on the name group. The module docstring and the paragraph "For these keys two more forms" of
`docs/specs/command-permissions.md` say so; the spec says the keys `wb run <command> <argument>` read `--provides` as before
until Increment C. Tests, written first: the new class `ProvidesCallIsLiteral` in `tests/test_command_gate.py` failed 20 subtests
on the unchanged gate, with the refusal `the command names wb upgrade ... run it as wb upgrade ... (rule: names)` that the
sc2bot agent reported, so the cause is confirmed by execution for the call form the skill gives; it passes after the change. The
existing test `test_the_provides_form_is_not_exempt_and_a_word_in_its_arguments_is` was renamed
`test_the_provides_form_is_literal_and_a_word_in_its_arguments_is_data` and its first assertion reversed; that is the only
assertion this plan reverses. `test_another_launcher_spelling_a_lookalike_or_the_provides_form_is_not_the_form` is unchanged
(it judges with the run key `wb run safe-git commit`, which stays read until C) and has a comment saying so.
The two cases the decision names and the plan's Result note for B asked for are pinned: a capability equal to the key's word
is data, and `python3 -m workbench run --provides ...` stays refused; an uppercase capability and one with a trailing newline are
refused. The step's wording "`--provides` after the command name" among the forms that keep failing cannot hold as written:
`wb run helper x --provides install` is a plain-token literal call and passes, as the renamed test pins; this is recorded here and
the test asserts the pass. Verification run: `python3 -B -m unittest tests.test_command_gate` (178 tests, OK), and
`tests.test_gate_corpus` (15), `tests.test_gate_heredoc` (28), `tests.test_gate_hook` (73), `tests.test_gatelog` (14) and
`tests.test_agent_gate` (68), each alone, OK; `wb check`: no problems. Security review of B, asked for by the owner (the
`security-reviewer` agent, on a copy; 43 hand-built cases through real bash with a fake `wb`, and 30,000 random strings after the
option, of which 1,795 were freed and each ran exactly one `wb run` call with a non-reserved name and a capability that does not
start with `-`): no finding of Critical, High or Medium severity; two Low and informational notes (the run keys' own regex does not
take `--provides` yet, which is Increment C; the limits of a text gate). Not run: the harness's own ask-rule matcher, other shells,
the whole suite. No other project was touched; sc2bot keeps the refusal until its installer is updated.

**Increment C.** `reads_argument_as_data` in `workbench/command_gate.py` takes the optional `--provides <capability>` in its `call`
pattern (not captured, so the command and the first argument stay groups 1 and 2); `literal_run` is still required first. Tests,
written first: the new class `ProvidesCallOfTheKeysCommand` failed on the unchanged rule with the `names` refusal and passes
after; two existing tests were changed only where they asserted what this plan reverses: `test_only_the_keys_own_command_is_freed`
(the `--provides` entry moved to the new class; the `--provides` forms of a differently named command stay refused) and
`test_the_freeing_is_decided_per_key` in `ProvidesCallIsLiteral` (the run key's own command with another first argument now
passes, with the key's argument first it is refused). A capability equal to the key's argument is data and is pinned. The spec
paragraphs say so, and the sentence of Increment B that said the run keys wait for C was replaced. Verification run:
`python3 -B -m unittest tests.test_command_gate` (190 tests, OK), `tests.test_gate_corpus` (15), `tests.test_gate_heredoc` (28),
`tests.test_gate_hook` (73), `tests.test_gatelog` (14) and `tests.test_agent_gate` (68), each alone, OK; `wb check`: no problems.
`tests/test_review_options.py` does not read the gate (searched), so it was not run. Not run: a second security review (the owner
asked for one of B, the same surface; the security reviewer's two notes for B named this increment as the remaining work, and the
reviewer agent found no risk in C). Not run: the whole suite.

**Increment D.** `workbench/command_gate.py`: `_reason` takes `run_call`; a new `_holds_run_call` and the constant `_RUN_PASSES` give
the advice "a `wb run [--provides <capability>] <command> <arguments>` call passes when it is the only command on the line ... and each
argument is a plain token or a single-quoted string" instead of "run it as `wb install ...` on its own", for the `names` refusal and
the `gap` refusal of a single-word key or `approve-plan`. No verdict changes, only the text; the rule it names is unchanged. Where the
plan's wording differs, this is the choice made: the Outcome and Choice 4 say "a command that begins with a launcher and `run`", and
the example of step 1 (`cd x && wb run ...`) does not begin with one; the code reads a launcher followed by `run` in command position
(the start, after `&&`, `||`, `;`, a pipe or a newline, or after `-c '`), which covers the example and the plain call, and not
`echo 'wb run '` or `echo wb run` (data), after the engine's R1-F1 and the reviewer agent's note on the first version, which matched
`wb run ` anywhere. A refusal of a run key (`wb run tool go`) keeps its reason, and so does every refusal with no such call. The spec is
not edited by D, because the plan's affected areas for D do not name it (engine R1-F2): the spec passage I first wrote was removed,
and a todo item (`describe-the-refusal-text-for-a-wb-run-call-in-the-command-p`) holds the note for the owner. Tests, written first:
new tests in `TheRuleIsNamed` failed on the unchanged gate (every reply said "run it as `wb install ...`") and pass after. Verification
run: `python3 -B -m unittest tests.test_command_gate` (195 tests, OK); `tests.test_gatelog` (14), `tests.test_gate_hook` (73),
`tests.test_gate_corpus` (15) and `tests.test_agent_gate` (68) were run alone before the narrowing of the matcher, all OK, and
`tests.test_gatelog` and `tests.test_gate_corpus` again after it, and `tests.test_gate_hook` (73), `tests.test_agent_gate` (68) and
`tests.test_gate_heredoc` (28) after it as the whole-plan rerun (C and D changed `command_gate.py` after B), all OK; `wb check`: no
problems. Not run: the whole suite. Known limits, accepted (advice text only, no verdict depends on them): the matcher reads text, so a launcher and
`run` inside quotes after a separator (`echo 'a; wb run x'`) or after `-c` of a command that is not a shell (`echo -c 'wb run ...'`)
still chooses the new advice, and a `wb run` after `env`, after an attached option (`bash -lc '...'`) or followed by a tab keeps the
older advice.

**Whole plan.** Completion criteria, each with the evidence: (1) the engine call of `run-increment` with a path holding `upgrade`,
`install`, `add`, `pin` or `approve` passes at `ask` and `none` and the refused forms are still refused: `ProvidesCallIsLiteral` in
`tests/test_command_gate.py`, 195 tests OK; (2) a `--provides` call of a run key's own command with the key's argument first is still
refused and another plain first argument passes: `ProvidesCallOfTheKeysCommand`; (3) a refused `wb run` call says what makes it pass:
`TheRuleIsNamed`; (4) the spec says what the gate does in the two places and the decision `2026-12-17-command-gate-reads-a-provides-call-as-literal`
is Accepted (commit `adac1e2`); (5) the gate test files named in B ran OK after the last code change. Each increment's recorded
verification stands; rerun after D, because C and D changed `command_gate.py` after B: `tests.test_command_gate`, `tests.test_gate_hook`,
`tests.test_agent_gate`, `tests.test_gate_heredoc`, `tests.test_gatelog` and `tests.test_gate_corpus`, all OK; `wb check` OK. Commits:
A `7b1867a` and `adac1e2`, B `dad57b9`, C `146adfc`, D `187f599`. Not done, and for the owner: updating the installer of the sc2bot
project (and any other) so the gate there is the new one, which is the owner's act; the note on the refusal text in the spec (a todo
item); a second security review for C and D, which the owner did not ask for (the one of B covered the same surface). The deferred
entry about naming the key that fired in the refusal is on the todo list.

For Increment B, beyond its listed steps: its tests also pin the two cases the record names (a capability equal to a key's word,
such as `wb run --provides extend review-engine preview x`, is data; `python3 -m workbench run --provides ...` stays searched),
an uppercase capability and a capability with a trailing newline, and the reproduction of the refusal on the unchanged gate comes first.
