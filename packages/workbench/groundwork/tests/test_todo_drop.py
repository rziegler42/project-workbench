"""The ``todo`` helper of ``groundwork``: ``drop`` and the drop log.

Plan ``2026-11-11-todo-list``, Increment C (``docs/specs/todo-list.md``). The helper is loaded by its path and run in process on a
synthetic project with a fixed date. The drop log is the file ``dropped.log`` in the list's folder."""

import datetime
import errno
import io
import json
import os
import stat
import threading
import unittest
import unittest.mock

from tests import support_docs, support_helpers

todo = support_helpers.load("todo")

FOLDER = ".workbench/local/todo"
TODAY = datetime.date(2026, 11, 11)
STAGED_DAY = datetime.date(2026, 12, 1)   # the day of a log line for a hidden file of the tests
ADVICE = "a hidden file whose title is in dropped.log was dropped; move any other back to <id>.md"
GITHUB = "gh" + "p_" + "A" * 36


def slurp(path):
    with open(path, "rb") as handle:
        return handle.read()


def header(title, added, **more):
    lines = ["title: " + title, "added: " + added]
    lines += ["%s: %s" % (key, value) for key, value in more.items()]
    return "\n".join(lines) + "\n\n"


class Base(support_docs.Base):
    def setUp(self):
        super().setUp()
        os.mkdir(os.path.join(self.root, ".git"))
        os.mkdir(os.path.join(self.root, ".workbench"))
        self.put(".workbench/manifest.json", json.dumps({"seed": "seed-one"}))
        patcher = unittest.mock.patch.object(todo, "today", lambda: TODAY)
        patcher.start()
        self.addCleanup(patcher.stop)

    def call(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        code = todo.main(list(argv), io.StringIO(""), out, err, self.root, False)
        return code, out.getvalue(), err.getvalue()

    def path(self, name=""):
        return os.path.join(self.root, *FOLDER.split("/"), *([name] if name else []))

    def item(self, identifier, title, added="2026-11-01", body="", **more):
        self.put("%s/%s.md" % (FOLDER, identifier), header(title, added, **more) + body)

    def files(self):
        return sorted(os.listdir(self.path())) if os.path.isdir(self.path()) else []

    def log(self):
        with open(self.path("dropped.log"), encoding="utf-8") as handle:
            return handle.read()

    def refused(self, *argv):
        code, out, err = self.call(*argv)
        self.assertEqual((1, ""), (code, out), err)
        self.assertTrue(err.startswith("refused: "), err)
        return err


class Drop(Base):
    def test_the_file_is_removed_the_item_is_printed_in_full_and_one_line_is_logged(self):
        self.item("a", "Rename the thing", body="Line one\nLine two", source="docs/plans/x.md#C", step="Open it", size="quick", owner="yes")
        self.item("b", "Another")
        code, out, err = self.call("drop", "a")
        self.assertEqual((0, ""), (code, err))
        self.assertEqual("dropped: a\ntitle: Rename the thing\nadded: 2026-11-01 (10 days ago)\nsource: docs/plans/x.md#C\nstep: Open it\n"
                         "size: quick\nowner: yes\n\nLine one\nLine two\n", out)
        self.assertEqual(["b.md", "dropped.log"], self.files())
        self.assertEqual("2026-11-11\ta\tRename the thing\n", self.log())

    def test_the_item_no_longer_appears_and_no_other_item_changes(self):
        self.item("a", "First")
        self.item("b", "Second")
        before = (slurp(self.path("b.md")), os.stat(self.path("b.md")).st_mtime_ns)
        self.call("drop", "a")
        self.assertEqual("  10d  -        Second  [b]\n", self.call("list")[1])
        self.assertEqual(before, (slurp(self.path("b.md")), os.stat(self.path("b.md")).st_mtime_ns))

    def test_two_drops_append_two_lines_and_the_log_is_private(self):
        self.item("a", "First")
        self.item("b", "Second")
        self.call("drop", "a")
        self.call("drop", "b")
        self.assertEqual("2026-11-11\ta\tFirst\n2026-11-11\tb\tSecond\n", self.log())
        self.assertEqual(0o600, stat.S_IMODE(os.stat(self.path("dropped.log")).st_mode))

    def test_an_id_may_be_used_again_after_its_item_is_dropped(self):
        self.assertEqual("added: same-title\n", self.call("add", "--title", "Same title")[1])
        self.call("drop", "same-title")
        self.assertEqual("added: same-title\n", self.call("add", "--title", "Same title")[1])

    def test_a_missing_item_is_refused_and_no_log_is_made(self):
        self.item("a", "Something")
        self.assertIn("there is no item nope", self.refused("drop", "nope"))
        self.assertEqual(["a.md"], self.files())

    def test_no_folder_is_a_missing_item_and_nothing_is_made(self):
        self.assertIn("there is no item a", self.refused("drop", "a"))
        self.assertFalse(os.path.exists(os.path.join(self.root, ".workbench", "local")))

    def test_the_name_may_be_given_with_its_suffix(self):
        self.item("a", "Something")
        self.assertEqual(0, self.call("drop", "a.md")[0])
        self.assertEqual(["dropped.log"], self.files())

    def test_wrong_forms_are_usage_errors(self):
        for argv in (["drop"], ["drop", "a", "b"]):
            code, out, err = self.call(*argv)
            self.assertEqual((2, ""), (code, out))
            self.assertIn("usage: todo", err)


class Names(Base):
    def test_an_argument_that_leaves_the_folder_or_names_a_hidden_file_is_refused(self):
        self.put(".workbench/local/secret.md", header("Outside the list", "2026-11-01"))
        self.item("a", "Kept")
        self.put("%s/.tmp-abc" % FOLDER, "temporary")
        for argument in ("../secret", "../../local/secret", "/etc/passwd", ".tmp-abc", "", "a\0b", "x" * 300):
            with self.subTest(argument=argument[:20]):
                self.assertIn("there is no item", self.refused("drop", argument))
        self.assertTrue(os.path.exists(os.path.join(self.root, ".workbench", "local", "secret.md")))
        self.assertEqual([".tmp-abc", "a.md"], self.files())

    def test_a_credential_shaped_argument_is_not_echoed_in_a_refusal(self):
        err = self.refused("drop", GITHUB)
        self.assertNotIn(GITHUB, err)
        self.assertIn("there is no item (name not shown)", err)
        self.assertNotIn("A" * 20, self.refused("drop", GITHUB + ".md"))

    def test_the_argument_in_a_refusal_is_printed_safely(self):
        self.assertNotIn("\x1b", self.refused("drop", "bad\x1b[31m"))

    def test_the_log_cannot_be_dropped_and_is_not_an_item(self):
        self.item("a", "Kept")
        self.call("drop", "a")
        for argument in ("dropped.log", "dropped", "dropped.log.md"):
            self.assertIn("there is no item", self.refused("drop", argument))
        self.assertEqual(["dropped.log"], self.files())
        self.assertEqual((0, "the list is empty\n", ""), self.call("list"))
        self.assertIn("there is no item", self.refused("show", "dropped"))

    def test_the_log_is_never_listed_even_beside_items_and_unreadable_files(self):
        self.item("a", "Kept")
        self.put("%s/dropped.log" % FOLDER, "2026-11-01\tx\tTitle\n")
        self.put("%s/broken.md" % FOLDER, "nonsense")
        self.assertEqual("  10d  -        Kept  [a]\nunreadable: broken.md\n", self.call("list")[1])

    def test_add_cannot_make_an_id_that_names_the_log(self):
        self.assertEqual("added: dropped-log\n", self.call("add", "--title", "dropped.log")[1])
        self.assertEqual("added: dropped\n", self.call("add", "--title", "dropped")[1])
        self.assertEqual(["dropped-log.md", "dropped.md"], self.files())


class Unreadable(Base):
    def test_a_file_that_is_not_an_item_is_dropped_by_its_name_and_never_printed(self):
        self.put("%s/broken.md" % FOLDER, "title: T\nsecret words")
        code, out, err = self.call("drop", "broken")
        self.assertEqual((0, "dropped: broken (not an item; its text is not shown)\n", ""), (code, out, err))
        self.assertEqual(["dropped.log"], self.files())
        self.assertEqual("2026-11-11\tbroken\t(not an item)\n", self.log())

    def test_a_file_whose_name_does_not_print_safely_is_dropped_only_by_its_exact_name(self):
        self.item("weird\x1b[2J", "Hidden title")
        code, out, err = self.call("drop", "weird\x1b[2J.md")
        self.assertEqual((0, ""), (code, err))
        self.assertNotIn("\x1b", out)
        self.assertNotIn("Hidden title", out)
        self.assertEqual("dropped: (name not shown) (not an item; its text is not shown)\n", out)
        self.assertEqual(["dropped.log"], self.files())
        self.assertNotIn("\x1b", self.log())
        self.assertEqual("2026-11-11\t(name not shown)\t(not an item)\n", self.log())

    def test_a_file_named_like_a_credential_is_dropped_without_echoing_the_name(self):
        self.put("%s/%s.md" % (FOLDER, GITHUB), "nonsense")
        code, out, err = self.call("drop", GITHUB + ".md")
        self.assertEqual((0, ""), (code, err))
        self.assertNotIn(GITHUB, out)
        self.assertNotIn(GITHUB, self.log())
        self.assertEqual(["dropped.log"], self.files())

    def test_a_directory_is_refused_and_stays(self):
        os.makedirs(self.path("dir.md"))
        self.assertIn("is a directory", self.refused("drop", "dir"))
        self.assertEqual(["dir.md"], self.files())

    def test_a_link_is_removed_and_its_target_is_not_touched(self):
        outside = os.path.join(self.outside, "o.md")
        with open(outside, "w", encoding="utf-8") as handle:
            handle.write(header("Outside secret", "2026-11-01"))
        os.makedirs(self.path())
        os.symlink(outside, self.path("o.md"))
        code, out, err = self.call("drop", "o")
        self.assertEqual((0, ""), (code, err))
        self.assertNotIn("Outside secret", out)
        self.assertTrue(os.path.exists(outside))
        self.assertEqual(["dropped.log"], self.files())

    def test_a_file_with_two_links_loses_this_name_only(self):
        self.item("a", "Twice")
        os.link(self.path("a.md"), self.path("b.md"))
        code, out, err = self.call("drop", "a")
        self.assertEqual((0, ""), (code, err))
        self.assertIn("not an item", out)
        self.assertEqual(["b.md", "dropped.log"], self.files())


class Credentials(Base):
    def test_a_field_with_a_credential_shape_is_not_printed_or_logged_and_the_file_is_removed(self):
        self.item("a", "Rotate " + GITHUB, body="the password: hunter2hunter2", source="docs/plans/x.md#C")
        code, out, err = self.call("drop", "a")
        self.assertEqual((0, ""), (code, err))
        for text in (out, self.log()):
            self.assertNotIn(GITHUB, text)
            self.assertNotIn("hunter2", text)
        self.assertIn("[title not shown: credential-shaped text (github-token)]", out)
        self.assertIn("[body not shown: credential-shaped text (assigned-secret)]", out)
        self.assertIn("source: docs/plans/x.md#C\n", out)
        self.assertEqual(["dropped.log"], self.files())
        self.assertIn("[title not shown", self.log())


class TheLog(Base):
    def test_a_log_at_its_bound_refuses_the_drop_and_keeps_the_item(self):
        self.item("a", "First")
        self.item("b", "Second")
        with unittest.mock.patch.object(todo, "MAX_LOG", 30):
            self.assertEqual(0, self.call("drop", "a")[0])   # the first line is 19 bytes, the second would make 39
            self.assertIn("trim it by hand", self.refused("drop", "b"))
        self.assertEqual(["b.md", "dropped.log"], self.files())
        self.assertEqual(19, os.path.getsize(self.path("dropped.log")))

    def test_the_bound_is_a_sensible_size(self):
        self.assertGreaterEqual(todo.MAX_LOG, 65536)
        self.assertLessEqual(todo.MAX_LOG, 1048576)

    def test_a_link_at_the_logs_place_is_refused_and_nothing_is_dropped_or_written(self):
        self.item("a", "Kept")
        target = os.path.join(self.outside, "elsewhere.log")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write("before\n")
        os.symlink(target, self.path("dropped.log"))
        self.assertIn("nothing was dropped", self.refused("drop", "a"))
        self.assertEqual(b"before\n", slurp(target))
        self.assertIn("a.md", self.files())

    def test_a_log_with_two_links_is_refused(self):
        self.item("a", "Kept")
        self.put("%s/dropped.log" % FOLDER, "x\n")
        os.link(self.path("dropped.log"), os.path.join(self.outside, "copy.log"))
        self.assertIn("nothing was dropped", self.refused("drop", "a"))
        self.assertIn("a.md", self.files())

    def log_opens_failing(self, times, error=errno.ENOENT):
        """``os.open`` that fails with `error` for the first `times` opens of the drop log, as macOS answers a create that
        another drop is making at the same moment; it counts the opens of the log in ``self.log_opens``."""
        real = os.open
        self.log_opens = 0

        def opening(path, *args, **kwargs):
            if path == todo.LOG:
                self.log_opens += 1
                if self.log_opens <= times:
                    raise OSError(error, os.strerror(error))
            return real(path, *args, **kwargs)
        return unittest.mock.patch.object(todo.os, "open", opening)

    def test_a_create_of_the_log_that_macos_answers_with_no_such_file_is_tried_again(self):
        self.item("a", "Gone")
        with unittest.mock.patch.object(todo, "CREATE_PAUSE", 0), self.log_opens_failing(2):
            self.assertEqual(0, self.call("drop", "a")[0])
        self.assertEqual(3, self.log_opens)
        self.assertEqual(["dropped.log"], self.files())
        self.assertIn("\ta\tGone\n", slurp(self.path("dropped.log")).decode("utf-8"))

    def test_the_tries_are_bounded_and_the_last_failure_refuses_the_drop(self):
        self.item("a", "Kept")
        with unittest.mock.patch.object(todo, "CREATE_PAUSE", 0), self.log_opens_failing(1000):
            self.assertIn("nothing was dropped", self.refused("drop", "a"))
        self.assertEqual(todo.CREATE_TRIES, self.log_opens)
        self.assertEqual(["a.md"], self.files())

    def test_any_other_failure_to_open_the_log_is_not_tried_again(self):
        self.item("a", "Kept")
        with unittest.mock.patch.object(todo, "CREATE_PAUSE", 0), self.log_opens_failing(1, errno.ELOOP):
            self.assertIn("nothing was dropped", self.refused("drop", "a"))
        self.assertEqual(1, self.log_opens)
        self.assertEqual(["a.md"], self.files())

    def test_a_log_that_is_not_a_file_is_refused(self):
        self.item("a", "Kept")
        os.mkfifo(self.path("dropped.log"))
        self.assertIn("nothing was dropped", self.refused("drop", "a"))
        self.assertIn("a.md", self.files())

    def test_a_log_that_cannot_be_written_after_the_removal_is_reported_and_the_item_is_still_printed(self):
        self.item("a", "Printed anyway")
        with unittest.mock.patch.object(todo.os, "write", side_effect=OSError(28, "No space left on device")):
            code, out, err = self.call("drop", "a")
        self.assertEqual(0, code)
        self.assertIn("title: Printed anyway", out)
        self.assertIn("the drop log could not be written (No space left on device)", err)
        self.assertEqual(["dropped.log"], self.files())

    def test_a_short_write_to_the_log_is_reported(self):
        self.item("a", "Printed anyway")
        with unittest.mock.patch.object(todo.os, "write", return_value=3):
            code, out, err = self.call("drop", "a")
        self.assertEqual(0, code)
        self.assertIn("title: Printed anyway", out)
        self.assertIn("the drop log could not be written (a short write)", err)

    def test_two_drops_at_once_leave_two_whole_lines(self):
        for number in range(20):
            self.item("i%02d" % number, "Item %02d" % number)
        threads = [threading.Thread(target=self.call, args=("drop", "i%02d" % number)) for number in range(20)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        lines = self.log().split("\n")
        self.assertEqual("", lines.pop())
        self.assertEqual(sorted("2026-11-11\ti%02d\tItem %02d" % (number, number) for number in range(20)), sorted(lines))
        self.assertEqual(["dropped.log"], self.files())


class ClosedOutput(io.StringIO):
    def write(self, text):
        raise BrokenPipeError(32, "Broken pipe")


class AsciiOutput(io.StringIO):
    def write(self, text):
        text.encode("ascii")
        return super().write(text)


class Output(Base):
    def call_with(self, out, *argv):
        err = io.StringIO()
        code = todo.main(list(argv), io.StringIO(""), out, err, self.root, False)
        return code, err.getvalue()

    def test_an_output_that_cannot_be_written_after_the_removal_is_reported_and_the_drop_stands(self):
        self.item("a", "Gone anyway")
        code, err = self.call_with(ClosedOutput(), "drop", "a")
        self.assertEqual(0, code)
        self.assertIn("the item is removed, but its text could not be written to the output", err)
        self.assertEqual(["dropped.log"], self.files())
        self.assertEqual("2026-11-11\ta\tGone anyway\n", self.log())

    def test_an_output_that_cannot_take_a_character_gets_the_escaped_text(self):
        self.item("a", "Café ☃")
        out = AsciiOutput()
        code, err = self.call_with(out, "drop", "a")
        self.assertEqual((0, ""), (code, err))
        self.assertTrue(out.getvalue().isascii())
        self.assertIn("dropped: a\ntitle: Caf", out.getvalue())
        self.assertEqual(["dropped.log"], self.files())

    def test_list_and_show_report_an_output_that_cannot_take_a_character_and_do_not_fail_with_a_traceback(self):
        self.item("a", "Café")
        for argv in (["list"], ["show", "a"]):
            out = AsciiOutput()
            code, err = self.call_with(out, *argv)
            self.assertEqual(1, code)
            self.assertTrue(err.startswith("refused: the output cannot be written in the encoding"), err)
        self.assertEqual(["a.md"], self.files())


class Batch(Base):
    """A batch drop: ``drop --preview <id>...`` prints the set and a digest; ``drop <id>... --digest <digest>`` drops exactly that set
    (plan ``2026-12-21-todo-triage``, increment C)."""

    def preview(self, *identifiers):
        code, out, err = self.call("drop", "--preview", *identifiers)
        self.assertEqual((0, ""), (code, err), out)
        last = out.rstrip("\n").split("\n")[-1]
        self.assertRegex(last, r"\Adigest: [0-9a-f]{32}\Z")
        return out, last[len("digest: "):]

    def test_the_preview_prints_each_item_as_show_does_and_a_digest_and_changes_nothing(self):
        self.item("b", "Second", body="Body\n")
        self.item("a", "First", source="s")
        out, digest = self.preview("b", "a")
        shown = self.call("show", "a")[1] + self.call("show", "b")[1]
        self.assertEqual(shown + "digest: %s\n" % digest, out)
        self.assertEqual(digest, self.preview("a", "b")[1])   # the order given does not matter
        self.assertEqual(["a.md", "b.md"], self.files())

    def test_the_digest_drops_exactly_the_previewed_set(self):
        for name in ("a", "b", "c"):
            self.item(name, "Item " + name)
        _, digest = self.preview("a", "b")
        code, out, err = self.call("drop", "a", "b", "--digest", digest)
        self.assertEqual((0, ""), (code, err))
        self.assertIn("dropped: a\ntitle: Item a\n", out)
        self.assertIn("dropped: b\ntitle: Item b\n", out)
        self.assertEqual(["c.md", "dropped.log"], self.files())
        self.assertEqual("2026-11-11\ta\tItem a\n2026-11-11\tb\tItem b\n", self.log())

    def test_a_changed_item_refuses_the_whole_batch(self):
        self.item("a", "Item a")
        self.item("b", "Item b")
        _, digest = self.preview("a", "b")
        self.item("b", "Item b", body="changed\n")
        self.assertIn("nothing was dropped", self.refused("drop", "a", "b", "--digest", digest))
        self.assertEqual(["a.md", "b.md"], self.files())

    def test_a_different_set_refuses_the_whole_batch(self):
        for name in ("a", "b", "c"):
            self.item(name, "Item " + name)
        _, digest = self.preview("a", "b")
        for argv in (("a", "c"), ("a", "b", "c"), ("a",)):
            with self.subTest(argv=argv):
                self.assertIn("nothing was dropped", self.refused("drop", *argv, "--digest", digest))
        self.assertEqual(["a.md", "b.md", "c.md"], self.files())

    def test_a_log_that_cannot_take_every_line_refuses_the_whole_batch_before_anything_is_removed(self):
        self.item("a", "Item a")
        self.item("b", "Item b")
        _, digest = self.preview("a", "b")
        line = len("2026-11-11\ta\tItem a\n")
        self.put(FOLDER + "/dropped.log", "x" * (todo.MAX_LOG - line - 1))
        self.assertIn("trim it by hand", self.refused("drop", "a", "b", "--digest", digest))
        self.assertEqual(["a.md", "b.md", "dropped.log"], self.files())

    def test_a_missing_or_unreadable_item_refuses_the_preview(self):
        self.item("a", "Item a")
        self.put(FOLDER + "/bad.md", "not an item")
        self.assertIn("nope", self.refused("drop", "--preview", "a", "nope"))
        self.assertIn("bad", self.refused("drop", "--preview", "a", "bad"))
        self.assertEqual(["a.md", "bad.md"], self.files())

    def test_at_most_20_ids_in_a_preview_and_a_batch(self):
        for number in range(21):
            self.item("i%02d" % number, "Item %02d" % number)
        names = ["i%02d" % number for number in range(21)]
        self.assertIn("20", self.refused("drop", "--preview", *names))
        _, digest = self.preview(*names[:20])
        self.assertIn("20", self.refused("drop", *names, "--digest", digest))
        self.assertEqual(0, self.call("drop", *names[:20], "--digest", digest)[0])
        self.assertEqual(["dropped.log", "i20.md"], self.files())

    def test_a_digest_that_is_not_one_and_wrong_forms_are_refused(self):
        self.item("a", "Item a")
        self.item("b", "Item b")
        self.assertIn("digest", self.refused("drop", "a", "b", "--digest", "XYZ"))
        for argv in (["drop", "--preview"], ["drop", "a", "b", "--digest"], ["drop", "a", "b"]):
            with self.subTest(argv=argv):
                code, out, err = self.call(*argv)
                self.assertEqual((2, ""), (code, out))
                self.assertIn("usage: todo", err)
                self.assertIn("--digest", err)
        self.assertEqual(["a.md", "b.md"], self.files())

    def test_one_id_with_its_digest_drops_it(self):
        self.item("a", "Item a")
        _, digest = self.preview("a")
        self.assertEqual(0, self.call("drop", "a", "--digest", digest)[0])
        self.assertEqual(["dropped.log"], self.files())


class AllOrNothing(Base):
    """A batch drop removes every item or none: each item is first moved to a hidden name, checked against its previewed bytes, logged in one
    write, and only then removed (plan ``2026-12-21-todo-triage``, increment C)."""

    preview = Batch.preview

    def three(self):
        for name in ("a", "b", "c"):
            self.item(name, "Item " + name)
        return self.preview("a", "b", "c")[1]

    def at_staging(self, change):
        """Run `change(name)` just before an item file is moved, as another program might."""
        real = os.rename

        def rename(source, target, *args, **kwargs):
            if isinstance(source, str) and source.endswith(".md"):
                change(source)
            return real(source, target, *args, **kwargs)
        return unittest.mock.patch.object(todo.os, "rename", rename)

    def check_nothing_dropped(self, code, out, err, files):
        self.assertEqual(1, code, err)
        self.assertEqual("", out)
        self.assertIn("nothing was dropped", err)
        self.assertEqual(files, self.files())
        self.assertFalse(os.path.exists(self.path("dropped.log")) and self.log())

    def test_an_item_replaced_between_preview_and_drop_keeps_every_item(self):
        digest = self.three()

        def replace(name):
            if name == "c.md":
                self.item("c", "Item c", body="replaced\n")
        with self.at_staging(replace):
            code, out, err = self.call("drop", "a", "b", "c", "--digest", digest)
        self.check_nothing_dropped(code, out, err, ["a.md", "b.md", "c.md", "dropped.log"])
        self.assertIn("replaced", slurp(self.path("c.md")).decode("utf-8"))

    def test_an_item_removed_between_preview_and_drop_keeps_every_other_item(self):
        digest = self.three()

        def remove(name):
            if name == "b.md":
                os.unlink(self.path("b.md"))
        with self.at_staging(remove):
            code, out, err = self.call("drop", "a", "b", "c", "--digest", digest)
        self.check_nothing_dropped(code, out, err, ["a.md", "c.md", "dropped.log"])

    def test_a_log_write_that_fails_keeps_every_item(self):
        digest = self.three()

        def fail(*args):
            raise OSError(5, "Input/output error")
        with unittest.mock.patch.object(todo.os, "write", fail):
            code, out, err = self.call("drop", "a", "b", "c", "--digest", digest)
        self.check_nothing_dropped(code, out, err, ["a.md", "b.md", "c.md", "dropped.log"])

    def short_write(self):
        """A write that puts a real prefix of the bytes into the file, as a full disk might."""
        real = os.write
        return unittest.mock.patch.object(todo.os, "write", lambda descriptor, data: real(descriptor, data[:len(data) - 5]))

    def test_a_short_log_write_keeps_every_item_and_the_log_as_it_was(self):
        self.put("%s/dropped.log" % FOLDER, "2026-11-01\told\tAn old line\n")
        digest = self.three()
        with self.short_write():
            code, out, err = self.call("drop", "a", "b", "c", "--digest", digest)
        self.assertEqual(1, code, err)
        self.assertIn("nothing was dropped", err)
        self.assertNotIn("may hold lines", err)
        self.assertEqual(["a.md", "b.md", "c.md", "dropped.log"], self.files())
        self.assertEqual("2026-11-01\told\tAn old line\n", self.log())   # the part written is cut away

    def test_a_short_log_write_that_cannot_be_cut_back_says_the_log_may_hold_lines_for_items_kept(self):
        digest = self.three()

        def fail(*args):
            raise OSError(5, "Input/output error")
        with self.short_write(), unittest.mock.patch.object(todo.os, "ftruncate", fail):
            code, out, err = self.call("drop", "a", "b", "c", "--digest", digest)
        self.assertEqual(1, code, err)
        self.assertIn("may hold lines for items that were kept", err)
        self.assertEqual(["a.md", "b.md", "c.md", "dropped.log"], self.files())

    def test_a_name_that_comes_back_just_before_the_put_back_is_never_replaced(self):
        digest = self.three()
        armed, real_link = [], os.link

        def link(source, target, *args, **kwargs):
            if armed and target == "a.md":   # the name comes back just before the put-back
                armed.clear()
                self.item("a", "A new item a")
            return real_link(source, target, *args, **kwargs)

        def stage_change(name):
            if name == "c.md":
                self.item("c", "Item c", body="replaced\n")
                armed.append(True)
        with self.at_staging(stage_change), unittest.mock.patch.object(todo.os, "link", link):
            code, out, err = self.call("drop", "a", "b", "c", "--digest", digest)
        self.assertEqual(1, code, err)
        self.assertIn("A new item a", slurp(self.path("a.md")).decode("utf-8"))   # the new file is kept
        left = [name for name in self.files() if name.startswith(".")]
        self.assertEqual(1, len(left), self.files())
        self.assertIn(left[0], err)
        self.assertIn("Item a", slurp(self.path(left[0])).decode("utf-8"))

    def test_an_interruption_during_staging_puts_every_item_back(self):
        digest = self.three()

        def interrupt(name):
            if name == "c.md":
                raise KeyboardInterrupt()
        with self.at_staging(interrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.call("drop", "a", "b", "c", "--digest", digest)
        self.assertEqual(["a.md", "b.md", "c.md", "dropped.log"], self.files())
        self.assertEqual("", self.log())

    def interrupted_write(self, before=None):
        """``(error output, log)`` of a batch drop interrupted after its write put 10 bytes in the log; `before` runs at the write."""
        digest = self.three()
        real = os.write

        def write(descriptor, data):
            if before:
                before()
            real(descriptor, data[:10])
            raise KeyboardInterrupt()
        out, err = io.StringIO(), io.StringIO()
        with unittest.mock.patch.object(todo.os, "write", write):
            with self.assertRaises(KeyboardInterrupt):
                todo.main(["drop", "a", "b", "c", "--digest", digest], io.StringIO(""), out, err, self.root, False)
        self.assertEqual(["a.md", "b.md", "c.md", "dropped.log"], self.files())   # every item is put back
        return err.getvalue(), self.log()

    def test_an_interruption_during_the_log_write_puts_every_item_back_and_leaves_the_log_uncut(self):
        err, log = self.interrupted_write()
        self.assertEqual("2026-11-11", log)   # what was written is not known, so nothing is cut: a partial line stays
        self.assertIn("may hold lines for items that were kept", err)

    def test_an_interruption_during_the_log_write_keeps_a_line_another_drop_appended(self):
        def other():
            with open(self.path("dropped.log"), "a", encoding="utf-8") as handle:
                handle.write("2026-11-11\tother\tAnother drop\n")
        err, log = self.interrupted_write(other)
        self.assertTrue(log.startswith("2026-11-11\tother\tAnother drop\n"), log)
        self.assertIn("may hold lines for items that were kept", err)

    def hidden_holding(self, text):
        found = [name for name in self.files() if name.startswith(".dropping-") and text in slurp(self.path(name)).decode("utf-8")]
        self.assertEqual(1, len(found), self.files())
        return self.path(found[0])

    def test_a_staged_item_changed_while_a_later_one_is_staged_keeps_every_item(self):
        digest = self.three()

        def change(name):
            if name == "c.md":
                with open(self.hidden_holding("Item a"), "a", encoding="utf-8") as handle:
                    handle.write("changed while staged\n")
        with self.at_staging(change):
            code, out, err = self.call("drop", "a", "b", "c", "--digest", digest)
        self.check_nothing_dropped(code, out, err, ["a.md", "b.md", "c.md", "dropped.log"])
        self.assertIn("changed while staged", slurp(self.path("a.md")).decode("utf-8"))

    def test_a_staged_item_given_a_second_link_keeps_every_item(self):
        digest = self.three()

        def link(name):
            if name == "c.md":
                os.link(self.hidden_holding("Item b"), os.path.join(self.root, "elsewhere"))
        with self.at_staging(link):
            code, out, err = self.call("drop", "a", "b", "c", "--digest", digest)
        self.assertEqual(1, code, err)
        self.assertIn("nothing was dropped", err)
        self.assertEqual("", self.log())

    def test_a_short_write_after_another_line_was_appended_does_not_cut_that_line(self):
        digest = self.three()

        def append(name):
            if name == "a.md":
                with open(self.path("dropped.log"), "a", encoding="utf-8") as handle:
                    handle.write("2026-11-11\tother\tAnother drop\n")
        with self.at_staging(append), self.short_write():
            code, out, err = self.call("drop", "a", "b", "c", "--digest", digest)
        self.assertEqual(1, code, err)
        self.assertIn("may hold lines for items that were kept", err)
        self.assertTrue(self.log().startswith("2026-11-11\tother\tAnother drop\n"), self.log())
        self.assertEqual(["a.md", "b.md", "c.md", "dropped.log"], self.files())

    def test_an_item_put_back_whose_hidden_name_cannot_be_removed_is_reported_as_back_with_a_second_link(self):
        digest = self.three()
        real = os.unlink

        def unlink(name, *args, **kwargs):
            if name.startswith(".dropping-") and armed:
                raise OSError(1, "Operation not permitted")
            return real(name, *args, **kwargs)
        armed = []

        def change(name):
            if name == "c.md":
                self.item("c", "Item c", body="replaced\n")
                armed.append(True)
        with self.at_staging(change), unittest.mock.patch.object(todo.os, "unlink", unlink):
            code, out, err = self.call("drop", "a", "b", "c", "--digest", digest)
        self.assertEqual(1, code, err)
        self.assertNotIn("could not be put back", err)
        self.assertIn("back under its name", err)
        self.assertIn("second link", err)
        hidden = [name for name in self.files() if name.startswith(".")]
        self.assertEqual(3, len(hidden), self.files())
        for name in hidden:
            self.assertIn(name, err)
        self.assertEqual(["a.md", "b.md", "c.md", "dropped.log"], [name for name in self.files() if not name.startswith(".")])

    def test_an_interruption_names_on_the_error_output_the_items_it_could_not_put_back(self):
        digest = self.three()

        def interfere(name):
            if name == "b.md":
                self.item("a", "A new item a")
            if name == "c.md":
                raise KeyboardInterrupt()
        out, err = io.StringIO(), io.StringIO()
        with self.at_staging(interfere):
            with self.assertRaises(KeyboardInterrupt):
                todo.main(["drop", "a", "b", "c", "--digest", digest], io.StringIO(""), out, err, self.root, False)
        hidden = [name for name in self.files() if name.startswith(".")]
        self.assertEqual(1, len(hidden), self.files())
        self.assertIn("a", err.getvalue())
        self.assertIn(hidden[0], err.getvalue())
        self.assertIn("could not be put back", err.getvalue())

    def test_list_and_review_name_the_files_an_interrupted_batch_left(self):
        self.item("a", "Item a")
        names = [".dropping-%032x" % number for number in range(7)]
        for name in names:
            self.put("%s/%s" % (FOLDER, name), header("Hidden", "2026-11-01"))
        expected = "note: 7 items left hidden by an interrupted batch drop: %s and 2 more; %s" % (" ".join(names[:5]), ADVICE)
        for argv in (["list"], ["review"]):
            with self.subTest(argv=argv):
                code, out, err = self.call(*argv)
                self.assertEqual(0, code, err)
                self.assertIn(expected, out.split("\n"))
                self.assertIn("Item a", out)
        self.put("%s/.dropping-junk" % FOLDER, "x")   # a name of another form is not counted
        os.unlink(self.path(names[0]))
        self.assertIn("note: 6 items left hidden by an interrupted batch drop: %s and 1 more; %s" % (" ".join(names[1:6]), ADVICE),
                      self.call("list")[1].split("\n"))

    def test_a_staged_item_has_a_hidden_name_that_carries_its_id(self):
        digest = self.three()
        seen = []

        def look(name):
            if name == "c.md":
                seen.extend(other for other in self.files() if other.startswith(".dropping-"))
        with self.at_staging(look):
            code, out, err = self.call("drop", "a", "b", "c", "--digest", digest)
        self.assertEqual(0, code, err)
        self.assertEqual(["a", "b"], sorted(name.rsplit(".", 1)[1] for name in seen), seen)
        for name in seen:
            self.assertRegex(name, r"\A\.dropping-[0-9a-f]{32}\.[ab]\Z")

    def hide(self, identifier, title="Hidden"):
        name = ".dropping-%032x.%s" % (len(self.files()), identifier)
        self.put("%s/%s" % (FOLDER, name), header(title, "2026-11-01"))
        return name

    def note_of(self):
        code, out, err = self.call("list")
        self.assertEqual(0, code, err)
        return [line for line in out.split("\n") if line.startswith("note: ")]

    def test_the_note_never_advises_removal_on_a_log_line_alone(self):
        name = self.hide("a")
        self.put("%s/dropped.log" % FOLDER, "2026-11-30\tother\tOther\n%s\ta\tHidden\n" % STAGED_DAY.isoformat())
        self.assertEqual(["note: 1 item left hidden by an interrupted batch drop: %s (the log shows a dropped on 2026-12-01: remove it only"
                          " if that drop reported it dropped, else move it back to a.md)" % name], self.note_of())

    def test_the_note_on_a_logged_file_whose_name_came_back_says_to_compare_rather_than_move_it_back(self):
        name = self.hide("a")
        self.item("a", "A new item a")
        self.put("%s/dropped.log" % FOLDER, "%s\ta\tHidden\n" % STAGED_DAY.isoformat())
        self.assertEqual(["note: 1 item left hidden by an interrupted batch drop: %s (the log shows a dropped on 2026-12-01: remove it only"
                          " if that drop reported it dropped, else compare it with a.md, which exists again, and remove one)" % name],
                         self.note_of())

    def test_the_note_says_to_check_a_log_that_cannot_be_read_whole_before_moving_a_file_back(self):
        damaged = {
            "large": "x" * (todo.MAX_LOG + 1),
            "no newline at the end": "2026-11-30\tother\tOther\n2026-12-01\ta\tHid",
            "a cut record joined to the next": "2026-11-30\tb\n2026-12-01\tother\tOther\n",
            "a record cut before its second tab": "2026-11-30\tx2026-12-01\ta\tHidden\n",
            "a date cut short": "2026-12026-12-01\ta\tHidden\n",
            "no ID": "2026-12-01\t\tHidden\n",
        }
        for make in ("link",) + tuple(damaged):
            with self.subTest(make=make):
                for other in self.files():
                    os.unlink(self.path(other))
                name = self.hide("a")
                if make == "link":
                    self.put("elsewhere.log", "%s\ta\tHidden\n" % STAGED_DAY.isoformat())
                    os.symlink(os.path.join(self.root, "elsewhere.log"), self.path("dropped.log"))
                else:
                    self.put("%s/dropped.log" % FOLDER, damaged[make])
                self.assertEqual(["note: 1 item left hidden by an interrupted batch drop: %s (the drop log could not be read whole: check it"
                                  " for a before moving the file back to a.md)" % name], self.note_of())

    def test_a_log_not_read_whole_gets_the_compare_advice_when_the_name_came_back(self):
        name = self.hide("a")
        self.item("a", "A new item a")
        self.put("%s/dropped.log" % FOLDER, "2026-12-01\ta\tHid")
        self.assertEqual(["note: 1 item left hidden by an interrupted batch drop: %s (the drop log could not be read whole: check it"
                          " for a, then compare the file with a.md, which exists again, and remove one)" % name], self.note_of())

    def test_a_log_line_of_any_day_gets_the_cautious_advice_with_the_latest_day(self):
        name = self.hide("a")
        self.put("%s/dropped.log" % FOLDER, "2026-11-30\ta\tAn earlier item a\n2026-10-02\ta\tAn older one\n")
        self.assertEqual(["note: 1 item left hidden by an interrupted batch drop: %s (the log shows a dropped on 2026-11-30: remove it only"
                          " if that drop reported it dropped, else move it back to a.md)" % name], self.note_of())

    def test_a_whole_log_with_lines_of_other_forms_a_drop_writes_is_read_as_whole(self):
        name = self.hide("a")
        self.put("%s/dropped.log" % FOLDER, "2026-11-30\t(name not shown)\t(not an item)\n2026-11-30\t_old\tTab\\tescaped\n")
        self.assertEqual(["note: 1 item left hidden by an interrupted batch drop: %s (not dropped: move it back to a.md)" % name],
                         self.note_of())

    def test_the_note_says_to_move_back_a_hidden_file_when_the_log_has_no_line_for_its_id(self):
        name = self.hide("a")
        self.put("%s/dropped.log" % FOLDER, "2026-11-30\tab\tAnother item\n")
        self.assertEqual(["note: 1 item left hidden by an interrupted batch drop: %s (not dropped: move it back to a.md)" % name],
                         self.note_of())

    def test_the_note_says_to_remove_a_hidden_file_that_is_a_second_link_to_the_item_back_under_its_name(self):
        name = self.hide("a")
        os.link(self.path(name), self.path("a.md"))
        self.assertEqual(["note: 1 item left hidden by an interrupted batch drop: %s (a second link to a.md: remove it)" % name],
                         self.note_of())

    def test_the_note_says_to_copy_back_a_hidden_file_that_has_another_link_elsewhere(self):
        name = self.hide("a")
        os.link(self.path(name), os.path.join(self.root, "elsewhere"))
        self.assertEqual(["note: 1 item left hidden by an interrupted batch drop: %s (it has another link elsewhere: copy it to a.md, then"
                          " remove this file)" % name], self.note_of())

    def test_the_note_says_to_compare_a_file_with_another_link_when_its_name_holds_another_file(self):
        name = self.hide("a")
        os.link(self.path(name), os.path.join(self.root, "elsewhere"))
        self.put("%s/a.md" % FOLDER, header("A different item", "2026-11-02"))
        self.assertEqual(["note: 1 item left hidden by an interrupted batch drop: %s (it has another link elsewhere, and a.md exists again:"
                          " compare the two and remove one)" % name], self.note_of())

    def test_the_note_says_to_compare_a_hidden_file_with_an_item_that_came_back_under_its_name(self):
        name = self.hide("a")
        self.item("a", "A new item a")
        self.assertEqual(["note: 1 item left hidden by an interrupted batch drop: %s (not dropped, and a.md exists again: compare the two and"
                          " remove one)" % name], self.note_of())

    def test_the_note_names_each_file_of_both_forms_and_keeps_the_advice_for_the_old_form(self):
        old = ".dropping-%032x" % 99
        self.put("%s/%s" % (FOLDER, old), header("Hidden", "2026-11-01"))
        new = self.hide("b")
        self.assertEqual(["note: 2 items left hidden by an interrupted batch drop: %s (not dropped: move it back to b.md), %s; %s"
                          % (new, old, ADVICE)], self.note_of())

    def test_a_second_interruption_during_the_put_back_names_only_the_items_not_back(self):
        digest = self.three()

        def stop(name):
            if name == "c.md":
                raise KeyboardInterrupt()
        real, calls = os.link, []

        def link(*args, **kwargs):
            calls.append(args)
            if len(calls) == 2:
                raise KeyboardInterrupt()
            return real(*args, **kwargs)
        out, err = io.StringIO(), io.StringIO()
        with self.at_staging(stop), unittest.mock.patch.object(todo.os, "link", link):
            with self.assertRaises(KeyboardInterrupt):
                todo.main(["drop", "a", "b", "c", "--digest", digest], io.StringIO(""), out, err, self.root, False)
        hidden = [name for name in self.files() if name.startswith(".")]
        self.assertEqual(1, len(hidden), self.files())
        self.assertTrue(hidden[0].endswith(".b"), hidden)
        self.assertEqual(["a.md", "c.md", "dropped.log"], [name for name in self.files() if not name.startswith(".")])
        text = err.getvalue()
        self.assertIn("note: the batch drop was stopped; nothing was dropped, but b could not be put back and is still in the list's folder"
                      " as %s" % hidden[0], text)
        self.assertNotIn("a could not", text)

    def test_an_interruption_while_a_refusal_puts_items_back_does_not_report_an_item_already_back(self):
        digest = self.three()

        def change(name):
            if name == "c.md":
                with open(self.hidden_holding("Item a"), "a", encoding="utf-8") as handle:
                    handle.write("changed while staged\n")
        real, calls = os.link, []

        def link(*args, **kwargs):
            calls.append(args)
            if len(calls) == 2:
                raise KeyboardInterrupt()
            return real(*args, **kwargs)
        out, err = io.StringIO(), io.StringIO()
        with self.at_staging(change), unittest.mock.patch.object(todo.os, "link", link):
            with self.assertRaises(KeyboardInterrupt):
                todo.main(["drop", "a", "b", "c", "--digest", digest], io.StringIO(""), out, err, self.root, False)
        self.assertEqual(["a.md", "b.md", "c.md", "dropped.log"], self.files())
        self.assertNotIn("could not be put back", err.getvalue())

    def test_a_put_back_reports_an_item_whose_hidden_file_was_removed_meanwhile(self):
        digest = self.three()

        def remove(name):
            if name == "c.md":
                os.unlink(self.hidden_holding("Item a"))
        with self.at_staging(remove):
            code, out, err = self.call("drop", "a", "b", "c", "--digest", digest)
        self.assertEqual(1, code, err)
        self.assertIn("nothing was dropped", err)
        self.assertIn("a is neither back nor hidden (its hidden file was removed meanwhile)", err)
        self.assertEqual(["b.md", "c.md", "dropped.log"], self.files())

    def test_a_name_swapped_for_a_symbolic_link_before_staging_is_never_made_a_hard_link_to_its_target(self):
        digest = self.three()
        target = os.path.join(self.root, "target")
        self.put("target", "a file of the owner\n")

        def swap(name):
            if name == "a.md":
                os.unlink(self.path("a.md"))
                os.symlink(target, self.path("a.md"))
        with self.at_staging(swap):
            code, out, err = self.call("drop", "a", "b", "c", "--digest", digest)
        self.assertEqual(1, code, err)
        self.assertIn("nothing was dropped", err)
        self.assertEqual(1, os.stat(target).st_nlink)
        self.assertTrue(os.path.islink(self.path("a.md")))
        self.assertEqual(["a.md", "b.md", "c.md", "dropped.log"], self.files())

    def test_list_says_nothing_of_hidden_files_when_there_are_none(self):
        self.item("a", "Item a")
        self.assertNotIn("left hidden", self.call("list")[1])

    def test_an_unlink_that_fails_reports_what_was_dropped_and_the_file_left(self):
        digest = self.three()
        real, calls = os.unlink, []

        def unlink(name, *args, **kwargs):
            calls.append(name)
            if len(calls) == 2:
                raise OSError(1, "Operation not permitted")
            return real(name, *args, **kwargs)
        with unittest.mock.patch.object(todo.os, "unlink", unlink):
            code, out, err = self.call("drop", "a", "b", "c", "--digest", digest)
        self.assertEqual(1, code, err)
        left = [name for name in self.files() if name.startswith(".")]
        self.assertEqual(1, len(left), self.files())
        self.assertEqual(["dropped.log"], [name for name in self.files() if not name.startswith(".")])
        self.assertIn(left[0], err)
        self.assertIn("b", err)
        self.assertEqual("2026-11-11\ta\tItem a\n2026-11-11\tb\tItem b\n2026-11-11\tc\tItem c\n", self.log())
        self.assertIn("dropped: a\n", out)
        self.assertIn("dropped: c\n", out)

    def test_a_restore_that_fails_says_so_and_names_the_hidden_file(self):
        digest = self.three()

        def interfere(name):
            if name == "b.md":
                self.item("a", "A new item a")   # a new file where a staged item would go back
            if name == "c.md":
                self.item("c", "Item c", body="replaced\n")
        with self.at_staging(interfere):
            code, out, err = self.call("drop", "a", "b", "c", "--digest", digest)
        self.assertEqual(1, code, err)
        left = [name for name in self.files() if name.startswith(".")]
        self.assertEqual(1, len(left), self.files())
        self.assertIn(left[0], err)
        self.assertIn("could not be put back", err)
        self.assertIn("Item a", slurp(self.path(left[0])).decode("utf-8"))
        self.assertEqual(["a.md", "b.md", "c.md", "dropped.log"], [name for name in self.files() if not name.startswith(".")])

    def test_the_hidden_names_are_not_listed_while_a_batch_runs(self):
        digest = self.three()
        seen = []

        def look(name):
            if name == "c.md":
                seen.append(self.call("list")[1])
        with self.at_staging(look):
            self.assertEqual(0, self.call("drop", "a", "b", "c", "--digest", digest)[0])
        self.assertEqual(1, len(seen))
        self.assertNotIn("Item a", seen[0])
        self.assertIn("Item c", seen[0])


if __name__ == "__main__":
    unittest.main()
