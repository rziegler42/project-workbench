"""The status-line advisor, ``safe-git advise`` (plan ``2026-12-22-module-hook-rendering``, increment F; completion
criterion 5): it reads the session data Claude Code gives a status line on standard input, and prints the ``/compact`` line
only when the context is above 60% and the working tree is clean. It always exits 0, prints plain text that is never a JSON
value, and starts no program that the repository's configuration names."""

import io
import json
import os
import tempfile
import time
import unittest
import unittest.mock

from tests import support_helpers

import support_git
from support_git import git, needs_git

H = support_helpers.load("safe-git")
STANDARD = "/usr/bin" + os.pathsep + "/bin" + os.pathsep + "/usr/local/bin" + os.pathsep + "/opt/homebrew/bin"


def session(percent, **more):
    """A status-line input shaped as Claude Code's (``statusline.md``, retrieved 2026-12-22), with the context used."""
    document = {"session_id": "s", "transcript_path": "/t.jsonl", "cwd": "/p", "model": {"id": "m", "display_name": "M"},
                "workspace": {"current_dir": "/p", "project_dir": "/p"}, "version": "2.1.400",
                "context_window": {"used_percentage": percent, "context_window_size": 200000,
                                   "total_input_tokens": 1000}}
    document.update(more)
    return json.dumps(document).encode()


def not_json(text):
    try:
        json.loads(text)
    except ValueError:
        return True
    return False


@needs_git
class Advise(support_git.Repo):

    def setUp(self):
        support_git.Repo.setUp(self)
        home = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, home)
        patcher = unittest.mock.patch.dict(os.environ, {"PATH": STANDARD, "HOME": home, "XDG_CONFIG_HOME": home})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.marker = os.path.join(self.scratch, "ran")

    def advise(self, data, cwd=None):
        out, err = io.StringIO(), io.StringIO()
        started = time.monotonic()
        code = H.command_advise([], cwd or self.repo, out, err, stdin=io.BytesIO(data))
        self.elapsed = time.monotonic() - started
        self.assertEqual(0, code)
        self.assertEqual("", err.getvalue())
        text = out.getvalue()
        self.assertTrue(text.endswith("\n") and text.count("\n") == 1, text)
        self.assertTrue(not_json(text), text)
        self.assertTrue(all(" " <= c <= "~" for c in text.rstrip("\n")), text)
        return text.rstrip("\n")

    def recorder(self, name):
        """A program that leaves a marker when it runs."""
        path = os.path.join(self.outside, name)
        with open(path, "w") as handle:
            handle.write("#!/bin/sh\ntouch '%s'\ncat\n" % self.marker)
        os.chmod(path, 0o755)
        return path

    def test_above_60_with_a_clean_tree_prints_the_compact_line(self):
        line = self.advise(session(72.4))
        self.assertIn("/compact", line)
        self.assertTrue(line.startswith("context 72%"), line)

    def test_at_or_below_60_prints_no_compact_line(self):
        for percent in (0, 12.5, 60):
            with self.subTest(percent=percent):
                line = self.advise(session(percent))
                self.assertNotIn("/compact", line)
                self.assertEqual("context %d%%" % int(percent), line)

    def test_a_changed_or_untracked_file_prints_no_compact_line(self):
        self.write("a.txt", "two\n")
        self.assertNotIn("/compact", self.advise(session(80)))
        git(self.repo, "checkout", "--", "a.txt")
        self.assertIn("/compact", self.advise(session(80)))
        self.write("new.txt", "x\n")
        self.assertNotIn("/compact", self.advise(session(80)))
        self.assertIn("uncommitted", self.advise(session(80)))

    def test_input_it_cannot_read_prints_a_short_line(self):
        for data in (b"", b"not json", b"[]", b"{}", json.dumps({"context_window": None}).encode(),
                     session(None), session("70"), session(True), session(float("nan")).replace(b"NaN", b"1e999"),
                     session(-1), b"{" * 100000, b"\xff\xfe"):
            with self.subTest(data=data[:40]):
                line = self.advise(data)
                self.assertNotIn("/compact", line)
                self.assertEqual("context: not known yet", line)

    def test_input_past_its_bound_is_not_read(self):
        data = session(80, padding="x" * (H.ADVISE_INPUT + 10))
        self.assertEqual("context: not known yet", self.advise(data))

    def test_a_failing_git_prints_a_short_line(self):
        path = os.path.join(self.outside, "git")
        with open(path, "w") as handle:
            handle.write("#!/bin/sh\nexit 1\n")
        os.chmod(path, 0o755)
        with unittest.mock.patch.dict(os.environ, {"PATH": self.outside + os.pathsep + STANDARD}):
            line = self.advise(session(80))
        self.assertEqual("context 80% - tree not checked", line)

    def test_a_git_that_does_not_finish_prints_a_short_line_in_time(self):
        path = os.path.join(self.outside, "git")
        with open(path, "w") as handle:
            handle.write("#!/bin/sh\nexec sleep 30\n")
        os.chmod(path, 0o755)
        with unittest.mock.patch.dict(os.environ, {"PATH": self.outside + os.pathsep + STANDARD}), \
                unittest.mock.patch.object(H, "ADVISE_TIMEOUT", 1):
            line = self.advise(session(80))
        self.assertEqual("context 80% - tree not checked", line)
        self.assertLess(self.elapsed, 10)
        self.assertEqual(H.GIT_TIMEOUT, 120, "the advisor's bound does not stay set for other commands")

    def test_outside_a_repository_prints_a_short_line(self):
        self.assertEqual("context 80% - tree not checked", self.advise(session(80), cwd=self.outside))

    def test_the_file_system_monitor_does_not_run(self):
        self.config("core.fsmonitor", self.recorder("monitor"))
        self.write("a.txt", "one\n")   # the same bytes, a new time: git looks at the file again
        line = self.advise(session(80))
        self.assertFalse(os.path.exists(self.marker), "the file system monitor ran")
        self.assertIn("/compact", line)

    def test_a_clean_filter_does_not_run(self):
        self.config("filter.rec.clean", self.recorder("clean"))
        self.write(".gitattributes", "*.txt filter=rec\n")
        git(self.repo, "add", ".gitattributes")
        git(self.repo, "commit", "-q", "-m", "attributes")
        self.write("a.txt", "one\n")
        if os.path.exists(self.marker):
            os.remove(self.marker)   # the setup's own git ran it; the advisor must not
        line = self.advise(session(80))
        self.assertFalse(os.path.exists(self.marker), "the clean filter ran")
        self.assertEqual("context 80% - tree not checked", line)

    def test_a_submodule_is_not_entered(self):
        inner = os.path.join(self.scratch, "inner")
        os.mkdir(inner)
        git(inner, "init", "-q")
        with open(os.path.join(inner, "b.txt"), "w") as handle:
            handle.write("b\n")
        git(inner, "add", "b.txt")
        git(inner, "commit", "-q", "-m", "inner")
        commit = git(inner, "rev-parse", "HEAD").stdout.strip()
        git(self.repo, "update-index", "--add", "--cacheinfo", "160000,%s,sub" % commit)
        git(self.repo, "commit", "-q", "-m", "submodule")
        os.rename(inner, os.path.join(self.repo, "sub"))
        sub = os.path.join(self.repo, "sub")
        git(sub, "config", "core.fsmonitor", self.recorder("inner-monitor"))
        # A recorder that a git entering the submodule would run: a clean filter on a file whose time changed, so that git
        # must read it again. The file system monitor alone may never be asked for.
        git(sub, "config", "filter.rec.clean", self.recorder("inner-clean"))
        with open(os.path.join(sub, ".gitattributes"), "w") as handle:
            handle.write("*.txt filter=rec\n")
        git(sub, "add", ".gitattributes")
        git(sub, "commit", "-q", "-m", "attributes")
        with open(os.path.join(sub, "b.txt"), "w") as handle:
            handle.write("b\n")
        if os.path.exists(self.marker):
            os.remove(self.marker)   # the setup's own git ran it; the advisor must not
        line = self.advise(session(80))
        self.assertFalse(os.path.exists(self.marker), "the submodule's configuration ran a program")
        self.assertEqual("context 80% - tree not checked", line)

    def test_a_hook_does_not_stop_the_advice(self):
        hook = os.path.join(self.repo, ".git", "hooks", "pre-commit")
        with open(hook, "w") as handle:
            handle.write("#!/bin/sh\ntouch '%s'\n" % self.marker)
        os.chmod(hook, 0o755)
        self.assertIn("/compact", self.advise(session(80)))
        self.assertFalse(os.path.exists(self.marker))

    def test_the_status_runs_in_the_one_shape_and_environment(self):
        directory = self.recording_git()
        with unittest.mock.patch.dict(os.environ, {"PATH": directory + os.pathsep + STANDARD}):
            self.advise(session(80))
        statuses = [(args, env) for args, env in self.runs() if args[:1] == ["status"]]
        self.assertEqual(1, len(statuses), self.runs())
        args, env = statuses[0]
        self.assertEqual(["status", "--porcelain=v1", "-z", "--untracked-files=all"], args)
        self.assertEqual("0", env.get("GIT_OPTIONAL_LOCKS"))
        self.assertEqual("false", env.get("GIT_CONFIG_VALUE_0"))

    def test_a_filter_your_own_configuration_defines_stops_the_check(self):
        """Security review L1, the owner's choice of 2026-12-22: a filter from any scope, the owner's global one included."""
        with open(os.path.join(os.environ["HOME"], ".gitconfig"), "w") as handle:
            handle.write("[filter \"lfs\"]\n\tclean = %s\n" % self.recorder("lfs-clean"))
        self.assertEqual("context 80% - tree not checked", self.advise(session(80)))
        self.write(".gitattributes", "*.txt filter=lfs\n")
        self.assertEqual("context 80% - tree not checked", self.advise(session(80)))
        self.assertFalse(os.path.exists(self.marker), "the owner's filter ran")

    def test_a_program_the_repository_names_for_a_fetch_stops_the_check(self):
        """Security review L2: only hooks, a hooks path and the file system monitor, which status does not start here, let
        it go on."""
        self.config("core.sshCommand", self.recorder("ssh"))
        self.assertEqual("context 80% - tree not checked", self.advise(session(80)))
        git(self.repo, "config", "--unset", "core.sshCommand")
        self.config("core.hooksPath", self.outside)
        self.assertIn("/compact", self.advise(session(80)))

    def test_the_advice_follows_the_percentage_it_shows(self):
        self.assertEqual("context 60%", self.advise(session(60.0000001)))
        self.assertIn("/compact", self.advise(session(61)))

    def test_a_number_too_large_for_a_float_is_not_known(self):
        data = b'{"context_window": {"used_percentage": 1' + b"0" * 400 + b".5}}"
        self.assertEqual("context: not known yet", H.advise_line(data, self.repo))

    def test_a_cancelled_run_leaves_no_git_behind(self):
        """Security review M1: Claude Code cancels a status line still running; a git blocked on a FIFO must not outlive
        it."""
        import signal
        import subprocess
        import sys
        exclude = os.path.join(self.repo, ".git", "info", "exclude")
        if os.path.exists(exclude):
            os.remove(exclude)
        os.mkfifo(exclude)
        pids = os.path.join(self.scratch, "pids")
        wrapper = os.path.join(self.outside, "git")
        with open(wrapper, "w") as handle:
            handle.write("#!/bin/sh\necho $$ >> '%s'\nexec '%s' \"$@\"\n" % (pids, support_git.REAL_GIT))
        os.chmod(wrapper, 0o755)
        here = os.path.dirname(os.path.abspath(__file__))
        root = os.path.abspath(os.path.join(here, "..", "..", "..", ".."))
        code = ("import io, sys; sys.path[:0] = [%r, %r]; from tests import support_helpers; "
                "H = support_helpers.load('safe-git'); "
                "sys.exit(H.command_advise([], %r, sys.stdout, sys.stderr))" % (root, here, self.repo))
        env = dict(os.environ, PATH=self.outside + os.pathsep + STANDARD)
        child = subprocess.Popen([sys.executable, "-B", "-c", code], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, env=env)
        child.stdin.write(session(80))
        child.stdin.close()
        deadline = time.monotonic() + 10
        status_pid = None
        while time.monotonic() < deadline and status_pid is None:
            time.sleep(0.1)
            if os.path.exists(pids):
                with open(pids) as handle:
                    found = [int(line) for line in handle if line.strip()]
                for pid in found:
                    try:
                        with open("/proc/%d/cmdline" % pid, "rb") as handle:
                            if b"status" in handle.read():
                                status_pid = pid
                    except OSError:
                        out = subprocess.run(["ps", "-o", "command=", "-p", str(pid)], capture_output=True, text=True)
                        if "status" in out.stdout:
                            status_pid = pid
        self.assertIsNotNone(status_pid, "git status never started")
        child.send_signal(signal.SIGTERM)
        child.wait(timeout=10)
        child.stdout.close()
        child.stderr.close()
        time.sleep(0.5)
        alive = True
        for _ in range(20):
            try:
                os.kill(status_pid, 0)
            except ProcessLookupError:
                alive = False
                break
            time.sleep(0.1)
        if alive:
            os.kill(status_pid, signal.SIGKILL)
        self.assertFalse(alive, "git status outlived the cancelled advisor")

    def test_a_signal_after_the_run_raises_nothing(self):
        """Second security look N1: a signal that lands while the handlers are put back must not escape as a traceback, so
        the handler the run installed does nothing once the run is over."""
        import signal
        seen = {}

        def capture(data, cwd):
            seen["handler"] = signal.getsignal(signal.SIGHUP)
            return "context 1%"

        with unittest.mock.patch.object(H, "advise_line", capture):
            self.assertEqual("context 1%", self.advise(session(1)))
        self.assertTrue(callable(seen["handler"]))
        self.assertIsNone(seen["handler"](signal.SIGHUP, None))

    def test_the_handler_raises_at_most_once(self):
        """Third security look A: only the first signal raises, so one that lands later, while the run handles the first or
        before it marks itself over, cannot escape; the run prints its line, exits 0 and puts back the timeout and the
        handlers."""
        import signal
        before = {number: signal.getsignal(number) for number in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT)}
        seen = {}

        def capture(data, cwd):
            handler = signal.getsignal(signal.SIGTERM)
            try:
                handler(signal.SIGTERM, None)
            except H._Cancelled:
                seen["first"] = True
            seen["second"] = handler(signal.SIGHUP, None)
            return "context 1%"

        with unittest.mock.patch.object(H, "advise_line", capture):
            self.assertEqual("context 1%", self.advise(session(1)))
        self.assertEqual({"first": True, "second": None}, seen)
        self.assertEqual(120, H.GIT_TIMEOUT)
        self.assertEqual(before, {number: signal.getsignal(number) for number in before})

    def test_a_cancel_during_the_install_puts_every_handler_back(self):
        """Fifth security look C: a signal that lands just after the first handler is installed, before the next, still
        leaves every original handler in place."""
        import signal
        numbers = (signal.SIGTERM, signal.SIGHUP, signal.SIGINT)
        before = {number: signal.getsignal(number) for number in numbers}
        real, fired = signal.signal, []

        def installing(number, handler):
            previous = real(number, handler)
            if getattr(handler, "__name__", "") == "cancel" and not fired:
                fired.append(number)
                handler(number, None)   # the cancel lands right after the first install returns
            return previous

        with unittest.mock.patch.object(signal, "signal", installing):
            self.assertEqual("context: not known yet", self.advise(session(1)))
        self.assertEqual(1, len(fired))
        self.assertEqual(before, {number: signal.getsignal(number) for number in numbers})
        self.assertEqual(120, H.GIT_TIMEOUT)

    def test_a_handler_set_outside_python_is_left_alone(self):
        """Fifth security look: a signal whose handler Python cannot name (getsignal gives None) is neither taken over
        nor put back."""
        import signal
        real_get, real_set, touched = signal.getsignal, signal.signal, []

        def getting(number):
            return None if number == signal.SIGHUP else real_get(number)

        def setting(number, handler):
            touched.append(number)
            return real_set(number, handler)

        with unittest.mock.patch.object(signal, "getsignal", getting), \
                unittest.mock.patch.object(signal, "signal", setting):
            self.assertEqual("context 1%", self.advise(session(1)))
        self.assertNotIn(signal.SIGHUP, touched)
        self.assertIn(signal.SIGTERM, touched)

    def test_a_configuration_listing_past_its_bound_stops_the_check(self):
        """Second security look N3: the listing of every scope is read up to a bound; a longer one checks nothing."""
        with unittest.mock.patch.object(H, "ADVISE_CONFIG_LIMIT", 16):
            self.assertEqual("context 80% - tree not checked", self.advise(session(80)))
        self.assertIn("/compact", self.advise(session(80)))

    def test_main_runs_it_and_exits_zero_on_any_error(self):
        out, err = io.StringIO(), io.StringIO()
        with unittest.mock.patch.object(H, "advise_line", side_effect=RuntimeError("boom")):
            code = H.command_advise([], self.repo, out, err, stdin=io.BytesIO(session(80)))
        self.assertEqual((0, "context: not known yet\n", ""), (code, out.getvalue(), err.getvalue()))
        self.assertIn("advise", H.COMMANDS)


if __name__ == "__main__":
    unittest.main()
