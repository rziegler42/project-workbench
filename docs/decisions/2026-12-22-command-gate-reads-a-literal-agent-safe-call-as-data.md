# The command gate reads a literal call of an agent-safe verb as data

Status: Accepted by Robert Ziegler <25854477+rziegler42@users.noreply.github.com> on 2026-12-22
Date: 2026-12-22

## Context

While a key is at `ask` or `none`, `wb gate-command` refuses a Bash call that names the key's words, unless the call is one of a
few freed forms. Those that free a `wb` call whose arguments hold the words are:

- the literal `wb run` call (`2026-10-27-command-gate-literal-arguments`, extended to `approve-plan` by decision 4 of
  `2026-11-02-command-gate-reads-gaps-and-data-positions`, and to one `--provides` option by
  `2026-12-17-command-gate-reads-a-provides-call-as-literal`);
- the first-argument rule of `2026-10-28-gate-reads-module-arguments`.

The gate also removes the exact pair `preview <action>` and the exact token `delegate-approve-plan` before it searches. Neither
frees the arguments of a call. No form frees the arguments of the installer's other agent-safe verbs. The literal-arguments record named this as a consequence it
accepted: "`wb check tests/test_install.py`, `wb plan-status docs/plans/x-install.md` ... stay blocked".

The cost has proved larger than that record expected. Under the plan level `delegated`, every increment ends with
`wb increment-check '<plan>#<label>' --head <hash> -- <path>...`, and the paths are the files the increment changed. On 2026-12-22 the
gate refused this call twice:

- for increment A of the confirmation-code plan, because one path was the installer's source file named after the relaxed
  acknowledge command;
- for increment C, because a path held the words of the relaxed key `wb run groundwork accept`.

The owner had to run both checks from the prompt. The call runs only the increment check, and the words are file names.

The work is in the plan `2026-12-22-command-gate-reads-a-path-and-an-agent-safe-call`.

## Decision

Proposed; the owner decides. Nothing here is built; Increment B of that plan builds it.

1. **A literal call of an agent-safe verb names no relaxed key.** The gate skips its whole reading of a command for every relaxed
   key, both the names test and the gap rule, as the existing literal forms do, when all of the following hold:
   - The command is matched in full on the raw text by `(wb|<the guarded store's bin/wb>) <verb>( <argument>)*`.
   - `<verb>` is one of `check`, `verify`, `plan-status`, `settings`, `doctor` and `increment-check`. The list is closed and kept
     in `command_gate.py`, and a test keeps it a subset of `rules.AGENT_SAFE`.
   - Each `<argument>` is a plain token (`[A-Za-z0-9._/:=@,+-]+`) or one single-quoted string, as in the literal `wb run` form.

   This frees every relaxed key alike: the single-word keys, `approve-plan` and the `wb run <command> <argument>` keys. The reason
   is that the launcher dispatches on its first argument (`cli.main`), so a literal call of one of these verbs runs that verb and
   nothing else. A command with an operator, a newline outside quotes, a redirection, a substitution, or a double-quoted or escaped
   argument is judged as now. So is a `python3 -m workbench` spelling, or any other form.

   A single-quoted argument may hold `$ ? * [ {`, which bash does not expand inside single quotes. So such a call is freed even
   where the gap rule would refuse it today, as decision 3 of `2026-11-06-command-gate-and-prose-in-module-calls` noted for its own
   form. The security review is to look at this.
2. **The verbs left out, and why:**
   - `launch` passes the arguments after `--` to a pinned helper, so its text can choose a helper's action.
   - `run` and `preview` dispatch to an action named in their arguments. They keep the forms they have.
   - `gate`, `agent-gate` and `gate-command` are hook entry points, which the harness runs.
   - `delegate-approve-plan` is exempted from the word test already, and stays under the gap rule.
3. **The dependency it rests on.** Four of the verbs hand none of their arguments to any helper:
   - `settings` refuses any argument.
   - `check` chooses which project's pinned check helpers to run, and runs them with an empty argument list.
   - `doctor` starts no helper. It checks pins and reads the store.
   - `verify` reads the package directory it is given, and starts no subprocess.

   Two hand the agent's text to a pinned helper, but only as a value after an action that the installer fixes from a declaration:
   - `plan-status` and `increment-check` pass the plan path to the approval helper after the action `region`;
   - `increment-check` passes `<plan>#<label>` to the `peer-review` provider after the action `convergence`;
   - the installer accepts as a plan path only an existing regular file inside the project, with no link, that does not start with
     `-`, and limits a label to `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`.

   So the rule depends on those helpers taking their action from the first argument alone. That is the dependency of
   `2026-10-28-gate-reads-module-arguments`.
4. **Why it is accepted without the declared property that decision 3 of `2026-11-06-command-gate-and-prose-in-module-calls` asks
   for.** There, the agent's text would choose a helper's first argument, which is its action. Here, the installer fixes the first
   argument and the agent's text is a checked value after it.

   The same calls already pass the gate today with any plan path or label that holds no relaxed word. The rule changes only which
   paths and labels may reach those helpers, not whether the agent can reach them.

   The building increment reads each verb's handler again and leaves out any verb found to differ. It also tests that the first-party
   `code-work` region helper and `review-engine` convergence helper read a second argument that holds a relaxed word as a value.
5. **What this refines, without editing:**
   - decisions 1 and 2 of `2026-10-27-command-gate-command-position` and its clarification note. A launcher and a word in either
     order, and `approve-plan` as the word alone, are no longer read in these calls: `wb plan-status docs/plans/x-approve-plan.md`
     passes;
   - point 1 of `2026-10-27-command-gate-literal-arguments`, and its consequence that the calls above stay blocked;
   - decision 4 of `2026-11-02-command-gate-reads-gaps-and-data-positions` ("to the key `approve-plan` and to no other key"), for
     these verbs;
   - decision 2 of `2026-10-28-gate-reads-module-arguments` ("only the key's own command is freed"), for these verbs.

   Outside these calls, the command-position record and its note stand. A command that holds a launcher and a word in any other
   form is still refused.
6. **What stays refused.** With `wb upgrade` and the key `wb run groundwork accept` relaxed:
   - `wb launch ... -- groundwork accept`;
   - `wb increment-check x; wb upgrade` and `wb increment-check x && wb upgrade`;
   - `wb increment-check $(echo x) upgrade` and `wb increment-check "upgrade"`;
   - `wb check`, a newline, then `wb upgrade`;
   - `python3 -m workbench check ... upgrade`;
   - `wb checks upgrade`, `wb 'check' upgrade` and `w''b check upgrade`;
   - `git diff workbench/upgrade.py`.

## Alternatives considered

- **Read a launcher name as a path when it is the directory of a plain path word** (`git diff workbench/upgrade.py`). Rejected by
  the owner on 2026-12-22, after review.
  - A program can turn the freed word back into the launcher at run time: `(basename workbench/; echo upgrade) | xargs python3 -m`,
    or `dirname wb/x | xargs -I X X upgrade`.
  - No narrowing of the rule closes that class.
  - Such files are read with the data-position programs instead.
- **Free every agent-safe word.** Rejected: `launch` hands its text to a helper, and `run` and `preview` dispatch on their arguments.
- **Free the `python3 -m workbench` spellings too.** Rejected: an agent has no need of them, and the literal forms of the earlier
  records are limited to `wb` and the store's `bin/wb` in the same way.
- **Leave the gate as it is.** Rejected: every increment check whose paths hold a relaxed word becomes the owner's task. Under
  `delegated`, that is the step that lets increments go on without the owner.
- **Ask for the declared property of `2026-11-06`, decision 3, here too.** Rejected for the reason in point 4: the agent does not
  choose the helper's action. It would also make the rule wait on a plan that has not been written.

## Consequences

- Good:
  - `wb increment-check`, `wb check`, `wb plan-status` and the other three pass whatever file names or plan paths their arguments
    hold.
  - An increment whose changed files hold a relaxed word no longer needs the owner to run its check.
- Bad:
  - The freed form is a command the gate no longer reads. It is safe only while each of the six verbs takes its arguments as its own
    options and values.
  - Two helpers receive a value that may now hold a relaxed word. A module that declares `approval` or provides `peer-review` with
    a helper that re-dispatched on its second argument would be handed the word. That is the module's pinned code, which the owner
    approved, as the earlier records accepted for `wb run`.
- Bad, still true:
  - Every other false refusal of a path that holds a word stays: `git diff workbench/install.py`, `sed -n` over it, and a test run or
    a commit whose path holds a run key's two words.
  - The last of these is for decision 3 of `2026-11-06-command-gate-and-prose-in-module-calls` and its own plan.
- Bad: the gate has one more form to keep in step with `rules` and `cli.py`. A security review is owed when it is built, because it
  touches a permission boundary and a parser of untrusted text. It runs only when the owner asks. On 2026-12-22 the owner agreed
  to run it on a copy before that increment is committed.

## Evidence

- **The probe.** Run on 2026-12-22 at commit `b5a6986`, with Python 3.15.0. A throwaway driver fed commands to the installed gate,
  `wb gate-command claude`, with this clone's rendered keys, and kept nothing.
  - Refused by the rule `names`:
    - `wb increment-check ... -- workbench/acknowledge.py tests/test_acknowledge.py`;
    - the same check with the path `packages/workbench/groundwork/tests/test_decision_accept_helper.py`.
  - Allowed: `wb check`.
- **The dependency.** By reading:
  - the dispatch: `workbench/cli.py`, `main`;
  - the helper calls: `workbench/incrementcheck.py` and `workbench/approvalcmd.py` (`region`, `increment_convergence`,
    `_plan_argument`);
  - the first-argument dispatch: the `code-work` and `review-engine` helpers.

  Done on 2026-12-22 at commit `89522e2`, by the author and twice by a reviewer agent: once in the plan's third review exchange,
  once in the review of this record. The reviewers found no exploit.
  - `verify.py` was searched for a subprocess, an import of package code and a launch. None was found.
  - `doctor.py` calls no `launch` and no `checks.` function.
- The rule itself is not built or tested.

## Related files and decisions

- `docs/specs/command-permissions.md`, "The command gate" and "Limits"; `workbench/command_gate.py`
- [2026-10-27-command-gate-command-position](2026-10-27-command-gate-command-position.md)
- [2026-10-27-command-gate-literal-arguments](2026-10-27-command-gate-literal-arguments.md)
- [2026-10-28-gate-reads-module-arguments](2026-10-28-gate-reads-module-arguments.md)
- [2026-11-02-command-gate-reads-gaps-and-data-positions](2026-11-02-command-gate-reads-gaps-and-data-positions.md)
- [2026-11-06-command-gate-and-prose-in-module-calls](2026-11-06-command-gate-and-prose-in-module-calls.md)
- `docs/plans/2026-12-22-command-gate-reads-a-path-and-an-agent-safe-call.md`
