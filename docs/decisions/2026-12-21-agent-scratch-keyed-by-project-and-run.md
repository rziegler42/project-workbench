# A confined agent's scratch directory is keyed by the project, and each run works in its own folder

Status: Accepted by Robert Ziegler <25854477+rziegler42@users.noreply.github.com> on 2026-12-21
Date: 2026-12-21

## Context

Decision `2026-12-07-workbench-names-the-agent-scratch-directory`, item 2, keys a confined agent's scratch directory by the
user and the agent only. The Claude layout declares `/private/tmp/wb-agent-{uid}/{agent}`. The `security-reviewer` agent may
run only four pinned commands in it, `python3 -I -B {scratch}/probe1.py` to `probe4.py`.

On 2026-12-21 the owner reported that only one project on the machine could run a security review at a time. Every review uses
`/private/tmp/wb-agent-<uid>/security-reviewer/` and the same four probe names, so two at once overwrite and run each other's
probe scripts. The record
`2026-12-07` had named this risk under its consequences ("weaker isolation"). The owner asked for security reviews in several
projects, and in two sessions on one project working on different branches, to run at once without conflict.

Constraints that still hold from `2026-12-07`: the agent has no shell, so it can use only a path written in its instructions or
its prompt; the gate sees one hook call at a time (working directory, session id, tool and input) and never the prompt.

What the code gives to work with, at commit `738ba40`:

- Every installed project has a project ID, the SHA-256 of the `seed` in its tracked `.workbench/manifest.json`
  (`workbench/wbkit/project.py`, `project_id`, `read_id`). The gate already obtains it with the installed modules and does not
  use it (`workbench/agent_gate.py`, `installed_modules`).
- The gate finds the project by walking up from the working directory to a directory whose `.git` is a directory
  (`project.find_root`). A worktree nested inside the main checkout therefore resolves the main checkout, and reads the same
  manifest the agent file was rendered from. A linked worktree outside the main checkout has a `.git` file, not a directory,
  so the gate finds no project there and refuses every gated call, as today. Claude Code places its own worktrees inside the
  checkout, and a second clone has a `.git` directory of its own, so both resolve a project.
- The gate takes the scratch template from the workbench distribution that runs it (`harnesses.load` over the distribution's
  packages), while the agent file's text and the pinned commands come from the project's installed copy. The two change at
  different times: the first when the distribution changes, the second when the project is upgraded or re-rendered.
- The session that starts a review writes the agent's prompt, so it can hand the agent a run name.

The plan that builds this is drafted from this record.

## Decision

1. **This record replaces item 2 of `2026-12-07-workbench-names-the-agent-scratch-directory`, and items 3 and 5 in part.**
   Items 1 and 4 stand. Item 3 stands except for its placeholders (item 3 below), and item 5 stands except for the levels it
   names (item 5 below).
2. **The directory is keyed by the user, the project and the agent.** The project key is the first 16 hex digits of the
   project ID. The installer fills it from the manifest of the project it renders; the gate fills it from the manifest of the
   project it resolves. Nothing the harness chooses at run time decides it but which project holds the working directory.
3. **The layout's template names `{uid}`, `{project}` and `{agent}` each exactly once,** with a literal first segment, and, as
   a new rule the layout check enforces, `{uid}` as the first level below the literal part. The Claude layout declares
   `/private/tmp/wb-agent-{uid}/{project}/{agent}`.
4. **Each run works in a folder of its own, one level below the directory.**
   - The session that starts a confined agent gives it a run name in its prompt: 1 to 48 characters of `[a-z0-9-]`, starting
     with a letter or digit. The security-review skill forms it as `<branch part>-<suffix>`. The branch part is the current
     branch, lower-cased, every run of other characters made one `-`, leading and trailing `-` removed, cut to 32 characters;
     it is `run` when there is no branch or nothing is left. The suffix is always present: eight lower-case hex digits the
     session reads from the system's random source with a command the skill names, never digits it makes up. Two runs then
     share a folder only if their suffixes match, about one chance in four billion; the gate does not check it.
   - The neutral grammar of a pinned command replaces the token `{scratch}/<name>` with `{scratch}/{run}/<name>`, which matches
     `<directory>/<run>/<name>` for any `<run>` of that form; an agent file that still uses the old token is refused at install.
     The installer fills `{scratch}` in the agent's text as today and leaves `{run}` for the agent to fill with the name its
     prompt gives. An edit is admitted only strictly below `<directory>/<run>/` for a `<run>` of that form.
   - The gate checks the form of the run segment before it creates anything, then creates the run folder owner-only, and
     refuses it if it is a link, owned by another user, or open to a group or other users.
   - The gate cannot tell which run name the session gave, because it never sees the prompt. Keeping runs apart inside one
     project rests on each agent using the name it was given.
5. **The gate creates the levels the template adds below its literal part, and the run folder.** For the Claude layout these
   are `wb-agent-<uid>`, `<project>`, `<agent>` and `<run>`, each made owner-only when missing and checked as item 5 of
   `2026-12-07` says. They are the only things the gate writes.
6. **Where two sessions on one project can run at once.** In the main checkout, in a worktree inside it, and in a second
   clone. A linked worktree outside the main checkout stays unsupported: the gate refuses it before any scratch question
   arises, and changing how the gate finds a project is a separate decision.
7. **A project needs one re-render or upgrade after the distribution changes.** Until then its agent is told the old path and
   the old pinned commands, and the gate, which already uses the new template, refuses its writes and commands, naming the
   directory. This fails closed.

## Alternatives considered

- **The branch name as the key, rendered at install.** Rejected: the installer renders the path once, a checkout changes the
  branch without a re-render, and the harness loads one agent file for the main checkout and its worktrees, so every worktree
  would read the same branch. A branch can also hold `/` and other characters, and can be renamed during a run. The branch is
  kept as a part of the run name, made safe.
- **The project root's path as the key.** Rejected: the key would change when a project folder is moved or renamed, leaving
  the rendered path stale, and a path needs hashing to fit a segment, which the project ID already is.
- **A hash of the repository's first commit.** Rejected: it needs git at render and at every gated call, and it gives every
  clone and fork the same key, which the project ID also does; the project ID is already computed.
- **A new random ID written into the manifest at upgrade.** Rejected: the project ID already exists, and a new tracked field
  would be absent from a branch made before it.
- **Keep one directory per user and agent, and add only the run folder.** Rejected: two projects could pick the same run name,
  and each project's edit tools would still share a folder with every other project's.
- **A run folder that the gate names from the session id.** Rejected: the agent cannot learn the session id without a shell,
  so it could not name the path, and whether a subagent's hook carries its own session id is not established.
- **Read the template from the project's installed copy, so an un-rendered project keeps the old path.** Rejected for now:
  it would keep the shared directory in use in every project not yet re-rendered, which is the collision being removed. It is
  the alternative to choose if a refusal until re-render proves costly.

## Consequences

- **Good:** reviews in different projects no longer share a folder or a probe script, and two runs in one project, on the same
  branch or another, work in different run folders when each uses its given name.
- **Good:** each project's edit tools stay in that project's folder, while no two projects carry the same seed.
- **Bad: isolation between runs in one project is cooperative.** An agent may write to, and run probes in, any run folder of
  its project for its agent, including one another session is using or one left from an earlier run. A probe a hostile reviewed
  tree induced could reach those. This is the leftover-script risk of `2026-12-07`, now limited to one project.
- **Bad: not a read boundary.** The agent's read and search tools are not gated, and a probe runs as the user, so one project's
  reviewer can still read another project's scratch folders. The change removes accidental collisions; it does not hide one
  project's copies from another.
- **Bad: the agent depends on its prompt.** A session that gives no run name leaves the agent to guess one; the gate admits any
  name of the right form. The skill's wording is the only guard.
- **Bad: every project is refused until it is re-rendered** after the distribution changes (item 7).
- **Bad: not every worktree.** A session in a linked worktree outside the main checkout still cannot run a confined agent
  (item 6).
- **Bad: shared project keys.** Every tree with the same manifest seed, such as a clone or a fork, shares the project level.
  Run names still differ. The ID agrees across branches only while every branch carries the same seed. The seed is tracked and
  not secret, so a hostile reviewed tree can copy another project's seed and reach that project's level with its edit tools;
  this adds no reach beyond what its probes already have as the user.
- **Bad: leftovers grow.** Each run leaves a folder of throwaway files until it is removed.
- **Bad: the gate writes two more levels** outside any project than before.
- **Neutral:** the security-review skill stops passing "no directory" and passes a run name; its statement that the directory
  is the same in every session and worktree changes to the project and run form.

## Evidence

- The collision: the owner's report on 2026-12-21 that only one project on the machine could run a security review at a time.
  No command output of the incident was kept. Its cause was read from the code at commit `738ba40`: the Claude layout's
  template in `packages/workbench/claude/module.json` names no project or run, `layout.fill_scratch` fills only the user id
  and the agent, and the `security-reviewer` agent file pins four fixed probe names. Conclusion: two reviews at once, in any
  two projects, write and run the same files.
- A read-only survey of the repository at commit `738ba40`, on 2026-12-21, by a Claude Code 2.1.354 `Explore` subagent
  (model Opus 5.5), with read, search and grep only and no edits. Method: it searched `workbench/` and `packages/` for fixed
  paths under `/tmp` and the user's configuration and data folders, `tempfile` uses, locks (`flock`, `LOCK_NB`), ports,
  sockets, PID files and databases, and read each hit's code. Conclusion: the scratch directory and the fixed probe names are
  the only collision between different projects found; the others are within one project or one repository. A search of this
  kind can miss a path built at run time from parts it did not search for.
- Two read-only reviews of this record against the code at `738ba40`, on 2026-12-21, by the Claude Code 2.1.354 `reviewer`
  agent (read and search tools only, model Opus 5.5), and three rounds of the review engine with model `gpt-5.6-terra`. The
  reviewer agent found: `project.find_root` resolves a nested
  worktree to its main checkout; the gate loads the template from the distribution (`workbench/cli.py`, `harnesses.load`,
  `firstparty.default_distribution`) and the pinned commands from the project's installed agent file; `neutral.run_token_ok`
  admits only `{scratch}/<name>` today. Conclusion: item 7 and the grammar change of item 4 are needed.
- Where Claude Code puts a worktree: the live run recorded in `docs/specs/harness-modules.md`, which used a worktree under
  `.claude/worktrees/` inside the checkout. One observation, not a guarantee of the harness.

## Related files and decisions

- `2026-12-07-workbench-names-the-agent-scratch-directory` (item 2 replaced, items 3 and 5 replaced in part),
  `2026-10-24-declared-agent-confinement`, `2026-10-19-restrictive-only-permissions`
- `docs/specs/harness-modules.md`, `docs/specs/security-review.md`, and the module docstring of `workbench/agent_gate.py`,
  which describe the user-and-agent form
- The owner decides, when accepting this record, whether `2026-12-07-workbench-names-the-agent-scratch-directory` is marked
  `Superseded by` it. Its other items stand.
