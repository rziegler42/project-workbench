"""The ``todo`` helper of ``groundwork``: ``confirm``.

Plan ``2026-12-21-todo-triage``, Increment C (``docs/specs/todo-triage.md``). ``confirm <id>...`` writes the line ``confirmed: <date> <commit>``
into each named item and changes nothing else, by a new file renamed over the item only while the item is still the file it read."""

import os
import stat
import unittest
import unittest.mock

from test_todo_about import Base, RepoBase, header, todo


class InRepository(RepoBase):
    def setUp(self):
        super().setUp()
        self.head = self.commit("First", {"a.txt": "a\n"})

    def test_confirm_appends_the_date_and_the_commit_and_changes_nothing_else(self):
        self.item("a", "First item", source="s", body="Body\ntext\n", about="path:a.txt", anchor=self.head)
        before = self.read("a")
        self.assertEqual((0, "confirmed: a\n", ""), self.call("confirm", "a"))
        after = self.read("a")
        head, _, body = before.partition("\n\n")
        self.assertEqual(head + "\nconfirmed: 2026-12-21 " + self.head + "\n\n" + body, after)
        self.assertEqual(stat.S_IMODE(os.stat(self.path("a.md")).st_mode) & 0o077, 0)

    def test_a_second_confirm_replaces_the_line_in_place(self):
        self.item("a", "First item", confirmed="2026-10-01 " + "c" * 40, source="kept after")
        self.assertEqual(0, self.call("confirm", "a")[0])
        self.assertEqual(header("First item", "2026-11-01", confirmed="2026-12-21 " + self.head, source="kept after"), self.read("a"))

    def test_several_items_are_confirmed_and_a_missing_one_is_refused_alone(self):
        self.item("a", "First item")
        self.item("b", "Second item")
        code, out, err = self.call("confirm", "a", "nope", "b")
        self.assertEqual(1, code)
        self.assertEqual("confirmed: a\nconfirmed: b\n", out)
        self.assertIn("nope", err)
        self.assertIn("confirmed: 2026-12-21", self.read("b"))

    def test_an_item_that_changed_since_it_was_read_is_refused_and_kept(self):
        self.item("a", "First item")
        original = todo.write_temporary

        def change_then_write(folder, data):
            with open(self.path("a.md"), "a", encoding="utf-8") as handle:
                handle.write("changed meanwhile\n")
            return original(folder, data)

        with unittest.mock.patch.object(todo, "write_temporary", change_then_write):
            code, out, err = self.call("confirm", "a")
        self.assertEqual((1, ""), (code, out))
        self.assertIn("changed", err)
        self.assertEqual(header("First item", "2026-11-01") + "changed meanwhile\n", self.read("a"))
        self.assertEqual(["a.md"], self.files())

    def test_an_item_replaced_by_another_file_is_refused(self):
        self.item("a", "First item")
        original = todo.write_temporary

        def replace_then_write(folder, data):
            text = self.read("a")
            os.remove(self.path("a.md"))
            with open(self.path("a.md"), "w", encoding="utf-8") as handle:
                handle.write(text)
            return original(folder, data)

        with unittest.mock.patch.object(todo, "write_temporary", replace_then_write):
            self.assertEqual(1, self.call("confirm", "a")[0])
        self.assertNotIn("confirmed", self.read("a"))

    def test_an_item_the_line_would_push_past_the_bound_is_refused(self):
        wide = "\U0001f600"   # four bytes each
        head = header(wide * 120, "2026-11-01", source=wide * 200, step=wide * 200)
        self.put(".workbench/local/todo/big.md", head + "b" * (todo.MAX_ITEM - 30 - len(head.encode("utf-8"))))
        self.assertEqual(todo.MAX_ITEM - 30, os.path.getsize(self.path("big.md")))
        before = self.read("big")
        err = self.refused("confirm", "big")
        self.assertIn("6 KiB", err)
        self.assertEqual(before, self.read("big"))

    def test_an_unreadable_file_a_link_and_a_bad_name_are_refused(self):
        self.put(".workbench/local/todo/bad.md", "not an item")
        self.item("real", "Real")
        os.symlink(self.path("real.md"), self.path("link.md"))
        for argument in ("bad", "link", "../x", ".hidden", "a/b"):
            with self.subTest(argument=argument):
                code, out, err = self.call("confirm", argument)
                self.assertEqual((1, ""), (code, out))
        self.assertEqual(header("Real", "2026-11-01"), self.read("real"))
        self.assertTrue(os.path.islink(self.path("link.md")))

    def test_at_most_20_ids_and_at_least_one(self):
        for number in range(21):
            self.item("i%02d" % number, "Item %d" % number)
        self.assertIn("20", self.refused("confirm", *["i%02d" % number for number in range(21)]))
        self.assertFalse(any("confirmed" in self.read("i%02d" % number) for number in range(21)))
        code, out, err = self.call("confirm")
        self.assertEqual((2, ""), (code, out))
        self.assertEqual(0, self.call("confirm", *["i%02d" % number for number in range(20)])[0])

    def test_no_temporary_file_is_left_and_nothing_is_written_outside_the_folder(self):
        self.item("a", "First item")
        listing = sorted(os.listdir(self.root))
        self.call("confirm", "a")
        self.assertEqual(["a.md"], self.files())
        self.assertEqual(listing, sorted(os.listdir(self.root)))


class NoRepository(Base):
    def test_outside_a_repository_the_date_alone_is_written(self):
        self.item("a", "First item")
        self.assertEqual(0, self.call("confirm", "a")[0])
        self.assertEqual(header("First item", "2026-11-01", confirmed="2026-12-21"), self.read("a"))

    def test_no_list_is_a_missing_item(self):
        self.assertIn("no item", self.call("confirm", "a")[2])
        self.assertFalse(os.path.exists(os.path.join(self.root, ".workbench", "local")))


if __name__ == "__main__":
    unittest.main()
