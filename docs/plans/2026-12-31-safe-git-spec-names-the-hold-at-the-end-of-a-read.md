# safe-git spec: name the hold of the cancel signals at the end of a capped read

Status: Completed
Created: 2026-12-31
Candidate: none (a spec correction that follows from a finding of the review of the signal-race plan)
Specs: safe-git

## Goal

The section "How it runs git" of the safe-git spec names every span in which the helper holds `SIGTERM`, `SIGHUP` and
`SIGINT`, including the one the signal-race plan added for a capped call whose read ends: from the end of the read until
the kill.

## Scope

- One sentence of `docs/specs/safe-git.md`, "How it runs git", the one that says when the three signals are blocked. Add the
  hold from the end of a capped call's read until the kill, and rewrap the paragraph.

## Non-goals

- Any change to the helper, its tests or any package. This states what the helper already does.
- The second-cancel limit, which stays on the owner's todo list.

## Assumptions and constraints

- The helper blocks the three signals as the last step of `run_capped`'s read, and releases them only after git is killed and
  reaped. This is read from the current helper, which the signal-race plan committed.

## Completion criteria

1. The spec's sentence names the three holds: while git starts, from the end of a capped read until the kill, and from the kill
   until git is reaped.
2. `wb check` and the document check find no problems.

## Increments

### Increment A — Name the hold at the end of a capped read in the spec

**Outcome:** the spec's sentence matches the helper.
**Dependencies:** none.
**Affected areas:** `docs/specs/safe-git.md`, "How it runs git".
**Steps:**
1. Read `run_capped` in `packages/workbench/safe-git/helper/safe-git` and confirm where the signals are blocked after the read.
2. Edit the sentence and rewrap the paragraph.
**Verification:** `wb check` and `wb run code-work check`. No test reads the spec's prose, so no test is run.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-31-safe-git-spec-names-the-hold-at-the-end-of-a-read#A`.

## Verification for the plan as a whole

Increment A's verification is the whole of it; nothing else is rerun.

## Risks and sensitive actions

None identified.

## Review record

Increment A:

- The reviewer agent, two exchanges.
  - F1 (blocking), applied: the first wording claimed a hold from the end of any capped read until the kill. A timeout, an
    error or a cancel raises out of the read before the signals are blocked, so the sentence now names only the end of git's
    output and the cap.
  - F3, not applied: the uneven width of the paragraph's first lines was there before this change, and the scope is one sentence.
  - F4, a security finding, not in this plan: after a timeout or a read error in `run_capped`, one cancel before the kill can
    skip it. On the owner's word it went to the owner's todo list, and the helper is unchanged.
  - Second look: F1 resolved, nothing blocking. F2, a comma, rejected: the meaning is clear, and the engine had reviewed the
    wording as it stands.
- The review engine (gpt-6.1-terra), 2 rounds of a bound of 3, no findings in either; round 2 ran on the final wording.

## Deferred work

None.

## Result

Increment A:

- Step 1: `run_capped` blocks the three signals as the last statement of its read, reached when git's output ends or at the cap;
  a timeout, an error or a cancel raises before it.
- Step 2: the sentence in "How it runs git" names that hold for those two ends of the read, and the paragraph is rewrapped.
- Verification as run: `wb check` found no problems; `wb run code-work check` checked 164 plans and found no problems. No test was
  run, as the plan says.
