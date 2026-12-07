# The workbench names a confined agent's scratch directory, keyed by the user and the agent

Status: Accepted by Robert Ziegler <25854477+rziegler42@users.noreply.github.com> on 2026-12-07
Date: 2026-12-07

## Context

Decision `2026-10-24-declared-agent-confinement`, item 4, holds that "a harness layout declares where its session
temporary directory is". The Claude layout therefore declares a template of Claude Code's own session scratchpad,
`/private/tmp/claude-{uid}/{cwd_key}/{session_id}/scratchpad`. The agent gate fills it from each hook call's working directory
and session id. The template was observed once and is documented nowhere.

Since then, three cases have been seen in which that template does not give the scratchpad the agent uses:

1. **In a git worktree,** Claude Code keeps the session's scratchpad under the main project's folder name, while the hook's
   working directory is the worktree. The confined agent `security-reviewer` had every write and pinned command refused.
2. **Under a newer layout,** Claude Code now also gives sessions `/private/tmp/claude-{uid}/s/<numeric id>/scratchpad`, in use
   side by side with the older form. Neither the working directory nor the session id gives that path. No refusal of the agent
   under this layout is recorded. The template cannot express it.
3. **For a subagent,** the path the main session handed over and the path the gate derived from the agent's own calls did
   not agree. Every write and command was refused.

The agent has no general shell, so it can only use a path written out in its instructions or its prompt. The gate can only
use what the hook input and the installed project give it. The plan `2026-12-07-agent-gate-owns-its-scratch-directory`
records the design.

## Decision

1. **This record replaces item 4 of `2026-10-24-declared-agent-confinement`.** Items 2, 3, 5 and 6 of that record, and its
   dated note, stand. So does item 1, except for its example of a root, "the session's temporary directory", which this
   record replaces with the directory below.
2. **The workbench names the directory, not the harness.** A confined agent's scratch directory is keyed by the user and the
   agent only. Nothing the harness chooses at run time decides it: neither the session, nor the working directory, nor the
   harness's own scratchpad.
3. **The layout still declares the template.** A harness layout declares a template with the user id and the agent name as
   its only placeholders, each exactly once, and a literal first segment. The Claude layout declares
   `/private/tmp/wb-agent-{uid}/{agent}`.
4. **The installer tells the agent the path.** It renders the filled path into the confined agent's instructions, so the
   agent reads the literal path. A refusal of a write or command outside the directory also names the directory.
5. **The gate creates and checks it.** Only for an agent the project declares, the gate creates each level the template adds
   below its literal part (`wb-agent-<uid>` and `<agent>`) owner-only when it is missing. It refuses the directory when such a
   level is a link, is owned by another user, or grants any group or other permission. The literal parent (`/private/tmp`) is
   checked only to be a real directory, not a link, with the sticky bit. Those two levels are the only things the gate
   writes.

## Alternatives considered

- **Keep the harness's session scratchpad, and add the worktree and `s/<id>` forms to the template.** Rejected: the numeric
  id cannot be tied to a session from the hook input, and each new harness layout would break the gate again.
- **Key the directory by session.** Rejected: the agent has no shell and cannot learn a session id, so it cannot build the
  path. Whether a subagent's hook carries its own session id or the main session's is also not established, so the main
  session could not be sure to hand over the right one.
- **Key it by the project root.** Rejected: in a worktree the gate resolves the worktree as the root, while the agent file the
  harness loads comes from the main checkout, so the two sides differ.
- **Tell the agent the path only through the refusal.** Rejected as the sole channel. It costs a refused call each run, and it
  makes the path depend on the agent reading an error. Naming the directory in a refusal is kept as a help (Decision 4).
- **Render an `allow` rule for the directory.** Rejected by `2026-10-19-restrictive-only-permissions`.

## Consequences

- **Good, expected:** the agent and the gate are expected to agree on one path in a main checkout, a worktree, and every
  scratch layout seen so far. The plan's live run is the first end-to-end check.
- **Good:** the gate no longer depends on an undocumented harness path.
- **Bad: admission rests on a judgment.** The harness admits the directory through the auto-mode classifier's judgment, made
  per call, and not through a rule. That was seen once, with a built-in subagent rather than the confined agent. A later call
  or version may decide otherwise. The plan's live run of the real agent is the next check.
- **Bad: an extra prompt outside auto mode.** Outside the owner's usual auto mode, the harness's own permission layer is
  expected to prompt for a write to the directory. Whether it would have prompted for its own scratchpad is untested. The
  installer cannot lift this, because it renders no `allow`.
- **Bad: weaker isolation.** The directory is shared by every review the user runs, in every project, and keeps what earlier
  runs left. A leftover probe script, possibly one a hostile reviewed tree induced, runs if the agent runs it before writing
  it again. Copies of reviewed code persist there, readable by the user only.
- **Bad: a denial of service.** Another local user who creates `/private/tmp/wb-agent-<uid>` first denies the agent its
  directory. The gate fails closed.
- **Bad: a render as another user.** A render as another user, such as under `sudo`, writes a uid the gate never matches, so
  that agent is always refused.
- **Bad: no longer read-only.** The gate creates up to two directories outside any project, where until now it wrote nothing.
- **Neutral: the grammar does not fix the order of the placeholders.** A template whose first added level is not keyed
  by the user (for example `/private/tmp/{agent}/{uid}`) passes the grammar. Since each added level must be owned by the
  user, that level would serve only the first user to create it, and refuse every other user. This fails closed. The Claude
  template keys its first added level by the user. A layout author must do the same.
- **Neutral:** projects rendered before the change carry the old template and are refused until they are re-rendered.

## Evidence

- **Case 1:** the refusals rest on the owner's report from a knowledge-base session on 2026-12-07, whose Claude Code version
  is not recorded. A listing of `/private/tmp/claude-<uid>/` was read with `ls` on the same day, from a session running
  Claude Code 2.1.337. It showed that the directory the old template gives for that worktree session exists, made by Claude
  Code, with no `scratchpad` in it. The sessions under the main project's folder name hold the scratchpads. Conclusion: in a
  worktree, the old template names a directory the agent was not told to use.
- **Case 2:** the same listing showed the `s/<numeric id>` form for 18 sessions, the session writing this record among them,
  alongside directories of the older form. Conclusion: the session id and working directory no longer determine the
  scratchpad's path.
- **Case 3:** the review record of plan `2026-10-29-action-review-shadow-hook`. Conclusion: the main session's path and the
  gate's derived path disagreed for a subagent, and every call was refused.
- **The harness permission layer:** increment A of the plan, with Claude Code 2.1.337, at commit `826cf9c`, recorded in
  `docs/specs/harness-modules.md`, "A subagent's write and command in a workbench-named directory". One run of each case.
  - In interactive auto mode, with no `allow` rule configured, a built-in general-purpose subagent of the working session wrote
    to `/private/tmp/wb-agent-<uid>/probe` and ran `python3 -I -B` on the file, with no prompt. The workbench's gate hooks
    were active.
  - Under `claude -p`, every unlisted write and command was refused, so that mode does not separate the designs.
  - Conclusion: in the owner's usual mode the harness admitted the directory once, through its classifier and not a rule.

## Related files and decisions

- `2026-10-24-declared-agent-confinement` (item 4 replaced, item 1's example root replaced), `2026-10-19-restrictive-only-permissions`
- `docs/plans/2026-12-07-agent-gate-owns-its-scratch-directory.md`, `docs/specs/harness-modules.md`, `docs/specs/security-review.md`
- The owner decides, when accepting this record, whether `2026-10-24-declared-agent-confinement` is marked `Superseded by` it.
  Its other items stand.
