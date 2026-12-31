"""The ``todo`` helper of ``groundwork``: no item text reaches a command line an agent writes.

Plan ``2026-12-21-todo-triage``, Increment D, fix F1 (``docs/specs/todo-triage.md``, "As built"). An agent copies an ID or a reference that the
helper printed into its next command, so every ID the helper offers and every reference it accepts holds only characters that a shell gives no
meaning to: an ID only ``[A-Za-z0-9._-]``, a ``path:`` reference only ``[A-Za-z0-9._/-]``. A file name or a hand-written ``about`` with any other
character is read as unreadable and is never printed as an ID or a reference."""

import os
import re
import unittest

from test_todo_about import FOLDER, Base, todo

UNSAFE = ("$x", "a;b", "a`b", "a'b", 'a"b', "a b", "a(b)", "a*b", "a?b", "a~b", "a&b", "a|b", "a<b", "a>b", "a\\b", "a!b", "a{b}",
          "a[b]", "a%b", "a+b", "a=b", "a@b", "a,b", "a^b")
ID_SAFE = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9._-]*\Z")
REFERENCE_SAFE = re.compile(r"\A[A-Za-z0-9:#._/-]+\Z")


class PathReferences(Base):
    def test_add_refuses_a_path_reference_with_any_character_outside_the_safe_set(self):
        for path in UNSAFE:
            self.assertIn("about", self.refused("add", "--title", "Odd path", "--about", "path:src/" + path), path)
            self.assertIsNone(todo.parse_reference("path:src/" + path), path)
        self.assertFalse(os.path.exists(self.path("odd-path.md")))

    def test_add_accepts_a_path_of_letters_digits_dot_underscore_slash_and_dash(self):
        self.assertEqual(0, self.call("add", "--title", "Fine path", "--about", "path:src/A_b-c.9/x.py")[0])
        self.assertIn("about: path:src/A_b-c.9/x.py", self.read("fine-path"))

    def test_an_item_whose_about_holds_an_unsafe_reference_is_unreadable_and_never_printed(self):
        for number, path in enumerate(UNSAFE):
            if " " in path:
                continue   # a space separates references; the word after it is checked on its own
            self.item("odd-%d" % number, "Hidden title", about="path:" + path)
        self.item("fine", "Fine", about="path:src/x.py")
        out = self.lines("list")
        self.assertEqual(1, sum("[fine]" in line for line in out))
        self.assertEqual(len(UNSAFE) - 1, sum(line.startswith("unreadable: ") for line in out))
        self.assertNotIn("Hidden title", "\n".join(out))
        code, shown, err = self.call("show", "odd-0")
        self.assertNotEqual(0, code)
        self.assertNotIn("Hidden title", shown)
        review = "\n".join(self.lines("review"))
        self.assertNotIn("Hidden title", review)
        for path in UNSAFE:
            self.assertNotIn("path:" + path, review)

    def test_every_other_form_of_a_reference_allows_only_safe_characters(self):
        for name, pattern in (("NAME", todo.NAME), ("LABEL", todo.LABEL), ("CANDIDATE", todo.CANDIDATE)):
            self.assertIsNone(re.search(r"[^A-Za-z0-9._\[\]{},\-]", pattern), name)   # the pattern's own syntax aside
        for text in ("plan:a$b", "plan:2026-11-01-alpha#A;B", "spec:a b", "decision:a'b", "roadmap:r#a$b", "roadmap:r#a`b"):
            self.assertIsNone(todo.parse_reference(text), text)
        for text in ("plan:2026-11-01-alpha#A", "spec:a-b", "decision:x-1", "roadmap:r#a.b_c-1", "path:a/b.c"):
            reference = todo.parse_reference(text)
            self.assertIsNotNone(reference, text)
            self.assertRegex(reference.text(), REFERENCE_SAFE)


class Identifiers(Base):
    def test_a_readable_item_whose_name_holds_an_unsafe_character_is_listed_as_unreadable_and_never_offered_as_an_id(self):
        names = ["a$b", "a;b", "a'b", "a b", "a(b)", "a+b", "a@b", "a=b", "a,b", "a~b"]
        for name in names:
            self.put("%s/%s.md" % (FOLDER, name), "title: Hidden title\nadded: 2026-11-01\n\n")
        self.item("fine", "Fine")
        out = self.lines("list")
        self.assertEqual(["unreadable: (a file whose name is not shown)"] * len(names), [line for line in out if line.startswith("unreadable")])
        review = "\n".join(self.lines("review"))
        for text in (out, review):
            self.assertNotIn("Hidden title", "\n".join(text) if isinstance(text, list) else text)
        for name in names:
            self.assertNotIn(name, "\n".join(out))
            self.assertNotIn(name, review)
            self.assertIn("there is no item", self.refused("show", name))
            self.assertIn("there is no item", self.refused("confirm", name))
            self.assertIn("there is no item", self.refused("drop", "--preview", name))

    def test_a_file_whose_name_does_not_start_with_a_letter_or_a_digit_is_never_offered_as_an_id(self):
        names = ["-x", "--digest", "-", "_a"]   # a command would read the first three as options
        for name in names:
            self.put("%s/%s.md" % (FOLDER, name), "title: Hidden title\nadded: 2026-11-01\n\n")
        self.item("fine", "Fine")
        out = self.lines("list")
        self.assertEqual(["unreadable: (a file whose name is not shown)"] * len(names), [line for line in out if line.startswith("unreadable")])
        review = "\n".join(self.lines("review"))
        for text in ("\n".join(out), review):
            self.assertNotIn("Hidden title", text)
            for name in names:
                self.assertNotIn("[%s]" % name, text)
        for name in names:
            code, shown, err = self.call("drop", "--preview", name)
            self.assertNotEqual(0, code, (name, shown, err))
            self.assertNotIn("Hidden title", shown + err)
            self.assertNotIn("id: %s" % name, shown)

    def test_every_id_the_helper_prints_is_made_of_safe_characters(self):
        self.call("add", "--title", "Fix the $PATH; then `run` it & stop (now)")
        self.call("add", "--title", "Caf\u00e9 au lait")
        for line in self.lines("list"):
            if "[" in line:
                self.assertRegex(line.rsplit("[", 1)[1].split("]")[0], ID_SAFE)
        self.assertTrue(all(ID_SAFE.match(name[:-3]) for name in os.listdir(self.path()) if name.endswith(".md")))


if __name__ == "__main__":
    unittest.main()
