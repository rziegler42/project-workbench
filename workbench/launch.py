"""The launcher: run a pinned helper only if its bytes still match the pin.

``launch <id> <name> --root <project-dir> -- <args>`` takes the helper's location only from
the pin (``pins.py``), never from the caller:

1. It reads ``<root>/<pinned path>`` through the safe reader: the root must be a real
   directory, no symbolic link is followed on the way, and the file must be a regular one.
2. It hashes the bytes and compares them with the pinned hash.
3. It writes those exact bytes to a new file in ``bin/run/`` in the guarded store (a fresh
   private directory, mode 0700, file mode 0700) and runs that file with the arguments, with
   no shell. What runs is what was hashed, so a file swapped after the check changes nothing.
4. It removes the copy afterwards, also when the run fails or is interrupted.

A run stopped by ``SIGTERM``, ``SIGINT`` or ``SIGHUP`` stops its helper and removes the copy, and ``launch`` returns 128
plus the signal's number (decision ``2026-12-22-rendered-module-entries-name-their-capability-and-stop-only-the-helper``, point
2). The helper stays in the caller's process group, so a caller that kills that group kills the helper too, and a
helper at a terminal can read it; only the helper itself is signalled, while it is not yet reaped. A helper still
running ``STOP_GRACE`` seconds after the ``SIGTERM`` is killed. A signal that was ignored when the run began stays
ignored, and the handlers are set only on the main thread and put back afterwards. A signal noted before the helper
started is sent again only after the copy is removed. ``launch_captured`` starts its helper in a session of its own
and signals that group only while its leader is not reaped, so that the group is still the one this run created; a stop
signal stops that group, removes the copy and is then sent again to this process, so the caller stops as it would
have without the launcher. Where ``os.waitid`` is missing (macOS before Python 3.13) an exit is seen by reaping the
leader, and no group is signalled after that, so what the helper left running in its group is not stopped. A
``SIGKILL`` still leaves the copy.

A Python helper whose pin records a kit API number is run through the fixed runner (``runner.py``) in
an isolated interpreter instead of being run directly; the runner checks the number and loads the kit
(``docs/specs/module-boundary.md``). Without a number the copy is run as it is. The number comes
from the pin, which the owner set, never from the caller or the project.

A missing pin, a missing or unreadable helper, a symbolic link, a non-regular file, a path
outside the root or a hash difference runs nothing and exits 1 with a reason beginning
``refused:``. A helper that does run returns its own exit code, so a helper that exits 1 looks
the same as a refusal by exit code alone; the refusal text on standard error tells them apart.

Limits, on purpose: this is a pin check, not a sandbox. The helper runs with the caller's
privileges and environment. The copy is a path in a private directory of the guarded store,
which only the same account can write; a process under that account could replace it between
the write and the run (it can already do anything the helper can). The helper's executable
bit in the project is not needed: the copy is always runnable. A helper that reads files
next to itself will not find them next to the copy, so a pinned helper should be a single
self-contained file, or locate its project through the working directory.

``install_wrapper`` writes ``bin/wb``, a short script that runs this workbench, when it is missing,
damaged or names a directory that holds no workbench; only the commands that set up a project move one
that names another workbench (see the end of this module).
"""

import collections
import errno
import os
import selectors
import shutil
import signal
import stat
import subprocess
import sys
import threading
import time
import uuid

from . import pins, store
from .wbkit import display, safefs

# Test seam: called after the helper is hashed and before the copy is written.
_after_hash = None

WRAPPER_NAME = "wb"
RUNNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runner.py")


class LaunchError(Exception):
    """Nothing was run; the message says why."""


STOP_SIGNALS = (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)
STOP_GRACE = 2.0


class _Stopped(BaseException):
    """Raised inside a run by one of ``STOP_SIGNALS``."""

    def __init__(self, signum):
        super().__init__(signum)
        self.signum = signum


class _Stoppable:
    """While the block runs, the stop signals are caught; the block covers the run from before the private copy is
    written until after it is removed. Until ``arm`` is called with the started helper, a signal is only noted; ``arm``
    raises ``_Stopped`` for a noted one, and from then the first signal raises it, until ``quiet`` is called for the
    cleanup. Later signals are noted and dropped, so the stopping itself is not interrupted. A signal noted and never
    raised is sent again to this process by ``resend``, which the caller calls once the handlers are put back, so it is
    not lost."""

    def __init__(self):
        self.previous = {}
        self.ready = self.raised = False
        self.pending = None

    def _handler(self, signum, frame):
        if self.ready and not self.raised:
            self.raised = True
            raise _Stopped(signum)
        if self.pending is None:
            self.pending = signum

    def __enter__(self):
        if threading.current_thread() is threading.main_thread():
            for signum in STOP_SIGNALS:
                old = signal.getsignal(signum)
                if old == signal.SIG_IGN:
                    continue
                self.previous[signum] = old
                signal.signal(signum, self._handler)
        return self

    def arm(self):
        self.ready = True
        if self.pending is not None and not self.raised:
            self.raised = True
            raise _Stopped(self.pending)

    def quiet(self):
        self.ready = False

    def pass_on(self, signum):
        """Have ``resend`` send `signum`, which was raised and handled, again to this process."""
        self.pending, self.raised = signum, False
        self.ready = False

    def __exit__(self, kind, value, trace):
        for signum, old in self.previous.items():
            signal.signal(signum, old if old is not None else signal.SIG_DFL)
        self.previous = {}
        return False

    def resend(self):
        if self.pending is not None and not self.raised:
            self.raised = True
            os.kill(os.getpid(), self.pending)


def _signal(process, signum):
    """Send `signum` to the helper alone, only while it is not reaped, so that its process ID is still this run's."""
    if process.poll() is not None:
        return
    try:
        process.send_signal(signum)
    except (ProcessLookupError, PermissionError):
        pass


def _end(process):
    """Stop the helper: ``SIGTERM``, then ``SIGKILL`` after ``STOP_GRACE`` seconds, and reap it."""
    _signal(process, signal.SIGTERM)
    try:
        process.wait(timeout=STOP_GRACE)
    except subprocess.TimeoutExpired:
        _signal(process, signal.SIGKILL)
        process.wait()


_waitid = getattr(os, "waitid", None)


def _unreaped(process):
    """True while the helper is running, or has exited and is not yet reaped: its process ID, and the group it leads,
    are still this run's. Without ``os.waitid`` only a running helper counts."""
    if process.returncode is not None:
        return False
    if _waitid is None:
        return process.poll() is None
    try:
        _waitid(os.P_PID, process.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
    except ChildProcessError:
        return False
    return True


def _exited(process):
    """True once the helper has exited, without reaping it where ``os.waitid`` is there."""
    if process.returncode is not None:
        return True
    if _waitid is None:
        return process.poll() is not None
    try:
        return _waitid(os.P_PID, process.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None
    except ChildProcessError:
        return True


def _signal_group(process, signum):
    """Send `signum` to the process group the helper leads, only while the helper is not reaped."""
    if not _unreaped(process):
        return
    try:
        os.killpg(process.pid, signum)
    except (ProcessLookupError, PermissionError):
        pass


def _wait_exited(process, seconds):
    """Wait up to `seconds` for the helper to exit, without reaping it."""
    deadline = time.monotonic() + seconds
    while not _exited(process) and time.monotonic() < deadline:
        time.sleep(0.02)


def _end_group(process, grace):
    """Stop the helper's group: ``SIGTERM`` (when `grace` is given), then, after the leader exits or `grace` seconds,
    ``SIGKILL`` while the leader still holds the group's ID, so that what outlives it in its group is stopped too; then
    reap the leader."""
    if grace:
        _signal_group(process, signal.SIGTERM)
        _wait_exited(process, grace)
    _signal_group(process, signal.SIGKILL)
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        _signal(process, signal.SIGKILL)
        process.wait()


def _make_copy(guarded, name, data):
    """Write `data` as an executable file in a fresh private directory under ``bin/run``.

    Returns ``(path, directory)``; the caller removes `directory` when done.
    """
    try:
        root_fd = safefs.open_root(guarded.root, "guarded store")
    except safefs.SafeFsError as exc:
        raise LaunchError(str(exc))
    descriptors = [root_fd]
    try:
        bin_fd = safefs._open_dir("bin", root_fd, guarded.root + "/bin")
        descriptors.append(bin_fd)
        try:
            os.mkdir("run", store.DIR_MODE, dir_fd=bin_fd)
        except FileExistsError:
            pass
        run_fd = safefs._open_dir("run", bin_fd, guarded.root + "/bin/run")
        descriptors.append(run_fd)
        store._check_directory(run_fd, guarded.root + "/bin/run")
        ident = uuid.uuid4().hex
        os.mkdir(ident, store.DIR_MODE, dir_fd=run_fd)
        directory = os.path.join(guarded.root, "bin", "run", ident)
        try:
            dir_fd = safefs._open_dir(ident, run_fd, directory)
            descriptors.append(dir_fd)
            fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o700,
                         dir_fd=dir_fd)
            try:
                view = memoryview(data)
                while view:
                    view = view[os.write(fd, view):]
                os.fchmod(fd, 0o700)
                os.fsync(fd)
            finally:
                os.close(fd)
        except BaseException:
            shutil.rmtree(directory, ignore_errors=True)
            raise
        return os.path.join(directory, name), directory
    except (safefs.SafeFsError, OSError) as exc:
        raise LaunchError("cannot prepare the helper to run: %s" % (getattr(exc, "strerror", None) or exc))
    finally:
        for fd in descriptors:
            os.close(fd)


def _command(path, args, kit):
    """The command line: the private copy itself, or, for a Python helper that declared a kit API
    number, the fixed runner (isolated interpreter) that checks the number and runs the copy."""
    rest = [str(a) for a in args]
    if kit is None:
        return [path] + rest
    return [sys.executable, "-I", RUNNER, str(kit), path] + rest


def _prepare(guarded, project_id, name, root, kit):
    """Check the pin and the bytes and write the private copy: ``(path, directory, kit)``. The caller
    removes `directory`. Raises LaunchError, and nothing has run."""
    if kit is not None and (type(kit) is not int or kit < 1 or not sys.executable):
        raise LaunchError("the kit API number or the Python interpreter is not usable; nothing was run")
    try:
        pin = pins.lookup(guarded, project_id, name)
    except pins.PinError as exc:
        raise LaunchError(str(exc))
    if kit != pin.kit and kit is not None:
        raise LaunchError("the helper %s is pinned to run %s, not as asked; nothing was run" % (
            display.ascii_text(name)[:64],
            "through kit API %d" % pin.kit if pin.kit is not None else "directly"))
    kit = pin.kit
    try:
        with safefs.Root(root, "project root") as project:
            data = project.read_file(pin.path)
    except safefs.SafeFsError as exc:
        raise LaunchError("the helper %s cannot be read: %s" % (display.ascii_text(name)[:64], exc))
    digest = pins.hash_bytes(data)
    if digest != pin.sha256:
        raise LaunchError(
            "the helper %s has changed since it was pinned (pinned %s, now %s); it was not run. "
            "Review it and pin it again with `pin`." % (
                display.ascii_text(name)[:64], pin.sha256[:12], digest[:12]))
    if _after_hash is not None:
        _after_hash()
    path, directory = _make_copy(guarded, name, data)
    return path, directory, kit


def launch(guarded, project_id, name, root, args, *, stdin=None, stdout=None, stderr=None, kit=None, before=None):
    """Run the pinned helper. Returns its exit code. Raises LaunchError if it was not run.

    How it runs is the pin's: a pin that records a kit API number runs the helper through the runner,
    which refuses unless that number equals the workbench's kit API; a pin without one runs it as it
    is. `kit` is what the caller expects, and a caller that expects another way is refused; None
    accepts whatever the pin records.

    `before`, when given, is called with no argument after the pin and the bytes are checked and the private copy
    is written, and just before the helper starts: this is where ``wb run`` writes the attempt line of a run
    without a terminal (``ownerargs.py``). Whatever it raises stops the run, the copy is removed and the helper
    does not start."""
    stop = _Stoppable()
    try:
        with stop:
            directory = process = None
            try:
                path, directory, kit = _prepare(guarded, project_id, name, root, kit)
                if before is not None:
                    before()
                try:
                    process = subprocess.Popen(_command(path, args, kit), stdin=stdin, stdout=stdout,
                                               stderr=stderr)
                except (OSError, ValueError) as exc:
                    # ValueError: an argument holds a NUL byte, which no process can be given.
                    raise LaunchError("the helper could not be run: %s" % (getattr(exc, "strerror", None) or exc))
                stop.arm()
                code = process.wait()
                stop.quiet()  # from here a signal is noted, so the return and the cleanup are not cut short
                return code if code >= 0 else 128 - code
            except _Stopped as caught:
                if process is not None:
                    _end(process)
                return 128 + caught.signum
            finally:
                stop.quiet()  # a signal from here on is noted, and sent again once the copy is removed
                if process is not None and process.poll() is None:  # another interrupt: do not leave the helper running
                    _end(process)
                if directory is not None:
                    shutil.rmtree(directory, ignore_errors=True)
    finally:
        stop.resend()


# What `launch_captured` keeps of the end of the helper's standard error: enough to say why it failed.
STDERR_KEPT = 4096

Captured = collections.namedtuple("Captured", "code stdout stderr over timed_out")


def launch_captured(guarded, project_id, name, root, args, *, limit, timeout, kit=None, cwd=None, before=None):
    """Run the pinned helper like ``launch`` with its standard output read here, at most `limit`
    bytes, and for at most `timeout` seconds. Returns ``Captured(code, stdout, stderr, over,
    timed_out)``; the helper has been stopped (with its process group) when `over` or `timed_out`
    is true, and `stderr` is the last ``STDERR_KEPT`` bytes of what it wrote there. Standard input is
    closed. Raises LaunchError if the helper was not run. `before` is called as in ``launch``: after the
    checks and just before the helper starts, and whatever it raises stops the run."""
    out, err = bytearray(), bytearray()
    stop = _Stoppable()
    try:
        with stop:
            directory = process = None
            try:
                path, directory, kit = _prepare(guarded, project_id, name, root, kit)
                if before is not None:
                    before()
                try:
                    process = subprocess.Popen(_command(path, args, kit), stdin=subprocess.DEVNULL,
                                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd,
                                               start_new_session=True)
                except (OSError, ValueError) as exc:
                    raise LaunchError("the helper could not be run: %s" % (getattr(exc, "strerror", None) or exc))
                stop.arm()
                over = timed_out = False
                deadline = time.monotonic() + timeout
                exited = False
                with selectors.DefaultSelector() as pipes:
                    pipes.register(process.stdout, selectors.EVENT_READ, out)
                    pipes.register(process.stderr, selectors.EVENT_READ, err)
                    while pipes.get_map() and not over:
                        left = deadline - time.monotonic()
                        if left <= 0:
                            timed_out = True
                            break
                        ready = pipes.select(min(left, 0.2))
                        for key, _ in ready:
                            chunk = os.read(key.fileobj.fileno(), 65536)
                            if not chunk:
                                pipes.unregister(key.fileobj)
                            elif key.data is out:
                                out += chunk
                                over = len(out) > limit
                            else:
                                err += chunk
                                del err[:-STDERR_KEPT]
                        if ready:
                            exited = False
                        elif _exited(process):
                            if exited:
                                break
                            exited = True  # it may have written and exited after the wait: look once more
                stop.quiet()
                _end_group(process, None)  # also what a helper that has exited left running in its group
                code = process.returncode
                return Captured(code if code >= 0 else 128 - code, bytes(out[:limit]), bytes(err), over, timed_out)
            except _Stopped as caught:
                if process is not None:
                    _end_group(process, STOP_GRACE)
                stop.pass_on(caught.signum)  # sent again once the copy is removed: the caller is stopped too
                return Captured(128 + caught.signum, bytes(out[:limit]), bytes(err), False, False)
            finally:
                stop.quiet()  # a signal from here on is noted, and sent again once the copy is removed
                if process is not None:
                    if process.returncode is None:  # an interrupt: the helper is in its own session, so it would run on
                        _end_group(process, None)
                    for pipe in (process.stdout, process.stderr):
                        pipe.close()
                if directory is not None:
                    shutil.rmtree(directory, ignore_errors=True)
    finally:
        stop.resend()


def run(guarded, project_id, name, root, args, err):
    """The ``launch`` command: returns the helper's exit code, or 1 if nothing was run."""
    try:
        pins.check_id(project_id)
        pins.check_name(name)
        return launch(guarded, project_id, name, root, args)
    except (LaunchError, pins.PinError) as exc:
        err.write("refused: %s\n" % display.clean(str(exc)))
        return 1


# --- the `wb` wrapper -----------------------------------------------------------

# Python runs in isolated mode (-I): the current directory and PYTHONPATH are not put on the
# module search path, so a project that ships its own `workbench` package, or a `json.py`, cannot
# take the place of this workbench or the standard library. The workbench directory is added by
# hand. `python3 -m workbench` run from inside an untrusted project is exposed to exactly that.
_RUN = ("export WORKBENCH_DIR\n"
        "exec python3 -I -c 'import os, runpy, sys; sys.path.insert(0, os.environ[\"WORKBENCH_DIR\"]); "
        "runpy.run_module(\"workbench\", run_name=\"__main__\", alter_sys=True)' \"$@\"\n")
WRAPPER = ("#!/bin/sh\n"
           "# Generated by project-workbench. It is moved to another workbench directory only by the\n"
           "# commands that set up a project, and repaired when damaged, so do not edit it.\n"
           "WORKBENCH_DIR='%s'\n" + _RUN)
# The earlier forms of the text, read as naming their directory rather than as damaged.
_EARLIER = ("#!/bin/sh\n"
            "# Generated by project-workbench. It is rewritten whenever the guarded store is\n"
            "# initialized, so do not edit it.\n"
            "WORKBENCH_DIR='%s'\n" + _RUN,)

# Test seam: how another `wb` is looked for on PATH.
find_command = shutil.which


def wrapper_text(distribution):
    """The text of ``bin/wb`` for a distribution directory, or raise LaunchError."""
    if (not isinstance(distribution, str) or not os.path.isabs(distribution)
            or not distribution.isprintable() or "'" in distribution):
        raise LaunchError("the workbench directory cannot be written into a script safely")
    return WRAPPER % distribution


# The start of the note that a launcher was left naming another workbench directory.
ELSEWHERE = "the `wb` launcher names the workbench in "
# The start of the note that a command that sets up a project moved the launcher.
MOVED = "the `wb` launcher named the workbench in "


def named_directory(data):
    """The workbench directory a launcher's bytes name, or None when they are no known form of its text (damaged)."""
    try:
        text = data.decode("utf-8")
    except (AttributeError, UnicodeDecodeError):
        return None
    for form in (WRAPPER,) + _EARLIER:
        head, tail = form.split("%s")
        if len(text) > len(head) + len(tail) and text.startswith(head) and text.endswith(tail):
            middle = text[len(head):len(text) - len(tail)]
            try:
                wrapper_text(middle)
            except LaunchError:
                return None
            return middle
    return None


def holds_workbench(directory):
    """Whether `directory` may hold a workbench: false only when ``workbench/__main__.py`` is missing (``ENOENT``,
    ``ENOTDIR``), cannot ever be reached (``ELOOP``, ``ENAMETOOLONG``) or is not a regular file, read without following
    a link at that file. Any other error, such as a directory that cannot be read, counts as holding one, so a launcher
    naming it is kept and not taken by any command. It decides only whether a launcher naming the directory is dead and
    may be repaired by any command."""
    try:
        return stat.S_ISREG(os.lstat(os.path.join(directory, "workbench", "__main__.py")).st_mode)
    except (TypeError, ValueError):
        return False
    except OSError as exc:
        return exc.errno not in (errno.ENOENT, errno.ENOTDIR, errno.ELOOP, errno.ENAMETOOLONG)


def _same_directory(one, other):
    try:
        return os.path.realpath(one) == os.path.realpath(other)
    except (OSError, TypeError, ValueError):
        return one == other


def install_wrapper(guarded, distribution, moves=False):
    """Write ``bin/wb`` where the rule allows it; return warnings and notes, never raise.

    The launcher is written when it is missing, when its text is no known form (damaged), when the directory it names
    holds no workbench (dead), or when it already names `distribution`. One that names another workbench directory is
    moved to `distribution` only when `moves` is true, which only the commands that set up a project pass, after they
    succeed; otherwise it is left as it is and a warning names both directories.

    The name `wb` is kept as the specs state it. When the wrapper is written and another command named `wb` is found on
    ``PATH`` that is not this wrapper, a warning names it. The check is not repeated on every command, which would be
    noise for a command an agent runs often. Nothing is put on ``PATH``.
    """
    warnings = []
    wrapper = os.path.join(guarded.root, "bin", WRAPPER_NAME)
    wrote = False
    try:
        wanted = wrapper_text(distribution).encode("utf-8")
        found = guarded.kind("bin/" + WRAPPER_NAME)
        if found not in (None, "file"):
            raise LaunchError("bin/%s is not a regular file (%s)" % (WRAPPER_NAME, found))
        current = None if found is None else guarded.read("bin/" + WRAPPER_NAME)
        named = None if current is None else named_directory(current)
        # Each is judged once, so a link that changes between two looks cannot give two answers.
        live = named is not None and holds_workbench(named)
        same = named is not None and _same_directory(named, distribution)
        if live and same and not moves and named != distribution:
            # The same live directory through another spelling, such as a link: an ordinary command keeps the spelling
            # already written, so that repointing a link later cannot move the launcher without a command that sets up
            # a project. A setup command writes its own spelling, so it can replace a link spelling.
            wanted = wrapper_text(named).encode("utf-8")
        if current != wanted:
            elsewhere = live and not same
            if elsewhere and not moves:
                return [ELSEWHERE + "%s, and this command ran from %s; it was left as it "
                        "is, and install, adopt, upgrade, attach or rerender run from %s moves it there"
                        % (display.ascii_text(named), display.ascii_text(distribution),
                           display.ascii_text(distribution))]
            safefs.write_tree(guarded.root, {"bin/" + WRAPPER_NAME: wanted},
                              executable={"bin/" + WRAPPER_NAME})
            wrote = True
            if elsewhere:
                warnings.append(MOVED + "%s and now names %s"
                                % (display.ascii_text(named), display.ascii_text(distribution)))
    except (LaunchError, safefs.SafeFsError) as exc:
        warnings.append("the `wb` launcher was not written: %s" % display.clean(str(exc)))
    other = find_command(WRAPPER_NAME) if wrote else None
    if other:
        try:
            same = os.path.samefile(other, wrapper)
        except OSError:
            same = False
        if not same:
            warnings.append("another command named `wb` is on your PATH at %s; the workbench "
                            "launcher is %s" % (display.ascii_text(other), display.ascii_text(wrapper)))
    return warnings
