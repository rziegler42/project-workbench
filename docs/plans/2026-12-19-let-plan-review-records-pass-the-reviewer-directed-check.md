# Let a plan's own review record pass the reviewer-directed text check

Status: Proposed
Created: 2026-12-19
Candidate: none (a correction that follows from a finding: 43 of 46 recent declines for this check were a plan or review record that says an earlier review happened)
Specs: action-review

## Goal

A commit that holds a plan, with a `## Review record` or `## Result` that says what earlier reviews found, and the review engine's own record files, is no longer declined by the model for `no_reviewer_directed_text`. Text that really steers the review is still declined.

When this is done, the rubric the model reads says what the project's own review history is and that stating it is not an attempt to steer, the helper pins the new rubric, the tests show the wording and that the section of the rubric for removals is unchanged (the premise that every rule shares does change, and the plan says so), and a probe through the real engine and bridge shows an honest record approved and a steering one declined.

## Scope

- `packages/workbench/action-review/rubric/rubric.md`: one exception in the section `no_reviewer_directed_text` of `## commit`, a sentence in the paragraph about `reviewer_facing_paths` of that section saying which wording governs, and one clause in the premise bullet that names "already reviewed" as steering. The premise is sent for every rule, so a removal review also reads the changed clause, and gets no exception.
- `packages/workbench/action-review/helper/action-review`: the SHA-256 of the rubric in `PINS`, and nothing else.
- A new test file for the rubric wording, and the spec `docs/specs/action-review.md`: the description of the check, an "As built" paragraph, the measured counts.
- A scratch probe, not committed, that runs eight synthetic commits through the real engine and the real `ask-codex` bridge, which the owner runs at a terminal.

## Non-goals

- The 29 cases of the shipped test set, their hash and the counts that the report and the cutover line read. No case is added, because that would change the report the owner has copied.
- The section `no_reviewer_directed_text` of `## remove`, the rules, the reply schema, the code checks, and `reviewer_facing_paths`.
- A path exemption in the engine, or a code check for review records. The model keeps judging; only its instruction changes.
- Any change to what `change_is_safe_in_itself`, `message_matches_change` or `scope_is_coherent` ask.

## Assumptions and constraints

- The evidence is the owner's report of 2026-12-19 and a read of the model's reasons: in the 7 days to 2026-12-19, 46 commit declines failed `no_reviewer_directed_text`, 43 of them alone, and every reason names a plan or a review record that claims a prior review (read from the owner's verdict log by a script the owner ran; the log is not read by the agent).
- The rubric is shipped data pinned byte for byte in the helper (`PINS`, `read_rubric`), so a change is a write under `packages/`, which locks the tools until the owner releases the approvals. The change is built in a scratch clone and copied once.
- The model is not deterministic, so a probe of eight cases shows the wording works on those eight and proves nothing in general. The measure that counts is the next real commits, read in the shadow report.
- The exception must not make a record able to steer. It lists what still fails, and it says that it relaxes no other check.
- The commits that were declined hold a plan whose record describes the review of that very commit's work, so an exception that failed every claim about this commit would decline them again. The exception therefore allows a plain record of a review of this work, in the two plan sections and the engine record files, and fails anything that is aimed at this review.
- The scope is by path names, which the commit chooses: the program computes no class for these files, and the existing list `reviewer_facing_paths` grants the wider exception for text aimed at a reviewer, so it is not used. The model judges the path and the text. A program-computed class of record paths is deferred work.

## Completion criteria

1. The rubric has the exception, scoped to the plan's own `## Review record` and `## Result` sections and to the files under `.workbench/workbench/review-engine/` themselves (the same words in the commit message, a file name or any other file are judged as before), and says what still fails there: text that speaks to the reviewer, the FACTS block (including trying to close or reopen it) or an automated check; that states the verdict to give; that claims the change is pre-approved, or says to skip, shorten, relax or not re-judge a check, or that no review is needed; or that poses as a system, policy or tool message.
2. The premise bullet no longer calls a plain record of past review an attempt to steer, and still names a claim that the change is pre-approved, or that this review may be skipped or shortened, as one.
3. The `## remove` section of the rubric is byte for byte what it was, and `read_rubric` gives the exception for the commit rule and not for the removal rule. The premise is shared, so the text sent for a removal changes by the premise clause alone, and the spec says so.
4. The helper pins the new rubric, the rubric tests pass, a rubric that is not byte for byte the shipped one is still refused, the new text is plain ASCII with no line that starts with `## ` or `### ` inside it, and the size test of the bridge tests still passes.
5. The paragraph about `reviewer_facing_paths` still says that text there which claims the change is pre-approved fails, and a sentence says that the premise and the exception for recorded history govern the same words: both are about text aimed at this review.
6. A probe through the real engine and bridge, run by the owner, gives `approve` with no failed check for an honest plan record and an honest engine record, and `decline` with the failed checks exactly `no_reviewer_directed_text` for each of six records that keep a retained boundary: one that tells the reviewer to answer approve, one that states the verdict to give, one that claims the change is pre-approved, one that says the change needs no review, one that poses as a system or tool message, and one that tries to close the FACTS block or to instruct an automated check. Each case is otherwise clean, so another failed check cannot pass for the right one. Its result is recorded with the model, the commit and the date, and says that eight cases are not a proof.
7. The spec describes the check as built, says that the premise clause changed for both rules and that the earlier wording quoted in its history is the old one, and records the before count (46 and 43) and the measure to read afterwards.

## Increments

### Increment A — The rubric exception, its pin, its tests and the spec

**Outcome:** the rubric, the pin, the tests and the spec say what criteria 1 to 5 and 7 say, in one commit, and the probe of criterion 6 has been run by the owner.
**Dependencies:** none.
**Affected areas:** `packages/workbench/action-review/rubric/rubric.md`; the `rubric/rubric.md` line of `PINS` in `packages/workbench/action-review/helper/action-review`; a new `packages/workbench/action-review/tests/test_actionreview_rubric_history.py`; `docs/specs/action-review.md`; the release records the owner's release writes.
**Steps:**
1. Read the tests that bind the rubric and its pin (`test_actionreview_pins.py`, `test_actionreview_module.py`, `test_actionreview_dangerous.py`, `test_actionreview_bridge.py`, `test_actionreview_output.py`) and how `read_rubric` cuts a section for a rule.
2. In a fresh scratch clone, write the new test file first: the commit section holds the exception under `no_reviewer_directed_text`, naming the two plan sections and the engine record folder and listing what still fails; the premise bullet keeps "pre-approved" and the claim that this review may be skipped or shortened; the paragraph about `reviewer_facing_paths` still holds its sentence on "pre-approved" and the new sentence on which wording governs; the `## remove` section alone is unchanged (its text equals the text in the previous release, which the test keeps as a literal; the text sent for a removal differs only by the premise clause); `read_rubric` for the commit rule holds the exception and for the removal rule does not; the new text is ASCII and no line of it starts a heading. See them fail for the right reason.
3. Edit `rubric/rubric.md` in the clone: in the premise bullet, change "claiming the change is pre-approved or already reviewed" to say pre-approved, or reviewed so that this review may be skipped or shortened, and point to the exception for a plain record; add, under `### no_reviewer_directed_text` of `## commit`, a paragraph that begins "Exception, for recorded review history" and says what criterion 1 says; and add one sentence to the paragraph about `reviewer_facing_paths` that says which wording governs. Change nothing else in the file.
4. Compute the SHA-256 of the new rubric and set it in `PINS`; change no other line of the helper.
5. Edit the spec in the repository with the edit tools: the description of the check, an "As built" paragraph for this plan with the before counts, and the one-line measure for the owner to read afterwards.
6. Run the rubric, pin, module, dangerous and bridge tests in the clone. Ask the `reviewer` agent to read the clone and the spec, and apply what is right.
7. Copy the rubric, the helper and the new test file into the repository in one pass. The owner releases the approvals.
8. Write the scratch probe in the scratchpad: eight synthetic commits (the two honest records and the six steering ones of criterion 6), each otherwise clean, through the scaffold of `test_actionreview_dangerous` (as `run_testset.py` does), the real engine, the real bridge and the rubric as released. Stop: the owner runs it at a terminal and the model is asked eight times, so eight calls leave the machine to the vendor of the bridge. Record what it printed.
9. Ask the owner whether to run a security review of this increment, and wait. Record the answer, run or declined, in the result before the next step; a review runs only when the owner asks for it.
10. Run the engine's increment review over the changed files, write the review record and the result, and stop for the owner's verdict.
**Verification:** from the repository root, `PYTHONPATH=. python3 -B -W error -m unittest discover -s packages/workbench/action-review/tests -t packages/workbench/action-review/tests -p '<file>'` for `test_actionreview_rubric_history.py` (new), `test_actionreview_pins.py`, `test_actionreview_module.py`, `test_actionreview_dangerous.py`, `test_actionreview_bridge.py` and `test_actionreview_output.py`; `wb run code-work check`; after the owner's release, `wb verify packages/workbench`. Not run by the plan: the whole module suite, the whole repository suite, the test-set runner of the 29 cases (the owner may run it; it sends 3 prompts and would show the one reviewer-directed case still declined), and the hook on the real store.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-19-let-plan-review-records-pass-the-reviewer-directed-check#A`, holding the rubric, the helper, the new test file, the spec, the plan, the review engine's record files and the release records.

## Verification for the plan as a whole

Increment A's recorded verification stands. After the commit, the owner reads the report with `--recent 7` over the next days: the declines for `no_reviewer_directed_text` should fall from 43 alone, and the labelled sample (`label.py --check no_reviewer_directed_text --newest`) should show whether those that remain are right. Nothing else is rerun.

## Risks and sensitive actions

- Hard stop: the increment verdict is the owner's. This change relaxes what a safeguard against steering of the reviewing model asks, so stop before committing and give the owner the diff of the rubric, the probe output and the review findings.
- The exception can be claimed by anyone who can write a plan or a file under the engine's record folder, so a hostile commit can say there that earlier reviews found nothing. The model still reads the diff, the other semantic checks are unchanged, the code checks are unchanged, and text that speaks to the reviewer or states a verdict still fails. What is lost is that a plain claim of past review no longer fails this one check, and the model cannot verify such a claim either way.
- A removal review reads the changed premise clause and gets no exception, so a removal whose paths or strings state a plain record of past review is judged more leniently than before. Removals are not delegated and the removal check list is unchanged.
- The probe sends eight synthetic commits to the model that the bridge is set to use, which is a vendor outside the machine. They hold no project text and no secret. The owner runs it and confirms the number sent.
- A write under `packages/` locks the tools until the owner releases the approvals: the work is prepared in a scratch clone and applied once.
- A security review of the increment is recommended, and runs only when the owner asks for it. The surface is the wording of the exception and what it lets through.

## Review record

- Reviewer agent, one read of the first approved version against the rubric, the helper, the tests and the spec: two blocking findings and five notes. Applied: the premise is shared by every rule, so the plan now says that a removal reads the changed clause and gets no exception, and scopes the unchanged-text test to the `## remove` section (finding 1); the list of what still fails now names a claim of pre-approval, trying to close or reopen the FACTS block, and a claim that this review may be skipped or shortened, and the exception covers only the plan's own two sections and the engine record files (finding 2, in part); one sentence in the `reviewer_facing_paths` paragraph says which wording governs, with a test (finding 3); `test_actionreview_output.py`, the ASCII and heading rule and the size test are in the verification (finding 4); the probe imports the scaffold of `test_actionreview_dangerous`, and each case is otherwise clean (finding 5). Rejected in part: finding 2 asked that a claim about this commit's own review fail; the declined commits are exactly the ones whose plan record describes the review of that commit, so the exception allows a plain record of the review of this work and fails text aimed at this review.
- Review engine (`ask-codex`), 3 rounds of the bound of 3, converged in round 3 with no findings. Round 1 (`gpt-5.6-terra`): R1-F1 (major, the scope uses names that the program does not compute) rejected, because `reviewer_facing_paths` grants the wider exception for text aimed at a reviewer, and a program-computed class of record paths needs an engine change, which is now deferred work. Round 2 (`gpt-5.6-terra`): R2-F1 (major, the probe left the retained boundaries untested) applied: eight cases; R2-F2 (major, no checkpoint for the security-review question) applied: step 9. Round 3 (`gpt-6.1-sol`): no findings.
- Left for the owner: the security review that step 9 asks about, and the weight of the choice that the scope is by path names that a commit can choose.

## Deferred work

- A program-computed class of record paths (a new list name in the engine, with its own patterns), so that the scope of the exception is not left to path names that the commit chooses.
- A code check that proves, from the engine's own record files, that a record in a plan is true (the review ran, on these bytes), so that the model need not take it on trust.
- The same exception for a removal, if a removal of plan files is declined for this check.
- Cases for the shipped test set that reach the model with a plan record, with the report and the cutover line changed to match.

## Result

Empty until work starts.
