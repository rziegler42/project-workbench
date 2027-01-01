# safe-git: a bounded config listing, strict lines, the limits describe names, and the signal race

Status: Completed
Created: 2026-12-31
Candidate: none (defects and gaps found by earlier security looks and reviews of safe-git and the secret scan)
Specs: safe-git

## Goal

Five small changes to the safe-git helper and the secret scan's tests, each with a test that shows it:

- the repository config listing that `repo_program_findings` reads is bounded, and a listing over the bound is a finding, so a
  commit refuses and the status line shows nothing, instead of reading a config of any size;
- `_lines` decodes strictly, so two different byte strings that are not UTF-8 can no longer give the same lines;
- `describe commit` names, in a new fact, the limits that made it leave the diff out;
- the secret scan's tests guard that a random key followed by a run of consecutive characters is still caught;
- a cancel signal that lands just after git starts no longer leaves git running, in `run` and `run_capped`.

## Scope

- **Increment A, the safe-git helper, in the first release:**
  - `repo_program_findings`: list the config with `run_capped` and a cap of 1 MiB (1,048,576 bytes); a listing cut at the cap is
    the finding `config:too-large`, which, like `config:unreadable`, makes a commit refuse (`repo_selects_program`), makes
    `push-check` refuse, and is not one the status line treats as safe. A nonzero exit is still `config:unreadable`.
    `run_capped` takes the same `env_extra` as `run`, so the listing reads no global or system config, as today.
  - `_lines`: decode with `"utf-8"` strictly. Every caller today passes only UTF-8 text (`_change_facts` sets the rest aside as
    binary), so a decode error there is a defect of the caller and raises.
  - `describe commit`: a new fact `diff_limits`, an array placed right after `diff`, that names the limits that made the
    helper leave the diff out: `file_size` (a path over the read cap, not read), `comparison_cost` (a file past `MAX_COST`),
    `time` (the time budget was spent) and `diff_size` (the diff past `MAX_DIFF`), each at most once, in that order; empty when
    the helper left nothing out. A diff that only the object cap left out has an empty `diff_limits` and is named in `omitted`.
  - `docs/specs/safe-git.md`: the `repo_selects_program` row names a config listing over its bound; the commit fact table gets
    the `diff_limits` row; the caps table names the 1 MiB bound of the config listing.
  - Tests in the safe-git tests: a config over the bound is `config:too-large`, and a commit refuses on it; `_lines` refuses
    bytes that are not UTF-8; `diff_limits` names each of the four limits, and is empty for a diff that is given.
- **Increment B, the secret scan's tests, in the first release:**
  - `packages/workbench/action-review/tests/test_actionreview_scan_shapes.py`, class `CharacterSet`: a guard test that a random
    key followed by a run of 4 or more consecutive characters is still caught, in a code, a test and a plan file.
- **Increment C, the safe-git runner, in a second release:**
  - `run` and `run_capped`: the three signals the advise command turns into a cancel (`SIGTERM`, `SIGHUP`, `SIGINT`) are blocked
    from just before git starts until the cleanup that stops git is in place, and git itself starts with them unblocked. `run`
    keeps git in the helper's process group, so a signal sent to the group still reaches it, and kills git on a timeout and on
    any exception; `run_capped` keeps git in its own session and kills its group, as today. The mask is read before the signals
    are blocked, and the blocking is inside the part that puts it back. The cleanup kills git first, with no Python call before
    the kill, and then blocks the three signals again until git is reaped. An error in the child before git starts is refused
    like a git that cannot start (these after the security review of 2026-12-31, on the owner's word).
  - A test that a cancel landing between the start of git and the cleanup leaves no git running, in each of the two functions;
    tests that `run` keeps git in the helper's session, that a cancel as the signals are blocked leaves the mask as it was, and
    that an error in the child is refused.
  - `docs/specs/safe-git.md`: the status line's paragraph on a cancelled run no longer says that a signal landing between starting
    git and its cleanup leaves git running; "How it runs git" says how each call is stopped, that the three signals are held while
    git starts, and that this holds because the helper runs in one thread (added on the owner's word of 2026-12-31).
- Both releases: the installed copies and the manifest the owner's upgrade writes, and the shipped approval files the release
  writes.

## Non-goals

- The action-review engine naming the limit in its reason: that reads `diff_limits` and is later work.
- The `diff` of `describe push`, which has its own bounds.
- Any other change to the runner, to the secret scan or to the describe contract.
- A choice the owner has not made: the old-git hardening and trusted git filters stay on the list.

## Assumptions and constraints

- A write under `packages/` locks the tools until the owner releases the approvals. The commit helper commits whole files, so
  the three safe-git changes of A are one increment: A and B are prepared in a scratch copy and applied in one pass, the owner
  releases once, and A and B are committed one after the other; C is prepared, applied and released after B is committed.
- The engine accepts a fact it does not know, so `diff_limits` needs no new contract number.
- Step 1 of C is an experiment: whether a blocked signal mask is inherited by git, and whether it can be unblocked in the child
  only. If no form works without a thread or a change to how git is found, C stops and is reported.
- The safe-git suite takes about 7 minutes; it is the verification of A and C because every helper command goes through the
  runner and the findings.

## Completion criteria

1. A config listing over 1 MiB is `config:too-large`, and a commit refuses on it.
2. `_lines` refuses bytes that are not UTF-8.
3. `describe commit` names in `diff_limits` each limit that left the diff out.
4. The guard test for a key followed by a character run passes.
5. A cancel between the start of git and its cleanup leaves no git running, in `run` and `run_capped`.
6. The tests named in each increment pass.

## Increments

### Increment A — A bounded config listing, strict lines, and the limits describe names

**Outcome:** the three safe-git helper changes of the Scope are in the package, released and installed.
**Dependencies:** none.
**Affected areas:** `packages/workbench/safe-git/helper/safe-git`, the safe-git tests, `docs/specs/safe-git.md`, `.workbench/`,
`workbench/shipped_approvals/packages/`.
**Steps:**
1. In a scratch copy, write the tests for the config bound, for `_lines` and for `diff_limits`, and see them fail.
2. Make the three changes, and see the tests pass.
3. Write the spec rows.
4. Apply A's and B's package files in one pass and the spec; the owner releases the approvals from the preview; run the upgrade
   from its preview at `ask`.
**Verification:** `python3 -B -m unittest discover -s packages/workbench/safe-git/tests -t packages/workbench/safe-git/tests -p 'test_safegit_*.py'`;
`python3 -B -m unittest discover -s packages/workbench/action-review/tests -t packages/workbench/action-review/tests -p 'test_actionreview_*.py'`,
because the engine parses the object `describe` prints; `wb verify packages/workbench`; `wb check`; `wb run code-work check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-31-safe-git-bounds-strict-lines-describe-limits-and-the-signal-race#A`.

### Increment B — A guard test for a key followed by a character run

**Outcome:** the secret scan's tests guard that such a token is caught.
**Dependencies:** A (the same release).
**Affected areas:** `packages/workbench/action-review/tests/test_actionreview_scan_shapes.py`.
**Steps:**
1. In the scratch copy, write the test and see it pass against the current scan (it guards behaviour that exists); then break
   the scan in the copy only, so that the test fails, and restore it.
2. It is applied with A in step 4 of A.
**Verification:** `python3 -B -m unittest discover -s packages/workbench/action-review/tests -t packages/workbench/action-review/tests -p 'test_actionreview_scan_shapes.py'`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-31-safe-git-bounds-strict-lines-describe-limits-and-the-signal-race#B`.

### Increment C — No git left running by a cancel that lands as it starts

**Outcome:** `run` and `run_capped` hold the three signals until the cleanup is in place; released and installed.
**Dependencies:** B.
**Affected areas:** `packages/workbench/safe-git/helper/safe-git`, `packages/workbench/safe-git/tests/test_safegit_git.py`,
`docs/specs/safe-git.md`, `.workbench/`, `workbench/shipped_approvals/packages/`.
**Steps:**
1. In a scratch copy, test whether a signal mask blocked around the start of git is inherited by git, and whether unblocking it
   in the child alone works; stop and report if neither does.
2. Write the tests, with a cancel made to land right after git starts, and see them fail.
3. Make the change in both functions, and see the tests pass.
4. Write the spec sentences.
5. Apply the package files in one pass; the owner releases the approvals from the preview; run the upgrade from its preview at
   `ask`.
**Verification:** `python3 -B -m unittest discover -s packages/workbench/safe-git/tests -t packages/workbench/safe-git/tests -p 'test_safegit_*.py'`;
`wb verify packages/workbench`; `wb check`; `wb run code-work check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-31-safe-git-bounds-strict-lines-describe-limits-and-the-signal-race#C`.

## Verification for the plan as a whole

Each increment's recorded verification stands unless a later one changed its inputs. C changes the helper again, so the safe-git
suite of A is rerun as C's own verification; B's test file is not touched by C. No wider run is named: the changes reach only the
safe-git helper and one test file of action-review, whose suite A runs.

## Risks and sensitive actions

- The package edits lock the tools until the owner releases the approvals; the owner runs that command, twice.
- The config bound, the strict decode and the signal handling are in the helper that makes every commit; a mistake there could
  refuse every commit or leave git running. The full safe-git suite is run after each.
- C changes how git is started for every helper command, a subprocess boundary: I will ask the owner whether to run a security
  review before C is committed.

## Review record

Increment A:

- The reviewer agent, two exchanges. Round 1 found nothing blocking, with four findings that do not block and one question.
  - Applied: `diff_size` was not named beside another limit, which is the same as the engine finding below.
  - Applied: the `repo_selects_program` row now says a listing that failed, timed out or could not start is `config:unreadable`.
  - Applied: the caps row now names the push check.
  - No change: the action-review approval goes with B, as the plan's assumptions say.
  - The question, whether `run_capped` can kill git between its closing output and its exit and so refuse a full listing, is older
    than this plan and has no evidence. It went to the owner's todo list.
  - Round 2, on the final files: no findings.
- The review engine (gpt-6.1-terra), 2 rounds of a bound of 3.
  - Round 1, R1-F1 (major), applied: the byte size of the diff was skipped when another limit had left it out. It is now measured
    every time, with a test.
  - Round 2: no findings, converged.

Increment B:

- The reviewer agent, two exchanges, nothing blocking.
  - Applied: the guard passed no kind, so it checked only that the line was caught. It now asks for `high_entropy`, the check that holds
    the character-set exemption.
  - Noted in the Result: B's affected areas leave out the approval records that its release writes.
  - Round 2, on the final file: no findings. It noted that the replaced tracked records are due for removal, which the close does.
- The review engine (gpt-6.1-terra), 2 rounds of a bound of 3. Neither round found anything. Round 2 ran on the final files and
  converged.

Increment C:

- The security-reviewer agent, three looks, asked for by the owner before the commit.
  - Look 1 found no Critical or High issue. There was one Medium and four Low findings.
    - Medium: `run` in its own session let a signal to the helper's process group leave git running. The owner chose to keep
      `run`'s git in the helper's group, and the plan was amended and approved again.
    - Low, applied: the blocking call could leave the signals blocked; a second cancel during cleanup could skip the kill; an
      error in the child came out as a traceback; the one-thread assumption is now stated in the spec.
  - Look 2 found that blocking before the kill still let a handler skip it. The fix is to kill first, with no Python call
    before the kill. Applied.
  - Look 3, on the final order, found nothing left.
- The reviewer agent, three exchanges, nothing blocking.
  - F1, applied: `run` could signal a process ID it had already reaped. The kill is now guarded by `returncode`, with a test.
  - F2, applied: a test renamed to what it checks.
  - F3, applied: the group test compares the process group as well as the session.
  - F4, in the Result: which tests guard behaviour that already existed.
  - F5, no change: the replaced approval records stay out of the commit.
  - Look 3: T1 is answered in the Result. T2, a clause the spec lacks, went to the owner's todo list: the engine had used its
    last round on the spec as it stands.
- The review engine (gpt-6.1-terra), 3 rounds of a bound of 3.
  - Round 1: no findings.
  - Round 2, R2-F1 (major), applied on the owner's word: after a full read, `run_capped` entered its cleanup with the signals
    unblocked, so a cancel could skip the kill. It now blocks them as the last step of the read, with a test. The part of the
    finding about a second cancel as a failed call's cleanup starts is a limit the owner accepted; it went to the todo list.
  - Round 3: no findings, converged.

## Deferred work

- The action-review engine naming the limit from `diff_limits` in its reason.
- The limits of the `describe push` diff.

## Result

Increment A:

- What was done.
  - The repository config listing goes through `run_capped`, bounded at 1 MiB (`MAX_CONFIG_LISTING`). A cut listing is the
    finding `config:too-large`. The global and system config are still not read.
  - `_lines` decodes strictly.
  - `describe commit` has the fact `diff_limits`. `diff_size` is measured in bytes as the object cap measures it, whatever else
    left the diff out.
  - The spec has four rows or paragraphs changed: the status-line limits, `repo_selects_program`, `diff_limits` and the caps row.
- A change of code the plan did not name: a config listing that times out or cannot start is now `config:unreadable` and refuses
  as `repo_selects_program`, where before it refused as `repository_unreadable`. Both refuse.
- Verification as run.
  - In a scratch copy, the new tests failed against the old helper (5 failures, 11 errors) and passed against the new one. The
    test for the byte size beside another limit failed against the first released helper and passes now.
  - On the tree after the first release and upgrade: the safe-git suite ran 750 tests, OK. The action-review suite ran 592
    tests, OK. `wb verify packages/workbench` and `wb check` found no problems, and `wb run code-work check` found no problems
    in 163 plans.
  - After the fix, the second release and upgrade: the safe-git `test_safegit_describe_*` files pass, and `wb verify` and
    `wb check` found no problems. The full safe-git suite was not rerun after the fix: it changed one condition in
    `_change_facts`, which only the describe tests reach.
- Two approval records from the first release were replaced by the second and are not committed.

Increment B:

- What was done: a guard test in `CharacterSet`. A random key followed by a run of 4, 10 or 26 consecutive characters still hits
  the entropy check in a code, a test and a plan file. The scan is unchanged.
- Verification as run.
  - The test passed against the current scan.
  - In a scratch copy, `_alphabet_runs` was loosened to judge only the last run. The guard then failed in all 12 subtests, and no
    other test in the file failed. The scan was restored.
  - On the tree after the release and upgrade, the scan-shapes file ran 11 tests, OK, and `wb check` found no problems. The
    action-review suite had run 592 tests, OK, before the kind was pinned. The kind changes only this test.
- B also carries the approval records its release wrote, which its affected areas leave out. The approval records of the first
  release for B were replaced and are not committed.

Increment C:

- What was done.
  - `run` and `run_capped` read the signal mask, then block `SIGTERM`, `SIGHUP` and `SIGINT` inside the part that puts the mask
    back. Git starts through a `preexec_fn` that unblocks them in the child.
  - The mask is released only once the cleanup is armed. The cleanup kills git first, with no Python call before the kill, and
    then blocks the signals until git is reaped.
  - `run` keeps git in the helper's process group and kills git only while it is not yet reaped. `run_capped` keeps its own
    session and kills the group. After a full read it blocks the signals before its cleanup; this was added on the owner's word
    after the engine's round 2, within the scope's "until the cleanup that stops git is in place".
  - An error in the child before exec is refused as a git that cannot start.
  - The spec has the new cancelled-run text and the "How it runs git" sentences.
- Verification as run.
  - Step 1, the experiment, on macOS (Python 3.15) and on ned (Linux, Python 3.14): a blocked mask passes to the child, the
    `preexec_fn` unblocks it there only, and a held signal is delivered on unblock.
  - Tests. `CancelAtStart` has 10 tests.
    - These failed against the helper before C: the two tests of a cancel right after git starts, the mask left as it was when a
      cancel lands as the signals are blocked, and the error in the child.
    - These guard behaviour that already existed: git starts with the signals unblocked and the caller keeps its mask; `run`
      keeps git in the helper's session and group; a timeout of `run` kills git.
    - These failed against an earlier version of C and pass now: no pid is signalled once git is reaped; the signals are held at
      the kill after a full read.
  - On ned, in a throwaway copy, the git-runner and status-line tests passed; the git-runner tests last ran there after the pid guard
    and before the hold at the end of a read.
  - On the tree after the last release and upgrade: the full safe-git suite ran 760 tests, OK; `wb verify packages/workbench` lists
    14 modules; `wb check` finds no problems.
- Limits left, all on the owner's todo list or in the spec:
  - The guarantee holds while the helper runs in one thread.
  - A second cancel that lands as a failed call's cleanup starts can still skip the kill. It is reached only by a handler that
    raises each time, such as repeated Ctrl-C in commit, describe or push-check. It was not seen in about 47,000 storm runs.
  - A `SIGKILL`, or a `SIGTERM` or `SIGHUP` sent to the helper alone with no handler, leaves git running, as before C.
  - The spec does not yet name the hold at the end of a full read.
- Four approval records from the earlier releases for C were replaced and are not committed.

The plan as a whole: A's verification is covered again by the full safe-git suite run after C, which touched the same helper. B's
still stands, because C changed nothing in action-review. Nothing else was rerun.
