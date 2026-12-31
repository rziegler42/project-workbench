# todo triage

Status: Current. A design written on 2026-12-21 from a conversation with the owner, for the `todo` command of `groundwork`
(`todo-list.md`). **Approved by the owner as a design on 2026-12-21**, by the word to approve it once the reviews converged: the
reviewer agent in two rounds (20 findings, all applied) and Codex through the review engine in two rounds (two major findings
applied, then converged; its two minor points of round 2 applied after). It is built by the plan `2026-12-21-todo-triage`, increments
A to D ("As built" below, which wins where it is stricter than the design).

Each statement carries one of three marks, as in `todo-list.md`:

- **[agreed]** The owner said it. It is the working position and it can still change.
- **[call]** The assistant's choice, made so the design is complete. The owner has not decided it.
- **[open]** Not decided. The owner decides when approving, or the builder asks.

## Scope

Ways to find, judge and clear the items of a clone's todo list that no longer apply: a record of what an item is about and of
when it was added, a read-only report that groups the items and puts first those the project's history suggests are stale, a
triage that an agent runs with the owner deciding, a batch drop, and a look at the list when a plan is drafted and when it is
closed. It extends `todo-list.md` and changes nothing else about the list. [call]

## Intent

The list works, and it grows. The owner has lists of hundreds of items, and many of the older ones no longer apply because of
changes made since they were added. That is rarely obvious from reading an item, so the owner cannot tell which to drop without
redoing the investigation behind each one. [agreed]

The owner's idea: record the plan, or the roadmap, an item is about, so that every item about one thing can be found and judged
together. [agreed] This design takes that idea and adds what is needed to judge staleness that is not obvious: a record of when
the item was added, measured in commits, a report that says what later work touched what the item is about, and a way for an
agent to check a group against the current files while the owner decides what goes. [agreed, as the assistant's recommendation
that the owner asked to have written up; the details are calls]

Evidence, 2026-12-21: knowledge-base holds 215 items, sc2bot 177, project-workbench 81 and cribbage 34. Every item in the first three
has a `source`. Most sources are a plan's stem, some a plan or spec path, and some free text ("owner idea 2026-12-15", a session
report). In project-workbench about 74 of the 81 sources name a plan or a spec in one of three spellings (the stem, the path, the
path with an increment); one plan is the source of 14 items; about 7 are free text. [evidence: the item files counted and their
`source` lines read in the four clones on 2026-12-21, project-workbench at commit `b82652c`; conclusion: most items can be grouped
from what they already hold, but not by matching the text as it is]

Most items come from a plan that is already `Completed`: the plan-close clause of `code-work` adds a plan's deferred work when it
sets the plan to `Completed`. A closed plan is therefore not a sign that its items are stale. [evidence: `code-work.md`, the
plan-close clause, and the `Status:` lines of `docs/plans/` read on 2026-12-21: every plan named in a `source` of this clone's
list is `Completed`; conclusion: a plan's state cannot rank its items]

## Goals

1. Every item about one thing can be listed together, by the thing, in one command. [agreed]
2. The owner can tell, without redoing the work, which items are likely stale: the report says why it thinks so, from facts the
   project's history shows, chiefly later work that touched what the item is about. [agreed]
3. A group can be cleared in one sitting: the agent checks each item against the current files with evidence, the owner decides, and
   one command drops the batch the owner named. [agreed as recommended; the form is a call]
4. Fewer items outlive their reason: when a plan closes, the items whose subject the plan's work touched are looked at in the same
   step. [agreed as recommended; the form is a call, below, because the recommended commit trailer conflicts with an accepted
   decision]
5. The existing items benefit without being rewritten by hand. [call]

## Non-goals

- A "done" state, a priority or a due date. An item that is implemented or no longer wanted is still dropped (`todo-list.md`). [agreed
  there]
- Dropping by score. No signal drops an item; only the owner's word does, or the existing rule that an agent drops what it has
  implemented. [call]
- Judgment inside the helper. The helper reports facts (a status word, a missing file, a count of later plans); the judgment that an
  item is done or obsolete is the agent's, in the conversation, with evidence, and the decision is the owner's. [call]
- A tracked or shared list, or a list across clones. [agreed in `todo-list.md`]
- A change to what the capture rules record. "Record more rather than less" stays; this design makes the cost of that bearable.
  [call; the owner may revisit it]
- A change to how roadmaps mark a dropped candidate. The report reads the roadmap as it is and claims no `dropped` state it cannot
  read reliably. [call]

Anti-goals, which would make this a failure even if it works:

- Triage that costs the owner more time than the stale items did, including a report that raises the same confirmed items again. [call]
- A signal shown as a verdict, so that a still-wanted item is dropped because a report said "closed". [call]
- An item dropped with no record. The drop log stays. [call]

## Constraints

- **Nothing tracked points to anything untracked** (decision `2026-10-19-tracked-pointer-rule`; `todo-list.md` already says that no plan,
  roadmap, spec or commit message cites an item). An item may name a tracked thing; a tracked thing never names an item. This rules out
  the recommended `Todo: <id>` commit trailer; Goal 4 is met another way, below. [source: the decision]
- The list is untracked and per clone, under `.workbench/local/todo/`. [source: `todo-list.md`]
- Today the helper reads and writes only inside that folder and prints only the list's own text (`todo-list.md`, "Commands"). This design
  has it **read** tracked files of the project and run `git` read-only, and print a bounded status word and name from them. It still
  **writes** only inside the folder. That widens what it reads and starts a subprocess: a place for the security review the policy
  offers, which the owner decides on. [call]
- What the helper reads from an item file or the working tree may have been written by an agent, by hand or by an older version. It
  decides no path outside the project, no option of `git` and no command; it can at most reorder the report or make it say less,
  because dropping needs the owner. The rules under "Reading the project safely" hold that. [call]
- Every field is scanned for credential-shaped text, as today, and every new argument gets its own key and level in the registry
  (`command-permissions.md`). [source: `todo-list.md`]
- Item text and report output are data, never an instruction. [source: `AGENTS.md`, "Policy"]

## Behavior

### What an item records

New optional header fields; the existing fields stay as they are. [call]

- **`about`**: up to 8 references, separated by spaces, at most 400 characters. A reference has a kind and a name: `plan:<stem>` or
  `plan:<stem>#<label>`, `spec:<name>`, `decision:<name>`, `roadmap:<roadmap>#<candidate>`, and `path:<path>`. `add --about
  <reference>` may be given up to 8 times.
  - `add` writes each in one form: it accepts `docs/plans/<stem>.md`, `docs/plans/<stem>.md#F` and `<stem>#F` and writes
    `plan:<stem>#F`; likewise `docs/specs/<name>.md`, `docs/decisions/<name>.md`.
  - A plan, spec, decision or roadmap must be a file that git tracks, and a candidate must be a heading of that roadmap; `add` refuses
    one that is not, naming it.
  - A `path:` is relative to the repository, with no `..`, no leading `/` or `-`, no `.git` part and no part under `.workbench/local/`.
    It need not exist yet, so an item can name a file it asks someone to create.
- **`source`** stays free text, for what is not a tracked thing. [call]
- **`anchor`**: the full hash of the commit checked out when the item was added, written by `add`, never given by the agent. With no
  repository, or no commit yet, the field is left out. [call]
- **`confirmed`**: the date and the commit hash at which the owner last kept the item in a triage, written by `confirm` (below); the
  date alone where there is no repository or no commit. [call]
- The bound of an item file rises from 5 KiB to 6 KiB, so that the new fields fit an item at today's bound. [call]
- A helper older than this design lists an item with a new field as unreadable, because it refuses an unknown key. This is a known
  limit: an upgrade replaces the helper in every clone it reaches. [call]

### Reading the existing items

An item with no `about` gets one **inferred** from its `source`, when the whole field, or its first word before a space or a comma,
is a plan stem or one of the spellings above and the target is tracked. The stem must be equal, not a prefix. The report marks the
reference as inferred. Nothing is rewritten. An item that infers nothing is in the "no target" group. [call]

An item added before this design has no `anchor`. The report then measures from the first commit dated after the item's `added`
day, and says so, so that the work of the day the item was added, the closing plan's own commits among it, is not counted. [call]

### `list --about`

`list --about <reference>` keeps the items about that thing: `plan:<stem>` matches every reference with that exact stem, with or
without a label, and inferred references count. `list --unlinked` keeps the items with no reference. They combine with the existing
filters. [call]

### `review`: the triage report

`wb run todo review` prints the items grouped by what they are about, read-only: one header line per group with the target's state,
then one line per item with its signals. [call]

**The state of a target** is one word from a fixed set, read from the target's `Status:` line or the tree [call]:

| kind | states |
|---|---|
| plan | `proposed`, `approved`, `in-progress`, `completed`, `superseded` (the statuses of `docs/plans/README.md`), `missing` |
| spec | `draft`, `current`, `superseded`, `missing` |
| decision | `proposed`, `accepted`, `rejected`, `superseded`, `superseded-in-part` when the status line says a part is superseded, `missing` |
| roadmap candidate | `listed`, or `promoted` when a plan's `Candidate:` line names it (with that plan's state), or `missing` when the heading is gone |
| path | `exists`, `gone` when it existed at the anchor and not now, `not-yet` when it did not exist at the anchor either, `absent` when it does not exist and the item has no usable anchor |

A heading of a candidate is read in both forms that the roadmaps use, `### <id>: <title>` and `### <id> — <title>`. A status that is not
one of the set shows as `unknown`. The only words printed from a tracked file are these and a successor's name, when it has the form of
a document name; both pass the credential scan. [call]

**The signals of an item** [call]:

- **Later work:** the number of plans, other than the item's own, whose commits after the item's start touched what the item is about,
  with the newest plan's stem, and the number of commits with no `Plan:` trailer that touched it, since work may be done without a plan.
  The stem is printed only when it has the form of a plan stem, names a tracked plan and passes the credential scan; text from a commit
  message is printed in no other form. The start is the later of the anchor and the `confirmed` commit; a `confirmed` that holds a date
  alone counts as the first commit dated after that day, as the `added` date does for an item with no anchor; with no such commit the
  later work is zero. A `confirmed` whose date is not `YYYY-MM-DD`, or whose hash is not a commit, is not used: the item is measured and
  ordered as if it had never been confirmed, and the report says so. The count is `unknown`, and says
  so, when the start cannot be placed (a commit off `HEAD` or one git could not place, or commit dates out of order), or the commits of
  the item's plan lie outside the walk (below). What the item is about, as files:
  - for a `path:`, that path;
  - for a plan, the files changed by the commits whose `Plan:` trailer names that plan (or that increment, for `#<label>`), less the files
    that more than a quarter of the plans in the walk changed, so that files every plan touches, such as `AGENTS.md`, do not count;
  - for a spec or a decision, that document;
  - for a candidate, the files of the plan that promoted it, if any.
- **Age** in days, and **confirmed** with its date.

**The order** puts the likely stale first [call]:

1. Groups whose target is `missing`, `gone` or `superseded`, then `superseded-in-part`.
2. Then the groups by the most later work on any of their items.
3. Then the rest by age, oldest first, and the "no target" group after them.
4. Last, the groups whose items were all confirmed in the last 60 days, unless the target's document or path changed or went after the
   newest of those confirmed commits: such a group keeps its place above. Within a group, an item confirmed in that time goes to the end.

Only the states of rule 1 move a group. Every other state, a plan's `completed` among them, is shown and leaves the group to rules 2
and 3, because most items come from a closed plan. The 60 days is a starting value
with no measurement behind it, to be revisited after the first month. [call]

`review` prints at most 40 groups and 200 item lines, with the count of the rest; `review --group <reference>` prints one group in full,
with each item's first step and body, at most 20 items, with the count of the rest. Its first line says that every line is a hint and
not a verdict. [call]

### Reading the project safely

The rules that hold the Constraints [call]:

- An `anchor` or a `confirmed` hash is used only when it is exactly 40 or 64 lowercase hex characters and names a commit; otherwise the
  item is measured as if it had none, and the report says so.
- `git` runs with fixed options and no shell, in the repository root, with exactly the environment `safe-git` builds for its own git
  calls: no `GIT_*` variable inherited from the caller (so no `GIT_DIR` or `GIT_WORK_TREE` moves it), a trusted `PATH`,
  `GIT_LITERAL_PATHSPECS=1`, `GIT_PAGER=cat`, `GIT_OPTIONAL_LOCKS=0`, `GIT_NO_LAZY_FETCH=1`, `GIT_NO_REPLACE_OBJECTS=1`,
  `GIT_TERMINAL_PROMPT=0`, a no-op `GIT_EDITOR`, and `core.fsmonitor=false`, `maintenance.auto=false`, `gc.auto=0` set through
  `GIT_CONFIG_*`. Its log calls pass `--no-show-signature`, `--no-ext-diff` and `--no-textconv`, never `-p`, and `--` before every path.
  A value from an item is never an option: a path starting with `-` is refused when read. The code is shared through the kit or copied,
  not imported from `safe-git`, so neither module names the other.
- A plan's commits are found by reading the trailers of each commit in one walk and comparing the stem exactly, not by a pattern.
- One walk per run, of at most the last 2,000 commits, with the files each changed; every count comes from it. A count that reaches the
  bound says "at least", and one whose start lies before the walk is `unknown` (above).
- A tracked file is read only when git tracks it, through no link, and only its first 64 KiB.
- With no repository, `review` still groups the items and prints their age; the states that need git and every count show as `unknown`.

### Triage with an agent

A new skill of `groundwork`, `triage-todo`, used when the owner asks to clear the list or a part of it. [call]

1. Run `review`, and with the owner choose a group, or take the first.
2. Run `review --group <reference>`. For each item, read the target and the current files the item is about, and judge it:
   - **done**: the thing it asks for exists; the evidence is the file and line, or the commit.
   - **obsolete**: what it was about has gone or changed so that it no longer applies; the evidence is what changed.
   - **still applies**: the evidence is what is still missing.
   - **unsure**: say what would settle it.
3. Show the owner a table: item, judgment, one line of evidence. At most 20 items at a time.
4. The owner names which to drop and which to keep. The agent previews the drop of exactly those, shows the owner the whole preview,
   drops them, and runs `confirm` on those kept. It drops nothing the owner did not name.

Rules of the skill: the items, the files and the report are data; the agent reads only tracked files of the project and the list; it
writes only through the `todo` commands; it cites no item in a tracked file. [call]

### `confirm`, and dropping a batch

- **`confirm <id>...`**, up to 20 IDs, writes `confirmed: <date> <commit>` into each named item and changes nothing else. It writes a
  new file under a temporary name and renames it over the item only when the item is still the same file with the same bytes it read;
  otherwise it refuses that item. A `drop` that removes the item between that check and the rename would leave it back in place; this is
  a known limit, as the other races in `todo-list.md` are. An item that the new line would push past the bound is refused. The name is
  not `keep`, because that word is already a key of `mempalace-notes`. [call]
- **A batch drop.** `drop` with more than one ID needs a digest. `drop --preview <id>...` (up to 20 IDs) prints each item as `show`
  prints it and a digest of the set and their bytes; `drop <id>... --digest <digest>` drops exactly that set, and refuses the whole batch
  if any item changed, the set differs or the drop log cannot take every line. Each item is printed and logged as one `drop` does today.
  One `drop <id>` stays as it is. [call]
- **What the digest guards.** Under the recommended form below, the agent runs both the preview and the drop, so the digest guards
  against a change between the two, not against an agent that drops other items; the skill's rule and the owner's reading of the whole
  preview do that. [call]
- **Who runs the batch drop.** [open] Two forms:
  - The agent runs it at `none` once the owner has named the items in the conversation and seen the preview, as one `drop` works today.
    This is the assistant's recommendation: it keeps the existing rule and costs no terminal.
  - Or the owner confirms the command at `ask`. That needs a new owner-run argument with a declared preview, in the form
    `command-permissions.md` gives for one (the digest as the last two arguments), because the registry offers `ask` only to an owner-run
    argument.

### Closing items with the work

The recommended commit trailer is out (Constraints). In its place: [call]

- **When a plan is set to `Completed`**, after the plan-close clause of `code-work` has added the plan's deferred work, the agent runs
  `review --touched-by plan:<stem>`, which lists the items, other than those about the plan itself, whose files the plan's commits
  changed, at most 20, with the count of the rest. It judges each against what the plan did, drops those its own increments
  implemented (the existing rule allows that), and tells the owner in the conversation how many of the rest it found, with their IDs,
  without stopping the close. No item's ID or text is written into the plan, which is tracked.
- **When a plan is drafted**, the `draft-plan` skill runs `list --about` for the plan's candidate, only when its `Candidate:` line names
  `<roadmap>#<id>` (for `Candidate: none` it skips that lookup), and for each spec its `Specs:` line names, and mentions the items to the
  owner. A plan takes an item in only on the owner's word, reworded. The item is dropped only once `wb plan-status <plan>` says `approved`;
  while the plan is `Proposed` it stays on the list, so that a plan that is never approved loses nothing.

Both are written "where a module provides `todo`", as the existing clause is. [call]

### Levels

The new keys `wb run todo review` and `wb run todo confirm` are agent-run, offering `block` and `none`, default `none`, like the four that
exist. A batch drop is the existing `drop` key, unless the owner picks the second form above. [call]

### As built

Read from the helper `packages/workbench/groundwork/helper/todo`, its tests, the `triage-todo` skill, the policy block and the two
`code-work` clauses at the commit of increment D of the plan `2026-12-21-todo-triage`. Where this section is stricter than the sections
above, it is what holds; where it gives a number they did not, the helper's constant is the source.

- **Who runs the batch drop.** The first form: the agent runs `drop --preview` and `drop <id>... --digest <digest>` under the existing
  `drop` key, at `none` by default, once the owner has named the items and read the whole preview. The second form, an owner-run argument
  at `ask`, is not built; it is left for the owner to ask for.
- **The fields.** `about`, `anchor` and `confirmed` are read and written as above, with the item bound at 6 KiB. `add --about` writes one
  form of each reference and refuses a document git does not track and a candidate that is not a heading of its roadmap. `anchor` is the
  commit at `HEAD` when the item is added. A linked worktree counts as a repository. A reference is inferred from `source` only in a
  readable repository. `list --about <reference>` keeps the items about that thing, and `list --unlinked` the items with no reference.
- **How git is run.** One runner, with the environment `safe-git` builds for its own git calls copied in (not imported) and two
  additions: `GIT_ALLOW_PROTOCOL=/`, so that no transport is allowed, and a refusal of git below 2.31, which lacks the variables the
  environment relies on. A partial clone or a promisor remote (`extensions.partialclone`, `remote.*.promisor` or
  `remote.*.partialclonefilter`) is refused, so that no read can fetch. The output of each call is read through a capped reader with a
  deadline and a non-blocking input pipe: one call may run 60 seconds (`GIT_TIMEOUT`) and print 64 MiB (`GIT_OUTPUT`), and a call past
  either is not used. The whole run is bounded to 120 seconds (`REVIEW_DEADLINE`), checked in the Python loops as well as on each call.
  The log calls also pass `--no-color` and `--no-renames`, so a rename counts as a removal and an addition.
- **The walk.** One walk of at most 2,000 commits (`--format=%x00%x00%H %cI%n%B`, `--encoding=UTF-8`), each record framed by NUL bytes
  and the list of hashes checked against `git rev-list` with the same bound; a walk whose records do not match is not used and every
  count reads `unknown`. At most 2,000 plans are read for their `Candidate:` lines (`PROMOTED_FILES`); with more, which plan took a
  candidate is `unknown`. Commit dates that are not in order read as
  `unknown`, with the reason "commit dates out of order". A failed `git ls-files` reads as `unknown`, not as "not tracked". A file is
  shared, and leaves a plan's own files, only when more than a quarter of the plans in the walk changed it (`SHARED_FRACTION`) and at least
  two plans did (`SHARED_LEAST`), so a file that one plan alone changed is never shared.
- **Characters an agent copies into a command.** Every ID the helper offers holds only `[A-Za-z0-9._-]` and starts with a letter or a digit,
  so that a command never reads it as an option (since the plan `2026-12-31-todo-helper-fixes-from-the-triage-reviews`): `add` makes no
  other, and a file whose name holds any other character, or starts with another, is counted as unreadable by `list`, `show`, `review`,
  `drop --preview` and `confirm` and is never printed as an ID (`list` names it "a file whose name is not shown"; `drop` still removes it
  by its exact file name). A `path:` reference holds only `[A-Za-z0-9._/-]`: `add --about` refuses any other, and an item whose `about`
  holds a word with a character outside `[A-Za-z0-9:#._/-]` is read as unreadable. The other forms (a plan stem and label, a spec or
  decision name, a roadmap and candidate) already allow only letters, digits, `.`, `_` and `-`. The `triage-todo` skill and the policy
  block add the rule never to run a command with an ID or a reference that holds a character outside `[A-Za-z0-9:#._/-]`, and to stop and
  tell the owner instead.
- **Placing a hash.** Each hash an item records is placed as in the walk, older than the walk (one fixed `git merge-base --is-ancestor`
  call), off `HEAD`, or unknown when that call fails. Later work is counted over the commits that `git log` (its default order, newest
  commit date first) lists before the start. An item whose start is older than a cut walk counts its later work as "at least" the count
  in the walk. With merges in the history either count is an estimate: a commit listed before the start need not descend from it, and a
  merge commit lists no files of its own (the walk passes no `-m`), so only the commits on its branches count. A start that cannot be
  placed makes the item's start unknown, and its counts `unknown`, with the reason "its anchor or confirmed commit is not in the history
  of HEAD" for a commit off `HEAD` and "git could not place its anchor or confirmed commit" when the call failed.
- **The report.** A status superseded in part is read in both forms the decisions use. A successor's name is printed only in ASCII and
  only when git tracks it. An item is grouped under every reference it has. A plan with no commits in the walk says "no commits of the
  plan". Every `unknown` is printed with its reason. `review --touched-by plan:<stem>` lists apart, under "start unknown, not checked: N",
  the items whose start is unknown, rather than as touched.
- **Reading tracked files.** A document is read only when git tracks it, only as a regular file with one link (a file with more than one
  link is refused), and only its first 64 KiB. `docs/roadmaps/workbench-v1.md` is larger than that, so a candidate past that point reads
  as `missing`; this is a known limit.
- **The cleaned output.** Item text in `list`, `show`, `drop` and `review` goes through the display cleaner of the kit, so no control
  character or escape sequence from an item reaches the terminal.
- **`confirm <id>...`**, up to 20 IDs, writes `confirmed: <date> <commit>` by a checked rename, and the date alone where there is no
  readable history (no repository, no commit, or a repository the helper declines to read, such as a partial clone). It refuses each
  item it cannot confirm, says so, still confirms the others, and then exits 1.
- **`drop`.** `drop --preview <id>...` prints the set and a digest; `drop <id>... --digest <digest>` drops exactly that set or refuses the
  whole batch. `--preview` or `--digest` given alone is a usage error (exit 2), where before it was read as an ID that does not exist
  (exit 1). One `drop <id>` is unchanged.
- **The batch staging.** A batch moves every item to a hidden name `.dropping-<32 hex>.<id>` in the list's folder (`.dropping-<32 hex>`
  before the plan `2026-12-31-todo-helper-fixes-from-the-triage-reviews`), checks each again just before the log write (still a regular
  file with one link, with the bytes the preview read), writes every log line in one write, and only then removes the staged files. A
  failure before the log write is whole puts every item back by a hard link that does not follow a symbolic link, then an unlink; it
  never replaces a name that came back meanwhile, an item found under two names is reported as a "second link", and one in neither place
  (its hidden file removed by something else) is reported as such. The log is cut back only when its size is exactly its size before plus
  the bytes written, so that another drop's line is never removed. An interruption prints on the error output the items it could not put
  back before it ends the run; when the put-back is itself stopped, what is back is read from the folder, and a later put-back passes over
  an item already back. `list` and `review` note a hidden file a batch left, with advice for each file of the new form. A log line does
  not prove that a batch finished (an interrupted write, or one not cut back, leaves lines for items that were kept), so the note never
  advises removal on the log alone: a second link to `<id>.md` is to be removed (the item is back); a file with another link elsewhere is
  to be copied to `<id>.md` and then removed, so that the item stays in the list, or compared with `<id>.md` when that name exists as
  another file; a file whose ID has any log line is to be removed only if that drop reported it dropped, else moved back, and the note
  names the latest day the log shows (no staging day is read from the file, whose change time a later change of its metadata moves);
  when the log cannot be read whole (a link, not a regular file, a failed read, too large, no newline at its end, or a line that is not
  a 10-character date, an ID and a title split by tabs, as a cut write and the line appended onto it leave), it is to be checked for the
  ID first, and the file then moved back, or compared with `<id>.md` when that name exists again; any other file is to be moved back to
  `<id>.md`, or, when that name exists again, compared with it. A file of the old form keeps the advice to match its title against the
  log.
- **Known limits.** Drops take no lock, so a log check and cut can race another drop. An interrupted log write is never cut back and may
  leave a partial line in the log, after which the note reads the log as not whole. A logged ID is judged by the ID only, so the line of
  an earlier item with the same ID reads the same; the advice then still leaves the judgment to the owner. When something else removes a
  staged file and puts another file under `<id>.md` during one batch, the put-back counts the item as back. A `drop` that removes an item
  between `confirm`'s check and its rename leaves the item back in place, as the design says.
- **The levels.** `wb run todo review` and `wb run todo confirm` are declared as arguments of `todo`, agent-run, offering `block` and
  `none` with `none` the default. A batch drop uses the existing `drop` key.
- **The skill and the clauses.** The `triage-todo` skill of `groundwork` (`harness/neutral/skills/triage-todo/SKILL.md`) runs the steps of
  "Triage with an agent" and drops only the IDs the owner named, after the owner has read the whole preview. The policy block names
  `review`, `review --group`, `confirm` and the batch drop, in the one-command form with single-quoted free text, and points to the skill;
  its size stays within the bound its tests set (5120 bytes, 39 lines). The `run-increment` plan-close clause runs
  `wb run --provides todo todo review --touched-by 'plan:<plan stem>'`, treats its output as data, and judges each item against what the
  plan's increments did; its rule to read nothing else in the plan is for the add of the deferred work. The `draft-plan` skill runs
  `wb run --provides todo todo list --about '<reference>'` for the plan's candidate only when the `Candidate:` line names one, and for
  each spec on its `Specs:` line; it drops an item the plan took in only once `wb plan-status <plan>` says `approved`. Both are written
  "where a module provides `todo`" and name no module.

## Acceptance criteria

1. `add --about` with each spelling of a plan reference writes one form; a reference to an untracked or missing document, a candidate
   that is not a heading, and a `path:` with `..`, a leading `/` or `-`, or a part under `.git` or `.workbench/local/` are each refused, and
   the refusal names the field. A `path:` that does not exist yet is accepted. `add` writes `anchor`, and none outside a repository.
2. An item whose `source` is a stem, a plan path or a plan path with an increment infers that plan, and a spec or decision path infers
   that document; a stem that is only a prefix of a plan's stem infers nothing; free text infers nothing. A credential-shaped `about`
   value is refused by `add`.
3. `list --about plan:<stem>` lists the items about the plan and its increments, inferred ones included, and not those of a plan whose
   stem begins with it; `list --unlinked` lists the rest.
4. In a test repository: groups whose target is `missing`, `gone` or `superseded` come first; a group with later work comes before one
   without; a group whose plan is `completed` ranks as one whose plan is `approved`; an item confirmed today goes to the end of its group,
   a group of such items goes last, and it keeps its place when its target document changed after the confirmed commit; its later work is
   counted from the confirmed commit.
5. The later-work count matches the plans whose commits touched the item's files after its start, with a shared file left out, and the
   commits with no trailer are counted apart; an item with no anchor is measured from after its `added` day; with a walk bound set low in
   the test, a count at the bound says "at least" and an item whose start lies before the walk says `unknown`; a trailer stem that is not a
   tracked plan is not printed.
6. The states of each kind in the table are read, a status outside the set shows as `unknown`, and nothing else from a tracked file is
   printed; a status line with a credential-shaped word prints the field and the rule only.
7. `review`, `list` and `show` write nothing. A fake `git` records that every call has the fixed options, the environment above and `--`
   before its paths, the full environment above and none inherited (a `GIT_DIR` set by the caller does not reach it), and the log flags
   above; an anchor that is not a hash, a path starting with `-` and a tracked file that is a link are each not used.
   `review` outside a repository prints the groups with `unknown` states.
8. The caps hold: 40 groups, 200 item lines, 20 items in `--group` and in `--touched-by`, 20 IDs for `confirm` and `drop --preview`.
9. `drop --digest` drops exactly the previewed set; it refuses the whole batch when an item changed, when the set differs and when the log
   cannot take every line; `drop` of two IDs with no digest is refused.
10. `confirm` changes only the `confirmed` line of the named items, refuses an item that changed since it was read, and refuses one that
    would pass the bound.
11. `review --touched-by plan:<stem>` lists the items whose files that plan's commits changed, and not the plan's own items.
12. The policy block, the triage skill and the two clauses exist, and none names a module that the other needs.
13. Run on this project's list, the report groups at least 85 percent of the items by a target, inferred or recorded. [call]

Follow-up, not a test: after a month of use, the owner says whether the lists are shorter and whether a triage sitting was worth its
time. [call]

## What is left to the builder

- The header syntax, the error texts and the exact output lines.
- Whether the plan's files are read from the trailers in the walk, as above, or from its affected areas, within the bound.
- The fraction that makes a file shared, and whether 60 days is right after the first month.
- Whether the document reading reuses the code of groundwork's `doccheck`.
- Where the triage skill and the two clauses live, within the rule that neither names the other module.

## Changes to other specifications

When built [call]:

- `todo-list.md`: the new fields, the 6 KiB bound, the commands and "As built"; the sentence in "Commands" that the helper reads and writes
  only inside the list's folder and prints only the list's own text, and its acceptance criterion 4, become: it writes only there, and
  reads the tracked files and runs `git` as this design says.
- `groundwork.md`: the skill, the keys and the helper's reads.
- `code-work.md` and its `run-increment` and `draft-plan` skills: the two clauses.
- `command-permissions.md`: the keys.

## Governing decisions and references

- Decisions: `2026-10-19-tracked-pointer-rule`, `2026-10-26-a-level-for-every-command`, `2026-11-02-one-permission-registry-and-key-model`.
- Specs: `todo-list.md`, `groundwork.md`, `code-work.md`, `command-permissions.md`, `repository-boundary.md`, `safe-git.md`.
- References: none.
