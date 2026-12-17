# The command gate reads a `wb run --provides` call as a literal call

Status: Accepted by Robert Ziegler <25854477+rziegler42@users.noreply.github.com> on 2026-12-17

## Context

`2026-10-27-command-gate-literal-arguments` (accepted) frees a command that is exactly one literal `wb run <name> <arguments>` from the
name test of a single-word key (`wb upgrade`, `wb install`, ...) and of `approve-plan`: `wb run` dispatches to a declared, pinned module
command and never to an owner-run verb, so a word in its arguments is data. `2026-10-28-gate-reads-module-arguments` (accepted) frees,
for a key `wb run <command> <argument>`, the literal call of that command whose first argument is a plain token other than the
key's. Both state the form as `wb run <name> ...`, and `2026-10-28-gate-reads-module-arguments` (line 30) says in terms that a name that
starts with `-`, as in `wb run --provides <cap> ...`, does not match and stays searched. The spec `command-permissions` repeats it
("is not exempted (a name does not start with `-`)", and `wb run --provides` among the forms judged as before), and the gate's tests
pin it. This record changes an explicit rule, not a silence.

The skills of this project give the review engine's calls with `--provides`: `run-increment` step 7 runs
`wb run --provides peer-review review-engine review-increment '<plan>#<label>' --head <hash> -- <path>...`, and its
`convergence` call the same way. On 2026-12-17 an agent in the sc2bot project reported that the gate refused the Codex review of an
increment because the paths held `parts/spending/spare_gas_to_upgrade.py`: the gate read the word `upgrade` in the path as the
owner-run `wb upgrade` (rule `names`), and its reason told the agent to run `wb upgrade ...` on its own, which that agent may not do.
The agent stopped, as it should. The exact command was not seen; the cause is read from `workbench/command_gate.py` at `d833d7e`:
`literal_run` matches `run (<name>)(...)` with `_RUN_NAME = [A-Za-z0-9][A-Za-z0-9._+-]{0,63}`, so `--provides` cannot be the name and the
call is not literal.

In `workbench/commands.py` (`split`, `resolve`), `wb run` reads `--provides <capability>` only as the first two tokens, with the
capability matching `[a-z0-9][a-z0-9:._-]{0,63}`; the next token is the command name (which may not start with `-`), and a command
whose module does not provide the capability is refused before anything runs. Everything after the command name is the helper's.
So the option decides whether the declaring module may answer, never what is dispatched: a verb of `rules` is not a declared module command with
or without it, and `owner_refusal` tests the first argument whichever way the call was spelled.

## Decision

Proposed. Nothing here is built; Increments B, C and D of `2026-12-17-gate-reads-a-provides-call-as-literal` build it once the owner
accepts this record (B points 1 and 3, C point 2, D point 4).

1. **A literal call may carry one `--provides <capability>` before the command name.** The literal form of
   `2026-10-27-command-gate-literal-arguments` becomes `(wb|<the guarded store's bin/wb>) run [--provides <capability> ]<name>( <argument>)*`,
   matched in full on the raw text, where `<capability>` is spelled as `commands.py` accepts it (`[a-z0-9][a-z0-9:._-]{0,63}`), one
   space on each side, and `<name>` and the arguments are as before (the name is not a launcher, a verb of `rules`, `python` or `python3`;
   an argument is a plain token or one single-quoted string). Such a call names a relaxed single-word key's word, and `approve-plan`'s, only as data.
2. **The first-argument rule of `2026-10-28-gate-reads-module-arguments` holds with it.** For a key `wb run <command> <argument>`, a
   literal `wb run [--provides <capability> ]<command> <first> ...` whose `<command>` is the key's and whose `<first>` is a plain
   token other than the key's `<argument>` is not searched for the key's words.
3. **Nothing else changes.** A second `--provides`, the option after the command name, an empty or malformed capability, a capability
   that holds an expansion, a quote or an escape, any other option before the name, a double-quoted or escaped argument, an operator,
   a substitution, a newline outside quotes, a trailing newline, a lookalike launcher, the `forms` the `ask` rule matches, the
   `gap`, `size-limit` and `dollar-quote-limit` rules, the levels, the rendering and the deny patterns are judged as the accepted
   decisions say. A key's own call (the form the `ask` rule matches) is not widened to `--provides`.
   Two cases are pinned by tests. A capability that equals a key's word or argument (`wb run --provides extend review-engine preview x`)
   is a plain token of a literal call and is data, as any other argument is. The spelling `python3 -m workbench run ...` is not
   a literal call today (the form matches only `wb` and the guarded store's `bin/wb`) and stays one that is searched.
4. **The refusal says why.** The reason of a refusal for a command that begins with a launcher and `run` says that a `wb run` call
   passes when its arguments are plain tokens or single-quoted strings, one command, and does not tell the agent to run an owner-run
   command of another name. The rule it names is unchanged.

This refines the statement in the spec, and the form in the two accepted decisions, that the `--provides` spelling is not exempted. It does not edit those records.

## Alternatives considered

- **A spec-only change.** The spec and the tests say what is true now, and an accepted decision is not edited; widening what the
  gate frees without a record leaves the two accepted decisions saying one thing and the gate doing another. Rejected, as
  `2026-11-09-command-gate-lets-a-run-keys-own-call-carry-quoted-arguments` did for its widening.
- **Free every option set before the command name.** The launcher knows only `--provides`; accepting more would free spellings that `wb run`
  itself refuses or reads differently. Rejected.
- **Leave the gate and have the agents call the plain form.** `wb run --provides <capability>` makes `wb run` refuse the call unless
  the module that declares the command provides the capability, and the plain form drops that check (`commands.py`, `resolve`). The
  skills do not state why they prescribe it, so this record claims no more than the check's existence. Rejected: the skills'
  call form is right as written, and the gate is what is narrow.
- **Strip `--provides <capability>` before the name test and read the rest as today.** Smaller to write. Rejected: it splits the
  match in two steps, so the text is no longer matched in full on the raw text, which is what keeps the freed form as narrow as one
  pattern.
- **Drop the words from the key** (`upgrade` and the others) **so paths cannot trip them.** The word is what the key guards;
  removing it from the search is the hole the gate exists to close. Rejected.

## Consequences

- Good: the engine's calls that `run-increment` gives pass whatever words the reviewed paths hold, at `ask` and `none`, and the
  reason of the refusals that remain no longer sends an agent to an owner-run command.
- Good: one option form, matched on the raw text with the tokens the plain form already allows. No shell parser is added.
- Bad: the freed form is wider by one option, in a parser of untrusted text; a spelling of the option or the capability that bash reads
  differently from the gate (a quote, an escape, an expansion, a lookalike character) would let a command that names a relaxed word pass.
  The tests of the plan pin each such spelling as refused, and a security review of Increment B is recommended.
- Bad: a path that holds a restricted word in a command that is not a literal `wb run` call (`git diff workbench/install.py`,
  `cd x && wb run ...`) is still refused, as the spec says; the new reason only explains it.
- Bad: the gate stays a speed bump; a word built at run time is the limit of the earlier decisions, and this record does not move it.
- Bad: a project gets the change only when its installer is updated, which is the owner's act; sc2bot keeps the refusal until then.

## Evidence

- The report: 2026-12-17, the sc2bot project, an agent's message to the owner quoted in the conversation: the gate refused the Codex
  review of an increment (rule `names`, the word of `wb upgrade`) with a path `parts/spending/spare_gas_to_upgrade.py`. The command itself was not seen.
- The code read, at commit `d833d7e5b3db7ca7feb3a07589dc9db024c179a7`: `workbench/command_gate.py` (`literal_run`, `_RUN_NAME`,
  `reads_argument_as_data`, `verdict`) and `workbench/commands.py` (`split`, `resolve`, `_CAPABILITY`, `owner_refusal`). Run: only `wb check` (workbench 0.1.0, Python 3.15.0, the working tree at `d833d7e` plus this record uncommitted) on 2026-12-17: "check found no problems". Not run: no probe of the gate was made
  before this record, because a first attempt was stopped by the auto-mode check. The plan's Increment B begins with a test that
  reproduces the refusal on the unchanged gate; if it does not reproduce it, this record is superseded by a new one.
- The spec statement and the tests that pin the other reading: `docs/specs/command-permissions.md` ("For these keys two more forms", and
  "A key `wb run <command> <argument>`") and `tests/test_command_gate.py`
  (`test_the_provides_form_is_not_exempt_and_a_word_in_its_arguments_is`, `test_only_the_keys_own_command_is_freed`).
- The conclusion: `--provides` selects a module and does not change what is dispatched, so a literal call with it names a relaxed
  word only as data, as the plain call does, provided the capability is matched as the launcher matches it.
