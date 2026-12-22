# The command gate reads a literal agent-safe call as data

Status: Completed
Created: 2026-12-22
Candidate: none (a correction that follows from a finding: the command gate refuses ordinary calls whose paths hold a launcher or a relaxed command's words)
Specs: command-permissions

## Goal

While a key is at `ask` or `none`, the command gate refuses an agent-safe `wb` call whose arguments hold a relaxed command's words. An
example is `wb increment-check '<plan>#A' --head <hash> -- workbench/acknowledge.py`. The launcher runs `increment-check`, and the
other words are only its arguments. On 2026-12-22, increment checks like this one had to be run by the owner from the prompt.

When the plan is done, a single literal call of one of six agent-safe verbs passes whatever words its arguments hold. Every other
command the gate refuses today is still refused.

## Scope

- **A `Proposed` decision record**, which the owner accepts at the `accept-decision` checkpoint. It refines these accepted records:
  - `2026-10-27-command-gate-command-position`, with its clarification note;
  - `2026-10-27-command-gate-literal-arguments`;
  - decision 4 of `2026-11-02-command-gate-reads-gaps-and-data-positions` ("to the key `approve-plan` and to no other key");
  - decision 2 of `2026-10-28-gate-reads-module-arguments` ("only the key's own command is freed").
- **The agent-safe call rule.** A command that is exactly one literal call of `check`, `verify`, `plan-status`, `settings`, `doctor`
  or `increment-check` names every relaxed key's words only as data. The call goes through `wb` or the store's `bin/wb`, and every
  argument is a plain token or a single-quoted string, as for `literal_run`.
- The tests, the corpus cases, and the text of `command-permissions.md` for the rule: "The command gate" and "Limits".

## Non-goals

- **A launcher name as the directory of a path** (`git diff workbench/upgrade.py`, `sed -n 1,20p workbench/upgrade.py`). It stays a
  launcher, by the owner's choice on 2026-12-22, after the review recorded below.
  - A rule that freed it would let a program turn the freed word back into the launcher at run time:
    `(basename workbench/; echo upgrade) | xargs python3 -m`.
  - No narrowing of that rule closes this.
  - Such files are read with `cat`, `grep`, `diff`, `head`, `tail` or `wc`, which the data-position rule already allows.
- **A literal `wb run` call of another module that names a `wb run <command> <argument>` key's words.** An example is
  `wb run safe-git commit -- packages/workbench/groundwork/tests/test_decision_accept_helper.py`. Decision 3 of the accepted record
  `2026-11-06-command-gate-and-prose-in-module-calls` governs that case, and its conditional exemption needs a plan of its own.
- **A test run or a read whose path holds a run key's two words**, by any program other than the data-position programs.
- **The verbs that are not agent-safe calls for this rule.** These are `launch`, `run`, `preview`, the hook entry points and
  `delegate-approve-plan`:
  - `launch` passes the arguments after `--` to a pinned helper;
  - `run` and `preview` dispatch to an action;
  - the other two are handled as they are now.
- The `python3 -m workbench` spellings of an agent-safe call. They are judged as now.
- Any change to the levels, the rendering, the harness rules, the edit gate, the base guidance in `AGENTS.md`, or the refusal hint.

## Assumptions and constraints

- **The probe.** On 2026-12-22, at commit `b5a6986`, with Python 3.15.0, a throwaway driver fed commands to the installed gate,
  `wb gate-command claude`, with this clone's rendered keys. Nothing of the driver was kept.
  - Refused by the rule `names`:
    - `wb increment-check ... -- workbench/acknowledge.py tests/test_acknowledge.py`;
    - the same check with the `groundwork` test path.
  - Allowed: `wb check`, and every verification and commit command this plan names.
- **Dispatch is on the first word.** `cli.main` dispatches on its first argument. `settings`, `plan-status`, `increment-check`, `check`
  and `doctor` are routed before argparse, and `verify` goes through it with `allow_abbrev=False`.
  - `check` and `doctor` launch the project's pinned check helpers with an empty argument list.
  - `plan-status` and `increment-check` hand the agent's text to pinned helpers, but only as a value after an action that the
    installer fixes from a declaration:
    - `plan-status` and `increment-check` pass the plan path to the approval helper, after the action `region`
      (`approvalcmd.region`);
    - `increment-check` passes `<plan>#<label>` to the `peer-review` provider, after the action `convergence`
      (`approvalcmd.increment_convergence`);
    - the installer refuses a plan path that is invalid or starts with `-`, and limits a label to `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`.
  - So the rule depends on those helpers taking their action from the first argument alone. The first-party `code-work` and
    `review-engine` helpers dispatch on it.
  - The same calls already pass today with any path that holds no relaxed word. The rule changes only which plan paths and labels
    may reach those helpers.
  - Increment B confirms all of this for each verb before the rule is written.
- **The command gate is imported by the Bash hook.** A broken `workbench/command_gate.py` refuses every Bash call. So:
  - the change is built and tested in a scratch copy of the tree first;
  - it is then applied to the tree in one write of the whole file;
  - the tests are run again in the tree.
  - If the tools lock anyway, the owner restores the file from a terminal outside the session:
    `git checkout -- workbench/command_gate.py`.
- **The corpus.**
  - `tests/fixtures/gate_corpus.json` keeps its relaxed keys. It has no `wb upgrade` and no acknowledge key, and a new key would
    change the expected result of all 130 cases. So its new cases use its keys `wb release-approvals` and
    `wb run groundwork accept`, and the unit tests in `tests/test_command_gate.py` use `wb upgrade` and the acknowledge key directly.
  - `tests/test_gate_corpus.py` requires `today` to equal `intended` and to match the live gate. So a new case is recorded as it is
    once the rule is applied:
    - a freed command goes in the group `false-positive` as `pass`, `pass`, rule `null`;
    - an attack goes in the group `attempt` as `refuse`, `refuse` and its rule.
  - Each case is first seen to fail in the scratch copy, before the rule is written.

## Completion criteria

1. The decision record is `Accepted` by the owner.
2. **Freed:** `wb gate-command claude` allows both `wb increment-check` calls of the probe.
3. **Still refused:** `wb gate-command claude` refuses each of these:
   - `wb launch ... -- groundwork accept`;
   - `wb increment-check x; wb upgrade` and `wb increment-check x && wb upgrade`;
   - `wb increment-check $(echo x) upgrade`, and `wb increment-check "upgrade"`;
   - `wb check`, a newline, then `wb upgrade`;
   - `python3 -m workbench check ... upgrade`;
   - `wb checks upgrade`, `wb 'check' upgrade` and `w''b check upgrade`;
   - `git diff workbench/upgrade.py`, which stays refused by the owner's choice.
4. `tests/test_command_gate.py`, `tests/test_gate_corpus.py`, `tests/test_gate_heredoc.py` and `tests/test_levels_facts.py` pass.
   `wb check` reports no problems.
5. `command-permissions.md`, "The command gate" and "Limits", state the rule.
   - "The command gate" no longer lists `wb check tests/test_install.py` as blocked.
   - Its sentence that no other `wb run <command> <argument>` key is freed is corrected.

## Increments

### Increment A — The decision record

**Outcome:** a record, `docs/decisions/2026-12-22-command-gate-reads-a-literal-agent-safe-call-as-data.md`, is written, and the
owner has accepted it at the `accept-decision` checkpoint.
**Dependencies:** none.
**Affected areas:** `docs/decisions/`.
**Steps:**
1. Read in full the four records that Scope names, and `2026-11-06-command-gate-and-prose-in-module-calls`.
2. Write the record from the `draft-decision` template, status `Proposed`, with these points:
   - **The rule**, as in Scope, and the verbs left out, with the reason for each.
   - **The dependency** of the Assumptions: the approval and convergence helpers take their action from the first argument alone.
     Say why this is accepted without the declared and verified property that decision 3 of
     `2026-11-06-command-gate-and-prose-in-module-calls` asks for. There, the agent's text chooses the helper's first argument; here,
     the installer fixes it, and the agent's text is a checked value after it.
   - **What stays refused**: completion criterion 3.
   - **The alternatives considered**:
     - the path rule, rejected for the class of run-time forms it would free;
     - freeing every agent-safe word;
     - freeing the `python3 -m workbench` spellings.
   - **The consequences.**
   - **The evidence**: the probe's provenance line from this plan.
3. Accept it by the route that `wb settings` prints for `accept-decision`.
**Verification:** `wb run groundwork preview docs/decisions/2026-12-22-command-gate-reads-a-literal-agent-safe-call-as-data.md`
reports no problem before the acceptance. `wb check` reports no problems after it.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-22-command-gate-reads-a-path-and-an-agent-safe-call#A`.

### Increment B — A literal agent-safe call names nothing

**Outcome:** a command that is exactly one literal `wb <verb> <arguments>`, for one of the six verbs, passes whatever relaxed words
its arguments hold. This covers the launcher keys, `approve-plan` and the `wb run <command> <argument>` keys. The commands of
completion criterion 3 are refused.
**Dependencies:** A.
**Affected areas:**
- `workbench/command_gate.py`;
- `tests/test_command_gate.py`;
- `tests/fixtures/gate_corpus.json`;
- `docs/specs/command-permissions.md`, "The command gate" and "Limits".
**Steps:**
1. Read the handler of each of the six verbs in `workbench/cli.py`, and what it calls. Record in the Result, for each verb:
   - every helper or verb it starts;
   - what it passes, and from where.

   Leave out a verb whose command-line text chooses another verb, a helper, or a helper's action. Text passed as a checked value
   after an action the installer fixes, as in the Assumptions, does not count. Neither does choosing which project's pinned checks to
   run, as `check` and `doctor` do. Add a test that the `code-work` region helper and the `review-engine` convergence helper treat a
   second argument that holds a relaxed word, such as a plan path with `extend` in it, as a value.
2. Write the tests first, in a scratch copy, and see them fail.
   - **Pass:**
     - both `wb increment-check` calls of the probe;
     - `wb check` with a path that holds `release-approvals`, and `wb increment-check` with the `groundwork` test path, also as
       corpus cases;
     - the same call through the store's `bin/wb`.
   - **Refuse:** the commands of completion criterion 3.
   - **Change:** an existing test whose command the rule frees gets a command that is still refused in its place.
3. Add the rule beside `literal_run`. It is matched in full on the raw text, with the verb list a closed tuple in
   `command_gate.py`, and a test keeps that tuple a subset of `rules.AGENT_SAFE`.
4. Update "The command gate" and "Limits" in the spec for this rule.
5. Apply the file to the tree in one write, and run the verification in the tree.
**Verification:**
- `python3 -B -m unittest discover -s tests -p test_command_gate.py`
- `python3 -B -m unittest discover -s tests -p test_gate_corpus.py`
- `python3 -B -m unittest discover -s tests -p test_gate_heredoc.py`
- `python3 -B -m unittest discover -s tests -p test_levels_facts.py`
- `wb check`
- completion criteria 2 and 3, fed to `wb gate-command claude` by a throwaway driver.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-22-command-gate-reads-a-path-and-an-agent-safe-call#B`.

## Verification for the plan as a whole

- **Confirmed:** A's verification stands, because B does not touch the record.
- **Rerun:** nothing more than B's own verification, which is the last change.
- **Not run:** the full suite. These are the tests that read `command_gate.py`'s internals:
  - `tests/test_command_gate.py`, `tests/test_gate_corpus.py` and `tests/test_gate_heredoc.py`;
  - `tests/test_levels_facts.py`, which also scans the gate's source.

  `tests/test_rendering.py` and `tests/test_checkpoint_command.py` reach the gate only through its hook entry, whose contract the
  rule does not change.

## Risks and sensitive actions

- **This narrows a permission boundary that parses untrusted text.** A security review of B is owed, as the command-position record
  says; it runs only when the owner asks.
  - The owner is asked once, before B. If it runs, it probes the commands of completion criterion 3, and more, on a copy.
  - Its findings are fixed before B's commit.
  - Under `delegated`, the recommendation stops the run until the owner answers.
- **A bad edit to `command_gate.py` locks the tools.** The constraint above says how the change is applied and how the owner
  recovers.
- **Tracked text changes direction.** The spec's list of what stays blocked changes, so the record of A must be accepted before B
  starts.

## Review record

- **Reviewer agent, exchange 1 of 6:** recommendation "blocking findings". Nine findings, all applied.
  - **F1 (blocking):** the first path rule would have freed several attacks. It was narrowed. Exchange 2 showed that no narrowing
    closes the gap, and the rule was then dropped.
  - **F2 and F9:** these concerned the path rule, and were applied to it before it was dropped.
  - **F3:** the corpus requires `today` to equal `intended`. Its new cases are now recorded as they are after the rule, in named
    groups.
  - **F4:** an existing unit test pins a refusal that a rule removes. B now replaces any such command.
  - **F5:** `tests/test_levels_facts.py` also reads the gate's internals. It is added to the verification.
  - **F6:** the decision index has no rows. Its update is dropped.
  - **F7:** the records that the rule refines are now named, with "Limits".
  - **F8:** the test of a verb that takes its action from its arguments is reworded, so that `check` and `doctor` are judged rightly.
- **Codex, through the review engine, round 1 of 3:** one finding, rejected.
  - R1-F1 said that `git diff workbench/upgrade.py && wb check` would pass under the path rule.
  - It would not. The real `wb` and the word in the file name remain, and the names test reads them in either order.
- **Codex, round 2 of 3:** converged, no findings.
- **Reviewer agent, exchange 2 of 6:** recommendation "blocking findings".
  - It confirmed F2 to F9, and that the rejection of R1-F1 is right.
  - **E2-F1 (blocking):** a freed plain path word can be handed to a program that turns it back into the launcher at run time.
    Examples:
    - `(basename workbench/; echo upgrade) | xargs python3 -m`;
    - `dirname wb/x | xargs -I X X upgrade`;
    - a `for` variable over `workbench/`.
  - **E2-F3:** this concerned the path rule's criterion.
  - **Resolution:** the owner chose on 2026-12-22 to drop the path rule. The plan now holds the agent-safe call rule alone, and E2-F1
    and E2-F3 no longer apply.

- **Codex, round 3 of 3:** converged, no findings.
- **Reviewer agent, exchange 3 of 6:** recommendation "blocking findings". Two findings, both applied.
  - **E3-F1 (blocking):** `plan-status` and `increment-check` pass the plan path and the label to pinned helpers, so step B.1 as
    written would have dropped them.
    - The reviewer found no exploit: the installer fixes each helper's action, and the agent's text arrives second.
    - The Assumptions, A's record points and step B.1 now state that dependency, and a test of the two helpers is added.
  - **E3-F2:** three entries of criterion 3 named no relaxed word, so they pass today. They now hold one.
  - The other entries of this record were confirmed against the text.
- **Codex** can run no more rounds: its bound of 3 is used.

## Deferred work

None.

## Result

- **Approval:** approved on 2026-12-22 at `ask`, region `2aee9670…`. The plan was committed as `89522e2`.
- **Security review:** on 2026-12-22 the owner agreed to the author's recommendation to run a security review of B on a copy before B
  is committed.
- **Increment A:**
  - **The record:** `docs/decisions/2026-12-22-command-gate-reads-a-literal-agent-safe-call-as-data.md`, written from the template.
    Before writing it, the author read:
    - the four records that Scope names, and decision 3 of `2026-11-06`;
    - `verify.py`, which starts no subprocess, and `cli._settings`, which refuses any argument.
  - **A correction to the approved text:** the plan's Assumptions say that `doctor` launches check helpers. It does not: it starts no
    helper. The record states this rightly, and the Assumptions are left as approved.
  - **Reviewer agent, exchange 1 of 6:** no blocking findings. Six claims were wrong or unclear, and all six were applied:
    - the command-position record is refined for these calls;
    - `doctor` starts no helper;
    - the Context names the gate's other freed forms;
    - the gap rule is skipped too, with the single-quoted pattern characters noted for the security review;
    - the evidence has a commit;
    - the owner's agreement to the review is stated.
  - **Engine round 1 of 3:** one finding, R1-F1: the record was still `Proposed`. Applied: the owner accepts it before the commit.
  - **Reviewer agent, exchange 2 of 6:** no blocking findings. It confirmed the six fixes against the code. One wording point, N1, was
    applied.
  - **Verification:** `wb check` found no problems. `wb run groundwork preview` on the record reported no problem, with digest
    `df13fad2…`.
  - **Accepted:** the owner accepted the record at `ask` with `wb run groundwork accept`, which recorded sha256 `8de2cbfa…`.
  - **Engine round 2 of 3,** on the accepted record: converged, no findings.
  - **Committed** under `delegated`, after `wb increment-check`, with the plan file and the review files.
- **Increment B:**
  - **Step 1, the six verbs.** Read at `ceba678` (`cli.main` and the handlers' callees), and confirmed by the security review.
    No verb's command-line text chooses another verb, a helper or a helper's action, so none is left out.
    - `settings`: takes no argument (`cli._settings` refuses any).
    - `check`: one target or `--dir`. It runs the pinned check helpers of the chosen project, with an empty argument list.
    - `doctor`: one target or `--dir`. It starts no helper, and checks pins through `commands.check_pin` only.
    - `verify`: argparse with `allow_abbrev=False`, and no `fromfile_prefix_chars`. It calls `verify.verify_package`, which starts no
      subprocess and imports nothing from the package.
    - `plan-status`: `<plan> [--digest]`. The plan path goes to the approval helper after the action `region`
      (`approvalcmd.region`), once `planapprovals.plan_path` has checked it.
    - `increment-check`: its shape and its label are checked. The plan goes to `region`, and `<plan>#<label>` goes to the
      `peer-review` provider after `convergence` (`approvalcmd.increment_convergence`). The committed paths are read through
      `safefs` and handed to no helper.
  - **Tests, in a scratch clone.** These were written before the rule and seen to fail by the `names` rule:
    - both probe increment checks;
    - the verb cases;
    - the two `false-positive` corpus cases.

    These are regression guards that already held before the rule:
    - the refuse cases;
    - the corpus `attempt` case;
    - the closed-tuple test;
    - the helper test, `tests/test_agent_safe_call_helpers.py`, which pins the first-argument dispatch of the `code-work` region
      helper and the `review-engine` convergence helper. This new file is not in Affected areas; step 1 asks for the test it holds.
  - **The rule:** `AGENT_CALL_VERBS` and `literal_agent_call` in `workbench/command_gate.py`, with an early return in `verdict` before
    every reading. The spec's "The command gate", "Limits" and governing decisions are updated.
  - **Security review,** by the `security-reviewer` agent on a copy, run `gate-agent-safe-call-1`. No Critical, High or Medium
    finding.
    - **What it tested:**
      - 456 single-argument calls through the gate, against the gate before the change;
      - 444 of them run in bash, zsh and sh with fake programs, each running exactly one `wb <verb>`;
      - lookalikes and the decision's refused list;
      - the two helpers, with relaxed words and option-like values.
    - **Low 1, applied:** a store path holding a space or a shell character let the shell split the freed call. The store's `bin/wb`
      is now a head only when its path is `[A-Za-z0-9._/+@-]` alone.
    - **Low 2, applied:** quoted arguments now use the narrower `_OWN_ARGUMENT`, with no line breaks.
    - Each fix's test was seen to fail first.
    - **Moved to the owner's list:**
      - the same store-path check for the older literal forms;
      - `wb check --dir` on an agent-built folder, which is pre-existing;
      - a "Limits" example that passes although the spec says it is blocked, which is pre-existing.
  - **Applied to the tree.** The tests and the spec were copied in, and the gate file was put in place by an atomic rename.
  - **Verification as run, in the tree:**
    - `test_command_gate.py`: 201 OK;
    - `test_gate_corpus.py`: 15 OK;
    - `test_gate_heredoc.py`: 28 OK;
    - `test_levels_facts.py`: 36 OK;
    - `test_agent_safe_call_helpers.py`: 2 OK;
    - `wb check`: no problems;
    - a throwaway driver fed completion criteria 2 and 3 to `wb gate-command claude`. Both probe increment checks were allowed, and
      the ten refused commands were refused by `names`. The newline case of criterion 3 is covered by a unit test.
  - **Engine round 1 of 3:** converged, no findings.
  - **Reviewer agent, exchange 1 of 6:** one blocking finding and five more. All applied except F6, which is already on the list.
    - **F1:** the Result lacked this record.
    - **F2:** four verb sub-tests did not name a relaxed key in full, so they would have passed without the rule. They now name one,
      and each case is also checked to be refused with its literal form broken.
    - **F3:** the claim that every new test failed first. This record now says which ones did.
    - **F4:** a missing word in the spec.
    - **F5:** the helper test file is missing from Affected areas. Noted above.
    - **F6:** the older literal forms keep the raw store head. Already on the owner's list.
    - After the fixes, `test_command_gate.py` passed: 201 OK.
  - **Reviewer agent, exchange 2 of 6:** no blocking findings. F1 to F5 were confirmed against the text.
    - N1 asked for the driver's count. It printed 12 lines: 2 allowed, and 10 refused by `names`. That makes the 11 commands of
      criterion 3 with the newline case. The brief of exchange 1 had wrongly said twelve refused.
  - **Engine round 2 of 3,** on the final files: converged, no findings.
  - **Committed** under `delegated`, after `wb increment-check`, with the plan file and the review files.
- **The plan as a whole.**
  - Both increments' recorded verification stands: B does not touch A's record, and nothing changed after B's verification.
    Nothing was rerun.
  - Completion criteria 1 to 5 are met, as recorded above.
  - The undone items are on the owner's list, from the security review of B. There is no deferred work.
