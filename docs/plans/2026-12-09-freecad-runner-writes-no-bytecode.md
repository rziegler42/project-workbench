# The FreeCAD example runner writes no bytecode files

Status: Proposed
Created: 2026-12-09
Candidate: none (a correction that follows from a finding: the runner left a cache folder under `packages/` on 2026-12-09)
Specs: module-contract

## Goal

Running `run_examples.py` on the module's own skills folder leaves the repository as it found it. When the plan is done, the
processes the runner starts are told not to write bytecode files (the environment variable, and for the code the runner
execs, `sys.dont_write_bytecode`), so a block that imports a script from its skill
folder (today `freecad-reverse-engineering/scripts/mesh_report.py`) leaves no `__pycache__` folder under `packages/`.

The finding. On 2026-12-09 the runner was run over the in-place skills folder (plan `2026-12-08-freecad-26-refresh`, increment
J). FreeCAD imported the bundled `mesh_report.py` and wrote `scripts/__pycache__` next to it. That changed the package tree, so
the tree no longer matched its release and every agent tool was refused until the owner deleted the folder. The runner's own
`python3 -B` does not reach the FreeCAD process it starts, which reads its settings from the environment it is given; the
runner passes none (`run(..., env=None)`), so the child inherits the caller's.

## Scope

- `packages/workbench/freecad/tests/run_examples.py`: `run()` builds the environment of every process it starts (the two
  FreeCAD calls and the two `git` calls; git writes no bytecode and is covered only because there is one start point), and the
  prefix the runner puts before a block's code sets `sys.dont_write_bytecode`.
- `packages/workbench/freecad/tests/test_freecad_module.py`: tests of both.
- Its docstring, the sentence that says a block runs with the user's environment.
- The release records the owner's release writes: two new folders under `workbench/shipped_approvals/packages/<hash>/`, each
  holding one `approval.json` (the package and the freecad module), and the removal of the two folders of the previous release,
  `a4629f4c6050c6c0566d8632115686c5701401f4e78fc249bd1fef995ecd5fab` and
  `ce9530fc8faee0d0891b8dd5ea8ef9a97b25a8475bb6a609cc1421cf3ecf0991`, as whole folders and only on the owner's word (the
  release itself prints "remove it by hand" for every record it does not write, and this project's earlier increments removed
  the previous release's two folders each time; if the owner declines, the commit holds the two new records only). Older stale
  records are left.

## Non-goals

- Changing which blocks run, how they are marked, or any skill text.
- Making the runner copy the skills to a scratch folder; one environment variable is enough for the finding.
- Cleaning other files a block could write into the skill folder; no block does.
- The four failing tests of the repository's root suite, and the other items on the owner's todo list.

## Assumptions and constraints

- FreeCAD 26.3 embeds Python 3.13, which honours `PYTHONDONTWRITEBYTECODE` in the environment (to be shown by the probe in
  step 1, not assumed).
- The package tree gate: any in-place edit under `packages/` locks every agent tool until the owner releases the approvals,
  so the two files are changed in a scratch copy and copied in with one command, then the owner runs `wb preview
  release-approvals` and `wb release-approvals --digest <digest>`.
- The runner must not be run against the in-place skills folder while this plan is being carried out; it runs on a scratch copy.
- The work is on the branch `freecad-26-refresh`; nothing is pushed.

## Completion criteria

1. After a run of the runner over `freecad-reverse-engineering` on a fresh scratch copy of the skills (made with no
   `__pycache__` in it), none exists in the copy, where before the change one does.
2. The module's tests pass in place, including the new one.
3. `wb check`, `wb run code-work check` and `git diff --check` report no problems.

## Increments

### Increment A — Tell the processes the runner starts to write no bytecode

**Outcome:** every process the runner starts gets an environment with `PYTHONDONTWRITEBYTECODE=1` (forced, even if the caller
set it to something else) and the exec'd block runs with `sys.dont_write_bytecode` true, and tests say so.
**Dependencies:** none.
**Affected areas:** `packages/workbench/freecad/tests/run_examples.py`; `packages/workbench/freecad/tests/test_freecad_module.py`;
the four approval record paths of the Scope (two added, two removed); the plan's own Result.
**Steps:**
1. Make a fresh scratch copy of the skills (no `__pycache__` in it). With `env -u PYTHONDONTWRITEBYTECODE`, run the
   runner on `freecad-reverse-engineering` and see a `__pycache__` appear in `scripts/` (the before); note which block wrote
   it. On a second fresh copy run it with the variable set in the caller and see none (the probe that FreeCAD 26.3 honours
   it).
2. Test first. (a) Patch `subprocess.Popen` and call `run_examples.run` with `env=None`: the environment given holds
   `PYTHONDONTWRITEBYTECODE` equal to `1` and keeps a marker variable set with `mock.patch.dict(os.environ, ...)`; with the
   caller's value set to `0` it is still `1`; and the environment of a call that passes its own `env` also has it. (b) Patch
   `run` with a recorder (it takes `env` positionally or by keyword and returns `(0, "")`), call `run_block`, and assert that
   the `-c` text it was given sets `sys.dont_write_bytecode`. See both fail.
3. In `run()` build the environment from the given one, or the caller's, with the variable set to `1`; add the
   `sys.dont_write_bytecode` statement to the confine prefix in `run_block`; amend the docstring sentence about the user's
   environment.
4. Repeat step 1's first run with the changed runner on a fresh scratch copy that has no `__pycache__`; see none.
5. Ask the `reviewer` agent to review the two files. Record the result and review in the plan.
6. Copy in with one command; ask the owner for `wb preview release-approvals` and `wb release-approvals --digest <digest>`.
   Read the new records and the preview of the removals (`wb run safe-git remove --recursive -- <the two folders>`), show
   them to the owner, and wait for the owner's word before deleting.
**Verification:** the module's tests (`env PYTHONPATH=. python3 -B -W error -m unittest discover -s packages/workbench/freecad/tests -t packages/workbench/freecad/tests`),
the before and after runs of step 1 and step 4 on scratch copies, `wb check`, `wb run code-work check` and `git diff --check`.
No wider run: the change touches only the runner's environment, and the runner's own tests are in that root.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-09-freecad-runner-writes-no-bytecode#A`, holding exactly:
the two changed files, the plan, the two new approval records and the two removed ones. `git status` before the commit shows
no other path of this plan.

## Verification for the plan as a whole

One increment, so the plan's verification is the increment's. The runner's recorded output for all twenty skills (plan
`2026-12-08-freecad-26-refresh`, J) stands: no block or skill changes, and the runner's result for a block does not depend on
bytecode. It is not rerun.

## Risks and sensitive actions

- The runner starts FreeCAD processes with the owner's rights; that is unchanged. Step 1's runs start FreeCAD on a scratch copy
  and run only at the owner's word to start the increment.
- A copy into `packages/` locks the agent's tools until the owner releases the approvals; the release is the owner's act.
- If a skill's block does need bytecode to be written (none does), it would fail; the step 4 run shows it for the one skill that
  imports a file, and the module's tests cover the rest.

## Review record

Reviewed 2026-12-09 in two steps; both stand as advice, not approval.

- The `reviewer` agent (read-only), one round, no blocking findings. Applied: the environment is built once in `run()` so all
  four process starts are covered and git is named; a second guard, `sys.dont_write_bytecode` in the prefix the runner puts
  before a block; the test's shape (patch `Popen` for `run`, a recorder for `run_block`, a marker variable, a caller value of
  `0` forced to `1`); the before run is made with the variable unset on a fresh copy and notes which block wrote the cache;
  the docstring sentence to amend is named.
- The review engine with Codex (`ask-codex`), 3 rounds of 3, converged in round 3 with no findings. Round 1, one major
  finding, applied: the release writes tracked approval records, so the Scope, Affected areas, step order and Evidence now
  name the two new records and the two older folders. Round 2, one major finding, rejected: it said earlier release records
  must be kept; the text it relies on belongs to `wb approve`, the release command itself tells the owner to remove stale
  records by hand, and earlier increments removed them on the owner's word. The plan now says the removal is the owner's
  choice and, if declined, the commit holds the two new records only.

## Deferred work

None.

## Result

Empty until work starts.
