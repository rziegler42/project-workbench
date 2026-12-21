# A knowledge module may let the agent write its own records and ask the owner's servers

Status: Rejected
Date: 2026-12-21

## Context

`docs/specs/knowledge-tools.md`, "Reads and writes", sets the rule every knowledge module follows for which of its commands an agent
may run:

- a read that changes no stored content and sends nothing out of the machine is a command an agent may run;
- a command that creates or changes a store, mines content, or can send content to a service is owner-run, listed in the command's
  `owner` field.

Plan `2026-12-21-drafting-skills-allow-knowledge-search` added a sentence to the drafting skills `brainstorm`, `draft-plan`,
`draft-decision` and `draft-roadmap` that follows that rule: a module providing a `knowledge-search` capability may have "its
searches and reads that change no stored content and send nothing off the machine" run.

The knowledge base is built in its own project as the `kb` package's module, which declares `kb:knowledge-search`. Against kb
version 0.1.9 (knowledge-base commit `edf0196`), as that project's brief to this one reports, the rule leaves the drafting skills only
word search and reading. It shuts out:

- the problem search and the theme walk, whose text goes to the owner's own model server on the owner's network;
- the record of what a book changed, which is the evidence the knowledge-base roadmap counts;
- marking news as seen and the two crawl requests, which write records the module keeps.

The owner chose, on 2026-12-21, to widen the rule rather than narrow the kb block, and asked for this record.

The workbench already lets an agent send text to an owner-configured server: `ask-ollama ask` sends a prompt to the server the owner
names in `bridge-endpoints.json` in the owner's guarded store (`docs/specs/ask-ollama.md`; decision
`2026-11-01-endpoint-records-in-the-store`). That decision records that where the server is, is the owner's word and is not checked.

## Decision

1. **The rule of "Reads and writes" gains a third kind of command an agent may run.** A knowledge module may leave out of its
   `owner` field a command that does both of these, and no more:
   - it writes only records the module itself keeps, in its own store, within bounds its own engine enforces per call or per period;
   - it sends content only to a server the owner configured outside the project, in a file the agent cannot write, and to no other
     host.
   Every other command that creates or changes a store, mines content or can send content to a service stays owner-run.
2. **The module's spec and policy say which commands are of that kind, and why each qualifies.** The workbench cannot check where a
   command sends data or what it writes. The owner's approval of the module, which reads that statement, is the check.
3. **The drafting skills allow those commands by the capability, as the module's policy gives them.** The sentence added by plan
   `2026-12-21-drafting-skills-allow-knowledge-search` is replaced, in the same four skills, by one that allows the commands the
   providing module's policy names, when they send nothing except to a server the owner configured outside the project and write
   nothing except the records that module keeps. It still names no package, module or command. `draft-spec` still gets none.
4. **Content sent to the owner's server is put in general words.** The module's policy requires that a question sent to a server
   names no project, person or anything private; that is the module's rule, and the drafting skills do not repeat it.

## Alternatives considered

- **Narrow the kb block to what the current rule allows.** Rejected by the owner: the problem search, the theme walk and the record
  of what a book changed are the uses the drafting work wants, and the record is the knowledge base's own evidence.
- **Leave these commands owner-run and have the agent ask the owner each time.** Rejected: a drafting task can make several
  searches, and a stop for each would make the library unusable during drafting.
- **Have the workbench check the destination or the writes.** Rejected for now: the workbench runs a module's helper and does not see
  its network calls or its store. A check would need a new boundary, such as a network sandbox, which is not built.
- **Widen the skills' sentence only, and leave the spec's rule as it is.** Rejected: the module's `owner` field follows the spec, so
  the commands would stay owner-run and the sentence would allow nothing new; and the skills would contradict the spec.

## Consequences

- **Good:** the drafting skills can use the library as the owner wants, through one sentence that names no module.
- **Good:** the rule stays one rule for every knowledge module, written in the spec.
- **Bad: text leaves the machine on the agent's call.** A question goes to the owner's model server without a stop. If the endpoint
  file names a host that is not the owner's, the text goes there; the location is the owner's word, as for `ask-ollama`.
- **Bad: the agent writes to a store.** Records the module keeps change on the agent's call, within the engine's bounds. A hostile
  reviewed text could lead an agent to write misleading records; the bounds limit how many.
- **Bad: the check is a statement, not an enforcement.** The workbench relies on the module's spec and policy to say which commands
  qualify. A module that misdescribes a command is caught only by the owner's reading at approval.
- **Bad:** the `mempalace` module keeps the stricter rule ("an agent cannot add to the palace"), so two knowledge modules differ in
  what an agent may write. That is each module's choice under the wider rule.
- **Neutral:** no workbench code changes; the spec, the four skills and their tests do.

## Evidence

- `docs/specs/knowledge-tools.md`, "Reads and writes", at commit `29b943f`: the current rule, read on 2026-12-21.
- The four skills and their tests at `29b943f`: the sentence of plan `2026-12-21-drafting-skills-allow-knowledge-search`.
- The knowledge-base project's brief to this project, 2026-12-21, follow-up section: the kb 0.1.9 commands the current sentence shuts
  out and the owner's choice. A brief from another project's session, not checkable from this repository; cited for the owner's choice
  and the command list only.
- `docs/specs/ask-ollama.md` and decision `2026-11-01-endpoint-records-in-the-store` at `29b943f`: the precedent of an agent sending
  text to an owner-configured server, and that the server's location is the owner's word.

## Related files and decisions

- `docs/specs/knowledge-tools.md`, `docs/specs/mempalace.md`, `docs/specs/ask-ollama.md`
- `2026-11-01-endpoint-records-in-the-store`, `2026-10-19-restrictive-only-permissions`
- Plan `2026-12-21-drafting-skills-allow-knowledge-search` (its sentence is replaced)

## Rejected, 2026-12-21

The owner rejected this record on 2026-12-21, before acceptance, after a review by the reviewer agent. The review found that an
existing mechanism meets the goal without changing the spec's rule: a module keeps such commands in its `owner` field and declares
`levels` for them (`docs/specs/module-contract.md`, `commands[].levels`; decision `2026-10-27-owner-run-arguments-take-a-level`), and
the owner sets each one's level in the personal settings, where the command gate enforces it on every call. The review also found that
item 1's second condition cannot be applied as written, since the only file the workbench keeps the agent from writing is the guarded
store and only in a harness that provides `permissions`, and that an agent-written crawl request may lead to a fetch from a host the
agent names. The drafting skills follow the `levels` route instead (plan `2026-12-21-knowledge-search-calls-the-owners-servers`).
