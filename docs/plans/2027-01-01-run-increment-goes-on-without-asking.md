# run-increment goes on without asking at delegated, and a compaction does not carry a habit of asking

Status: Completed
Created: 2027-01-01
Candidate: none (a wording correction that follows from what an agent in the sc2bot clone did)
Specs: code-work

## Goal

At `delegated` or `none`, for a delegable plan, an agent goes from one increment to the next, and from the plan's approval
to its first increment, without asking the owner, and stops only for a reason the skill lists or the plan writes into a
step. A compaction does not turn a stop that applied once into a rule.

What was seen, in the sc2bot clone's session on 2026-12-31 and 2027-01-01: each time, the agent read
`level increment-verdict: delegated` and got `"delegable": true`. Even so, after each committed increment it asked "Shall I
start increment B?", and then C and D, with no cap, finding or plan step that called for a stop, and the owner answered
"Yes" each time. One plan had a step that said "B starts on the owner's word". After that, a compaction summary wrote
"asking the owner before each as has been the pattern", and the next plans followed it. The skill's opening says the agent
"may go on to the next", and step 10 says "a commit may still ask the owner". Neither line says that going on needs no word.
The changes of 2026-12-31 to `run-increment` (reading `wb settings` whole, the `record-paths` refusal at `none`) did not
cause it.

## Scope

- `packages/workbench/code-work/harness/neutral/skills/run-increment/SKILL.md`:
  - The opening says that at `delegated` or `none` the agent goes on to the next increment without asking.
  - It also says that the skill applies right after the owner approves a plan in this conversation. Before starting from that
    approval, the agent reads the level with `wb settings` and runs the delegable check of step 7. At `delegated` or `none`,
    for a delegable plan, it starts the first increment at once; otherwise it asks. An approval known only from a compaction
    summary, and a delegated approval the installer records, are not that word.
  - Step 10's last bullet says: start the next increment at once, without asking. The owner's approval of the plan is the
    word for each increment. A stop written into one increment's step binds that step only. A stop the owner asks for holds
    as far as the owner said; one asked for at a single increment binds only that increment.
  - "a commit may still ask the owner" becomes: the harness may still prompt at a commit, and that prompt is no reason to ask
    first.
  - After a compaction, the level is read again with `wb settings`. What a summary says was asked before is not a level.
- `packages/workbench/code-work/helper/code-work`: the `resume` text's last line adds that the level of
  `increment-verdict` is read again with `wb settings`, and that a summary's pattern of asking is not a level.
- The tests that pin that text: `packages/workbench/code-work/tests/test_codework_skills.py` and
  `packages/workbench/code-work/tests/test_codework_resume.py`.
- `docs/specs/code-work.md`:
  - The increment loop's item 6 says the same as the skill, the harness prompt at a commit and the owner's stops included.
  - The `resume` paragraph names the new line.
- The installed copies in this clone (`.workbench/`), the manifest and the approval records that the release and
  `wb upgrade` write.
- The rendered copy the agent reads, `.claude/skills/run-increment/SKILL.md`, in this clone and in sc2bot. `wb upgrade`
  does not write it; only `wb rerender` does, and that is at `block`, so the owner runs it in a terminal in each clone.
- Increment B: the same upgrade in the sc2bot clone, and its rerender, so that its agent reads the new text.

## Non-goals

- Any change to a level, a cap, the delegable check, the increment check or what stops a run. The list of stops is unchanged.
- The policy block in `AGENTS.md`: a change there needs `wb rerender` in every clone.
- Upgrading the other clones (knowledge-base, cribbage). They pick the text up at their next upgrade.
- Committing anything in the sc2bot clone; its upgrade stays uncommitted there, as its current one is.

## Assumptions and constraints

- The owner releases after each package edit. The first release is done; the fixes from the reviews need one more.
- The owner runs `wb rerender --package <directory>` in a terminal in each clone. The agent asks for both rerenders at once,
  after B's upgrade.
- Starting the first increment on the owner's approval is not named by decision
  `2026-12-08-the-increment-verdict-is-a-checkpoint-the-owner-may-relax`, which names going on to the next increment and the
  close. The owner chose it on 2027-01-01, as part of this plan.
- At `delegated`, both reviewers review A, as `run-increment` says.
- `wb upgrade` is at `ask` in both clones, so the agent runs its preview and then the upgrade with the preview's digest.

## Completion criteria

1. The run-increment skill, the `resume` text and `docs/specs/code-work.md` say that at `delegated` or `none` a delegable
   plan goes on without asking, and that the level is read again after a compaction.
2. The code-work tests pass, `wb verify packages/workbench` lists the modules, and `wb check` finds no problems.
3. The rendered `run-increment` skill in this clone and in the sc2bot clone holds the new text.

## Increments

### Increment A — Say that a delegated run goes on without asking, and read the level again after a compaction

**Outcome:** the skill, the `resume` text and the spec say what the Goal says; this clone runs the released text.
**Dependencies:** none.
**Affected areas:** the run-increment skill, the `code-work` helper's `resume` text, `test_codework_skills.py`,
`test_codework_resume.py`, `docs/specs/code-work.md`, the installed copies, the manifest and the approval records.
**Steps:**
1. Tests first: pin the new phrases in `test_codework_skills.py` and the new `resume` line in `test_codework_resume.py`, and
   drop the pin on "a commit may still ask the owner". See them fail.
2. Edit the skill and the helper's `resume` text in one pass from a scratch copy. Then the owner releases, and the agent
   acknowledges and upgrades this clone. A fix from a review is made the same way, with one more release.
3. Edit `docs/specs/code-work.md`.
4. The rendered copy in this clone is refreshed by the owner's rerender, asked for with B's (step 3 of B).
**Verification:** the code-work tests (`python3 -B -m unittest discover -s packages/workbench/code-work/tests -t
packages/workbench/code-work/tests`), `wb verify packages/workbench`, `wb check` and `wb run code-work check`.
**Evidence:** the one local commit, with the trailer `Plan: 2027-01-01-run-increment-goes-on-without-asking#A`.

### Increment B — Upgrade the sc2bot clone

**Outcome:** the sc2bot clone's installed and rendered skill, and its hook text, are the new ones; so is this clone's
rendered skill.
**Dependencies:** A.
**Affected areas:** in the sc2bot clone, only what `wb upgrade` and `wb rerender` write. In this clone, the rendered skills
and the plan's Result.
**Steps:**
1. In the sc2bot clone, run `wb preview upgrade --package /Users/rziegler/projects/project-workbench/packages/workbench`.
   Stop and report if it shows anything other than changed installed files of the workbench modules and its manifest.
2. Run `wb upgrade` there with the preview's digest. Commit nothing there.
3. Ask the owner to run `wb rerender --package <directory>` in a terminal, once in this clone and once in the sc2bot clone.
4. Check that each clone's rendered `.claude/skills/run-increment/SKILL.md` holds the new text, and record it in the Result.
**Verification:** in each clone, a `grep` of the rendered skill finds the sentence "goes on to the next increment without
asking", and a `diff` of the rendered and the installed skill shows no difference past the front matter, which rendering
quotes.
**Evidence:** the one local commit of this plan's Result, with the trailer `Plan: 2027-01-01-run-increment-goes-on-without-asking#B`.

## Verification for the plan as a whole

Increment A's verification still stands after B, which changes nothing in this clone but the plan and the rendered skills,
which are untracked and which no test reads. Nothing is rerun.

## Risks and sensitive actions

- The text tells the agent to ask less. Every stop in the skill's list still applies, at every level, and the delegable check
  and the increment check are unchanged.
- Increment B writes into another clone, the sc2bot one, while its own session may be running. The upgrade changes only
  installed workbench files there.

## Review record

Increment A:

- The reviewer agent, 3 rounds of the cap of 3.
  - Round 1, F1 (blocking), applied by amending the plan on the owner's word: `wb upgrade` does not write the rendered skill
    the agent reads, and the plan had no rerender step. B's check would also have passed with both copies stale.
  - Round 1, F2 to F5, applied:
    - the first increment started on a check the skill runs later;
    - an approval known only from a summary, or recorded by the installer, was not excluded;
    - "a stop the owner asked for once binds only where it was asked" could narrow a standing instruction from the owner;
    - the spec left out two of the skill's points.
  - Round 1, F6, not applied: the guard test forbids only the exact phrase "without asking the owner". The skill's new
    wording is what the plan wants, and the guard still catches that phrase.
  - Round 1, its question whether a decision covers starting the first increment on approval: none does. The plan and the
    spec now say that the owner chose it in this plan. Whether it needs a decision record of its own is left for the owner.
  - Round 2, nothing blocking. Its three points: the replaced approval records stay out of the commit; the Result says the
    rendered copy waits on B; the decision question, as above.
  - Round 3, nothing new.
- The review engine (gpt-6.1-terra), 3 rounds of a bound of 3.
  - Round 1: R1-F1 (major, the same point as the reviewer agent's F2) and R1-F2 (minor, the spec's stops), both applied.
  - Round 2: R2-F1 (major), applied. The spec's start on approval did not repeat the `delegated` or `none` condition.
  - Round 3: no findings, converged.

Increment B, a plan-only increment:

- The reviewer agent, 1 round, nothing blocking. All its points were applied:
  - the two path counts and the commands that printed them;
  - step 2 was changed too;
  - which form the gate's refusal named.
  - The `git status` it asked about was run.
- No engine round, as for a plan-only increment.

## Deferred work

None.

## Result

Increment A:

- **What was done:**
  - The skill's opening applies right after the owner approves a plan. Before starting, the agent reads the level and runs
    the delegable check, starts at once at `delegated` or `none` for a delegable plan, and asks otherwise. An approval known
    only from a compaction summary, or recorded by the installer, is not that word.
  - Step 10 goes on with no further word. A stop written into a step binds that step only, and a stop the owner asks for
    holds as far as the owner said.
  - A harness prompt at a commit is no reason to ask. After a compaction, the level is read again.
  - The `resume` text's last line says to read the level again. The spec's item 6 and its `resume` paragraph say the same.
  - The skill stays within its 85-line cap.
- **Verification as run:**
  - The new phrase tests and the new `resume` test failed before the text changed.
  - On the tree, after the second release and upgrade: the code-work tests ran 415, OK (skipped=2).
    `wb verify packages/workbench` lists 14 modules; `wb check` and `wb run code-work check` find no problems.
  - In the scratch copy, the same suite had 31 errors from its missing install base, which the tree run covers.
- **Not yet done:** the rendered copy in this clone, `.claude/skills/run-increment/SKILL.md`, still has the old text. It waits
  on the owner's rerender in B. The `resume` text is live now, since it comes from the installed helper.
- The approval records of the first release for this plan (`1158795a`, `455ff8ee`), and the two that release had replaced,
  are left out of the commit. They are removed at the close.

Increment B:

- **A change from steps 1 and 2.** In the sc2bot clone, `wb preview upgrade` refused: "the project differs from what was
  last acknowledged (66 paths)". A `wb preview acknowledge` there a little later listed 68: 66 of its own review-engine records,
  which its live session was still adding, and `README.md` and `docs/README.md`, which its own reviewed commits had changed.
  On the owner's word, the agent tried `wb acknowledge` there twice and stopped:
  - the command gate refused it behind a `cd`, and named the form `wb acknowledge ...` on its own;
  - the agent used that form once, with `--dir`, and `wb` refused it, because it reads the level from the project it runs in.
  So the agent could not run the acknowledge, or the upgrade of step 2, at `ask` from this clone. The owner ran both in a
  terminal, with no digest.
- **What the owner ran, in a terminal:**
  - in sc2bot: `wb acknowledge`, `wb upgrade --package <this clone's packages/workbench>` and `wb rerender` with the same
    package;
  - in this clone: `wb rerender --package packages/workbench`.
  - Nothing was committed in sc2bot.
- **Verification as run:**
  - In each clone, `grep -c 'goes on to the next increment without asking'` over `.claude/skills/run-increment/SKILL.md`
    printed 1.
  - A `diff` of the rendered and the installed skill showed only the two front-matter lines, which rendering quotes.
  - sc2bot's installed helper holds the new `resume` line.
  - `git status` in sc2bot shows only `.workbench/` files changed by the upgrade, beside its own work in progress, which was
    left alone.
