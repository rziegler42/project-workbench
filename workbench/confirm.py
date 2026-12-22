"""What the owner-run write commands share: the typed digest and the report of a failed write.

``install`` was the first of them; ``upgrade``, ``add`` and ``acknowledge`` ask the same
question and report a stopped write the same way, so the code is written once:

* the owner types the confirmation code, the first twelve characters of a digest, which the
  kit's ``confirmcode`` shows and checks for every such command: typed-ahead input is discarded
  first and the answer is bounded, so a pasted or queued line cannot answer for the owner;
* a write that fails after it began lists what was written and what was not, and says the
  marker is left in place.

The typed text is friction, not authentication; what stops an agent is the deny rule a harness
renders for each command and for the guarded store.
"""

from . import projectfs
from .wbkit import confirmcode, display
from .wbkit.confirmcode import termios  # noqa: F401  (tests patch ``confirm.termios``)

CONFIRM_CHARS = confirmcode.LENGTH
MAX_ANSWER = confirmcode.MAX_ANSWER
LISTED = 40            # paths listed per group in a failure report
prompt = confirmcode.prompt


class Progress:
    """What has happened, for the report when something fails."""

    def __init__(self):
        self.started = False
        self.writer = None
        self.plan = None
        self.stored = []


def token_of(digest):
    """The text the owner types for a digest: its confirmation code."""
    return confirmcode.code_of(digest)


def typed_matches(stdin, digest):
    """Discard typed-ahead input, read one bounded answer and say whether it is the digest's confirmation code."""
    return confirmcode.read_matches(stdin, digest)


def _group(title, items, err):
    if not items:
        return
    err.write("%s:\n" % title)
    for item in items[:LISTED]:
        err.write("  %s\n" % display.ascii_text(item))
    if len(items) > LISTED:
        err.write("  and %d more\n" % (len(items) - LISTED))


def report_failure(progress, cause, err, what="install", hint=""):
    writer, plan = progress.writer, progress.plan
    written = list(writer.written)
    if writer.made_target:
        written.insert(0, "./ (the target directory)")
    planned = []
    for action in plan.actions:
        if action.kind in ("create-file", "create-dir"):
            planned.append(action.path + ("/" if action.kind == "create-dir" else ""))
        elif action.kind == "git-init":
            planned.append(".git/")
    have = set(writer.written)
    missing = [path for path in planned if path not in have]
    missing += [path for path, _ in plan.store_writes if path not in progress.stored]
    err.write("failed: %s\n" % display.ascii_text(cause))
    _group("written", written, err)
    _group("not written", missing, err)
    if len(missing) and not [path for path in planned if path not in have]:
        err.write("the project's files are written but its guarded store entries are not\n")
    err.write("the %s is unfinished: %s is left in place, so this directory is not "
              "accepted as a project\n" % (what, projectfs.MARKER))
    err.write("run `wb recover` yourself to see what the project holds and where it is safe to "
              "clear the marker\n")
    if hint:
        err.write("%s\n" % hint)
