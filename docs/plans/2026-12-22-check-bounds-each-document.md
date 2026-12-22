# The document check of `wb check` bounds each document, with a large total as a backstop

Status: Completed
Created: 2026-12-22
Candidate: none (a bound in an existing check was crossed a second time by the ordinary growth of the tracked documents)
Specs: harness-modules

## Goal

`wb check` reads every tracked Markdown document for a pointer to untracked content, up to 8 MiB in all
(`MAX_DOCUMENT_BYTES` in `workbench/check.py`). On 2026-12-22 the tracked Markdown is 8,414,522 bytes in 526 files, so the
check stops reading and reports "more documents or references than are looked at; not all were looked at", and `wb check`
exits 1 on every run. The plan `2026-10-29-raise-check-document-cap` raised the same bound from 4 MiB for the same reason;
the documents have about doubled since, mostly plans (5.0 MB in 147 files), which are kept as records and only grow.

Done means the bound that stops ordinary growth is a bound on each document, not on the sum: a document over 1 MiB is not
read and is named, and the total stops only at 128 MiB, a backstop against a hostile repository. Groundwork's document
checks already bound each document at 1 MiB (with 4 MiB in all), and its reference check reads up to 128 MiB
(`docs/development.md`). `wb check` reports no problem on this repository, and the check still stops at each bound.

## Scope

- In `workbench/check.py`: a bound of 1 MiB on one document, and the total `MAX_DOCUMENT_BYTES` raised to 128 MiB. A
  document over the per-document bound is skipped and reported by path as a problem; the documents after it are still read.
- Tests in `tests/test_check.py` for the per-document bound and the new total.
- The sentences that state the old figure: `docs/specs/harness-modules.md` ("within 8 MiB, 5,000 documents") and
  `docs/development.md` ("8 MiB of them").

## Non-goals

- Leaving completed plans, or any other documents, out of the check.
- Any change to the per-file bound of the project reader (`safefs.MAX_FILE_BYTES`, 16 MiB), to the counts of documents and
  lookups (5,000 each), or to the stray scan.
- Moving or archiving old plans.

## Assumptions and constraints

- The check reads one document at a time through the project's no-follow reader, so memory is bounded by the reader's
  16 MiB per file whatever the totals are; the total bounds the work, not the memory.
- No tracked document here is near 1 MiB: the largest is `docs/specs/action-review.md`, 198,442 bytes.
- A document over 1 MiB is read by the reader (up to its 16 MiB) and then measured; it is not searched for pointers. That is
  simpler than a size test before the read and costs at most 16 MiB once per such file, inside the 128 MiB total.
- Passing a bound stays a problem, as the spec says, so `check` exits 1; a skipped document is a problem that names it.

## Completion criteria

1. `wb check` on this repository reports no problem from the document check.
2. A tracked document over 1 MiB is not searched for pointers, is named in a problem, and the documents after it in path
   order are still searched.
3. A tracked set over 8 MiB and under 128 MiB in all, with every document under 1 MiB, is searched in full.
4. The existing tests that the check stops at its bounds still pass, and a test shows the stop at the total with the bound
   patched small.
5. The two sentences state the new bounds.

## Increments

### Increment A — Bound each document, and raise the total to a backstop

**Outcome:** criteria 1 to 5 hold.
**Dependencies:** none.
**Affected areas:** `workbench/check.py` (`_pointers` and the constants), `tests/test_check.py`,
`docs/specs/harness-modules.md`, `docs/development.md`.
**Steps:**
1. Write the tests first, in a scratch clone, and see them fail: a document of 1 MiB and one byte is named in a problem and a
   document after it that points to untracked content is still reported; a set of nine documents of 1,000,000 bytes each (over
   8 MiB in all) is searched in full; with the total patched small the check reports that not all were looked at.
2. Add `MAX_ONE_DOCUMENT_BYTES = 1024 * 1024`, set `MAX_DOCUMENT_BYTES = 128 * 1024 * 1024`, and in `_pointers` skip and name a
   document over the per-document bound, counting its bytes against the total.
3. Correct the two sentences.
4. Copy the change into the tree with one archive call, so `workbench/check.py` is written whole.
**Verification:** `tests/test_check.py`, in the clone before the copy and in the tree after it; `wb check` and
`wb run code-work check` in the tree.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-22-check-bounds-each-document#A`.

## Verification for the plan as a whole

The increment's verification is the plan's. No wider run is named: the change is inside one function of the check, and
`tests/test_check.py` is the only test file that exercises it.

## Risks and sensitive actions

- **A larger bound on a filesystem read.** A hostile repository can now make `wb check` read up to 128 MiB of tracked
  Markdown, where it could read 8 MiB, at most 16 MiB at a time. The read is through the no-follow reader and nothing is run
  or written. The owner is asked once whether to run a security review; on 2026-10-29, for the same bound, the owner declined
  one.
- **A skipped document is not searched.** A document over 1 MiB could hold a pointer to untracked content that is not found;
  it is named as a problem, so it is never skipped silently.

## Review record

Empty until a review is asked for.

## Deferred work

None.

## Result

### Increment A — built, stopped before review

- **Built** in a scratch clone at `87f2543` and copied in with one archive call: `MAX_ONE_DOCUMENT_BYTES = 1024 * 1024` and
  `MAX_DOCUMENT_BYTES = 128 * 1024 * 1024` in `workbench/check.py`; `_pointers` counts a document's bytes against the total,
  then skips and names one over the per-document bound ("<path>: larger than 1048576 bytes, so it was not looked at"); the
  two sentences in `docs/specs/harness-modules.md` and `docs/development.md`.
- **Tests, written first:** the document over 1 MiB named and the one after it still searched, and nine documents of
  1,000,000 bytes searched in full, both failed against the old code; the total patched small still stops the search, which
  passed before and after, as a guard of the backstop. The test of the October plan, three documents of 1.5 MiB, failed
  against the new per-document bound; it was changed to five documents of 1,000,000 bytes, which keeps its intent (a set
  over 4 MiB searched in full).
- **Verification as run:** `tests/test_check.py` 48 OK in the clone and in the tree; `wb check` in the tree, "check found no
  problems", exit 0; `wb run code-work check`, no problems.
- **Found while building:** the Goal says these are the bounds of groundwork's reference check. They are not quite:
  groundwork's document checks bound 1 MiB per document and 4 MiB in all, and its 128 MiB is of references. The design is
  unaffected; the sentence needs a correction and a new approval.
- **The owner's decisions:** no security review, as on 2026-10-29 for the same bound (only the size changes, not the path the
  input takes); correct the Goal sentence and approve again.
- **Reviews, round 1.** Engine (`gpt-5.6-terra`) at head `87f2543`: one major, R1-F1, that a document over the reader's own
  16 MiB bound is refused by the reader and only counted among the documents that could not be read, never named. Reviewer
  agent, exchange 1, no blocking findings; it raised the same gap (F1), that no test pins a document of exactly 1 MiB (F4),
  and that the test of the total did not show the search stopped (F5).
- **Applied:** `_pointers` names a document the reader refuses as too large with the same problem as one over 1 MiB; tests
  for that (with the reader's bound patched to 64 KiB), for a document of exactly 1 MiB still searched, and a pointer after
  the total that is not reported. The test of the refused document failed against the code before the fix. R1-F1 recorded
  as applied. `tests/test_check.py` 50 OK in the clone and the tree; `wb check`, no problems.
- **A security point, reported to the owner:** the reviewer's F2 says a document that fails to read is not counted against
  the 128 MiB total, so 5,000 documents over 16 MiB would make the check read about 80 GiB, and that the Risks section
  understates this. Read against the code, the reader refuses a file over 16 MiB from its size (`fstat`) before it reads a
  byte (`projectfs.read_file`, `_open_regular` then `_read_all`), so such a file costs an open and no read; only a file that
  grows while it is read is read up to 16 MiB, which needs a process writing on the machine at that moment. The behaviour is
  older than this plan. The proposed judgment is to reject it with that reason; the owner decides.
- **The owner's decision:** reject F2 for that reason, and finish the reviews and the commit.
- **Round 2.** Engine: one major, R2-F1, that a document over 1 MiB which is also the one that passes the total ended the search
  unnamed, since the total was tested first. Applied: the per-document problem is added before the total is tested; a test
  with both bounds patched small, on a document that sorts first, failed before the reorder and passes after. Reviewer
  agent, exchange 2: no blocking findings; its F6 (the message assumes the reader's bound is at least 1 MiB) is true today and
  said in the code comment; its F7 (the match on the start of the error's text, and no test of the grown-while-read refusal)
  is put on the owner's list rather than widen the reader in this plan. `tests/test_check.py` 51 OK in the clone and the tree;
  `wb check`, no problems.
- **Round 3:** engine converged, no findings. Reviewer agent, exchange 3: no blocking findings; its one note, that the new
  test's comment overstates which document sorts first (a document under a dot directory would sort before `0.md`), does not
  weaken the test, which fails if any earlier document passes the total, and was left so as not to change a reviewed file.
- **Committed** under `delegated`, after `wb increment-check`.
