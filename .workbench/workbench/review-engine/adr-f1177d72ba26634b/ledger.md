# Review of docs/decisions/2026-12-21-agent-scratch-keyed-by-project-and-run.md

This file is a rendering of state.json for people. It is never read back.

- Kind: adr
- Rounds in this window: 4 of 4 rounds (ceiling 5)
- Rounds in all: 4
- Decisions recorded: 4
- Closed: no

## Rounds

- Round 1, 2026-12-21T19:44:45Z: the reviewer said changes_needed, the engine read changes_needed, 1 findings, model gpt-5.6-terra
- Round 2, 2026-12-21T19:46:15Z: the reviewer said changes_needed, the engine read changes_needed, 1 findings, model gpt-5.6-terra
- Round 3, 2026-12-21T19:48:18Z: the reviewer said changes_needed, the engine read changes_needed, 1 findings, model gpt-5.6-terra
- Round 4, 2026-12-21T19:50:33Z: the reviewer said changes_needed, the engine read changes_needed, 1 findings, model gpt-5.6-terra

## Decisions

- R1-F1: applied on 2026-12-21T19:45:05Z: The record now says which places work at once  main checkout, nested worktree, second clone  and that a linked worktree outside the checkout stays unsupported as a separate decision
- R2-F1: applied on 2026-12-21T19:46:42Z: The run name now always ends in eight hex digits read from the system random source, also with no branch; the chance and the absence of a gate check are stated
- R3-F1: applied on 2026-12-21T19:48:29Z: The survey and review evidence now give the tool, its version, the model, the method or tools used, the commit, the date, the conclusion and the survey limit
- R4-F1: applied on 2026-12-21T19:50:45Z: The incident now rests on the owner report and on the code at the named commit that causes it; unbacked detail about which files were overwritten was removed
