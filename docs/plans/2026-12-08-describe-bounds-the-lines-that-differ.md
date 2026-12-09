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
- The comparison keeps a time bound at least as tight as today's against a hostile file, measured on the same machine.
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
    each region's two sides. The pass that finds the regions is linear in the file and counts in the measured time.
  - **The bound is 200,000, not 500 × 500.** The cost is not exactly the product: a lopsided pair of sides costs more
    than a square one of the same product.
    - **The reference** is today's worst: 500 lines of `a` against 500 lines that alternate `a` and `b`, timed as a plain
      `difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()`. It took 0.847 s.
    - **At 250,000** the worst found was 0.89 s, for 350 lines of `a` against 714 lines of `ab`.
    - **At 200,000** the worst found was 0.656 s, or 0.77 of the reference, for 316 lines of `a` against 632 lines of
      `ab`. The sweep covered side ratios from 1:1 to 1:20, in both orientations, for `a` against `ab` and against `aab`.
      That leaves a margin of about a quarter for timing noise.
    - Measured on 2026-12-08 on the owner's machine, Python 3.15.0, median of 3, as plain `difflib` on the sides (the
      costliest branch of the change compares them whole). The Result's earlier single-call figures (0.87 s and 0.91 s)
      are from one run each and are superseded by these.
  - **The figure.** The October pass recorded about 0.6 s at the old bound, but today's worst on this machine is about
    0.85 s. So the figure is relative to the reference above, which the test times in the same run: one file's comparison
    takes no longer than the reference, and at most 1.0 s. A file past the bound is omitted with `truncated: true`, as
    today.
  - The 20 s `DIFF_BUDGET` stays. It is checked between files.
- **A value is never cut** (decision `2026-10-25-describe-interface-for-action-review`, item 3). A diff is whole or omitted.

## Completion criteria

1. **A small change far apart is no longer truncated.** A commit that changes a plan's `Status:` line and appends to its
   Result, more than 500 lines apart, gets a whole `diff` and `truncated: false`, with a test. So does a source file with
   two small edits far apart.
2. **The hostile inputs stay fast.** Each finishes one file's comparison no slower than the reference (above), timed in
   the same test run, and in at most 1.0 s, or is omitted with `truncated: true`. Each has a test, and the time is
   recorded with its provenance. The inputs:
   - the M2 inputs and the 1,000 alternating lines;
   - the costly shapes the increment review found: lines of `a` against lines of `ab` or `aab`, with the product of the
     sides just under 200,000 and just over it, at side ratios from 1:1 to 1:20, in both orientations;
   - one such costly region between unique anchors in a long file, and blocks of them whose sum of products sits just
     under 200,000, and just over it;
   - a side near `MAX_SIDE` of tens of thousands of one-line regions between unique anchors;
   - a side near `MAX_SIDE` that alternates unique anchors with changed blocks, whose sum of products passes the bound.
3. **The diff is correct.**
   - Applying the diff `describe` builds to the old side gives back exactly the new side. This is tested first, on random
     inputs with repeated lines, moved blocks, many anchors and a missing final newline.
   - The test counts the cases it compared and those that went through the anchors. It fails unless at least 90 % of
     its cases are compared, and at least half go through the anchors. It also checks each hunk's ranges on both sides.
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
     - the costly blocks between anchors whose sum sits just under 200,000 are compared.
   - **These are guards, and may pass before the change:**
     - the round trip of criterion 3, with its counts;
     - the hostile inputs of criterion 2 finish no slower than today's worst in the same run, and within 1.0 s, or are
       omitted with `truncated: true`;
     - the `difflib` equality on the existing distinct-line cases.
2. **Change `_text_diff` so the comparison is bounded by its cost, not by the span of the changes.** For example, split the
   middle on lines that occur exactly once on each side and in the same order, and compare only the regions between them.
   Bound the sum over the regions of the product of each region's two sides by 200,000 (`MAX_COST`).
   - Keep the shared-prefix and shared-suffix shortcut.
   - Keep `DIFF_BUDGET`.
   - Never cut a value.
3. **Measure one file's comparison** on the hostile inputs and on the far-apart cases, on this machine, and record the times
   with their provenance in the Result.
4. **Update `safe-git.md`:**
   - a row for `MAX_COST` in "Caps and their sources";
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
- **Round 3, after the revision to a lower bound: no blocking findings; five applied.** This was the last round under the
  cap of 3.
  - The relative figure names its reference: 500 lines of `a` against 500 that alternate `a` and `b`, timed in the same
    test run.
  - The costly shapes are swept over side ratios from 1:1 to 1:20, in both orientations. The worst found is recorded
    with its shape.
  - The two sets of timings are reconciled: the medians of 3 are the baseline.
  - The uncommitted spec edit now gives 200,000, and lands with the code.
  - The round trip's minimums are stated.
  - Noted, not a defect: a further revision that needs this reviewer would hit the cap.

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
- **Round 4, after the revision to a lower bound:** the owner extended the bound from 3 to 5 at `ask`. On
  `second-opinion` (gpt-6.1-sol), no findings. Converged.
- **Left for the owner:** the new approval of the revised plan.

## Deferred work

- Whether a commit over `MAX_DIFF` or the prompt limit could be reviewed in parts, instead of declining whole.
- Whether `describe` should report why it omitted a diff, so the engine's reason says which limit was passed.

## Result

### Increment A: built to the revised plan, reviewed, waiting for the security checkpoint and the owner's verdict

The work is in a scratch copy and is applied to `packages/` in one pass after the owner's word.

**What changed:**
- **`helper/safe-git`:**
  - imports `bisect` and `collections`;
  - `MAX_MIDDLE` is replaced by `MAX_COST` = 200,000;
  - `_anchors` and `_middle_codes` are new, and `_text_diff` calls them.
- **`tests/test_safegit_describe_span.py`** is new, with 12 tests.
- **`tests/test_safegit_describe_pass.py`:** the limit test sizes its sides from `MAX_COST`.
- **`docs/specs/safe-git.md`:**
  - a `MAX_COST` row in "Caps and their sources";
  - "As built, and its limits", on the bound and the times.

**Verification as run** (Python 3.15.0, the owner's machine, the scratch copy, 2026-12-08):
- **The new test file against an unchanged copy at `f7eaf80`:** 12 tests, failures=25 counting subtests, and errors=2, from the
  two tests that call the new functions. These passed: the over-the-bound and near-the-read-cap omissions, and the
  first security pass's inputs, which the old bound omits too.
- **The same file against the changed helper:** 12 tests, OK, in 53 s.
- **The `safe-git` root:** 714 tests, OK, in 549 s.
  - After that run, round 2's finding 1 changed one test. That test was run alone through discover (`-k costly_region`):
    OK, and it reached the anchors.
- **The `action-review` root:** 1,046 tests, one failure, `test_the_environment_holds_exactly_path_home_and_lang`. It
  fails on the unchanged copy too: macOS adds `__CF_USER_TEXT_ENCODING`. It predates this plan and is on the owner's todo
  list.
- **The times** come from a sweep of plain `difflib`, the median of 3:
  - the reference is 500 lines of `a` against 500 of `abab`: 0.847 s;
  - the worst at 200,000 is 316 lines of `a` against 632 of `ab`: 0.656 s, over ratios from 1:1 to 1:20 in both
    orientations;
  - 38,071 one-line regions near the read cap: 0.17 s;
  - the M2 rewrite is omitted in 0.03 s.

**Security checkpoint (step 5).** The owner asked for the review. The `security-reviewer` agent ran it on the scratch copy,
on 2026-12-08, with Python 3.15.0. It found no material finding.
- **Fidelity.** An applier written independently of the test, splitting on LF only and rebuilding bytes, together with a
  rebuild from the opcodes, applied all of these exactly:
  - 36 edge cases: CR, CRLF, lone CR, the missing-newline marker on either side or both, lines that look like a marker
    or a header, NUL, U+2028 and NEL;
  - 11 anchor-edge cases;
  - 3,575 of 4,000 fuzzed diffs; 886 of them went through the anchors.
- **Against the old helper.** Wherever no anchor was used, the two diffs were byte-identical: 3,741 of 3,741.
- **Cost.** The reference took 0.847 s.
  - Shape families at 11 ratios, 40 sampled periodic shapes, blocks between anchors, lopsided regions, and an anchor
    pass over about 53,000 unique lines.
  - The worst was 0.640 s, or 0.75 of the reference.
- **Notes, none reachable through this change:**
  - `_lines` decodes with `backslashreplace`, so different invalid bytes can read alike. The UTF-8 gate before it
    blocks this today. It is on the owner's todo list.
  - Diff-like content, such as a lone CR or a line that begins `+@@`, is shown exactly, as before.
- **A weakness in this increment's test.** `apply_diff` splits with `str.splitlines`, which also splits on CR, VT, FF,
  NEL and U+2028. It would wrongly fail on such content, though it hides no bug.
  - The owner allowed the fix, and one review round past the cap.
  - Applied: `apply_diff` splits on LF only, and the random cases include CR, CRLF, VT, FF, U+2028 and NEL lines.
  - The U+2028 is written as ` `, so a reader can see it.
  - The file was run through discover: 12 tests, OK. It is the only file changed since the full run of the `safe-git`
    root.
- **Disclosure.** The reviewer's first call ran an older probe left in the scratch area. It read the project, rebuilt a
  copy in its own scratch directory, and ran `git diff` there. It wrote nothing in the project.

**Not run yet:** `wb check`, after the owner's release of the package write.

**Review.** The `reviewer` agent, 3 rounds of 3, 3 exchanges of 6.
- **Round 1:** two blocking findings, a cheap test input and a round trip that counted nothing. They led to the stop
  recorded below and to the plan's revision.
- **Round 2:** one blocking finding, applied: the anchored-region test never reached the anchors. Two findings not
  blocking: this Result, and the wording of the caps row. Both are applied.
- **Round 3:** no findings.
- **Round 4, past the cap, which the owner allowed for the security review's test fix:** no blocking findings. One note:
  the reviewer read the U+2028 as missing. It was present as a raw character, and is now written as an escape.
- **The engine:** the plan is not delegable, because of its hard stop, so no engine round runs. The verdict is the owner's.

### Increment A, earlier: stopped on a failed criterion (2026-12-08)

**Done so far, before the revision.** The change is built and tested in a scratch copy; nothing under `packages/` has been written. The spec
`docs/specs/safe-git.md` is edited in the project ahead of the code, and lands with it or is reverted.

- **Tests written first.** A new file, `test_safegit_describe_span.py`. On the unchanged helper, 6 of its 10 tests
  failed, as intended. The 4 guards passed.
- **The change.** `_anchors` (the patience method), `_middle_codes` and `MAX_COST` = 500 × 500, all in
  `helper/safe-git`.
- **Verification.** The `safe-git` root, run with `python3 -B -m unittest discover` on the scratch copy, ran 712 tests,
  OK.
- **The action-review root.** On the scratch copy it ran 1,046 tests with one failure,
  `test_the_environment_holds_exactly_path_home_and_lang`. It fails because macOS adds `__CF_USER_TEXT_ENCODING` to the
  child's environment. The same test fails on an unchanged copy at `f7eaf80`, so the failure predates this plan.

**Why it stopped.** The reviewer agent's round 1 returned two blocking findings:

- The test input "just under the bound" is the same sequence shifted by one line, which is cheap for `difflib`, so the
  timings proved less than they claimed.
- The round-trip guard skips every trial whose diff is omitted, and counts nothing.

Measuring the shapes the reviewer named (Python 3.15.0 on the owner's machine, one call, `_text_diff`) showed:

- 500 lines of `a` against 250 pairs of `ab`: 0.87 s on the unchanged helper, 0.84 to 0.87 s on the new one.
- 400 lines of `a` against 624 of `ab`: 0.91 s on the new helper. The old bound omits this input, because one side is
  over 500 lines.
- 38,071 one-line regions between unique anchors: 0.17 s.
- The M2 `%02d` shape, at 500 × 500 and at lopsided sizes: at most 0.005 s.

So criterion 2's figure of 0.8 s fails, and it fails on today's code too. Today's real worst on this machine is about
0.87 s, not the 0.6 s the October pass recorded. The new bound's worst is about 5 % above today's, which also misses the
Goal's "at least as tight as today's".

**The owner's decision, 2026-12-08.** The owner chose to lower the bound rather than accept the extra time. The plan's
bound became 200,000 and its figure became relative: no slower than today's worst on the same machine, and at most
1.0 s. The costly shapes joined the test inputs. The revised plan goes back to review and to the owner's approval.

**Left open, before the revision.** The fix needed the owner's word, because it changes the approved plan's bound or its
figure. The other
findings, to apply after that:

- the test inputs;
- the round-trip counts;
- a row for `MAX_COST` in "Caps and their sources".
