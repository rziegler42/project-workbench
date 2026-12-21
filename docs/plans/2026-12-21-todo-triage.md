# Build the todo triage

Status: In Progress
Created: 2026-12-21
Candidate: none (an extension of the built `todo` command that the owner asked for on 2026-12-21, designed in `todo-triage.md`)
Specs: todo-triage, todo-list, groundwork, code-work, command-permissions

## Goal

Build the design `todo-triage.md`, which the owner approved on 2026-12-21: an item records what it is about and when it was added;
`list --about` finds the items about one thing; `review` groups the items and puts first those the project's history suggests are
stale; `confirm` keeps an item out of the way for a while; a batch drop removes the items the owner names; and a skill and two clauses
put these to use in a triage and when a plan is drafted or closed. When the plan is done, the specs say what was built.

## Scope

- The `todo` helper of `groundwork` (`packages/workbench/groundwork/helper/todo`), its tests and its declaration.
- A new `groundwork` skill, `triage-todo`, and the `groundwork` policy block.
- The `run-increment` and `draft-plan` skills of `code-work`, for the two clauses.
- The specs `todo-triage.md`, `todo-list.md`, `groundwork.md`, `code-work.md` and `command-permissions.md`.

## Non-goals

- Anything the design marks out of scope: a done state, dropping by score, judgment in the helper, a shared list, a change to the capture
  rules or to how roadmaps mark a dropped candidate.
- The second form of the batch drop (an owner-run argument at `ask`). The design leaves it open and recommends the first; this plan builds
  the first. The owner may ask for the second later.
- Rewriting the existing items. They are read as they are.
- Upgrading the other projects. That is the owner's, after this plan.

## Assumptions and constraints

- The owner approved the design with the batch drop run by the agent once the owner names the items (the recommended form). If the
  owner chooses otherwise before increment C, the plan stops for a new approval.
- A write under `packages/` locks the edit and shell tools until the owner releases the shipped approvals (`wb preview release-approvals`
  and `wb release-approvals --digest <digest>`). Each increment is prepared in a scratch clone and copied in in one pass, then waits for the
  owner's release before its verification can run.
- The helper's git calls use the environment of `safe-git`'s `git_environment`, copied into the helper, not imported (`todo-triage.md`,
  "Reading the project safely").
- The decision `2026-10-19-tracked-pointer-rule`: nothing tracked cites an item.

## Completion criteria

1. Every acceptance criterion of `todo-triage.md` (1 to 13) is met by a test, or, for 13, by a run of `review` on this project's list whose
   share of grouped items is recorded in the Result.
2. The existing todo tests pass unchanged, other than the bound of an item rising to 6 KiB.
3. `todo-list.md`, `groundwork.md`, `code-work.md` and `command-permissions.md` say what was built, and `todo-triage.md` has an "As built"
   section and the status `Current`.

## Increments

### Increment A — What an item records, and `list --about`

**Outcome:** `add` takes `--about` (up to 8, each normalized and checked) and writes `anchor`; the reader accepts `about`, `anchor` and
`confirmed` and the 6 KiB bound; an item with no `about` infers one from its `source`; `list --about <reference>` and `list --unlinked`
filter. The helper has one hardened git runner, used here to read `HEAD` and to test whether a document is tracked.
**Dependencies:** none.
**Affected areas:** `packages/workbench/groundwork/helper/todo`; new test file `packages/workbench/groundwork/tests/test_todo_about.py`;
`packages/workbench/groundwork/tests/test_todo_add.py` and `test_todo_read.py` where the bound appears.
**Steps:**
1. Write the tests first: each spelling of a plan, spec and decision reference; the refusals of acceptance criterion 1; an `anchor` from a
   test repository and none outside one; the inference of criterion 2; the filters of criterion 3; the credential scan of an `about`; a
   fake `git` that records its arguments and environment, for the runner.
2. Add the git runner: the environment of `safe-git`'s `git_environment` (no inherited `GIT_*`, a trusted `PATH`, the variables and the
   `GIT_CONFIG_*` settings the design lists), fixed arguments, no shell, `--` before paths.
3. Add the fields, the bound, the normalization, the checks, the inference and the two filters.
4. Run the tests and see them pass.
**Verification:** `python3 -B -W error -m unittest discover -s packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p 'test_todo_*.py'`; `wb run code-work check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-21-todo-triage#A`.

### Increment B — The `review` report

**Outcome:** `review`, `review --group <reference>` and `review --touched-by plan:<stem>` print the report the design describes: the
states of each kind read as one word from a fixed set, one walk of at most 2,000 commits, later work per item from its start, shared files
left out, the order of the four rules, the caps, and the no-repository case. The declaration gains the argument `review`.
**Dependencies:** A.
**Affected areas:** `packages/workbench/groundwork/helper/todo`; `packages/workbench/groundwork/module.json`; new test file
`packages/workbench/groundwork/tests/test_todo_review.py`.
**Steps:**
1. Write the tests first, in throwaway repositories made by the test: acceptance criteria 4 to 8 and 11, with the walk bound set low through
   a test-only constant where criterion 5 needs it.
2. Build the document readers, the walk, the signals, the order and the output.
3. Add `review` to the declaration's arguments.
4. Run the tests and see them pass.
**Verification:** `python3 -B -W error -m unittest discover -s packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p 'test_todo_*.py'`; `python3 -B -m unittest discover -s packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p 'test_groundwork_module.py'` because `module.json` changed; `wb verify packages/workbench`; `wb run code-work check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-21-todo-triage#B`.

### Increment C — `confirm` and the batch drop

**Outcome:** `confirm <id>...` writes the `confirmed` line by a checked rename; `drop --preview <id>...` prints the set and a digest, and
`drop <id>... --digest <digest>` drops exactly that set or refuses the whole batch; one `drop <id>` is unchanged. The declaration gains
the argument `confirm`.
**Dependencies:** A.
**Affected areas:** `packages/workbench/groundwork/helper/todo`; `packages/workbench/groundwork/module.json`;
`packages/workbench/groundwork/tests/test_todo_drop.py`; new test file `packages/workbench/groundwork/tests/test_todo_confirm.py`.
**Steps:**
1. Write the tests first: acceptance criteria 9 and 10, the 20-ID cap, and the existing single-drop behaviour.
2. Build `confirm` and the batch drop.
3. Add `confirm` to the declaration's arguments.
4. Run the tests and see them pass.
**Verification:** `python3 -B -W error -m unittest discover -s packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p 'test_todo_*.py'`; `python3 -B -m unittest discover -s packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p 'test_groundwork_module.py'`; `wb verify packages/workbench`; `wb run code-work check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-21-todo-triage#C`.

### Increment D — The skill, the clauses and the specs

**Outcome:** the `triage-todo` skill exists; the `groundwork` policy block names `review`, `confirm` and the batch drop; the `run-increment`
plan-close clause runs `review --touched-by` and the `draft-plan` skill runs `list --about`, each "where a module provides `todo`"; the
five specs say what was built.
**Dependencies:** B, C.
**Affected areas:** new `packages/workbench/groundwork/harness/neutral/skills/triage-todo/SKILL.md`; `packages/workbench/groundwork/module.json`
if a skill is declared there; `packages/workbench/groundwork/files/blocks/policy.md`;
`packages/workbench/code-work/harness/neutral/skills/run-increment/SKILL.md`; `packages/workbench/code-work/harness/neutral/skills/draft-plan/SKILL.md`;
`packages/workbench/groundwork/tests/test_todo_guidance.py`; `docs/specs/todo-triage.md`, `docs/specs/todo-list.md`, `docs/specs/groundwork.md`,
`docs/specs/code-work.md`, `docs/specs/command-permissions.md`.
**Steps:**
1. Extend the guidance tests first: the skill's rules, the policy block's size bound, and that neither clause names the other module.
2. Write the skill, the policy text and the two clauses.
3. Write "As built" in `todo-triage.md` and set it `Current`; update the other four specs as the design's "Changes to other
   specifications" says.
4. Run `review` on this project's list and record the share of grouped items (acceptance criterion 13).
**Verification:** `python3 -B -W error -m unittest discover -s packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests`; `python3 -B -m unittest discover -s packages/workbench/code-work/tests -t packages/workbench/code-work/tests`; `wb verify packages/workbench`; `wb run code-work check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-21-todo-triage#D`.

## Verification for the plan as a whole

Each increment's recorded verification stands unless a later increment changed its inputs. B, C and D change the helper and the
declaration after A, so the whole groundwork test folder, which D runs, is the rerun for A to C. No repository-wide suite: the installer
and the other modules are not changed. The risk that would call for one is a change to how the installer reads a declaration's arguments,
which this plan does not make.

## Risks and sensitive actions

- The helper starts reading tracked files and running `git`, from values that an item file holds. This is the surface the policy names
  for a security review; the owner decides whether one runs, and when. The rules of "Reading the project safely" are built and tested in
  A and B.
- Each increment writes under `packages/`, which locks the tools until the owner releases the shipped approvals.
- `drop` gains a form that removes up to 20 items at once. The items are untracked; each is printed and logged, so a mistaken drop can be
  added again from that text.

## Review record

### Increment A

- **Reviewer agent** (read-only), three exchanges of the cap of 6. Round 1: one blocking finding (free text inferred as a plan outside a
  repository) and four others; applied: no inference without a repository, the capped output reader, the docstring; not applied: an
  early commit lookup that B uses (kept so the git code is in one place). Round 2: one blocking finding (a blocking write to git's input
  that the deadline could not stop) and four others; applied: a non-blocking input pipe with a test, a fixture between the old and the
  new bound, references past the eighth counted as unused; rejected: a reference to an untracked target staying out of `list` filtering
  (the engine's finding R1-F2, below, asked for that; B's `review` shows it as `missing`), and a docstring that describes the check B
  uses. Round 3: no blocking finding; one cosmetic point (a local name shadowing an unused function) left as it is.
- **Review engine**, Codex `gpt-5.6-terra` at medium, three rounds of the bound of 3, converged. Round 1: R1-F1 linked worktrees, R1-F2
  recorded references to untracked targets, R1-F3 inference without a repository, R1-F4 a trailing slash in a path; all applied with
  tests. Round 2: no findings. Round 3: one minor point, the early commit lookup, as above.
- Left for the owner: nothing.

### Increment B

- **Reviewer agent** (read-only), four exchanges of the cap of 6. Round 1: findings F1 to F8; applied: a status superseded in part read
  in both forms, the successor name read in ASCII and only when tracked, an unplaced start makes the item's start unknown, an item grouped
  under every reference, the wording for a plan with no commits, NUL-framed walk records checked against `rev-list`, a docstring; kept as
  built: "at least" for a start given as a date before a cut walk. Round 2: one blocking finding, N1 (an anchor older than a cut walk read
  as off HEAD, so a confirmed group could not go last and a deleted path read `unknown`), and three others; N1 and the reasons printed for
  `unknown` applied, the comment on the git environment corrected; the stricter reading rules and the cleaned output of `list`, `show` and
  `drop` go to "As built" in D. Round 3: no blocking finding; four small points (a reason when git gives no answer, stale comments, one
  git call per old anchor, the estimate with merges) left for later, the last to "As built". Round 4, on the `--touched-by` change: no
  blocking finding; an out-of-date docstring and an untested path that shares the same code, left for later.
- **Review engine**, Codex `gpt-5.6-terra`, four rounds of the bound of 3 extended by one on the owner's confirmation, converged. Round 1:
  R1-F1 a status superseded in part, R1-F2 grouping by every reference; both applied. Round 2: R2-F1 a path anchor older than the walk;
  applied with the reviewer's N1. Round 3: R3-F1 `review --touched-by` listing an item whose start is unknown as touched; applied, such
  items are listed apart. Round 4: no findings.
- **Security review** with experiments, on the owner's request (git 2.54, Python 3.9): no Critical, High or Medium finding. Six Low
  findings, all fixed on the owner's word, each with a test that failed first: a partial clone filter counted as a promisor, the deadline
  checked in the Python loops, a failed `ls-files` read as `unknown`, commit dates out of order read as `unknown`, NUL record framing,
  item text printed through the display cleaner. Tested and sound: lazy fetch blocked, configuration canaries, the environment stripped,
  no planted git used, forged records failing closed, the deadlines and caps on git, no write outside the todo folder.
- Left for the owner: nothing.

### Increment C

- **Reviewer agent** (read-only, a new one for C), four exchanges of the cap of 6, no blocking finding in any round. Round 1: F1 a batch
  dropped in part with exit 0, F2 later items removed after a failed log write, F3 the exit-code docstring; all applied. F4 the extra test
  file, F5 `drop --preview` alone now a usage error, F6 a date-only `confirmed` where the helper declines to read history; recorded here
  and for "As built". Round 2: G1 a put-back over a name that came back, G2 a short log write leaving lines, G3 an interrupted batch
  leaving hidden items; all applied; G4 a checked-then-used random hidden name, negligible, not changed. Round 3: H1 a cut-back removing
  another drop's line, H2 a half put-back's message, H3 the leftover note's advice, H4 items an interruption could not put back left
  unnamed, H5 a dead test patch; all applied. Round 4: J1 an interrupted write cutting another drop's line, closed by the last fix; J2 the
  leftover advice misleading after a reused title or for a second link, J3 a second interruption's message; left for later.
- **Review engine**, Codex `gpt-5.6-terra`, four rounds of the bound of 3 extended by one on the owner's confirmation, not converged.
  Round 1: R1-F1 IDs `--preview` and `--digest` no longer droppable, rejected (`add` cannot make an ID that starts with a dash); R1-F2 a
  batch not all-or-nothing, applied (items staged under hidden names, checked, logged in one write, then removed); R1-F3 the window between
  `confirm`'s check and its rename, rejected (a known limit the design accepts). Round 2: R2-F1 a short log write and a failed removal
  after the log, applied (the log cut back; after a whole log write the batch is done and a leftover is reported). Round 3: R3-F1 a staged
  item changed after staging, applied (every staged item checked again before the log write); R3-F2 a cut-back removing another drop's
  line, applied (cut only when the size shows no other writer). Round 4: R4-F1 the same on an interrupted write, applied after the round
  (an interrupted write is never cut back). At the extended bound the owner chose to fix R4-F1 and give the verdict on C without a fifth
  round.
- Left for the owner: the verdict on C, since the engine did not converge.

### Increment D

- **Reviewer agent** (read-only, a new one for D), two exchanges of the cap of 6, no blocking finding. Round 1: F1, a security finding:
  item text could reach a shell command line, since a `path:` reference and a hand-made file name could hold shell characters and the
  skill has the agent paste references and IDs into commands. The run stopped and the owner chose the fix: the helper accepts a `path:`
  reference only of `[A-Za-z0-9._/-]`, reads an item whose `about` holds another character as unreadable, and offers as an ID only names
  of `[A-Za-z0-9._-]`; the skill and the policy block say to stop rather than run a command holding another character. Also applied: F4
  tighter guidance tests, F5 a cited rule that did not exist and the drop of an item taken into a plan moved to the plan's approval (the
  owner's choice), F6 the plan-close wording, F7 missing "As built" facts, F8 a plan with `Candidate: none`, F9 a test name; F2 and F3
  are recorded in the Result. Round 2: the character checks cover every reference form and ID path, and a refused item's text reaches no
  output; N1 a hand-made ID that starts with a dash cannot be dropped, N2 nothing later drops an item taken into a plan once it is
  approved, both left for later; N3 recorded in the Result; N4 no exposure.
- **Review engine**, Codex `gpt-5.6-terra`, two rounds of the bound of 3, converged. Round 1: R1-F1 the draft-plan clause with
  `Candidate: none`; applied. Round 2: R2-F1 a stale provenance line in `todo-list.md`, minor; rejected for now, since fixing a reviewed
  file after convergence needs another round, and left for later.
- Left for the owner: nothing.

## Deferred work

- The second form of the batch drop, if the owner wants it.
- The upgrade of the other projects to the new helper.

## Result

### Increment A (done)

- Built in a scratch clone and copied in: `add --about` (up to 8, one form each, documents tracked, candidates a heading, the `path:`
  rules), `anchor` from `HEAD`, the fields `about`, `anchor` and `confirmed` read with the 6 KiB bound, inference from `source` only
  in a readable repository, `list --about` and `list --unlinked`. One git runner with `safe-git`'s environment copied in, a capped
  output reader with a deadline, a non-blocking input pipe. A linked worktree counts as a repository.
- Verification as run, after the owner released the shipped approvals: `python3 -B -W error -m unittest discover -s
  packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p 'test_todo_*.py'`: `Ran 171 tests`, `OK`;
  `wb run code-work check`: no problems (142 plans). The new tests failed before the code was written.
- Not run: Python 3.9 and Linux for this state (the non-blocking write is the part that differs on Linux); the whole groundwork folder,
  which increment D runs.
- Noticed and not fixed, added to the owner's todo list: a timing race in an existing groundwork module test, and an existing drop test
  that fails now and then.
- The release records the owner wrote while A was copied in are not part of A's commit; they are handled at the end of the plan.

### Increment B (done)

- Built in a scratch clone and copied in: `review`, `review --group` and `review --touched-by` with the fixed state words, one walk of at
  most 2,000 commits, later work from each item's start, shared files left out, the four order rules and the caps; `review` added to the
  declaration. Each hash an item records is placed as in the walk, older than a cut walk (one fixed `git merge-base --is-ancestor`), or
  off HEAD. The git runner adds to `safe-git`'s environment `GIT_ALLOW_PROTOCOL=/`, refuses git below 2.31 and a partial clone, bounds the
  whole run to 120 seconds, and the walk is NUL-framed and checked against `rev-list`.
- Deviations from the plan's affected areas: B also changes `tests/test_todo_add.py` and `tests/test_todo_about.py` (the expected git
  environment). Item text in `list`, `show` and `drop` now goes through the display cleaner as well.
- Verification as run in the project, after the owner released the shipped approvals: `python3 -B -W error -m unittest discover -s
  packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p 'test_todo_*.py'`: `Ran 246 tests`, `OK`;
  `python3 -B -m unittest discover -s packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p
  'test_groundwork_module.py'`: `Ran 52 tests`, `OK`; `wb verify packages/workbench`: no mismatch; `wb run code-work check`: no problems
  (142 plans). The new tests failed before the code was written.
- Not run: Python 3.9 and Linux at this state (the security review's experiments and the build at C ran the todo tests on Python 3.9);
  the whole groundwork folder, which D runs.
- Known limit: a document is read up to 64 KiB, and `docs/roadmaps/workbench-v1.md` is larger, so a candidate past that point reads as
  `missing`. Small review points left for later were added to the owner's todo list.

### Increment C (done)

- Committed on the owner's verdict, since the engine did not converge within its extended bound.
- Built in the scratch clone and copied in: `confirm <id>...` (up to 20) writes `confirmed: <date> <commit>` by a checked rename, the
  date alone where there is no readable history; `drop --preview <id>...` prints the set and a digest, and `drop <id>... --digest <digest>`
  drops exactly that set or refuses the whole batch. A batch stages every item under a hidden `.dropping-<hex>` name, checks each again
  just before one log write, and only then removes them; any failure before the log is whole puts every item back without replacing a
  name that came back, and cuts the log back only when the bytes written are known and no other writer appended. `list` and `review`
  report hidden files an interrupted batch left. `confirm` added to the declaration; one `drop <id>` unchanged.
- Deviations from the plan's affected areas: C also changes `tests/test_todo_add.py` (the expected argument list). `drop --preview` or
  `drop --digest` given alone is now a usage error (exit 2) where it was read as an ID that does not exist (exit 1).
- Known limits: drops are not serialized by a lock, so a log check and cut can race another drop; an interrupted log write is never cut
  back and may leave a partial line; the window between `confirm`'s check and its rename stays, as the design says.
- Verification as run in the project, after the owner released the shipped approvals: `python3 -B -W error -m unittest discover -s
  packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p 'test_todo_*.py'`: `Ran 285 tests`, `OK`;
  `python3 -B -m unittest discover -s packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p
  'test_groundwork_module.py'`: `Ran 52 tests`, `OK`; `wb verify packages/workbench`: no mismatch; `wb run code-work check`: no problems
  (142 plans). In the scratch clone the todo tests also ran on Python 3.9.6: `Ran 285 tests`, `OK`. The new tests failed before the
  code was written.
- Not run: Linux; the whole groundwork folder, which D runs.
- Small review points left for later were added to the owner's todo list.

### Increment D (done)

- Built in the scratch clone and copied in: the `triage-todo` skill; the policy block's triage bullet; the plan-close clause of
  `run-increment` (`review --touched-by`) and the drafting clause of `draft-plan` (`list --about`, the candidate only when there is one,
  a taken-in item dropped once the plan is approved), each where a module provides `todo`; "As built" in `todo-triage.md`, now `Current`,
  and the updates to `todo-list.md`, `groundwork.md`, `code-work.md` and `command-permissions.md`. From the security finding F1: the
  character rules in the helper and in the skill and the policy block.
- Deviations from the plan's affected areas: D also changes `packages/workbench/groundwork/helper/todo` (the character rules), adds
  `packages/workbench/groundwork/tests/test_todo_shell_safe.py` and `packages/workbench/code-work/tests/test_codework_todo_clause.py`,
  and changes `tests/test_groundwork_module.py`, `code-work/tests/test_codework_skills.py` and `code-work/tests/test_codework_module.py`:
  the policy block's line cap from 34 to 39, the new skill exempt from the drafting skills' closing-sentence and memory-search checks
  (the guidance tests check it instead), and the new `todo` commands in two lists of allowed commands. `module.json` is unchanged.
- Verification as run in the project, after the owner released the shipped approvals: `python3 -B -W error -m unittest discover -s
  packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests`: `Ran 577 tests`, `OK`; `python3 -B -m unittest discover
  -s packages/workbench/code-work/tests -t packages/workbench/code-work/tests`: `Ran 379 tests`, `OK (skipped=2)`; `wb verify
  packages/workbench`: no mismatch; `wb run code-work check`: no problems (142 plans). In the scratch clone the todo tests also ran on
  Python 3.9.6: `Ran 309 tests`, `OK`. The new guidance and character tests failed before the text and code were written, except the
  checks that pin text that was already right.
- Step 4, acceptance criterion 13: `wb run todo review` on this project's list, after the owner upgraded the project, groups 81 of 88
  items by a target, recorded or inferred (92 percent); 7 have no target. The run used the helper before the F1 change, which does not
  change grouping.
- Not run: Linux.
- The owner's upgrade and re-render ran on an earlier state of D, so the rendered files of this project (`AGENTS.md` and the copies
  under `.workbench/`) are not part of D's commit; they follow a new upgrade, on the owner's word. Small review points left for later
  were added to the owner's todo list.

### The plan as a whole

- Confirmed: D ran the whole groundwork folder (577 tests, OK) on the final helper and declaration, which covers A to C's tests; the
  code-work folder ran on the final clauses. No other module changed. Nothing was rerun beyond that.
