# Bound describe's diff by the lines that differ, not by their span

Status: Proposed
Created: 2026-12-08
Candidate: none (a correction that follows from a finding: the commit prompt of the delegated increment verdict's live trial, and the action-review log)
Specs: safe-git.md, action-review.md

## Goal

A commit that changes a few lines far apart in a long file gets a full `describe` object, so the action-review hook can
review it and, at `delegated`, answer the prompt. Today such a commit is truncated and declined before any model sees it.

When the plan is done:

- `describe commit` omits a file's diff only when the cost of comparing the regions that differ passes a bound. The
  distance between the first and the last change no longer counts.
- A whole new file, a deletion or an append is shown up to `MAX_DIFF`, since comparing it costs nothing. Today it is
  omitted past 500 lines.
- The comparison keeps a time bound at least as tight as today's against a hostile file.
- The secret scan's false hits on ordinary repository content are measured on a wider sample. Those confirmed false are
  narrowed, and each narrowed shape keeps a test that a real key shape still hits.

## Scope

- **`describe` in `safe-git`.** How the per-file diff is computed and bounded (`_text_diff`, `MAX_MIDDLE`, `DIFF_BUDGET`),
  and its tests.
- **The secret scan of the `action-review` engine** (`secret_kind`, `diff_secret_kind` and their options), only for shapes
  increment B confirms false.
- **Specs.** `safe-git.md` and `action-review.md`, where they state these limits.
- **Reading history.** A read-only reading of the commit history of this repository and of the owner's `knowledge-base`
  project, for the measurements in A, B and the plan's verification. No file there is written.

## Non-goals

- **No other caps change.** `MAX_DIFF` (96 KiB), `MAX_OBJECT`, `MAX_SIDE` and the bridge's prompt limit stay as they are. A
  commit past them still declines and the owner sees the prompt.
- **The checks' rules stay as they are.** No check of a rule is removed or made optional, and nothing changes which commits
  reach the hook.
- **The commit prompt stays.** At `delegated`, the rendered `ask` rule remains the fallback.
- **No change to `describe remove` or `describe push`,** beyond what shares the same diff code.

## Assumptions and constraints

- **The diagnosis this plan rests on.** It was made on 2026-12-08, read only, at `60e0540` of this repository, with Python
  3.15.0 and git 2.54.0. The method: import the engine's functions from a scratch copy, and read `git log` and `git show`.
  - **The hook's log.** The owner reported a summary of the action-review hook's log, from a read-only count the owner ran on
    2026-12-08. It covered 852 reviewed commits from 2026-11-04 to 2026-12-08:
    - 455 were declined;
    - `no_secret_lines` failed in 336 of them, and `facts_complete` in 218.

    The log itself is the owner's and is not cited here.
  - **This repository's last 30 commits.**
    - 9 have a file whose changed span is over 500 lines. Each such commit made on 2026-12-08 was declined on the fixed
      checks, and each within the span reached the model.
    - 4 tripped the secret scan on tokens that are not credentials: a test identifier, a path in a test, a long path in a
      plan, and a `{scratch}` placeholder assignment.
  - **knowledge-base's last 40 commits.** 14 are over the span.
- **`MAX_MIDDLE` is a security fix and must keep its purpose.**
  - Plan `2026-10-25-safe-git-describe` set it (finding M2 of its security pass): `difflib` took 3.6 to 6.8 s on one file of
    262 KB of repeated short lines. 1,000 alternating lines took 2.5 s, and 500 took about 0.6 s.
  - **Why two line counts are not enough.** `difflib`'s cost grows with the product of the two sides. A bound T on all
    differing lines with a bound R on each region still allows about T/R regions of size R, costing about T·R, which
    passes today's ceiling once T is above about 500.
  - **So the new bound is on the cost.** Inside one file it bounds the sum, over the regions compared, of the product of
    each region's two sides, at most today's 500 × 500. The pass that finds the regions is linear in the file and counts
    in the measured time.
  - **The figure.** One file's comparison on this machine (Python 3.15.0) takes at most 0.8 s on every hostile input:
    today's 0.6 s plus a margin of 0.2 s. A file past the bound is omitted with `truncated: true`, as today.
  - The 20 s `DIFF_BUDGET` stays. It is checked between files.
- **A value is never cut** (decision `2026-10-25-describe-interface-for-action-review`, item 3). A diff is whole or omitted.

## Completion criteria

1. **A small change far apart is no longer truncated.** A commit that changes a plan's `Status:` line and appends to its
   Result, more than 500 lines apart, gets a whole `diff` and `truncated: false`, with a test. So does a source file with
   two small edits far apart.
2. **The hostile inputs stay fast.** Each finishes one file's comparison in at most 0.8 s on this machine, or is omitted
   with `truncated: true`. Each has a test, and the time is recorded with its provenance. The inputs:
   - the M2 inputs and the 1,000 alternating lines;
   - the review's input: a side near `MAX_SIDE` that alternates one unique anchor line with blocks of repeated short lines,
     each block changed on the other side, sized so the sum of the products sits just under 500 × 500, and again just over
     it.
3. **The diff is correct.**
   - Applying the diff `describe` builds to the old side gives back exactly the new side. This is tested first, on random
     inputs with repeated lines, moved blocks, many anchors and a missing final newline.
   - On the existing distinct-line cases, the diff still equals `difflib`'s.
   - A value is never cut.
4. **The secret scan.**
   - Each shape narrowed has a test that it no longer hits.
   - Each change names the exact matchers and the file or path condition it affects.
   - For every credential pattern a change could affect, there is a regression case of a real key in a file of the narrowed
     class that still hits. Where the change touches the entropy or long-hex test, that detector gets cases too. One
     representative `pattern` case is not enough, since the scan reports every named pattern as the one kind `pattern`.
   - A shape not confirmed false is left as it is and recorded.
5. **The specs state what is built.**
   - `safe-git.md` gives the new bound and its limits.
   - `action-review.md` gives the narrowed scan.

## Increments

### Increment A — Bound the comparison by the lines that differ

**Outcome:** `describe commit` compares a file whose changes are far apart, and omits its diff only when the cost of
comparing the regions that differ passes the bound. A new file, a deletion or an append is shown up to `MAX_DIFF`.

**Dependencies:** none.

**Affected areas:**

- `packages/workbench/safe-git/helper/safe-git`: `_text_diff`, its limits, and the diff loop's budget;
- `packages/workbench/safe-git/tests/`, as needed;
- `docs/specs/safe-git.md`: "Caps and their sources", and "As built, and its limits".

**Steps:**

1. **Write the tests first.**
   - **These must fail before the change:**
     - two one-line changes 1,200 lines apart, in a long Markdown file and in a long source file, give a whole diff;
     - a new file of more than 500 lines gives a whole diff up to `MAX_DIFF`;
     - the review's input sized just under the bound is compared.
   - **These are guards, and may pass before the change:**
     - the round trip of criterion 3, on random inputs with repeated lines, moved blocks, many anchors and a missing final
       newline;
     - the hostile inputs of criterion 2 finish within 0.8 s, or are omitted with `truncated: true`;
     - the `difflib` equality on the existing distinct-line cases.
2. **Change `_text_diff` so the comparison is bounded by its cost, not by the span of the changes.** For example, split the
   middle on lines that occur exactly once on each side and in the same order, and compare only the regions between them.
   Bound the sum over the regions of the product of each region's two sides by 500 × 500.
   - Keep the shared-prefix and shared-suffix shortcut.
   - Keep `DIFF_BUDGET`.
   - Never cut a value.
3. **Measure one file's comparison** on the hostile inputs and on the far-apart cases, on this machine, and record the times
   with their provenance in the Result.
4. **Update `safe-git.md`:**
   - the stated limit, what counts toward it, the times, and what the bound still lets through;
   - that a whole new file, a deletion or an append is now shown up to `MAX_DIFF`, so more text reaches the bridge.
5. **Security checkpoint, before the commit.** Ask the owner whether to run the installed `security-review` on the new bound
   against hostile input, and wait.
   - If the owner says yes, run it, fix or record each finding, and rerun the verification the fixes affect.
   - If the owner declines, record that and the reason in the Result.
   - Either way, stop if any security finding is open.
6. **Review and verdict.**
   - The `reviewer` agent reviews the increment, as `request-review` says.
   - Its findings are judged as `evaluate-findings` says and recorded in the Review record, within the caps.
   - The outcome goes in the Result.
   - Then report and wait for the owner's verdict: the plan's hard stop makes it not delegable, so this holds at every
     level. Commit only on the owner's word.

**Verification:**

- `python3 -B -m unittest discover -s packages/workbench/safe-git/tests -t packages/workbench/safe-git/tests`.
- The `action-review` tests that run the real `describe`:
  `python3 -B -m unittest discover -s packages/workbench/action-review/tests -t packages/workbench/action-review/tests`.
  Those tests are the engine's use of these facts, so they are the area the change reaches.
- `wb check`, after the owner's release.

**Evidence:** the one local commit, with the trailer `Plan: 2026-12-08-describe-bounds-the-lines-that-differ#A`.

### Increment B — Narrow the secret scan's confirmed false hits

**Outcome:** the secret scan no longer flags the shapes a wider sample confirms are not credentials, and still flags every
real key shape it flagged before.

**Dependencies:** none; independent of A.

**Affected areas:**

- `packages/workbench/action-review/helper/action-review`: the scan's options or patterns, only for confirmed shapes;
- `packages/workbench/action-review/tests/`;
- `docs/specs/action-review.md`: where it states the scan and its exemptions.

**Steps:**

1. **Take the sample.**
   - Run the engine's scan functions, imported from a copy in the session's scratch directory, with Python's `-B` so
     nothing is written to the package tree.
   - Run them over the last 200 commits of this repository and of knowledge-base.
   - For each hit, record only its kind, its path class and a shape made of character classes and length, never a
     substring of the token. Also record the counts.
   - A hit that looks like a real credential is reported to the owner at once, and is not written into the plan.
2. **Classify each shape:** credential-like, or plainly not a credential (an identifier, a path, a placeholder).
   - Show the owner the list and wait for the owner's word on which shapes to narrow.
   - Record the owner's list in the Result before any edit.
3. **For each shape the owner names, write the tests.**
   - One shows the shape no longer hits. Write it first and see it fail.
   - Name the exact matchers and the file or path condition the change affects.
   - Add a regression case for every credential pattern the change could affect, each a real key in a file of the narrowed
     class, plus the entropy and long-hex detectors where they are touched. These are guards, and they pass before and after
     the change.
4. **Narrow the scan for those shapes only, and update `action-review.md`.** Narrow by token form. Narrow by path only
   where no token form will do, and only with the owner's word, since anyone who can name a file can claim a path exemption
   (`action-review.md`, the security review of the hash-record exemptions).
5. **Security checkpoint, before the commit.** Ask the owner whether to run the installed `security-review` on the narrowed
   patterns, and wait.
   - If the owner says yes, run it, fix or record each finding, and rerun the verification the fixes affect.
   - If the owner declines, record that and the reason in the Result.
   - Either way, stop if any security finding is open.
6. **Review and verdict,** as in A's step 6. Commit only on the owner's word.

**Verification:**

- `python3 -B -m unittest discover -s packages/workbench/action-review/tests -t packages/workbench/action-review/tests`.
- The sample run again, with the counts before and after, and no new hit missed among the real-key tests.
- `wb check`, after the owner's release.

**Evidence:** the one local commit, with the trailer `Plan: 2026-12-08-describe-bounds-the-lines-that-differ#B`.

## Verification for the plan as a whole

- **Confirmed.** Each increment's recorded verification stands. A and B change different modules; neither reruns the
  other's tests unless a change reaches the other's code.
- **Rerun.** The span measurement over the last 30 commits of this repository and the last 40 of knowledge-base, with the
  new bound, counting commits whose diff would now be whole.
- **Observed after completion, not a criterion of it.** The next live commit in this repository: whether the hook reviewed
  it with the model, and how it answered.

## Risks and sensitive actions

- **Both increments change what guards a commit.**
  - A weakens a time bound that a security pass set. A recommends a security review of the new bound against hostile input
    before its commit.
  - B narrows a secret scan, which could let a real secret reach a commit and a bridge. B narrows only the shapes the owner
    names, each with a real-key test, and recommends a security review of the narrowed patterns.
- **The model sees more.** More commits will reach the model through the bridge (`ask-codex`, a vendor cloud), so more diff
  text leaves the machine. The secret scan still runs first on every diff that is sent.
- **The level of `increment-verdict`.** The owner's level is `delegated`, but this plan changes the reviewer of commits
  itself. The line below makes the plan not delegable, so `run-increment` reads the level as `block` for it: each increment
  stops for the owner's verdict before its commit.
- Hard stop: committing an increment of this plan without the owner's verdict on its review.
- **Owner steps.** Both increments are package edits, so each needs the owner's `wb release-approvals`, and the agent's
  tools stay locked between the write and the release.

## Review record

**The `reviewer` agent (Claude), 2 rounds of 3, 2 exchanges of 6, on 2026-12-08.**

- **Round 1: one blocking finding and eight not blocking, all applied.**
  - Blocking: the `difflib` equality test could not catch a wrong anchored diff. It became the round-trip criterion,
    tested on repeated and moved lines.
  - The others:
    - a cost model for the time bound, with a named figure;
    - narrowing by token form, with the real-key test in a file of the same class;
    - a masked shape with no substring;
    - the owner's list recorded before any edit;
    - the real-key test treated as a guard;
    - provenance and one baseline of 30 commits;
    - the live commit observed after completion;
    - the knowledge-base reading in Scope.
- **Round 2: no blocking findings; four applied.**
  - The Goal and A's outcome match the cost bound, which also shows whole new files, deletions and appends up to `MAX_DIFF`.
    A new test covers it, and the spec says so.
  - The review's hostile input is sized against the product bound.
  - Criterion 5 matches each increment's spec.
  - A's tests are split into those that must fail first and guards.

**The review engine, through `ask-codex`, 3 rounds of its bound 3, on 2026-12-08:** rounds 1 and 2 on `standard`
(gpt-5.6-terra), round 3 on `second-opinion` (gpt-6.1-sol). Converged.

- **Round 1: R1-F1 and R1-F2, both major, both applied.**
  - R1-F1: the scan reports every named pattern as one kind. So criterion 4 and B step 3 now name the matchers each change
    affects, and require a real-key case for every pattern it could affect.
  - R1-F2: each increment now ends with a security checkpoint that asks the owner, records a decline, and stops on an open
    finding.
- **Round 2: R2-F1, major, applied.** Running at `block` was only a recommendation. Each increment now has a review and
  verdict step. A `Hard stop:` line in Risks makes the plan not delegable (`wb run code-work delegable` reports false), so
  each increment waits for the owner's verdict at any level.
- **Round 3:** no findings.
- **Left for the owner:** nothing.

## Deferred work

- Whether a commit over `MAX_DIFF` or the prompt limit could be reviewed in parts, instead of declining whole.
- Whether `describe` should report why it omitted a diff, so the engine's reason says which limit was passed.

## Result

Empty until work starts.
