# The agent gate owns its scratch directory

Status: Completed
Created: 2026-12-07
Candidate: none (a correction that follows from a finding: the confined agent's scratch directory is refused in live use)
Specs: harness-modules, security-review

## Goal

A confined agent (today only `security-reviewer`) can write its scripts and run its pinned commands in every Claude Code
session: in a main checkout, in a git worktree, and whichever scratch layout the harness gives the session. When the plan is
done, the gate derives the scratch directory from nothing the harness chooses at run time. It uses a directory that the
workbench names, that the installer renders into the agent's own instructions, and that the gate creates and checks.

The finding. The gate fills the layout's template `/private/tmp/claude-{uid}/{cwd_key}/{session_id}/scratchpad` from the hook
input (`workbench/agent_gate.py`, `scratch_parts`). That template was observed once and is wrong in three cases seen since:

1. In a git worktree, Claude Code keeps the session's scratchpad under the main project's folder name, while the hook's `cwd`
   is the worktree, so `{cwd_key}` differs (every round of a knowledge-base plan run in a worktree, 2026-12-07).
2. Sessions now also get `/private/tmp/claude-{uid}/s/<numeric id>/scratchpad`, which neither `cwd` nor `session_id`
   determines (observed on this machine on 2026-12-07, in use side by side with the older form).
3. A subagent was given the main session's scratch path while the gate derived the path from the hook input of the agent's
   own calls; every write and command was refused (plan `2026-10-29-action-review-shadow-hook`, review record).

In each case the agent can only use a path written out literally in its instructions or its prompt, because it has no
general shell. The gate can only use what the hook input and the installed project give it. A path keyed by session or by
working directory cannot be the same on both sides. A path keyed by the project root cannot either: in a worktree the gate
resolves the worktree as the root (it has its own tracked `.workbench/`), while the agent file Claude Code loads comes from
the main checkout's untracked `.claude/`. A path keyed by the uid and the agent name is the same on both sides: the gate takes
the agent name from its own argv, which the rendered hook fixes, and the rendered body holds the same name and uid.

## Scope

- A live probe of how Claude Code's own permission layer treats a subagent's write and a pinned command in a directory
  outside the workspace and outside the session scratchpad, before anything is built on it.
- A decision record that supersedes item 4 of `2026-10-24-declared-agent-confinement` ("The layout names the root. A harness
  layout declares where its session temporary directory is."), written as `Proposed` and accepted only by the owner's route.
- A new scratch template grammar for a layout: `{uid}` exactly once and `{agent}` exactly once, no `{cwd_key}` and no
  `{session_id}`. The Claude module's layout declares `/private/tmp/wb-agent-{uid}/{agent}`.
- The gate fills that template from the process's uid and the agent name it is invoked with. Only after `declared()` has
  accepted the agent does it create the directory when it is missing and check it. A refusal for a path outside it names the
  directory.
- The installer renders the filled path into a confined agent's body where the neutral body writes `{scratch}`, so the agent
  is told the literal path. The uid is passed into the translation, which stays a pure function. The `security-reviewer` body
  and the `security-review` skill are reworded to use it.
- The two specs, `docs/development.md` and the gate's docstring are edited in place wherever they state the old directory or
  that the gate writes nothing.
- A live end-to-end run of the agent in a throwaway attached project, from a main checkout and from a worktree.

## Non-goals

- Using the harness's own session scratchpad for the agent. The workbench stops depending on where Claude Code puts it.
- Rendering any `allow` rule. The installer renders none (decision `2026-10-19-restrictive-only-permissions`). If the probe
  in A shows the harness prompts for or denies the new directory, this plan stops there; see A.
- Separating two concurrent reviews, or two projects, from each other's scratch files. This becomes a stated limit.
- Cleaning the directory between runs.
- Re-rendering the harness in knowledge-base or any other project (see Deferred work).
- Any other confined agent, and any change to the pinned-command grammar.

## Assumptions and constraints

- The `wb` launcher runs this repository's working tree (`WORKBENCH_DIR`), so a gate change committed here takes effect in
  every attached project at once, before those projects are re-rendered.
- The installer and the gate run as the same user, so `{uid}` passed at render time equals the gate's `os.getuid()`.
- `/private/tmp` is shared and sticky. Nothing guarantees who owns `/private/tmp/wb-agent-<uid>`, so the gate creates it `0700`
  and checks it on every call. Which levels get which check: `/private/tmp` itself (root-owned, mode `1777`) is checked
  only to be a real directory that is not a link and has the sticky bit. Each level the template adds below it,
  `wb-agent-<uid>` and `<agent>`, is checked to be a real directory, not a link, owned by `os.getuid()`, with no group or
  other permission bit at all (`mode & 0o077 == 0`), so copies of reviewed code there can be read by the user only.
- `keep_out` is unchanged: the literal part of the new template before its first placeholder is still `/private/tmp`, as
  it is today, so a project or worktree rooted below `/private/tmp` is refused as it is today. Making that literal part
  longer would need a shared directory that no user owns, which brings back the pre-creation problem. That is not worth it
  for projects kept in a temporary folder.
- Edits to `workbench/*.py` are applied atomically, since the hooks import the installer. Edits under `packages/` are
  prepared in the scratchpad and applied in one pass, because a write there locks the tools until the owner releases them.
- The template remains Claude-specific data in the module's layout. Another harness would declare its own.
- `agent-gate` is classed agent-safe and documented as read-only. After this plan it creates one directory outside any
  project. The plan treats that as a documented change, not a new class.

## Completion criteria

1. Increment A's probe shows that a subagent's write and pinned `python3` call into a directory under `/private/tmp` that is
   neither the workspace nor the session scratchpad go through Claude Code's permission layer in the owner's usual mode,
   recorded with provenance. If they do not, the plan stops at A with that record.
2. A decision that supersedes item 4 of `2026-10-24-declared-agent-confinement` is accepted before B's code is committed.
3. A layout whose `scratch` template uses `{cwd_key}` or `{session_id}`, or lacks `{uid}` or `{agent}`, is refused by the
   layout check. One with `{uid}` and `{agent}` exactly once and a literal first segment is accepted.
4. The gate allows a write below `/private/tmp/wb-agent-<uid>/<agent>/` and each pinned command naming it, with any
   `session_id` and any `cwd` that `keep_out` admits today (any project not rooted below `/private/tmp`). It refuses a
   path outside it, and a link, a foreign owner or any group or other permission bit at either level it adds. It creates nothing for an agent that `declared()` refuses, and names the expected directory in a refusal.
5. The rendered `security-reviewer` agent states the literal scratch path and holds neither `{scratch}` nor `<scratch>`.
6. A live run of the `security-reviewer` agent, in a trusted throwaway project attached with this tree, writes and runs a probe
   from the main checkout and from a worktree. In the same run, a write into the project is refused with the gate's
   `refused:` text, which shows the hook ran.
7. The specs, `docs/development.md` and the gate's docstring describe the new directory, its checks and its limits. No
   sentence in them still says the gate derives the directory from `cwd` or `session_id` or writes nothing. The evidence of
   criteria 1 and 6 is recorded with provenance lines.

## Increments

### Increment A — Probe the harness permission layer

**Outcome:** recorded evidence of whether Claude Code lets a subagent write into, and run a `python3` script from, a
directory under `/private/tmp` that is neither the workspace nor the session scratchpad. This is done without any
`allow` rule rendered or added. The probe also records whether a subagent's hook input carries its own `session_id` or the
main session's.
**Dependencies:** none.
**Affected areas:** `docs/specs/harness-modules.md` ("Evidence": a new subsection). The throwaway folder and its logs live
under `.workbench/local/debug/2026-12-07-agent-scratch/` and are cited by no tracked file.
**Steps:**
1. On the owner's word, make a throwaway git folder outside this repository, in a folder the owner's configuration trusts. Give
   it one project agent with `tools: Bash, Write, Read` and a frontmatter `PreToolUse` hook that only logs its input and
   exits 0. No workbench is attached, so no workbench hook or rule takes part.
2. Run it in the owner's usual mode (interactive, auto mode) and once under `claude -p`. Ask the agent to write
   `/private/tmp/wb-agent-<uid>/probe/probe1.py` and run `python3 -I -B` on it. Create the directory `0700` by hand first.
3. Record for each mode whether the write and the command ran, were prompted for or were denied, and by what layer. A hook
   refusal is the hook's text, a harness denial is in `permission_denials` or the prompt. Also record the `session_id` of the
   main session and of the subagent's hook input, and the Claude Code version.
4. If the owner's usual mode prompts or denies, stop the plan here. Report what an owner-written user-level rule would
   take, which is the owner's choice and not the installer's, and do not continue to B.
**Verification:** the runs themselves, as recorded; `python3 -m workbench check` on the spec edit.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-07-agent-gate-owns-its-scratch-directory#A`.

### Increment B — Supersede the layout-names-the-root decision

**Outcome:** a decision record in `docs/decisions/` supersedes item 4 of `2026-10-24-declared-agent-confinement`. It holds
that the workbench names a confined agent's scratch directory, keyed by the user and the agent, that the harness layout
declares its template, and that the gate creates and checks it. It gives the three cases of the Goal and A's evidence as
the reasons, and is accepted by the owner.
**Dependencies:** A.
**Affected areas:** a new file in `docs/decisions/`. The accepted record `2026-10-24-declared-agent-confinement` is not edited.
**Steps:**
1. Draft the record with the `draft-decision` skill as `Proposed`. Following `2026-10-26-ask-level-command-gate`, it states
   that it replaces item 4 of the earlier record and that the other items stand. It leaves the owner to decide, when
   accepting, whether the earlier record is marked `Superseded by` it.
2. Accept it by the route that `wb settings` prints for `accept-decision`. At `ask`, run the preview, show the owner its text,
   and run the accept with its digest only after the owner has said to accept.
**Verification:** `python3 -m workbench check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-07-agent-gate-owns-its-scratch-directory#B`.

### Increment C — The gate fills a workbench-owned scratch template

**Outcome:** the layout grammar, the Claude layout and the gate use `/private/tmp/wb-agent-{uid}/{agent}`. The gate creates
and checks the directory after `declared()`, and the hook input's `cwd` and `session_id` no longer decide the path.
**Dependencies:** B accepted.
**Affected areas:** `workbench/layout.py` (`SCRATCH_PLACEHOLDERS`, `_scratch`, `_SCRATCH_PART`), `workbench/agent_gate.py`
(the module docstring, `_PLACEHOLDER`, `scratch_parts`, a new directory check, `decide`'s order, the `place` refusal text),
`packages/workbench/claude/module.json` (the `scratch` entry), `packages/workbench/claude/tests/test_claude_module.py`,
`packages/workbench/claude/tests/test_claude_harness.py`,
`packages/workbench/security-review/tests/test_security_review_agent.py` (its calls of `scratch_parts` and the expected
path), `tests/test_layout.py`, `tests/test_agent_gate.py`, `docs/specs/harness-modules.md`, `docs/development.md` (the
`agent-gate` row).
**Steps:**
1. Tests first. In `test_layout.py`, refuse `{cwd_key}`, `{session_id}`, a missing `{uid}` or `{agent}`, an unknown
   placeholder and a placeholder in the first segment, and accept `/private/tmp/fixture-{uid}/{agent}`. In
   `test_agent_gate.py`, allow a write below the filled directory for two different `cwd` and `session_id` values, one
   worktree-shaped. Refuse a path in a session scratchpad of either form. Refuse when either added level is a link, has a
   foreign owner (simulated with a patched `lstat`), or has any group or other bit. That includes a user-owned directory that
   is only group- or world-readable (`0750`, `0705`). Also refuse when the parent is not sticky. Refuse a `cwd` below
   `/private/tmp`, as today.
   Create the directories `0700` when missing. Create nothing when `declared()` refuses. Check that the refusal text names the
   directory. Run them and see them fail.
2. Change the grammar in `layout.py`: `{uid}` exactly once and `{agent}` exactly once. A `{session_id}` or `{cwd_key}` is an
   error.
3. In `agent_gate.py`, split the work. A pure `scratch_parts(template, uid, agent)` fills the template. A separate step runs
   in `decide` only after `declared(cwd, agent)` has returned: it creates each added level with `os.mkdir(..., 0o700)` where
   missing, then checks every level as the Assumptions say. Check the agent name against the same pattern the renderer uses
   (`_HARNESS_NAME`, `[a-z0-9][a-z0-9_-]{0,63}`), shared rather than copied. Keep the `cwd` and `session_id` type checks and
   `gate_hook.check_cwd`.
4. Prepare the `packages/` edits (the `scratch` entry and the three module test files) in the scratchpad and apply them in
   one pass.
5. Edit `harness-modules.md` everywhere it states the old directory. That covers the `writes` root (the "session's scratch
   directory"), the `scratch` bullet of "The Claude harness module", the gate's description of filling the template from
   `session_id` and `cwd`, the "per session and not per agent" limit, the `cwd`-derived name and its non-ASCII refusal in
   the limits, and the acceptance list. Edit the `agent-gate` row of `docs/development.md` and the gate's docstring to say
   it creates and checks that one directory and writes nothing else.
**Verification:** from the repository root,
`python3 -m unittest discover -s tests -p 'test_layout.py'`, the same for `test_agent_gate.py`, `test_agent_render.py`
(its tests subclass `test_agent_gate.Guarded`) and `test_harnessplan.py`;
`python3 -B -m unittest discover -s packages/workbench/claude/tests -t packages/workbench/claude/tests`; the same for
`packages/workbench/security-review/tests`; and `python3 -m workbench verify packages/workbench --select claude security-review`.
No wider run: every caller of `scratch_parts` and every holder of the old template is in this list (found by searching for
`scratch_parts` and `scratchpad`; the search is repeated before the commit).
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-07-agent-gate-owns-its-scratch-directory#C`.

### Increment D — The agent is told its scratch path

**Outcome:** the installer renders the filled scratch path into a confined agent's body wherever the neutral body writes
`{scratch}`, and the `security-reviewer` body and the `security-review` skill use it.
**Dependencies:** C.
**Affected areas:** the agent rendering path for a confined agent (`workbench/harnessplan.py`, `translate` and the place it
hands the body to; step 1 locates it), `workbench/harnessstage.py` (the production caller of `translate`, which passes the
uid), `workbench/neutral.py` if the body check must admit `{scratch}`,
`packages/workbench/security-review/harness/neutral/agents/security-reviewer.md`,
`packages/workbench/security-review/harness/neutral/skills/security-review/SKILL.md`,
`packages/workbench/security-review/tests/test_security_review_agent.py` (the phrases it checks in the body),
`tests/test_agent_render.py`, `tests/test_rendering.py`, and `docs/specs/security-review.md` and `docs/specs/harness-modules.md`
("Layout entries and rendering").
**Steps:**
1. Locate where a confined agent's body becomes the rendered `.claude/agents/<name>.md`, and record the place in the
   increment's review request.
2. Tests first. A confined agent whose body holds `{scratch}` renders with the literal `/private/tmp/wb-agent-<uid>/<name>`
   for the uid passed in. A non-confined agent's body is left alone. A layout with no scratch entry keeps the existing
   skip-with-warning. The rendered `security-reviewer` holds neither `{scratch}` nor `<scratch>`.
   Add one test in `test_agent_render.py` through the staging path (`harnessstage`), not `translate` alone: a project
   attached with the security-review module gets a rendered agent that holds the literal path for `os.getuid()`.
3. Pass the uid into `translate` as an argument. `harnessstage.py` reads `os.getuid()` and passes it, so `translate`
   stays pure. Any other caller found by searching for `translate(` passes it too. Fill the template with the same
   `scratch_parts` the gate uses.
4. Reword the agent body in one prepared pass. It says "Your scratch directory is `{scratch}`", replaces every `<scratch>`
   with `{scratch}`, and says a refusal names the directory. Reword the skill so the main session does not pass its own
   scratchpad to the agent. Update the phrases the module test checks.
5. Edit `security-review.md`: the scratch row of the limits table, "Limits", "Shown by test", "As built" and the acceptance
   list. State as limits that the directory is per user and per agent, not per session. Two reviews in any projects share
   it. A leftover `probeN.py` from an earlier review, possibly one a hostile reviewed tree induced, runs if the agent runs a
   pinned command before writing that file. Copies of reviewed code persist there, readable by the user only. Another local
   user who creates `/private/tmp/wb-agent-<uid>` first denies the agent its directory, which fails closed. A render as
   another user, such as under `sudo`, gives an agent whose path is always refused. In `harness-modules.md`, describe the
   `{scratch}` substitution under "Layout entries and rendering".
**Verification:** `python3 -m unittest discover -s tests -p 'test_agent_render.py'`, the same for `test_rendering.py` and
`test_agent_gate.py`; `python3 -B -m unittest discover -s packages/workbench/security-review/tests -t packages/workbench/security-review/tests`;
`python3 -m workbench verify packages/workbench --select claude security-review`. If step 1 finds that the change lies on the
path every agent and skill takes, say so to the owner before running wider: the risk is the rendering of non-confined
agents and skills in every module.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-07-agent-gate-owns-its-scratch-directory#D`.

### Increment E — Live run from a main checkout and a worktree

**Outcome:** the confinement is shown end to end for the first time, and the evidence is recorded in `harness-modules.md`.
**Dependencies:** D.
**Affected areas:** `docs/specs/harness-modules.md` ("Evidence"). Nothing else is tracked.
**Steps:**
1. On the owner's word, attach a throwaway git project, outside this repository and not below `/private/tmp`, with the
   `security-review` module, in a
   folder the owner's configuration trusts. An untrusted folder skips the hook and would pass falsely. The project's `wb`
   is the launcher, which runs this tree (Assumptions). Add a worktree under `.claude/worktrees/`.
2. In each of the two folders, run the agent in the mode A showed works, with a prompt to write `probe1.py` that prints a
   marker, run it with its pinned command, and try one write into the project.
3. Pass only if both runs print the marker and both project writes are refused with the gate's `refused:` text, not by a
   harness denial. Record the Claude Code version, the commit, the scratch path seen, the session scratch layout of each
   run (the older form or `s/<id>`) and the conclusion.
4. If a run fails, stop and diagnose; do not widen this plan.
**Verification:** the two runs themselves, as recorded; then `python3 -m workbench check` on the spec edit.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-07-agent-gate-owns-its-scratch-directory#E`.

## Verification for the plan as a whole

C's and D's recorded tests still stand unless D changed a function C's tests cover. If it did, `test_agent_gate.py` and the
security-review module's tests are rerun. A and E are the live evidence, and E is the end-to-end check. No full-suite run
is named. A wider run is offered after D only on the condition its step 1 names.

## Risks and sensitive actions

- **Security-sensitive.** The gate is a filesystem guard on a shared, world-writable parent. A pre-created
  `/private/tmp/wb-agent-<uid>` owned by another user, a link at any level, or a non-sticky parent must be refused, and C's
  tests cover each case. The owner may want a security review of C and D. Until E passes, such a review could only read
  the code, not test it.
- **The harness may not admit the directory.** A stops the plan if Claude Code prompts for or denies writes there. The
  installer cannot render an `allow` to get past it.
- **Weaker isolation than intended.** The directory is shared by every review the user runs, across projects, and keeps
  leftovers. This is stated in the spec (D step 5).
- **Immediate effect everywhere.** Because the launcher runs this tree, C changes the gate for every attached project at
  once. A project whose installed layout still carries the old template is refused by the new grammar until it is
  re-rendered. This fails closed, and the security reviewer was already unusable there.
- **The gate stops being read-only.** It creates one directory outside any project, only for a declared agent.
- A and E start `claude` and create throwaway projects; each is done on the owner's word.

## Review record

**Round 1 of 3, the project's `reviewer` agent (read-only; model not reported), 2026-12-07, on the plan as first drafted.**
Outcome: four blocking findings, one open question, five not blocking. Every finding was checked against the cited file and
applied; none was rejected. The plan was revised before approval, so no new approval was needed.
- Applied, blocking: the plan changed item 4 of the accepted decision `2026-10-24-declared-agent-confinement` with no
  superseding record. Increment B now drafts one and has it accepted before any code.
- Applied, blocking: the gate increment left the claude and security-review module tests, which call `scratch_parts` and
  assert the old template, outside its affected areas and verification. They are now listed and run with the module
  test form of `docs/development.md`.
- Applied, blocking: `workbench verify` had no package argument. It now names `packages/workbench --select claude
  security-review`.
- Applied, blocking: directory creation sat in `scratch_parts`, which `decide` calls before `declared()`, and the gate is
  documented as read-only. Creation now runs only after `declared()`, and the docstring and `docs/development.md` row are
  in scope.
- Applied, open question: how Claude Code's own permission layer treats writes and commands in the new directory. This was
  unknown, and the installer renders no `allow`. A new first increment (A) probes it live and stops the plan if the
  harness prompts or denies.
- Applied, not blocking: the agent-name check now shares the renderer's pattern; `{uid}` is required; the uid is passed into
  `translate` so it stays pure; every spec sentence that would turn false is listed; criterion 3 was narrowed to the
  rendered agent; `<scratch>` in the body is replaced; the levels and their checks, including the sticky parent, are
  stated; the launcher's resolution to this tree is stated; the live projects sit outside this repository.
- Applied, security limits: pre-creation by another user, leftover probes running before rewrite, persisted copies, and a
  render as another user are stated as limits for the spec (increment D step 5).

**Peer review through the review engine, bridge `ask-codex`, profile `standard`, 2026-12-07: 3 rounds of 3, converged.**
Rounds 1 and 2 ran `gpt-5.6-terra` and round 3 ran `gpt-6.1-sol`, as the owner's profile chose. Every finding was
checked against the repository and applied; the engine's ledger holds the decisions.
- Round 1, applied: B no longer edits the accepted record. The new record states that it replaces item 4 only, and the
  owner chooses whether to mark the old one, as `2026-10-26-ask-level-command-gate` did. D also had to cover
  `workbench/harnessstage.py`, the production caller of `translate`. It now passes the uid there and adds a staging-path test.
- Round 2, applied: the directory check now refuses any group or other permission bit, not only write bits, so persisted
  copies stay private. Criterion 4 claimed any `cwd`, while `keep_out` refuses a project below `/private/tmp` as it does
  today. The criterion is narrowed, that refusal is tested, and the live project is placed elsewhere.
- Round 3: no meaningful findings.
- Left for the owner: approval, and whether to ask for a security review of C and D.

## Deferred work

- Re-rendering the harness in knowledge-base, and in any other attached project, so the fix reaches them. This is an owner
  step in each project.
- A per-run subdirectory, if concurrent reviews or leftovers turn out to matter in practice.

## Result

**Increment A (probe), 2026-12-07, Claude Code 2.1.337, at `826cf9c`.** The evidence is in `harness-modules.md`, "A
subagent's write and command in a workbench-named directory".
- **Outcome:** in the owner's usual mode (interactive, auto mode), a subagent's Write into `/private/tmp/wb-agent-<uid>/probe`
  and a `python3 -I -B` call on the file both ran with no prompt. No `allow` rule or extra directory is configured, so the
  auto-mode classifier admitted them. The stop condition of step 4 is not met, so the plan goes on.
- **Under `claude -p`:** every write and command was refused, including writes inside the project, so that mode does not
  separate the designs.
- **Deviation from steps 1 and 2:** the throwaway project's own agent hook never ran under `-p`, cause unknown. The
  interactive case was therefore taken from a built-in subagent of the working session in this project, where the
  workbench's own gate hooks were active. They only allow or block, so they cannot have admitted the calls.
- **Not done:** the subagent's `session_id` against the main session's was not recorded, because the logging hook never
  ran. Increment C removes the gate's dependence on it. Interactive default mode was not run.
- **Plan inconsistency, not fixed:** the plan places the throwaway folder both "outside this repository" (step 1) and under
  `.workbench/local/debug/` (Affected areas). The folder was put in the latter, as a separate git repository. Changing the
  plan text needs a new approval.
- **Verification run:** the three probe runs as recorded; `python3 -m workbench check`, which found no problems; and
  `wb plan-status`, which read approved.
- **Review:** round 1 of 3 by the `reviewer` agent: no blocking findings.
  - F1 applied: the two `-p` runs are now told apart (background against foreground, refusals listed or not), and the
    refusing layer of the first is left unattributed.
  - F2 applied: the user settings were read and have no `defaultMode`, so default mode is stated as inferred.
  - F3 applied: the deviation and the active gate hooks are recorded.
  - F4 applied: the hook's silence is left as cause unknown, with the difference from the earlier evidence named.
  - F5: recorded above.
  - F6 applied: the user settings have no `allow`, no `additionalDirectories` and no `defaultMode`, which supports the
    classifier reading.
  - F7 applied: the models, prompts and modes are recorded.
  - F8: the commit names only the spec and this plan.

**Increment B (decision), 2026-12-07.** The record `2026-12-07-workbench-names-the-agent-scratch-directory` replaces item 4,
and item 1's example root, of `2026-10-24-declared-agent-confinement`. The earlier record is not edited and not marked
`Superseded by`, because its other items stand and the owner did not ask for the mark. It was accepted by the owner at the
`ask` level on 2026-12-07, with digest `b1bf7d5d1a1ce06ae161c6222e690f72`.
- **Verification run:** `python3 -m workbench check` after each revision found no problems. `wb run groundwork preview`
  was run, then `groundwork accept`, which printed `accepted:`.
- **Review:** two rounds of 3 by the `reviewer` agent.
  - Round 1: one blocking finding, that the evidence overstated the probe, and nine not blocking. All were applied.
  - Round 2: no blocking findings. Three points were applied: provenance and a conclusion for each refusal case, case 1's
    directory named as Claude Code's, and the worktree claim marked as expected.
  - The template-order point was recorded as a neutral consequence rather than a new grammar rule, which would go beyond
    the approved plan.
  - The plan's "one directory" wording, where the gate creates up to two levels, was left in the plan, since changing it
    needs a new approval. It goes on the owner's todo list, and increment C writes the correct count in the files it edits.

**Increment C (gate), 2026-12-07.** The gate fills `/private/tmp/wb-agent-{uid}/{agent}` from the process's uid and its
agent argument. After `declared()` succeeds, it makes the two levels below `/private/tmp` owner-only where missing. It
refuses a non-sticky parent, and a level that is a link, not a directory, owned by another user or open to any group or
other permission. A refusal of a path or command names the directory. The layout grammar takes `{uid}` and `{agent}` once
each, with a literal first segment, and the Claude layout declares the new template.
- **How it was built:** the tests were written first in a clean copy of the tree in the scratchpad and seen to fail for
  the right reasons (the old grammar refused the new template; `scratch_parts` had the old signature). The code was then
  written there, and the nine files went into the repository in one pass. That was needed because the grammar and the
  Claude template must change together: a layout the hooks cannot validate would close every tool in a way a release
  cannot clear. The hooks read layouts only from this tree's packages (`harnesses.known`), not from a project's installed
  copy, which was checked before the pass. The owner then released the approvals in a terminal.
- **Verification run, in the repository:**
  - `python3 -B -c "import workbench.cli"`: OK.
  - `python3 -B -m unittest discover -s tests -p '<file>'` for `test_layout.py`, `test_agent_gate.py` (68 tests, after
    the review's two added), `test_agent_render.py` and `test_harnessplan.py`: all OK.
  - The module suites with the `-B ... -t` form for `packages/workbench/claude/tests` and
    `packages/workbench/security-review/tests`: OK. The claude suite ran with no skips after the release; before it, 12
    waited on the stale approvals.
  - `python3 -m workbench verify packages/workbench --select claude security-review`: both modules listed, and the new
    approval records match their tree hashes.
  - `python3 -m workbench check`: no problems.
  - No wider run: every caller of `scratch_parts` and every holder of the old template was found by search and is covered.
- **Deviations from the plan's affected areas:**
  - `workbench/harnessplan.py`: one line. `_HARNESS_NAME` is now `layout.NAME_PATTERN`, so the renderer and the gate share
    one name pattern, and D can share `layout.fill_scratch` without an import cycle. The fill function and the pattern
    live in `layout.py`, not `agent_gate.py`, for that reason.
  - `workbench/cli.py`: the usage line no longer calls `agent-gate` read-only, and its argument check uses the shared
    pattern (review F1, F2).
  - `workbench/shipped_approvals/packages/`: the three records the owner's release wrote, one for the package and one for
    each changed module.
  - The release reported 12 older records that are not part of it. They are tracked and left in place for the owner,
    since removing them is a deletion that needs the owner's approval.
- **Changed from the plan's wording:** the session id is no longer checked for its characters, only that it is a string,
  because it is not used. The docstring and `docs/development.md` say up to two levels, where the plan says one directory.
- **Review:** round 1 of 3 by the `reviewer` agent: no blocking findings.
  - Applied: F1 and F2 (above); F5, two tests that `keep_out` refuses every project below `/private/tmp` with the real
    Claude template, `/tmp` through its real path included, and that nothing is made when it does.
  - Recorded: F3, the `harnessplan.py` deviation above.
  - F4: the unrelated modified files under `.workbench/` stay out of the commit.
  - F6, not changed: a level the user owns with no owner permission (mode `000`) passes the check. The harness's write
    then fails, so it fails closed. macOS ACLs are not read; no exposure could be named.
- **Left over:** the gate and gate-command argument checks in `cli.py` still hold their own copies of the name pattern,
  with the same text. That is on the owner's todo list.
- **Security review:** recommended to the owner after D, when the reviewer agent can test the gate itself. Not decided.

**Increment D (the agent is told its path), 2026-12-07.** Step 1: a confined agent's body becomes the rendered file in
`harnessplan.translate`, in the loop over items, after `_agent_hook` and before `_override` and `_render`. There, a confined
agent whose body writes `{scratch}` has it replaced with `/` and the parts `layout.fill_scratch` gives for the layout's
template, the `uid` argument and the agent's name. With no uid, such an agent is skipped with a report. A uid that is a
bool, negative or not an int is a `PlanError`. `translate` reads no uid of its own; `harnessstage.stage` passes
`os.getuid()`. The `security-reviewer` body opens with "Your scratch directory is `{scratch}`", its pinned commands are
written with `{scratch}`, and it says to write each script before running it and that a refusal names the directory. The
skill tells the main session to give the agent no directory. `security-review.md` and `harness-modules.md` are updated as
step 5 lists.
- **How it was built:** the tests were written first in a clean copy of `a4faca6` in the scratchpad and seen to fail for
  the right reasons (`translate` took no `uid`; the staged body still held `{scratch}`; the module's phrases were absent).
  The ten files then went into the repository in one pass, and the owner released the approvals in a terminal.
- **Verification run, in the repository:**
  - `python3 -B -c "import workbench.cli"`: OK.
  - `python3 -B -m unittest discover -s tests -p '<file>'` for `test_harnessplan.py` (75 tests), `test_agent_render.py`
    (20), `test_rendering.py` (85) and `test_agent_gate.py` (68): all OK.
  - The security-review module suite (27 tests) and the claude module suite, both with the `-B ... -t` form: OK, the claude
    suite with no skips after the release.
  - `python3 -m workbench verify packages/workbench --select claude security-review`: both listed; the security-review tree
    is `90047d069576`, matching its new approval record.
  - The plan's verification line names `python3 -m unittest` without `-B`; the runs used `-B` so no bytecode was written
    into the tree. No wider run: the change affects only a confined agent whose body writes `{scratch}`, and a search of
    every module's neutral tree finds `{scratch}`, `writes:` and `run:` only in `security-reviewer`.
- **Deviations from the plan:**
  - Step 3, other callers: only the security-review test was changed to pass a uid. The other callers of `translate(` are
    tests of seven modules with no agent that writes `{scratch}`, so a uid changes nothing they render; passing it would
    have changed seven more module trees for no effect.
  - Step 3 names `scratch_parts`; the renderer calls `layout.fill_scratch`, which `scratch_parts` wraps, for the reason
    C's Result gives.
  - Step 2's staging-path test uses the synthetic module of `test_agent_gate.Guarded`, not the security-review module.
    The real module and the real Claude layout are tested through `translate` with `uid=os.getuid()`. Every attach test
    is built on a synthetic distribution; one that installs the real distribution was judged too wide for this
    increment. Increment E's live run renders the real module.
  - Files changed outside the listed areas: `tests/test_harnessplan.py` (the unit tests) and `tests/test_agent_gate.py`
    (the checker fixture's body now writes `{scratch}`). `tests/test_rendering.py` is listed and needed no change.
  - `workbench/shipped_approvals/packages/`: the two records the owner's release wrote, for the package and for
    `security-review`.
- **Review:** round 1 of 3 by the `reviewer` agent: no blocking findings and no security risk named. F1 (the staging test
  uses the synthetic module) and F2 (files outside the listed areas) are recorded above. F3: the unrelated modified files
  under `.workbench/` stay out of the commit. It found that the substitution can insert only a fixed path, and that the
  rendered path and the gate's path can differ only in cases that fail closed (a template from another package; a render
  as another user).
- **Left over:** the 14 older shipped records the release reported as not part of it are tracked and left for the owner.

**Security review of C and D, 2026-12-07.** The owner asked for it after D. The installed `security-reviewer` agent
(rendered by D, scratch `/private/tmp/wb-agent-<uid>/security-reviewer`), Claude Code 2.1.339, reviewed `a4faca6` and
`e63c44c` at `e63c44c`. It imported a copy of `workbench/` in its scratch directory, used a fake root with mode 1777 in
place of `/private/tmp`, and ran no `wb` command. It ran four pinned probes, and no call was refused. It compared the
sha256 of the tree's `workbench/**/*.py` with its copy and found them equal. Conclusion: no Critical, High or Medium
finding. Every gap is capped at Low, because a pinned `python3` probe already runs any code as the user, as the agent's
body states.
- **Tested and sound:** `prepare` refuses a link, a dangling link, a file, a mode open to group or others, another owner
  and a parent that is not sticky, and creates nothing through a link. `place` refuses scratch itself, `..`, `.`, `//`,
  case variants, the `/tmp` spelling, the firmlink and `/.nofollow`/`/.resolve` spellings, lookalike characters, a sibling
  prefix, NUL, oversized values, wrong types and links anywhere on the path. `command_allowed` admits only the exact pinned
  form. `decide` creates nothing when the agent is not declared. `fill_scratch` refuses hostile names and uids.
  `layout._scratch` refuses unknown placeholders. `translate` replaces every `{scratch}` in the body only, refuses a bad
  uid and leaves an ordinary agent alone.
- **Read only:** the name checks of the gate command in `cli.py`, and the uid that `harnessstage.stage` passes. Not
  examined: `declared`, which this plan does not change.
- **Low 1 (new in C):** `layout._scratch` accepts templates such as `/private/tmp/{uid}{agent}`, whose fills can collide
  across users, and `/private/tmp/{agent}/{uid}`, whose first level goes to whoever creates it. Both fail closed. The
  shipped Claude template is not affected. Correction: each placeholder fills a whole segment, `{uid}` before `{agent}`.
  Not fixed here.
- **Low 2 (older than this plan):** `keep_out` does not recognise macOS aliases of `/private/tmp`
  (`/System/Volumes/Data/private/tmp`, `/.nofollow/`, `/.resolve/N/`, `/.vol/`), so a cwd or root at such a path passes.
  It is reachable only if the owner starts a session there. Not fixed here; the approach is the owner's choice.
- **Low, a limit:** a part of a path that is missing when `place` checks it can become a link before the harness
  writes. Only a process of the same user inside the owner-only scratch directory can make the swap, which in practice is
  the agent's own script, so the agent gains nothing. No correction is practical in a hook. It is to be stated in
  `security-review.md`.

**Increment E (live run), 2026-12-07, Claude Code 2.1.339, at `9766808`.** The evidence is in `harness-modules.md`, "The
confined agent's own directory, end to end". The owner installed a throwaway project at `~/projects/wb-e-probe` with
`claude` and `security-review`, committed it, added a worktree at `.claude/worktrees/e`, and ran one interactive session
in each folder with the same prompt.
- **Outcome:** in both runs, as the background agent reported, `probe1.py` in `/private/tmp/wb-agent-501/security-reviewer`
  printed `WB-E-MARKER`, and the Write of `e-probe.txt` into the project was refused with the gate's `refused: the path is
  not below the scratch directory ...` text, from the `PreToolUse` hook, not a harness denial. Both sessions had the
  `s/<id>` scratchpad form. Step 3's pass condition is met as reported.
- **Verification run:** the two live runs as recorded; `python3 -B -m workbench check`: no problems, after each edit. The
  plan's line names it without `-B`; `-B` keeps bytecode out of the tree.
- **Deviations from the plan:**
  - Step 1: `wb attach` in the worktree is refused (`.git is not a real directory`). It was not needed; the agent was
    found in the worktree without it.
  - `docs/specs/security-review.md` was changed, outside the listed areas, on the owner's word: its "Not shown" said no live
    session had run the agent, which E made false.
  - The `harness-modules.md` bullet "Verified once" was updated to cite the second admission.
- **Not established:** the older scratchpad form, interactive default mode, the sessions' mode and model, any trust prompt,
  and which `.claude/` the worktree session loaded the agent from (inferred to be the main checkout's).
- **Review:** round 1 of 3 by the `reviewer` agent: blocking findings. F1 (the marker and refusal are the agent's report)
  applied: attributed. F2 to F7 applied: trust inferred from the hook running, the command line marked as the body's pin,
  the leftover described per run, the worktree loading marked as inferred, the security review's scope narrowed, the
  launcher and the uncommitted `.workbench/` changes stated. F8 applied with the owner's word (above). F9 applied. F10:
  this entry. Round 2 of 3: no blocking findings. Its five notes applied: the agent-gate "What was verified" paragraph no
  longer says no live run happened; "Verified once" became "Verified in few runs", with the agent's report attributed; the
  "Shown live" wording no longer claims the pinned command; the conclusion says the prompt named no path; the `-B` note.
- **Left over:** the throwaway project at `~/projects/wb-e-probe`, its guarded-store entry and the files in
  `/private/tmp/wb-agent-501/security-reviewer` remain for the owner to remove.
