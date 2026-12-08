"""``increment-check``: a read-only check of one increment's review, run just before its commit.

``wb increment-check '<plan>#<label>' --head <hash> -- <committed path>...`` (plan
``2026-12-08-continue-increments-without-the-owner``, increment E; ``docs/specs/trust-and-approval.md``, "The increment
check"). An agent runs it; no harness denies it (``rules.AGENT_SAFE``). It reads the convergence report of the increment's
review from the one installed module that provides ``peer-review`` and declares ``convergence``, found the way delegated
plan approval finds it, and checks, stopping at the first failure:

1. the report is an increment's, of the plan and label asked for, converged within its bound (``approvalcmd``);
2. the given head, the head the last round recorded and the project's current ``HEAD`` are the same commit; ``HEAD`` is read
   from the files below ``.git`` with nothing followed and git never run (``read_head``);
3. the owner's ``delegate_profiles`` against the request of the last round, with the comparison delegated plan approval
   makes (``delegation.profile_check``); a settings file that cannot be used refuses;
4. the committed list: every path is a path the last round read, with the hash it has now (an absent path matches one the
   round read as absent); or the plan, while its approval reads ``approved``; or a record file of this review, in the
   spelling ``reviewrecords`` knows. Every path the round read is in the list, and no path is named twice, in any case.

It prints one line: ``ok: <plan>#<label> head <hash>, <n> paths`` on standard output, or ``refused: <reason>`` on standard
error. It reads the level of no checkpoint and records nothing: what ``ok:`` permits is the skill's, at the level of
``increment-verdict``. Nothing here writes to the project or to the guarded store. The installer knows no kind of review
beyond the report's ``kind``, as delegated plan approval does (``docs/specs/module-boundary.md``).
"""

import hashlib
import os
import re
import unicodedata

from . import approvalcmd, delegation, planapprovals, reviewrecords, settings
from .planapprovals import PlanApprovalError
from .wbkit import display, safefs

USAGE = "usage: wb increment-check <plan>#<label> --head <40 hex> -- <committed path>...\n"
MAX_COMMITTED = 256
MAX_PATH = 240
MAX_FILE = safefs.MAX_FILE_BYTES
MAX_HEAD_FILE = 512
MAX_PACKED_REFS = 4 * 1024 * 1024
LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z")
HEAD = re.compile(r"[0-9a-f]{40}\Z")
_DETACHED = re.compile(r"([0-9a-f]{40})\n\Z")
_SYMBOLIC = re.compile(r"ref: (refs/heads/[A-Za-z0-9._/+@-]{1,200})\n\Z")
_PACKED = re.compile(r"([0-9a-f]{40}) (\S{1,250})\Z")
_PEELED = re.compile(r"\^[0-9a-f]{40}\Z")
_FOLDER = tuple(reviewrecords.FOLDER.split("/"))
_RECORD_NAME = re.compile(reviewrecords.NAME_PATTERN)

# What a refusal of the profile comparison tells the agent to do instead.
OWNER = ("the owner gives the verdict", "the owner gives the verdict")


class Refused(Exception):
    """The check does not pass; the message says why."""


def _shown(text, limit=120):
    return display.ascii_text(str(text))[:limit]


def arguments(tokens):
    """``(target, head, paths)`` for ``<plan>#<label> --head <hash> -- <path>...``, or None. Nothing is checked beyond the
    shape and the forms of the head and the label."""
    if len(tokens) < 5 or tokens[1] != "--head" or tokens[3] != "--":
        return None
    target, head, paths = tokens[0], tokens[2], tokens[4:]
    if target.startswith("-") or "#" not in target or HEAD.match(head) is None:
        return None
    plan, _, label = target.rpartition("#")
    if not plan or LABEL.match(label) is None:
        return None
    return target, head, list(paths)


# --- the project's HEAD ------------------------------------------------------------------------------------------------------


def _ref_ok(ref):
    parts = ref.split("/")
    return all(part and not part.startswith(".") and not part.endswith(".lock") and not part.endswith(".") for part in parts) \
        and ".." not in ref and "@{" not in ref


def read_head(root):
    """The 40-digit commit the project's ``HEAD`` names, read from ``.git/HEAD`` and then the loose ref or ``packed-refs``,
    with no link followed and git never run, or ``Refused``. Only a detached ``HEAD`` or ``ref: refs/heads/<name>`` is
    accepted; a ref that is itself symbolic, a branch with no commit, a ``.git`` that is a file (a linked worktree), a ``.git``
    whose refs live elsewhere (``commondir``) or in a reftable (``reftable``), a hash of another length and any line that cannot be
    read refuse."""
    try:
        with safefs.Root(root, "project root") as held:
            for name in ("commondir", "reftable"):
                if held.git_bytes(name, MAX_HEAD_FILE) is not None:
                    raise Refused("the project's .git has %s, so its refs are not read here" % name)
            data = held.git_bytes("HEAD", MAX_HEAD_FILE)
            if data is None:
                raise Refused("the project has no .git/HEAD to read")
            text = _ascii(data, ".git/HEAD")
            found = _DETACHED.match(text)
            if found:
                return found.group(1)
            found = _SYMBOLIC.match(text)
            if found is None or not _ref_ok(found.group(1)):
                raise Refused(".git/HEAD names neither a commit nor a branch under refs/heads in a form this check reads")
            ref = found.group(1)
            loose = held.git_bytes(ref, MAX_HEAD_FILE)
            if loose is not None:
                found = _DETACHED.match(_ascii(loose, ".git/" + ref))
                if found is None:
                    raise Refused("the branch file .git/%s does not hold one commit" % _shown(ref))
                return found.group(1)
            packed = held.git_bytes("packed-refs", MAX_PACKED_REFS)
    except safefs.SafeFsError as exc:
        raise Refused("the project's HEAD cannot be read: %s" % _shown(exc, 200))
    if packed is None:
        raise Refused("the branch %s has no commit" % _shown(ref))
    commits = []
    for line in _ascii(packed, ".git/packed-refs").split("\n"):
        if not line or line.startswith("#") or _PEELED.match(line):
            continue
        entry = _PACKED.match(line)
        if entry is None:
            raise Refused(".git/packed-refs holds a line this check does not read")
        if entry.group(2) == ref:
            commits.append(entry.group(1))
    if len(commits) != 1:
        raise Refused("the branch %s has %s in .git/packed-refs" % (_shown(ref), "no commit" if not commits else "two entries"))
    return commits[0]


def _ascii(data, where):
    try:
        return data.decode("ascii")
    except UnicodeDecodeError:
        raise Refused("%s is not ASCII" % where)


# --- the committed list ------------------------------------------------------------------------------------------------------


def _fold(path):
    return unicodedata.normalize("NFC", path).casefold()


def _committed(paths):
    """The committed list, each path checked for its form, or ``Refused``."""
    if not 1 <= len(paths) <= MAX_COMMITTED:
        raise Refused("the committed list must hold 1 to %d paths" % MAX_COMMITTED)
    seen = {}
    for path in paths:
        if not isinstance(path, str) or not 1 <= len(path) <= MAX_PATH or path.startswith("-"):
            raise Refused("the committed path %s is not one to %d characters that cannot be taken for an option"
                          % (_shown(path, 80), MAX_PATH))
        try:
            parts = safefs.validate_relpath(path)
        except safefs.SafeFsError as exc:
            raise Refused("the committed path %s is refused: %s" % (_shown(path, 80), _shown(exc)))
        if "/".join(parts) != path or any(_fold(part) == ".git" for part in parts):
            raise Refused("the committed path %s is not in its one spelling or is under .git" % _shown(path, 80))
        if _fold(path) in seen:
            raise Refused("the committed list names %s twice" % _shown(path, 80))
        seen[_fold(path)] = path
    return list(paths)


def _record(path, review):
    """Whether `path` is a file of the review `review` in the engine's spelling."""
    parts = tuple(path.split("/"))
    return len(parts) == len(_FOLDER) + 2 and parts[:len(_FOLDER)] == _FOLDER and parts[-2] == review \
        and _RECORD_NAME.fullmatch(parts[-1]) is not None


def _plan_approved(guarded, start, plan):
    """Whether the installer's own reading of the plan says ``approved`` now, or ``Refused``."""
    process = approvalcmd.resolve(guarded, start)
    report = approvalcmd.region(guarded, process, plan)
    entries = planapprovals.load(guarded, process.project_id)
    found = planapprovals.status(entries, plan, report.region_hash, process.declaration, process.helper_sha256,
                                 planapprovals.delegating(guarded, process))
    return found.state == planapprovals.APPROVED


def check_committed(guarded, start, root, review, paths):
    """Each committed path against the review's last round, or ``Refused``."""
    try:
        _check_committed(guarded, start, root, review, paths)
    except safefs.SafeFsError as exc:
        raise Refused("the project cannot be read: %s" % _shown(exc, 200))


def _check_committed(guarded, start, root, review, paths):
    read = dict(review.paths)
    folded = {_fold(path) for path in paths}
    with safefs.Root(root, "project root") as held:
        for path in paths:
            try:
                data = held.read_if_present(path, MAX_FILE)
            except safefs.SafeFsError as exc:
                raise Refused("the committed path %s cannot be read: %s" % (_shown(path, 80), _shown(exc)))
            now = None if data is None else hashlib.sha256(data).hexdigest()
            if path in read:
                if now != read[path]:
                    raise Refused("the committed path %s %s since the last round" % (
                        _shown(path, 80), "is absent" if now is None else "was added" if read[path] is None else "changed"))
            elif path == review.plan:
                if data is None:
                    raise Refused("the plan %s is not there" % _shown(path, 80))
                if not _plan_approved(guarded, start, path):
                    raise Refused("the plan %s is committed, but its approval does not hold now" % _shown(path, 80))
            elif _record(path, review.review):
                if data is None:
                    raise Refused("the review record %s is not there" % _shown(path, 80))
            else:
                raise Refused("the committed path %s is not one the last round read, the plan, or a record of this review"
                              % _shown(path, 80))
    for path in sorted(read):
        if _fold(path) not in folded or path not in paths:
            raise Refused("the last round read %s, and the committed list leaves it out" % _shown(path, 80))


# --- the command ---------------------------------------------------------------------------------------------------------------


def check(guarded, target, head, paths, start):
    """The ``IncrementReview`` that passed every check, or ``Refused`` / ``ApprovalError`` / ``PlanApprovalError``."""
    paths = _committed(paths)
    plan_text, _, label = target.rpartition("#")
    root, ident, found = approvalcmd.installed_modules(start)
    plan = planapprovals.plan_path(root, start, plan_text)
    provider = approvalcmd.resolve_provider(guarded, ident, found)
    review = approvalcmd.increment_convergence(guarded, provider, plan, label)
    shown = "%s#%s" % (display.ascii_text(plan), label)
    if not review.converged:
        raise Refused("the review of %s has not converged (%d of %d rounds)" % (shown, review.rounds_used, review.bound))
    if review.rounds_used > review.bound:
        raise Refused("the review of %s used %d rounds, more than its bound of %d" % (shown, review.rounds_used, review.bound))
    if review.head != head:
        raise Refused("the last round of %s reviewed the head %s, not %s" % (shown, review.head, head))
    current = read_head(root)
    if current != head:
        raise Refused("the project's HEAD is %s, not the head %s the review read" % (current, head))
    loaded = settings.load(guarded)
    if loaded.levels_blocked:
        raise Refused("the owner's settings cannot be used (`wb settings` says why), so no profile can be compared; "
                      "the owner gives the verdict")
    delegation.profile_check(guarded, start, loaded, review, OWNER)
    check_committed(guarded, start, root, review, paths)
    return review


def increment_check(guarded, tokens, out, err, *, cwd=None):
    """``increment-check <plan>#<label> --head <hash> -- <path>...``. Exit 0 ok, 1 refused, 2 usage. Writes nothing."""
    parsed = arguments(tokens)
    if parsed is None:
        err.write(USAGE)
        return 2
    target, head, paths = parsed
    try:
        start = cwd if cwd is not None else os.getcwd()
    except OSError as exc:
        return _refuse(err, "the working directory cannot be read: %s" % (exc.strerror or "unknown error"))
    try:
        review = check(guarded, target, head, paths, start)
    except (Refused, PlanApprovalError, approvalcmd.ApprovalError) as exc:
        return _refuse(err, str(exc))
    out.write("ok: %s#%s head %s, %d paths\n" % (display.ascii_text(review.plan), review.label, review.head, len(paths)))
    return 0


def _refuse(err, text):
    err.write("refused: %s\n" % display.clean(text).replace("\n", " "))
    return 1
