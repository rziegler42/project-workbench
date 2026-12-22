# A confined agent's scratch directory is keyed by the project, and each run works in its own folder

Status: Completed
Created: 2026-12-21
Candidate: none (builds the accepted decision `2026-12-21-agent-scratch-keyed-by-project-and-run`, a correction that follows from the owner's finding that only one project on a machine can run a security review at a time)
Specs: harness-modules, security-review

## Goal

Security reviews in several projects on one machine, and in two sessions on one project, run at the same time without
writing or running each other's probe scripts. The accepted decision `2026-12-21-agent-scratch-keyed-by-project-and-run`
says how; this plan builds it and nothing more.

When the plan is done:

- the Claude layout declares the scratch template `/private/tmp/wb-agent-{uid}/{project}/{agent}`, and the installer and the
  agent gate both fill `{project}` with the first 16 hex digits of the project ID of the project they render or resolve;
- a pinned command names its file as `{scratch}/{run}/<name>`, and the gate admits a write or a pinned command only strictly
  below `<directory>/<run>/` for a run name of the decision's form, which it creates owner-only;
- the `security-review` skill gives the `security-reviewer` agent a run name of the decision's form, and the agent works only
  in that run's folder;
- `docs/specs/harness-modules.md` and `docs/specs/security-review.md` describe the project and run form;
- a live run shows two reviews at once, in two projects, each running its own probe.

## Scope

- The layout check, the filling of the template, and the template the Claude module declares (decision items 2, 3).
- The neutral grammar of a pinned command, the gate's run-folder rules and the levels it creates (items 4, 5).
- The installer passing the project's key to the renderer wherever it renders: `attach.stage`, which attach and re-render
  use, and `preview.prepare`, which install reaches. Upgrade renders nothing; it refreshes the installed neutral copy that the
  gate reads, and re-render then rewrites the agent file.
- The docstrings, the usage line and the commands table in `docs/development.md` that describe the user-and-agent form.
- The `security-reviewer` agent's text and pinned commands, and the `security-review` skill's run name (item 4).
- The two specs and the module docstring of `workbench/agent_gate.py`.
- A live run with the owner.

## Non-goals

- **The review engine's lock and the other in-project state the earlier survey listed.** The decision's survey found the scratch
  directory and the fixed probe names to be the only collision between projects; the rest is within one working tree or one
  repository, and none of it is decided. They are left for the owner to raise (Deferred work).
- **A linked worktree outside the main checkout** (decision item 6): the gate still finds no project there.
- **Reading the template from the project's installed copy** (an alternative the decision rejected for now).
- **Removing leftover folders,** the old `/private/tmp/wb-agent-<uid>/security-reviewer/` included. Nothing here deletes them.
- **Other harnesses.** Only the Claude module declares a scratch template.

## Assumptions and constraints

- **Read at commit `3105f68`:**
  - `layout.fill_scratch(template, uid, agent)` fills `{uid}` and `{agent}`, and `layout._scratch` requires each exactly once.
  - `agent_gate.decide` fills the directory before `declared` resolves the project. `approvalcmd.installed_modules` already
    returns the project ID, and `declared` drops it.
  - `harnessplan.translate(..., uid=None)` fills `{scratch}` in an agent's body and skips such an agent with no uid.
  - `harnessstage.stage` is called from `attach.stage` (`attach.py`, which `rerender.py` also uses) and `preview.prepare`
    (`preview.py`, which install reaches). The project ID is known at both: from the existing manifest's seed in attach, and
    from the seed the run draws (or the fixed `ASK_SEED`) in preview. `upgrade.py` does not render a harness.
  - `manifest.project_id` gives 64 hex digits; the key is its first 16.
  - `tests/test_install_attach.py` wraps `harnessstage.stage` in a function that passes positional arguments only.
  - `neutral.run_token_ok` admits `{scratch}/<name>` only.
- **Every increment that changes `packages/` is built in a scratch clone and copied in with one call.** The copy locks
  Edit, Write and Bash until the owner releases the approvals with `wb preview release-approvals` and
  `wb release-approvals --digest <digest>`. No `wb` command runs in the clone.
- **`workbench/*.py` is changed atomically by that one copy,** because the hooks import it.
- **The gate reads its template from the distribution, which is this tree, for every project on the machine** (decision item
  7). From the moment increment A is copied in, the `security-reviewer` agent is refused in every project until that project
  is upgraded (which refreshes the installed agent the gate reads) and then re-rendered (which rewrites the agent file).
  Increment B changes the agent's pinned commands again, so the owner upgrades and re-renders each project once, after B,
  not after A.
- **The refusal in that window.** Between A and B the gate refuses, naming the directory. From B's copy-in until a project is
  upgraded, the gate cannot read that project's installed agent, whose old token the new grammar refuses, and says so; that
  refusal names no directory.
- **A and B are built, reviewed and, if the owner asks, security-reviewed in the clone before A is copied in.** The agent still
  works in this project until A lands.
- **The suffix of a run name is read from the system's random source** with
  `python3 -I -c 'import secrets; print(secrets.token_hex(4))'`, and the branch with `git branch --show-current`. Both are
  read-only commands that name no gated word.
- The run name's form: 1 to 48 characters of `[a-z0-9-]`, starting with a letter or digit, made as decision item 4 says.

## Completion criteria

1. The Claude layout declares `/private/tmp/wb-agent-{uid}/{project}/{agent}`. The layout check refuses a template in which
   `{uid}`, `{project}` or `{agent}` is missing or repeated, in which the first segment that holds a placeholder does not
   hold `{uid}`, or in which the segment that holds `{uid}` holds another placeholder.
2. Two projects with different seeds get different directories, both in the rendered agent text and at the gate. A worktree
   nested in a main checkout gets the main checkout's directory.
3. At install, a pinned token `{scratch}/<name>` is refused and `{scratch}/{run}/<name>` is admitted. The rendered text
   fills `{scratch}` and keeps `{run}`.
4. The gate allows a write, and a pinned command, only strictly below `<directory>/<run>/` for a run name of the form, and
   creates that folder owner-only, in a step of its own after every other check has passed, so a refused call creates no run
   folder. Two run names give two folders. The gate refuses:
   - a run name outside the form, checked before any filesystem call;
   - the directory itself, and the run folder itself;
   - a run folder that is a link, a file, owned by another user, or open to a group or other users;
   - a pinned token with a path below the run folder, such as `<run>/sub/probe1.py` or `<run>/../probe1.py`;
   - a pattern whose `{scratch}/{run}/...` tokens name two different runs (a call of the plan's, not of the decision);
   - an old-form path or command, naming the directory.
5. The agent's text tells it to use only the run name its prompt gives, and to stop and report when there is none. The skill
   tells the session how to form that name, and the two commands it reads.
6. `harness-modules.md` and `security-review.md` describe the project and run form, its limits as the decision states them,
   and the one upgrade and re-render a project needs.
7. A live run records two reviews at once, in two projects, each reporting its own probe's marker and its own run folder.

## Increments

### Increment A — The scratch directory is keyed by the project

**Outcome:** the layout, the renderer and the gate key the directory by the user, the project and the agent. The pinned
commands are not changed yet.
**Dependencies:** none.
**Affected areas:**
- `workbench/layout.py`: `SCRATCH_PLACEHOLDERS`, the two patterns, `_scratch`, `fill_scratch`, a new `project_key`, and the
  module and `_scratch` docstrings.
- `workbench/harnessplan.py`: `translate` takes `project` beside `uid`; its docstring.
- `workbench/harnessstage.py`: `stage` takes and passes the project ID.
- `workbench/attach.py` and `workbench/preview.py`: they pass it.
- `workbench/agent_gate.py`: `declared` returns the ID, and `decide` fills the directory after it; the docstring's step 2
  and its count of levels.
- `workbench/cli.py`: the agent gate's usage line.
- `docs/development.md`: the agent-gate row of the commands table.
- `packages/workbench/claude/module.json`: the template.
- Their tests, and the wrapper in `tests/test_install_attach.py`.
**Steps:**
1. Write the tests first, and see them fail:
   - the layout check accepts the new template and refuses each malformed form of criterion 1;
   - `fill_scratch` fills the 16-digit key and refuses a key that is not 16 lower-case hex digits;
   - `project_key` gives the first 16 digits of a 64-digit project ID and refuses anything else;
   - two seeds give two rendered paths, and a confined agent whose body names `{scratch}` is skipped with no project ID;
   - `preview.prepare` renders the agent with the key of the seed it writes into the manifest, and its fixed-seed run gives
     the same digest twice;
   - the gate fills the directory of the project that holds `cwd`, the same for a nested worktree.
2. In `layout.py`, add `project` to the placeholders and the patterns. Add the rule that the first segment holding a placeholder
   holds `{uid}` and no other placeholder. Add `project_key(project_id)`, the one place the ID is cut to 16 digits. Make
   `fill_scratch(template, uid, project, agent)` check the key. Update the module and `_scratch` docstrings.
3. In `harnessplan.translate`, take `project=None`, the full project ID, and cut it with `project_key`. Treat it as the uid is
   treated: a body that names `{scratch}` is skipped, with a report, when either is missing. Update its docstring.
4. In `harnessstage.stage`, take the project ID as a parameter. In `attach.py` pass the one it already reads; in
   `preview.py` pass `manifest.project_id` of the seed it is given, so the fixed-seed run stays deterministic. Make the
   wrapper in `tests/test_install_attach.py` pass keyword arguments through.
5. In `agent_gate.py`, have `declared` return the ID, and fill the directory after it with `project_key`, the function the
   renderer uses. Keep `keep_out` of the working directory before `declared`, as now: it needs only the template's literal
   part. Correct the docstring's step 2 and its count of levels.
6. Change the Claude template to `/private/tmp/wb-agent-{uid}/{project}/{agent}`, and the tests that pin it. Correct the
   usage line in `cli.py` and the agent-gate row in `docs/development.md`.
**Verification:** each run on its own, from the repository root:
- `python3 -B -m unittest discover -s tests -p 'test_layout.py'`
- `python3 -B -m unittest discover -s tests -p 'test_harnessplan.py'`
- `python3 -B -m unittest discover -s tests -p 'test_agent_gate.py'`
- `python3 -B -m unittest discover -s tests -p 'test_agent_render.py'`
- `python3 -B -m unittest discover -s tests -p 'test_install_attach.py'`
- `python3 -B -m unittest discover -s tests -p 'test_module_asks.py'`
- `python3 -B -m unittest discover -s packages/workbench/claude/tests -t packages/workbench/claude/tests`
- `python3 -B -m unittest discover -s packages/workbench/security-review/tests -t packages/workbench/security-review/tests`
- after the owner's release, in the tree: `wb verify packages/workbench --select claude security-review`
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-21-agent-scratch-keyed-by-project-and-run#A`.

### Increment B — Each run works in a folder of its own

**Outcome:** a pinned command names `{scratch}/{run}/<name>`, the gate admits writes and pinned commands only in a run folder
it has checked and made, and the skill hands the agent its run name.
**Dependencies:** A.
**Affected areas:**
- `workbench/neutral.py`: `run_token_ok` and the prefix.
- `workbench/agent_gate.py`: `place`, `_matches`, `prepare` and the run folder; also the module docstring.
- `packages/workbench/security-review/harness/neutral/agents/security-reviewer.md`: the pinned commands and the body.
- `packages/workbench/security-review/harness/neutral/skills/security-review/SKILL.md`: the run name.
- Their tests.
**Steps:**
1. Write the tests first, and see them fail:
   - the grammar admits `{scratch}/{run}/<name>` and refuses `{scratch}/<name>`, at read and at install;
   - the gate allows a write and a pinned command in a run folder of the form, and two run names give two folders;
   - the gate refuses each case of criterion 4, with the refusal naming the directory, and a refused call leaves no run
     folder behind;
   - the tests of `place` and `command_allowed` that call them directly, on the real path, still create nothing;
   - the agent's text names the new commands and the stop on a missing run name;
   - the skill names the run name's form and its two commands.
2. In `neutral.py`, admit `{scratch}/{run}/<name>` as the only scratch token, and refuse the old one with a message that says
   so.
3. In `agent_gate.py`:
   - keep `place` and `_matches` free of writes: they check the run segment against the form before any filesystem call,
     admit an edit only strictly below `<directory>/<run>/`, match a pinned `{scratch}/{run}/<name>` token against
     `<directory>/<run>/<name>`, require every such token of one pattern to name the same run, and return the run;
   - in `decide`, after every other check has passed, make that run folder owner-only when missing, in a step of its own, and
     refuse it if it is a link, a file, owned by another user, or open to a group or other users;
   - update the docstring to the project and run form.
4. In the agent file:
   - change the four pinned commands to `python3 -I -B {scratch}/{run}/probe1.py` through `probe4.py`;
   - tell the agent that its prompt gives its run name, that it writes and runs only in `{scratch}/<run name>/`, and that
     without a run name of the form it stops and reports;
   - change the line about an earlier review's probe to that run folder.
5. In the skill, replace "no directory to write in" with the run name. The session reads the branch and eight random hex
   digits with the two commands of "Assumptions and constraints", forms `<branch part>-<suffix>` as decision item 4 says, and
   gives it in the prompt. Say that the directory is per user, project and agent, and that the run's folder stays until it is
   removed.
**Verification:** each run on its own, from the repository root:
- `python3 -B -m unittest discover -s tests -p 'test_neutral.py'`
- `python3 -B -m unittest discover -s tests -p 'test_agent_gate.py'`
- `python3 -B -m unittest discover -s tests -p 'test_agent_render.py'`
- `python3 -B -m unittest discover -s tests -p 'test_harnessplan.py'`
- `python3 -B -m unittest discover -s packages/workbench/security-review/tests -t packages/workbench/security-review/tests`
- `python3 -B -m unittest discover -s packages/workbench/claude/tests -t packages/workbench/claude/tests`
- `python3 -B -m unittest discover -s tests -p 'test_skill_names.py'`
- after the owner's release, in the tree: `wb verify packages/workbench --select claude security-review`
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-21-agent-scratch-keyed-by-project-and-run#B`.

### Increment C — The specs describe the project and run form

**Outcome:** the two specs state what is now true.
**Dependencies:** B.
**Affected areas:** `docs/specs/harness-modules.md` ("A confined agent", "The Claude harness module", "The agent gate", and
its stated limits); `docs/specs/security-review.md` (the agent's fields, its body, its limits, its as-built list).
**Steps:**
1. In `harness-modules.md`:
   - change every passage that defines, matches or renders the old token to `{scratch}/{run}/<name>` and the run-folder
     boundary: the example `run` line, the token rule of "A confined agent", the agent gate's step 2 (edit path) and step 3
     (command) rules, and the description of the rendered body (`{scratch}` filled, `{run}` kept); then search the spec for
     `{scratch}/` and check that no other passage still states the old form;
   - state the template grammar of criterion 1 and the Claude template;
   - state the run-folder rules and the levels the gate makes;
   - replace "the same in a main checkout, a worktree and every session" with the project and run form.
2. In `security-review.md`:
   - state the directory, the run name and the pinned commands;
   - replace the limit "per user and per agent, not per session" with each bad consequence the decision lists: isolation
     within a project is cooperative; it is not a read boundary; the agent depends on its prompt; every project is refused
     until it is re-rendered; not every worktree; shared project keys, a copied seed included; leftovers grow; the gate
     writes two more levels;
   - state the limit the security review of A and B found: the gate checks the run folder's path and then creates it by
     path, so a process of the same user that swaps a level for a link between the two can have it create one empty,
     owner-only folder outside the scratch directory; the write that follows goes by path as before;
   - state the one upgrade and re-render a project needs, and the two refusals of that window, the second naming no
     directory.
3. State the same limits in `harness-modules.md`'s own list of limits.
4. Cite decision `2026-12-21-agent-scratch-keyed-by-project-and-run` where `2026-12-07` is cited for item 2.
**Verification:** `wb check`, and a read of both sections against the code of A and B.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-21-agent-scratch-keyed-by-project-and-run#C`.

### Increment D — Live run: two reviews at once

**Outcome:** a recorded run shows two reviews, in two projects, at once, each in its own folder.
**Dependencies:** C, and the owner's upgrade and re-render of this project and of a second project.
**Affected areas:** `docs/specs/harness-modules.md`, a new subsection beside "The confined agent's own directory, end to end".
**Steps:**
1. The owner upgrades and re-renders this project and a second project. A throwaway probe project like the one of plan
   `2026-12-07-agent-gate-owns-its-scratch-directory`, increment E, will do.
2. At the same time, three sessions each start the `security-reviewer` agent as the skill says, with the task: write
   `probe1.py` printing a marker of its own, run it, and report the run folder and the output. The three sessions are:
   - one in this project's main checkout;
   - one in a worktree inside this checkout, on another branch;
   - one in the second project.
   The owner starts the sessions that this one cannot.
3. Record each agent's reported run folder and marker, any refusal, and what was not established, with a provenance line.
**Verification:** each marker is reported only by its own run, and the run folders differ. The owner reads the record.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-21-agent-scratch-keyed-by-project-and-run#D`.

## Verification for the plan as a whole

Each increment's recorded verification stands unless a later increment changed its inputs. B changes `agent_gate.py`, so A's
gate test is rerun in B, as its line says. C and D change only specs. After D, `wb check` and `wb run code-work check` are rerun.
No wider run is named.

## Risks and sensitive actions

- **The gate is a security boundary.** A and B change how it fills, creates and checks paths outside every project, and what
  it admits. Ask the owner once whether to run a security review with `security-reviewer` on A and B. It runs from the clone,
  before A is copied in, while the agent still works in this project.
- **A machine-wide outage of the agent,** from A's copy-in until each project is upgraded and re-rendered after B. It fails
  closed: writes and commands are refused, naming the directory, and from B's copy-in on, for a project not yet upgraded,
  with a refusal that names none.
- **The gate makes a folder named by the agent's tool input.** The name is checked against the run form before any
  filesystem call, and the form is lower-case ASCII, so no case or Unicode spelling of another folder passes. Nothing caps
  how many run folders an agent makes, and they stay, so an agent steered by the reviewed tree could fill the user's own
  area with empty folders. It gains no access beyond what its writes already have.
- **The run folder is created by path** after its path is checked, so a same-user link swap between the two can place
  one empty folder outside the scratch directory (the security review of A and B, Low). It is recorded as a limit in C,
  not narrowed in code: a re-check before the creation narrows the window but cannot close it.
- **Package writes** in A and B need the owner's release of the approvals, and stale records it reports are deleted only on
  the owner's word.
- **The upgrade overwrites this project's installed copies,** which hold uncommitted changes from the owner's earlier
  upgrade.
- **The fixed-seed preview digest:** the rendered agent text now derives from the seed. Preview must pass the fixed seed's
  project ID in its second run, or the digest the owner confirms would differ from the plan. Step A.4 covers it.

## Review record

- **Reviewer agent** (Claude Code `reviewer`, read and search only, model Opus 5.5), 1 exchange, against the code at
  `3105f68`. No blocking findings. Applied all twelve:
  - F1, the callers: attach and re-render render through `attach.stage`, install through `preview.prepare`, and upgrade
    renders nothing.
  - F2, one `project_key` for both sides.
  - F3, the run folder made in a step of its own in `decide`, so a refused call leaves none.
  - F4, more refusal cases, and one run per pattern.
  - F5, the second refusal of the upgrade window names no directory.
  - F6, the docstrings, the usage line and the commands table.
  - F7, the test wrapper.
  - F8, a preview test.
  - F9, `wb check` and `wb verify`.
  - F10, every consequence of the decision in the specs.
  - F11, a worktree on another branch in the live run.
  - F12, the unbounded folder count, named as a risk.
- **Review engine,** 3 rounds of 3, converged (rounds 1 and 2 `gpt-5.6-terra`, round 3 `gpt-6.1-sol`).
  - Rejected R1-F1, which asked for a roadmap candidate: the accepted decision sets the direction, and the plan of
    2026-12-07 took the same form. Adding a candidate is the owner's call.
  - Rejected R1-F2, which said the upgrade-then-re-render sequence departs from decision item 7's "one re-render or
    upgrade": the code needs both, because upgrade renders nothing and the gate reads the installed agent only an upgrade
    refreshes. Whether to add a clarifying note to the decision is the owner's call.
  - Applied R2-F1: increment C names every passage of `harness-modules.md` that states the old token.
- **Left for the owner:** the two rejected points, and whether to run a security review of A and B.

## Deferred work

- Whether two sessions in one working tree should be able to run the review engine at once (its lock), and the other in-project
  state the earlier survey listed. Neither has a decision; the owner raises it if wanted.
- Removing old and leftover scratch folders, including the user-and-agent directory of the earlier form.

## Result

### Increments A and B — built in a scratch clone, stopped at the security review

- **Built in a scratch clone** of `c56bbf9`: A changes 17 paths, B 9. Nothing is copied into the tree yet, and no `wb`
  command was run in the clone.
- **Tests first:** A's tests failed before its code (layout 7, harnessplan 29, gate 70, render 20, security-review 11,
  claude 3); B's failed before its code (neutral 5, gate 162, render 20, harnessplan 30, install-attach 2,
  security-review 10).
- **Verification in the clone, after B:** `test_layout` 87, `test_module_asks` 25, `test_neutral` 52, `test_harnessplan`
  78, `test_agent_gate` 79, `test_agent_render` 20, `test_install_attach` 21, `test_skill_names` 8, claude package 34
  (12 skipped), security-review package 29: all OK. Not run: `wb verify`, which waits for the copy and the release.
- **Security review** (Claude Code `security-reviewer`, model Opus 5.5), from the clone, of both increments. No Critical,
  High or Medium finding. Two Low findings, which stop the run for the owner:
  - **Path-based run folder creation:** a same-user link swap between the path check and the run folder's creation
    can make one empty owner-only folder outside the scratch directory. A re-walk just before the creation narrows the
    window but cannot close it; only the agent's own probes or another session of the user can make the swap.
  - **The uid rule is looser than decision item 3:** a segment may hold `{uid}` beside another placeholder. Nothing reaches
    it, because the template comes from the distribution.
  - An incident during the review: the agent's first probe ran a script that an earlier review of another project had
    left in the shared scratch directory. That script read that project's tree and ran its tests. It is the collision this
    plan removes.
- **The owner's decision on the findings,** 2026-12-21: as recommended. The uid rule is tightened in A (criterion 1, step
  A.2) and the run-folder race is recorded as a limit in C. The plan was re-approved with those two changes (region
  `d7722608`).
- **The fix:** a second commit on A in the clone, `8910f77`. Its test refused the old rule first (1 failure), then
  passed. B was replayed on top as `3ec7898`.
- **Verification in the clone after the fix:** the ten runs listed above passed again, with the same counts.
- **Reviewer agent on A** (Claude Code `reviewer`, Opus 5.5), 1 exchange. No blocking findings.
  - Applied F1: this record now names the fix.
  - Applied F2: the gate's usage line and commands-table row did not mention the run folder. They are corrected in B,
    within the plan's Scope.
- **Reviewer agent on B,** 1 exchange. No blocking findings.
  - Applied F1: the skill's leftover "no directory to write in" is gone.
  - Applied F3: the direct guard tests now assert they make nothing on the real path.
  - Rejected F2, which said the fixed levels are made before the run name is checked. The run name has no bearing on
    which levels are made, the order predates this plan, and the run name is checked before any filesystem call that
    concerns the run, as criterion 4 states.
  - The fixes are commit `ccc890f` in the clone. The security-review package (29), `test_skill_names` (8) and
    `test_agent_gate` (79) were rerun and passed.
### Increment A — done

- **Copied into the tree** at the clone's `8910f77`, in one step. The owner released the approvals: 15 written, with 3
  records of the earlier release left stale. Those stay until the owner says to delete them.
- **Verification in the tree,** as A names it:
  - `test_layout` 87, `test_harnessplan` 78, `test_agent_gate` 70, `test_agent_render` 20, `test_install_attach` 21 and
    `test_module_asks` 25, all OK;
  - claude package 34, OK, none skipped after the release;
  - security-review package 27, OK;
  - `wb verify packages/workbench --select claude security-review`: accepted, install order `claude`, `security-review`.
- **Engine review,** `review-increment` at head `c56bbf9` (`gpt-5.6-terra`): converged in round 1 with no findings.
- **Committed** under the owner's level `delegated`, after `wb increment-check`. The commit holds the reviewed list, this
  plan and the engine's record. The release's three new approval records are left out, because the check admits only
  paths the round read. They are committed on their own once the owner decides on the stale ones.
- **From this commit on, the security reviewer is refused** in every project not yet upgraded and re-rendered.

### Increment B — done

- **Copied in** at the clone's `ccc890f`, which holds B and its review fixes. Its 11 paths include the gate's usage line
  and the commands-table row. The owner released the approvals: 15 written, 5 stale. The stale records include two of
  A's that were never committed.
- **Verification in the tree,** as B names it:
  - `test_neutral` 52, `test_agent_gate` 79, `test_agent_render` 20 and `test_harnessplan` 78, all OK;
  - security-review package 29 and claude package 34, OK, none skipped;
  - `test_skill_names` 8, OK;
  - `wb verify packages/workbench --select claude security-review`: accepted.
  - Also rerun, because B changed it: `test_install_attach` 21, OK.
- **Engine review,** `review-increment` at head `94b4a94` (`gpt-5.6-terra`): converged in round 1 with no findings.
- **Committed** under `delegated`, after `wb increment-check`. The commit holds the reviewed list, this plan and the
  engine's record. The release's approval records are left for a commit of their own.

### Increment C — done

- **Changed** `docs/specs/harness-modules.md` and `docs/specs/security-review.md`, as steps C.1 to C.4 say:
  - the template and its grammar;
  - the token and the run folder;
  - the gate's order of checks and the levels it makes;
  - rendering with the project key;
  - the upgrade and re-render window and its two refusals;
  - every bad consequence of the decision, and the run-folder race the security review found;
  - the citations.
- **The old token** is left only where the spec says it is refused, and in the dated records of earlier live runs.
- **Verification:** `wb check` found no problems, before and after the review fixes. Both sections were read against the
  code of A and B, by me and by the reviewer.
- **Reviewer agent** (Claude Code `reviewer`, Opus 5.5), 1 exchange. No blocking findings. Applied all seven points, as
  wording fixes:
  - the run-name check is stated as coming before any filesystem call that concerns the run;
  - which refusals name the scratch directory;
  - a write at any depth below a run folder is allowed;
  - "the agent depends on its prompt" and the two extra levels are now in `harness-modules.md`'s own list of limits;
  - the old "below scratch" wording is gone;
  - the gate's tests claim only what they show;
  - the order of the two refusals, with the step that ends each.
- **Engine review** (`gpt-5.6-terra`), 2 rounds of 3, at head `c409c92`, converged.
  - Rejected R1-F1, which read the plan's "the second naming no directory" as a sequence. The plan counts in rollout
    order, while the specs describe a project as it stands now; both refusals and what ends each are stated.
  - Rejected R2-F1, minor: two unrelated seeds sharing the 64-bit key is negligible, and a copied seed is already a
    stated limit.
- **Committed** under `delegated`, after `wb increment-check`.

### Increment D — done

- **The owner** upgraded and re-rendered this project and `~/projects/sc2bot`, as the second project. sc2bot's re-render
  had nothing to change, and both rendered agents held the run form.
- **First attempt:** two `security-reviewer` runs at once from this session (`main-b4342d81`, `main-8d5fbf4a`), and one
  from a session in sc2bot that the owner started (`main-10f2d69c`). No worktree run was tried, on the owner's choice of
  this session's recommendation; the reason given, that a worktree would hold no agent, was wrong. sc2bot's run came 3
  minutes 42 seconds later. Each wrote and ran `probe1.py` with its own marker; none was refused.
- **Engine review, round 1** (`gpt-5.6-terra`) of that record, at head `ce369e0`: two blocking findings, both applied.
  R1-F1, the two projects' runs were not at once; R1-F2, no worktree session ran.
- **Second attempt, on the owner's word:** a worktree at `.claude/worktrees/d` on a new local branch `scratch-d-probe`, and
  a probe that prints its marker and the time, sleeps 60 seconds, and prints them again. The owner started sessions in
  the worktree (`scratch-d-probe-7214d109`) and in sc2bot (`main-ef548485`); this session ran `main-ba133308`. All three
  were running for the same 49 seconds, by their reported times, and none was refused.
- **Verification:** each marker was reported only by its own run, and the folders differ: the main checkout's and the
  worktree's under this project's key `72937f3ff8ad1e09`, and sc2bot's under `89cae77750c7bed7`. This session checked on
  disk the folders, each `probe1.py`'s marker, the owner-only modes, and the worktree's clean `git status`.
- **Recorded** in `harness-modules.md`, "Reviews in two projects, keyed by project and run", with a provenance line.
- **Whole-plan checks after D:** `wb check` and `wb run code-work check` (145 plans) found no problems.
- **Reviewer agent** (Claude Code `reviewer`, Opus 5.5), 1 exchange. No blocking findings. Applied all seven:
  - what made sc2bot's agent file current is stated as not established, and the re-render's note is kept;
  - the worktree reason is given as the owner's choice and the "no agent" reasoning as untested, since superseded by
    the second attempt;
  - the partial outcome was stated, since met by the second attempt;
  - the conclusion claims only that each run wrote in its own folder, and no read boundary;
  - the levels checked are named, the times read as last written, and the gap as 3 minutes 42 seconds;
  - the unrecorded session modes and models, the assumed same binary, and the inferred skill use in sc2bot are stated;
  - the whole-plan checks are recorded.
- **Engine review, round 2,** on the second attempt's record: converged, no findings. **Round 3 of 3,** after the
  reviewer's wording fixes: converged, no findings.
- **Reviewer agent, second exchange,** on the final record: no blocking findings. Applied all five, as wording fixes: the
  commands that were run, the folders that were checked, the second attempt's exact times, writes outside a run folder as
  not established, and the worktree, the branch and the run folders as left in place.
- **Reviewer agent, third exchange:** no blocking findings. Applied one: this list now names the run folders too.
  Rejected two: the second attempt's folders were listed by `ls -laT` after its runs ended, so "after each attempt"
  stands; and "prints only its own marker" describes the code `cat` showed in each file.
- **Left in place, to remove on the owner's word:** the worktree `.claude/worktrees/d`, the local branch
  `scratch-d-probe`, and every run folder of both attempts.
