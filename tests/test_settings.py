import json
import os
import tempfile
import types
import unittest

import support
from workbench import declarations, floor, levels, planapprovals, settings, store
from workbench.wbkit import profiles, safefs


class SettingsBase(unittest.TestCase):
    def setUp(self):
        support.forbid_real_store(self)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = os.path.realpath(self.tmp.name)
        self.root = os.path.join(self.base, "store")
        self.store = store.Store(self.root)
        self.store.ensure()

    def put(self, data):
        with open(os.path.join(self.root, "settings"), "wb") as handle:
            handle.write(data if isinstance(data, bytes) else json.dumps(data).encode())

    def raw(self):
        with open(os.path.join(self.root, "settings"), "rb") as handle:
            return handle.read()


class SeedTest(SettingsBase):
    def test_seeds_when_missing(self):
        self.assertTrue(settings.seed(self.store))
        document = json.loads(self.raw())
        self.assertEqual(document["version"], 3)
        self.assertEqual(document["floor"], [stop.id for stop in floor.FLOOR])
        self.assertEqual(document["levels"], {})
        self.assertNotIn("checkpoints", document)

    def test_seed_is_deterministic_and_does_not_overwrite(self):
        settings.seed(self.store)
        first = self.raw()
        self.put({"version": 1, "checkpoints": {"plan-approval": "delegate"}, "floor": []})
        edited = self.raw()
        self.assertFalse(settings.seed(self.store))
        self.assertEqual(self.raw(), edited)
        self.assertNotEqual(first, edited)

    def test_two_seeds_write_identical_bytes(self):
        settings.seed(self.store)
        first = self.raw()
        os.unlink(os.path.join(self.root, "settings"))
        settings.seed(self.store)
        self.assertEqual(self.raw(), first)

    def test_a_damaged_file_survives_initialization_unchanged_and_is_reported(self):
        self.put(b"{ not json")
        loaded = settings.initialize(self.store)
        self.assertEqual(self.raw(), b"{ not json")
        self.assertEqual(len(loaded.problems), 1)
        self.assertIn("damaged", loaded.problems[0])
        self.assertEqual(loaded.checkpoint("plan-approval"), "stop")

    def test_a_symbolic_link_in_place_of_the_file_is_not_followed_or_replaced(self):
        target = os.path.join(self.base, "target")
        with open(target, "wb") as handle:
            handle.write(b'{"version": 1, "checkpoints": {"x": "delegate"}}')
        os.symlink(target, os.path.join(self.root, "settings"))
        loaded = settings.initialize(self.store)
        self.assertTrue(os.path.islink(os.path.join(self.root, "settings")))
        with open(target, "rb") as handle:
            self.assertIn(b"delegate", handle.read())
        self.assertEqual(loaded.checkpoint("x"), "stop")
        self.assertIn("not a regular file", loaded.problems[0])

    def test_a_directory_in_place_of_the_file_is_reported(self):
        os.mkdir(os.path.join(self.root, "settings"))
        loaded = settings.initialize(self.store)
        self.assertIn("not a regular file", loaded.problems[0])
        self.assertEqual(loaded.checkpoint("x"), "stop")


class CheckpointTest(SettingsBase):
    def test_with_no_settings_every_checkpoint_stops(self):
        loaded = settings.load(self.store)
        self.assertEqual(loaded.problems, [])
        for name in ("plan-approval", "fetch-output", "anything", ""):
            self.assertEqual(loaded.checkpoint(name), "stop")

    def test_seeded_settings_stop_everything(self):
        loaded = settings.initialize(self.store)
        self.assertEqual((loaded.problems, loaded.checkpoint("plan-approval")), ([], "stop"))

    def test_delegate_applies_only_to_the_named_checkpoint(self):
        self.put({"version": 1, "checkpoints": {"plan-approval": "delegate", "other": "stop"}})
        loaded = settings.load(self.store)
        self.assertEqual(loaded.problems, [])
        self.assertEqual(loaded.checkpoint("plan-approval"), "delegate")
        self.assertEqual(loaded.checkpoint("other"), "stop")
        self.assertEqual(loaded.checkpoint("third"), "stop")

    def test_a_name_that_is_not_text_reads_as_stop(self):
        self.put({"version": 1, "checkpoints": {"a": "delegate"}})
        loaded = settings.load(self.store)
        for name in (["a"], {"a": 1}, None, 5, b"a", ("a",)):
            with self.subTest(name=name):
                self.assertEqual(loaded.checkpoint(name), "stop")

    def test_a_hostile_value_reads_as_stop(self):
        bad = ["DELEGATE", "Delegate", "allow", "", None, True, 1, ["delegate"],
               {"delegate": 1}, "delegate "]
        for value in bad:
            with self.subTest(value=value):
                self.put({"version": 1, "checkpoints": {"plan-approval": value, "ok": "delegate"}})
                loaded = settings.load(self.store)
                self.assertEqual(loaded.checkpoint("plan-approval"), "stop")
                self.assertEqual(loaded.checkpoint("ok"), "delegate")
                self.assertEqual(len(loaded.problems), 1)

    def test_an_invalid_checkpoint_name_is_reported_and_ignored(self):
        self.put({"version": 1, "checkpoints": {"Bad Name": "delegate", "x" * 65: "delegate"}})
        loaded = settings.load(self.store)
        self.assertEqual(loaded.checkpoints, {})
        self.assertEqual(len(loaded.problems), 2)

    def test_the_wrong_shape_makes_everything_stop(self):
        for document in ({"version": 1, "checkpoints": []}, {"version": 1, "checkpoints": "delegate"},
                         {"version": 6, "checkpoints": {"a": "delegate"}},
                         {"checkpoints": {"a": "delegate"}},
                         {"version": True, "checkpoints": {"a": "delegate"}},
                         {"version": "1", "checkpoints": {"a": "delegate"}}):
            with self.subTest(document=document):
                self.put(document)
                loaded = settings.load(self.store)
                self.assertEqual(loaded.checkpoint("a"), "stop")
                self.assertTrue(loaded.problems)

    def test_other_bad_documents_make_everything_stop(self):
        for data in (b"[]", b"null", b"", b"\xff\xfe", b'{"version": 1, "version": 1}',
                     b'{"version": 1.0}', b'{"version": NaN}', b'{"a": "\\ud800"}',
                     b"x" * (2 * 1024 * 1024)):
            with self.subTest(data=data[:20]):
                self.put(data)
                loaded = settings.load(self.store)
                self.assertEqual(loaded.checkpoint("a"), "stop")
                self.assertTrue(loaded.problems)

    def test_an_unknown_entry_is_reported_escaped_and_ignored(self):
        self.put({"version": 1, "checkpoints": {"a": "delegate"}, "evil\x1b[31m": 1})
        loaded = settings.load(self.store)
        self.assertEqual(loaded.checkpoint("a"), "delegate")
        self.assertEqual(len(loaded.problems), 1)
        self.assertNotIn("\x1b", loaded.problems[0])

    def test_an_unreadable_file_makes_everything_stop(self):
        self.put({"version": 1, "checkpoints": {"a": "delegate"}})
        os.chmod(os.path.join(self.root, "settings"), 0)
        self.addCleanup(os.chmod, os.path.join(self.root, "settings"), 0o600)
        if os.access(os.path.join(self.root, "settings"), os.R_OK):
            self.skipTest("this account can read a file with no permissions")
        loaded = settings.load(self.store)
        self.assertEqual(loaded.checkpoint("a"), "stop")
        self.assertIn("cannot be read", loaded.problems[0])


class CapsTest(SettingsBase):
    CAPS = (declarations.Cap("review-rounds", 3, 5), declarations.Cap("same-failure-retries", 1, 2))

    def effective(self, document=None, checkpoints=("approve-plan",)):
        if document is not None:
            self.put(document)
        loaded = settings.load(self.store)
        return loaded, settings.effective(loaded, checkpoints, self.CAPS)

    def test_with_no_caps_every_default_applies(self):
        for document in (None, {"version": 1}, {"version": 1, "caps": {}}):
            with self.subTest(document=document):
                loaded, got = self.effective(document)
                self.assertEqual({"review-rounds": 3, "same-failure-retries": 1}, got.caps)
                self.assertEqual([], loaded.problems + got.notes)

    def test_a_version_1_file_without_caps_still_loads(self):
        self.put({"version": 1, "checkpoints": {"a": "delegate"}, "floor": []})
        loaded = settings.load(self.store)
        self.assertEqual("delegate", loaded.checkpoint("a"))
        self.assertEqual(({}, []), (dict(loaded.caps), loaded.problems))

    def test_a_valid_owner_value_is_effective(self):
        _, got = self.effective({"version": 1, "caps": {"review-rounds": 5, "same-failure-retries": 1}})
        self.assertEqual({"review-rounds": 5, "same-failure-retries": 1}, got.caps)
        self.assertEqual([], got.notes)
        _, got = self.effective({"version": 1, "caps": {"review-rounds": 1}})
        self.assertEqual(1, got.caps["review-rounds"])

    def test_a_value_out_of_range_uses_the_default_with_a_note(self):
        for value in (0, -1, 6, 2 ** 70):
            with self.subTest(value=value):
                loaded, got = self.effective({"version": 1, "caps": {"review-rounds": value}})
                self.assertEqual(3, got.caps["review-rounds"])
                self.assertEqual(1, len(got.notes))
                self.assertIn("review-rounds", got.notes[0])
                self.assertEqual([], loaded.problems)

    def test_a_value_of_the_wrong_type_uses_the_default_with_one_note(self):
        for value in (True, False, "3", None, [3], {"n": 3}):
            with self.subTest(value=value):
                loaded, got = self.effective({"version": 1, "caps": {"review-rounds": value}})
                self.assertEqual(3, got.caps["review-rounds"])
                self.assertEqual(1, len(loaded.problems + got.notes))
                self.assertIn("review-rounds", (loaded.problems + got.notes)[0])

    def test_a_fraction_makes_the_file_damaged_so_every_default_applies(self):
        loaded, got = self.effective(b'{"version": 1, "caps": {"review-rounds": 3.0}}')
        self.assertEqual({"review-rounds": 3, "same-failure-retries": 1}, got.caps)
        self.assertIn("damaged", loaded.problems[0])

    def test_an_undeclared_cap_is_ignored_with_a_note(self):
        loaded, got = self.effective({"version": 1, "caps": {"nonsense": 4, "review-rounds": 2}})
        self.assertEqual({"review-rounds": 2, "same-failure-retries": 1}, got.caps)
        self.assertEqual(1, len(got.notes))
        self.assertIn("nonsense", got.notes[0])

    def test_an_invalid_cap_name_is_reported_escaped_and_ignored(self):
        loaded, got = self.effective({"version": 1, "caps": {"Bad Name\x1b[31m": 2, "x" * 65: 2}})
        self.assertEqual(2, len(loaded.problems))
        self.assertTrue(all("\x1b" not in text for text in loaded.problems))
        self.assertEqual({"review-rounds": 3, "same-failure-retries": 1}, got.caps)

    def test_caps_that_are_not_an_object_use_every_default(self):
        for value in ([], "3", 3, None):
            with self.subTest(value=value):
                loaded, got = self.effective({"version": 1, "caps": value})
                self.assertEqual({"review-rounds": 3, "same-failure-retries": 1}, got.caps)
                self.assertEqual(1, len(loaded.problems))

    def test_a_damaged_file_uses_every_default_and_the_existing_note(self):
        for data in (b"{", b"[]", {"version": 6, "caps": {"review-rounds": 4}}):
            with self.subTest(data=data):
                loaded, got = self.effective(data)
                self.assertEqual({"review-rounds": 3, "same-failure-retries": 1}, got.caps)
                self.assertEqual("stop", got.checkpoints["approve-plan"])
                self.assertTrue(loaded.problems)

    def test_a_checkpoint_is_delegate_only_when_declared_and_set_exactly(self):
        document = {"version": 1, "checkpoints": {"approve-plan": "delegate", "other": "delegate"}}
        _, got = self.effective(document, checkpoints=("approve-plan", "push-shared-branch"))
        self.assertEqual({"approve-plan": "delegate", "push-shared-branch": "stop"}, got.checkpoints)
        self.assertEqual(1, len(got.notes))
        self.assertIn("other", got.notes[0])

    def test_a_stop_for_an_undeclared_checkpoint_is_noted_too(self):
        _, got = self.effective({"version": 1, "checkpoints": {"other": "stop"}})
        self.assertEqual({"approve-plan": "stop"}, got.checkpoints)
        self.assertEqual(1, len(got.notes))

    def test_the_seed_is_the_table_and_not_the_version_1_object(self):
        settings.seed(self.store)
        self.assertEqual({"floor": [stop.id for stop in floor.FLOOR], "levels": {}, "version": 3}, json.loads(self.raw()))

    def test_a_seeded_file_reads_with_no_problem_and_every_key_at_its_default(self):
        settings.seed(self.store)
        loaded, got = self.effective(None)
        self.assertEqual(([], []), (loaded.problems, got.notes))
        self.assertEqual("block", got.levels["approve-plan"])
        self.assertEqual({"review-rounds": 3, "same-failure-retries": 1}, got.caps)
        self.assertEqual({}, loaded.checkpoints)
        self.assertEqual((), got.translated)


class LevelsTest(SettingsBase):
    """The ``levels`` table of a version 2 file (docs/specs/command-permissions.md, "The table")."""

    def effective(self, document=None, checkpoints=("approve-plan", "beta")):
        if document is not None:
            self.put(document)
        loaded = settings.load(self.store)
        return loaded, settings.effective(loaded, checkpoints, ())

    def owner_run_levels(self, got):
        """The set of levels of every key that is not an agent-run key."""
        agent = set(levels.agent_keys())
        return {level for name, level in got.levels.items() if name not in agent}

    def declared(self, got):
        """The levels of the two checkpoints these tests declare."""
        return {name: got.levels[name] for name in ("approve-plan", "beta")}

    def test_every_known_key_reads_as_block_with_no_file_or_a_version_1_file(self):
        for document in (None, {"version": 1}):
            with self.subTest(document=document):
                _, got = self.effective(document)
                agent = set(levels.agent_keys())
                self.assertEqual({"block"}, {level for name, level in got.levels.items() if name not in agent})
                self.assertEqual({"none"}, {got.levels[name] for name in agent})
                self.assertIn("wb install", got.levels)

    def test_with_no_file_or_a_version_1_file_every_key_reads_as_block(self):
        for document in (None, {"version": 1}, {"version": 1, "checkpoints": {"approve-plan": "stop"}}):
            with self.subTest(document=document):
                loaded, got = self.effective(document)
                self.assertEqual({"approve-plan": "block", "beta": "block"}, self.declared(got))
                self.assertEqual([], loaded.problems + got.notes)

    def test_a_version_1_checkpoint_of_delegate_reads_as_delegated_for_approve_plan_only(self):
        _, got = self.effective({"version": 1, "checkpoints": {"approve-plan": "delegate", "beta": "delegate"}})
        self.assertEqual({"approve-plan": "delegated", "beta": "block"}, self.declared(got))
        self.assertEqual({"approve-plan": "delegate", "beta": "stop"}, got.checkpoints)

    def test_a_version_2_file_without_levels_loads(self):
        loaded, got = self.effective({"version": 2, "checkpoints": {"approve-plan": "delegate"}})
        self.assertEqual([], loaded.problems + got.notes)
        self.assertEqual("delegated", got.levels["approve-plan"])

    def test_block_is_read_in_a_version_2_table(self):
        loaded, got = self.effective({"version": 2, "levels": {"approve-plan": "block", "beta": "block"}})
        self.assertEqual(({"approve-plan": "block", "beta": "block"}, []), (self.declared(got), loaded.problems + got.notes))

    def test_delegated_in_the_table_is_read_for_approve_plan_and_makes_it_delegate(self):
        loaded, got = self.effective({"version": 2, "levels": {"approve-plan": "delegated"}})
        self.assertEqual([], loaded.problems + got.notes)
        self.assertEqual(("delegated", "delegate"), (got.levels["approve-plan"], got.checkpoints["approve-plan"]))

    def test_delegated_for_any_other_key_reads_as_block_with_a_note(self):
        _, got = self.effective({"version": 2, "levels": {"beta": "delegated"}})
        self.assertEqual(("block", "stop"), (got.levels["beta"], got.checkpoints["beta"]))
        self.assertEqual(1, len(got.notes))
        self.assertIn("beta", got.notes[0])

    def test_ask_and_none_are_read_for_a_key_that_does_not_offer_them_as_block_with_a_note(self):
        for level in ("ask", "none"):
            with self.subTest(level=level):
                loaded, got = self.effective({"version": 2, "levels": {"beta": level}})
                self.assertEqual([], loaded.problems)
                self.assertEqual(("block", "stop"), (got.levels["beta"], got.checkpoints["beta"]))
                self.assertEqual(1, len(got.notes))
                self.assertIn(level, got.notes[0])

    def test_approve_plan_offers_ask_and_none_and_neither_makes_it_delegate(self):
        for level in ("ask", "none"):
            with self.subTest(level=level):
                loaded, got = self.effective({"version": 2, "levels": {"approve-plan": level}})
                self.assertEqual(([], []), (loaded.problems, got.notes))
                self.assertEqual((level, "stop"), (got.levels["approve-plan"], got.checkpoints["approve-plan"]))

    def test_a_value_that_is_not_one_of_the_four_levels_reads_as_block_with_a_note(self):
        bad = ["BLOCK", "Ask", "allow", "", None, True, 1, ["block"], {"block": 1}, "block "]
        for value in bad:
            with self.subTest(value=value):
                loaded, got = self.effective({"version": 2, "levels": {"approve-plan": value, "beta": "block"}})
                self.assertEqual("block", got.levels["approve-plan"])
                self.assertEqual(1, len(loaded.problems))
                self.assertIn("approve-plan", loaded.problems[0])

    def test_a_bad_value_does_not_unlock_a_delegate_checkpoint(self):
        loaded, got = self.effective({"version": 2, "checkpoints": {"approve-plan": "delegate"},
                                      "levels": {"approve-plan": "nonsense"}})
        self.assertEqual(("block", "stop"), (got.levels["approve-plan"], got.checkpoints["approve-plan"]))

    def test_levels_that_are_not_an_object_make_every_key_block(self):
        for value in ([], "block", None, 3):
            with self.subTest(value=value):
                loaded, got = self.effective({"version": 2, "checkpoints": {"approve-plan": "delegate"},
                                              "levels": value})
                self.assertEqual({"approve-plan": "block", "beta": "block"}, self.declared(got))
                self.assertEqual("stop", got.checkpoints["approve-plan"])
                self.assertEqual(1, len(loaded.problems))
                self.assertEqual({"block"}, self.owner_run_levels(got))

    def test_a_damaged_table_leaves_the_agent_run_keys_at_their_default_so_the_agent_can_report_it(self):
        """The owner's decision for increment C: a damaged file or table blocks every owner-run key and no agent-safe
        one, so `wb settings` and `wb check` still run to report the damage."""
        tables = ({"version": 2, "levels": ["x"]}, {"version": 2, "levels": {"Bad Key": "block"}},
                  {"version": 2, "levels": {"wb check": "block", "Bad Key": "block"}})
        for document in tables:
            with self.subTest(document=document):
                loaded, got = self.effective(document)
                agent = set(levels.agent_keys())
                self.assertEqual({"none"}, {got.levels[name] for name in agent})
                self.assertEqual({"block"}, self.owner_run_levels(got))
        for data in (b"{", b"[]", b'{"version": 6}', b'{"version": 2, "levels": {"a": "block", "a": "block"}}'):
            with self.subTest(data=data):
                self.put(data)
                got = settings.effective(settings.load(self.store), ("approve-plan",), ())
                self.assertEqual({"none"}, {got.levels[name] for name in levels.agent_keys()})
                self.assertEqual({"block"}, {level for name, level in got.levels.items()
                                             if name not in levels.agent_keys()})

    def test_a_single_bad_value_blocks_only_its_own_agent_key(self):
        loaded, got = self.effective({"version": 2, "levels": {"wb check": "nonsense", "wb verify": "block"}})
        self.assertEqual(("block", "block", "none"), (got.levels["wb check"], got.levels["wb verify"],
                                                      got.levels["wb settings"]))
        self.assertEqual(1, len(loaded.problems))

    def test_a_duplicate_key_damages_the_file_so_every_key_blocks(self):
        for data in (b'{"version": 2, "levels": {"beta": "block", "beta": "block"}}',
                     b'{"version": 2, "checkpoints": {"approve-plan": "delegate"}, "levels": {}, "levels": {}}'):
            with self.subTest(data=data):
                loaded, got = self.effective(data)
                self.assertEqual({"approve-plan": "block", "beta": "block"}, self.declared(got))
                self.assertEqual("stop", got.checkpoints["approve-plan"])
                self.assertIn("damaged", loaded.problems[0])

    def test_a_damaged_file_and_an_unsupported_version_read_every_key_as_block(self):
        for data in (b"{ not json", {"version": 6, "levels": {"approve-plan": "delegated"}},
                     {"version": True, "levels": {"approve-plan": "delegated"}}):
            with self.subTest(data=data):
                loaded, got = self.effective(data)
                self.assertEqual({"approve-plan": "block", "beta": "block"}, self.declared(got))
                self.assertEqual("stop", got.checkpoints["approve-plan"])
                self.assertTrue(loaded.problems)

    def test_a_version_1_file_does_not_read_levels(self):
        loaded, got = self.effective({"version": 1, "levels": {"approve-plan": "delegated"}})
        self.assertEqual(("block", "stop"), (got.levels["approve-plan"], got.checkpoints["approve-plan"]))
        self.assertEqual(1, len(loaded.problems))
        self.assertIn("levels", loaded.problems[0])

    def test_a_table_entry_wins_over_a_checkpoint_of_delegate_even_when_it_is_less_strict(self):
        loaded, got = self.effective({"version": 2, "checkpoints": {"approve-plan": "delegate"},
                                      "levels": {"approve-plan": "none"}})
        self.assertEqual(("none", "stop"), (got.levels["approve-plan"], got.checkpoints["approve-plan"]))
        self.assertEqual([], loaded.problems)

    def test_a_key_in_both_takes_the_table_entry_and_the_difference_is_noted(self):
        cases = (("delegate", "block", "block"), ("stop", "delegated", "delegated"),
                 ("delegate", "delegated", "delegated"), ("stop", "block", "block"),
                 ("delegate", "none", "none"), ("stop", "none", "none"),
                 ("delegate", "ask", "ask"), ("stop", "ask", "ask"))
        for checkpoint, level, want in cases:
            with self.subTest(checkpoint=checkpoint, level=level):
                loaded, got = self.effective({"version": 2, "checkpoints": {"approve-plan": checkpoint},
                                              "levels": {"approve-plan": level}})
                self.assertEqual(want, got.levels["approve-plan"])
                self.assertEqual("delegate" if want == "delegated" else "stop", got.checkpoints["approve-plan"])
                self.assertEqual([], loaded.problems)
                differs = {"delegate": "delegated", "stop": "block"}[checkpoint] != level
                self.assertEqual(1 if differs else 0, len(got.notes), got.notes)
                if differs:
                    self.assertIn("the level applies", got.notes[0])

    def test_a_checkpoint_word_is_read_as_a_level_and_the_translation_is_noted(self):
        loaded, got = self.effective({"version": 1, "checkpoints": {"approve-plan": "delegate", "beta": "stop"}})
        self.assertEqual({"approve-plan": "delegated", "beta": "block"}, self.declared(got))
        self.assertEqual([], loaded.problems + got.notes)  # a translation is reported apart from the problems
        self.assertEqual(2, len(got.translated), got.translated)
        self.assertEqual({("approve-plan", "delegate", "delegated"), ("beta", "stop", "block")}, set(got.translated))

    def test_a_key_in_both_is_one_level_and_is_not_also_translated(self):
        """One setting, one reading: the table entry is the level, so the checkpoint word beside it is not read a second
        time (increment G of ``2026-11-02-permission-system-consistency``)."""
        loaded, got = self.effective({"version": 2, "checkpoints": {"approve-plan": "delegate", "beta": "stop"},
                                      "levels": {"approve-plan": "delegated"}})
        self.assertEqual({"approve-plan": "delegated", "beta": "block"}, self.declared(got))
        self.assertEqual([("beta", "stop", "block")], list(got.translated))
        self.assertEqual([], loaded.problems + got.notes)

    def test_a_checkpoint_the_file_does_not_set_is_read_as_the_default_with_no_note(self):
        loaded, got = self.effective({"version": 1})
        self.assertEqual({"approve-plan": "block", "beta": "block"}, self.declared(got))
        self.assertEqual(([], ()), (loaded.problems + got.notes, got.translated))

    def test_a_table_entry_for_a_key_the_checkpoint_does_not_set_is_not_a_translation_and_has_no_note(self):
        loaded, got = self.effective({"version": 2, "levels": {"approve-plan": "none"}})
        self.assertEqual(([], ()), (loaded.problems + got.notes, got.translated))

    def test_a_checkpoint_of_delegate_for_a_key_that_cannot_delegate_is_noted_once(self):
        loaded, got = self.effective({"version": 1, "checkpoints": {"beta": "delegate"}})
        self.assertEqual("block", got.levels["beta"])
        self.assertEqual(1, len(got.notes), got.notes)
        self.assertIn("beta", got.notes[0])

    def test_a_table_entry_for_a_checkpoint_the_module_does_not_declare_does_not_delegate(self):
        self.put({"version": 2, "levels": {"approve-plan": "delegated"}})
        got = settings.effective(settings.load(self.store), (), ())
        self.assertEqual("delegated", got.levels["approve-plan"])
        self.assertNotIn("approve-plan", got.checkpoints)
        self.assertFalse(planapprovals.delegating(self.store, types.SimpleNamespace(checkpoints=())))

    def test_a_damaged_table_blocks_a_checkpoint_of_stop_too(self):
        for table in (["x"], {"Bad Key": "none"}):
            with self.subTest(table=table):
                loaded, got = self.effective({"version": 2, "checkpoints": {"approve-plan": "stop"},
                                              "levels": table})
                self.assertEqual(("block", "stop"), (got.levels["approve-plan"], got.checkpoints["approve-plan"]))
                self.assertEqual((), got.translated)

    def test_a_checkpoint_of_delegate_for_a_key_that_cannot_delegate_does_not_unlock_a_table_entry(self):
        for level in ("none", "delegated", "ask"):
            with self.subTest(level=level):
                loaded, got = self.effective({"version": 2, "checkpoints": {"beta": "delegate"},
                                              "levels": {"beta": level}})
                self.assertEqual(("block", "stop"), (got.levels["beta"], got.checkpoints["beta"]))
                self.assertTrue(any("beta" in note for note in got.notes), got.notes)

    def test_a_damaged_table_still_blocks_a_checkpoint_of_delegate(self):
        for table in (["x"], "delegated", {"Bad Key": "none"}):
            with self.subTest(table=table):
                loaded, got = self.effective({"version": 2, "checkpoints": {"approve-plan": "delegate"},
                                              "levels": table})
                self.assertEqual("block", got.levels["approve-plan"])
                self.assertEqual("stop", got.checkpoints["approve-plan"])

    def test_a_key_that_is_not_known_is_noted_and_ignored(self):
        loaded, got = self.effective({"version": 2, "levels": {"nope": "block", "wb run tool nothing": "block"}})
        self.assertNotIn("nope", got.levels)
        self.assertEqual(2, len(got.notes))

    def test_a_key_that_is_not_a_valid_name_blocks_the_whole_table(self):
        for key in ("Approve-Plan", "approve-plan ", "approve plan\n", "", "x" * 200, "a\tb"):
            with self.subTest(key=key):
                loaded, got = self.effective({"version": 2, "checkpoints": {"approve-plan": "delegate"},
                                              "levels": {key: "block", "approve-plan": "delegated"}})
                self.assertEqual(self.declared(got), {"approve-plan": "block", "beta": "block"})
                self.assertEqual("stop", got.checkpoints["approve-plan"])
                self.assertEqual({"block"}, self.owner_run_levels(got))
                self.assertEqual(1, len(loaded.problems))

    def test_a_known_key_that_no_checkpoint_declares_has_a_level(self):
        loaded, got = self.effective({"version": 2, "levels": {"wb install": "block"}})
        self.assertEqual("block", got.levels["wb install"])
        self.assertEqual([], loaded.problems + got.notes)

    def test_an_owner_run_argument_of_an_installed_command_is_a_key(self):
        self.put({"version": 2, "levels": {"wb run tool go": "block", "wb run tool other": "block"}})
        loaded = settings.load(self.store)
        got = settings.effective(loaded, ("approve-plan",), (), commands=(("tool", ("go",)),))
        self.assertEqual("block", got.levels["wb run tool go"])
        self.assertEqual(1, len(got.notes))
        self.assertIn("wb run tool other", got.notes[0])

    def test_an_agent_safe_key_reads_none_by_default(self):
        loaded, got = self.effective({"version": 2, "levels": {}})
        for name in ("wb verify", "wb preview install", "wb launch", "wb check", "wb plan-status", "wb settings"):
            with self.subTest(key=name):
                self.assertEqual("none", got.levels[name])
        self.assertEqual([], loaded.problems + got.notes)

    def test_an_agent_safe_key_reads_none_with_no_settings_at_all(self):
        got = settings.effective(settings.load(self.store), ("approve-plan",), ())
        self.assertEqual("none", got.levels["wb check"])
        self.assertEqual("block", got.levels["wb install"])

    def test_an_owner_may_tighten_an_agent_safe_key_to_block_with_no_note(self):
        loaded, got = self.effective({"version": 2, "levels": {"wb check": "block", "wb preview adopt": "none"}})
        self.assertEqual("block", got.levels["wb check"])
        self.assertEqual("none", got.levels["wb preview adopt"])
        self.assertEqual([], loaded.problems + got.notes)

    def test_a_level_an_agent_safe_key_does_not_offer_reads_as_block_with_a_note(self):
        for level in ("ask", "delegated"):
            with self.subTest(level=level):
                loaded, got = self.effective({"version": 2, "levels": {"wb check": level}})
                self.assertEqual("block", got.levels["wb check"])
                self.assertEqual(1, len(got.notes))
                self.assertIn("wb check", got.notes[0])

    def test_a_hook_entry_point_and_a_dispatcher_are_not_keys_and_are_noted_and_ignored(self):
        for name in ("wb gate", "wb agent-gate", "wb gate-command", "wb preview", "wb run", "wb delegate-approve-plan"):
            with self.subTest(key=name):
                loaded, got = self.effective({"version": 2, "levels": {name: "block"}})
                self.assertNotIn(name, got.levels)
                self.assertEqual(1, len(got.notes))
                self.assertIn(name, got.notes[0])

    def test_a_declared_argument_that_is_not_owner_run_is_a_key_that_reads_none(self):
        self.put({"version": 2, "levels": {"wb run tool look": "block"}})
        loaded = settings.load(self.store)
        got = settings.effective(loaded, ("approve-plan",), (), commands=(("tool", ("go",), ("go", "look")),))
        self.assertEqual("block", got.levels["wb run tool look"])
        self.assertEqual("block", got.levels["wb run tool go"])
        again = settings.effective(settings.load(self.store), ("approve-plan",), (),
                                   commands=(("tool", ("go",), ("go", "look", "see")),))
        self.assertEqual("none", again.levels["wb run tool see"])

    def test_the_agent_safe_keys_can_be_left_out(self):
        loaded = settings.load(self.store)
        got = settings.effective(loaded, ("approve-plan",), (), agent=False)
        self.assertNotIn("wb check", got.levels)
        self.assertIn("wb install", got.levels)

    def test_a_floor_action_cannot_be_named(self):
        for stop in floor.FLOOR:
            with self.subTest(stop=stop.id):
                loaded, got = self.effective({"version": 2, "levels": {stop.id: "none"}})
                self.assertEqual(1, len(loaded.problems))
                self.assertIn("floor", loaded.problems[0])
                self.assertNotIn(stop.id, got.levels)

    def test_a_level_a_key_does_not_offer_reads_as_block_with_a_note(self):
        for level in ("ask", "none", "delegated"):
            with self.subTest(level=level):
                loaded, got = self.effective({"version": 2, "levels": {"beta": level}})
                self.assertEqual("block", got.levels["beta"])
                self.assertEqual(1, len(got.notes))
                self.assertIn("beta", got.notes[0])

    def test_rerender_offers_block_only_and_any_other_level_reads_block_with_a_note(self):
        """``docs/decisions/2026-10-27-rerender-is-terminal-only``: the write is terminal-only, so no level but ``block`` is
        offered, and a level the owner writes for it is read as ``block`` with a note, as for any level a key does not offer."""
        key = levels.registry()["wb rerender"]
        self.assertEqual((("block",), "block"), (key.offers, key.default))
        self.assertEqual("block", self.effective({"version": 2, "levels": {}})[1].levels["wb rerender"])
        for level in ("ask", "none", "delegated"):
            with self.subTest(level=level):
                got = self.effective({"version": 2, "levels": {"wb rerender": level}})[1]
                self.assertEqual("block", got.levels["wb rerender"])
                self.assertEqual(1, len(got.notes))
                self.assertIn("wb rerender", got.notes[0])

    def test_approve_and_pin_offer_ask_and_none_but_not_delegated(self):
        for key in ("wb approve", "wb pin"):
            with self.subTest(key=key):
                for level in ("none", "ask"):
                    self.assertEqual(level, self.effective({"version": 2, "levels": {key: level}})[1].levels[key])
                got = self.effective({"version": 2, "levels": {key: "delegated"}})[1]
                self.assertEqual("block", got.levels[key])
                self.assertEqual(1, len(got.notes))

    def test_the_four_installer_commands_with_a_preview_offer_ask_and_none_but_not_delegated(self):
        # Plan 2026-11-02-permission-levels-for-every-command, increment B.
        for key in ("wb install", "wb adopt", "wb upgrade", "wb add"):
            with self.subTest(key=key):
                for level in ("ask", "none"):
                    got = self.effective({"version": 2, "levels": {key: level}})[1]
                    self.assertEqual(level, got.levels[key])
                    self.assertEqual([], got.notes)
                got = self.effective({"version": 2, "levels": {key: "delegated"}})[1]
                self.assertEqual("block", got.levels[key])
                self.assertEqual(1, len(got.notes))

    def test_an_invalid_key_is_reported_and_escaped(self):
        loaded, got = self.effective({"version": 2, "levels": {"Bad Key\x1b[31m": "block", "x" * 200: "block"}})
        self.assertEqual(2, len(loaded.problems))
        for text in loaded.problems:
            self.assertNotIn("\x1b", text)

    def test_a_key_with_a_trailing_newline_is_not_valid(self):
        loaded, _ = self.effective({"version": 2, "levels": {"approve-plan\n": "delegated"}})
        self.assertEqual(1, len(loaded.problems))

    def delegating(self, document):
        self.put(document)
        return planapprovals.delegating(self.store, types.SimpleNamespace(checkpoints=("approve-plan",)))

    def test_only_a_sound_delegated_reading_makes_the_plan_approval_delegate(self):
        self.assertTrue(self.delegating({"version": 1, "checkpoints": {"approve-plan": "delegate"}}))
        self.assertTrue(self.delegating({"version": 2, "levels": {"approve-plan": "delegated"}}))
        self.assertTrue(self.delegating({"version": 2, "checkpoints": {"approve-plan": "delegate"},
                                         "levels": {"approve-plan": "delegated"}}))
        # The table wins over a checkpoint of delegate: any other level, and any unreadable one, is not delegating.
        for level in ("block", "ask", "none", "DELEGATED", "", None, True, ["delegated"]):
            with self.subTest(level=level):
                self.assertFalse(self.delegating({"version": 2, "checkpoints": {"approve-plan": "delegate"},
                                                  "levels": {"approve-plan": level}}))
        for levels in ([], "delegated", None):
            with self.subTest(levels=levels):
                self.assertFalse(self.delegating({"version": 2, "checkpoints": {"approve-plan": "delegate"},
                                                  "levels": levels}))

    def test_the_table_cannot_make_a_key_less_strict_than_its_default(self):
        for level in ("ask", "none", "delegated"):
            with self.subTest(level=level):
                _, got = self.effective({"version": 2, "levels": {"beta": level, "approve-plan": level}})
                self.assertEqual("block", got.levels["beta"])
                self.assertEqual("stop", got.checkpoints["beta"])


class IncrementVerdictTest(SettingsBase):
    """Plan ``2026-12-08-continue-increments-without-the-owner``, increment C: the checkpoint ``increment-verdict`` (decision
    ``2026-12-08-the-increment-verdict-is-a-checkpoint-the-owner-may-relax``, item 1). Only the owner's personal settings set it:
    ``effective`` reads the guarded store's file and the module's declaration and nothing of the project, so no project file is
    an input here, and the module's declaration names the checkpoint but gives it no level."""

    CHECKPOINTS = ("approve-plan", "increment-verdict", "beta")

    def effective(self, document=None, checkpoints=CHECKPOINTS):
        if document is not None:
            self.put(document)
        loaded = settings.load(self.store)
        return loaded, settings.effective(loaded, checkpoints, ())

    def test_with_no_settings_it_reads_block_and_stops(self):
        for document in (None, {"version": 1}, {"version": 3, "floor": [], "levels": {}}):
            with self.subTest(document=document):
                loaded, got = self.effective(document)
                self.assertEqual(("block", "stop"), (got.levels["increment-verdict"], got.checkpoints["increment-verdict"]))
                self.assertEqual([], loaded.problems + got.notes)

    def test_delegated_and_none_are_taken_from_the_personal_table(self):
        for level, word in (("delegated", "delegate"), ("none", "stop"), ("block", "stop")):
            with self.subTest(level=level):
                loaded, got = self.effective({"version": 3, "floor": [], "levels": {"increment-verdict": level}})
                self.assertEqual([], loaded.problems + got.notes)
                self.assertEqual((level, word), (got.levels["increment-verdict"], got.checkpoints["increment-verdict"]))

    def test_ask_reads_as_block_with_a_note(self):
        loaded, got = self.effective({"version": 3, "floor": [], "levels": {"increment-verdict": "ask"}})
        self.assertEqual("block", got.levels["increment-verdict"])
        self.assertEqual(1, len(got.notes), got.notes)
        self.assertIn("increment-verdict", got.notes[0])
        self.assertIn("not offered", got.notes[0])

    def test_a_version_1_checkpoint_of_delegate_reads_as_delegated_with_no_note(self):
        loaded, got = self.effective({"version": 1, "checkpoints": {"increment-verdict": "delegate"}})
        self.assertEqual([], loaded.problems + got.notes)
        self.assertEqual(("delegated", "delegate"), (got.levels["increment-verdict"], got.checkpoints["increment-verdict"]))
        self.assertIn(("increment-verdict", "delegate", "delegated"), got.translated)

    def test_delegate_still_has_no_effect_for_any_other_checkpoint(self):
        _, got = self.effective({"version": 1, "checkpoints": {"beta": "delegate", "increment-verdict": "delegate"}})
        self.assertEqual(("block", "stop"), (got.levels["beta"], got.checkpoints["beta"]))
        self.assertEqual(["settings set the checkpoint beta to delegate; delegation has no effect for it, so it stops"], got.notes)

    def test_no_named_profile_relaxes_it(self):
        for profile in settings.PROFILES:
            with self.subTest(profile=profile):
                loaded, got = self.effective({"version": 3, "floor": [], "profile": profile})
                self.assertEqual([], loaded.problems)
                self.assertEqual("block", got.levels["increment-verdict"])
                self.assertNotIn("increment-verdict", dict(got.profiled))

    def test_a_module_command_mapped_to_it_cannot_carry_it_or_add_ask(self):
        """A module's command that maps an owner-run argument to the checkpoint is ignored for it: the checkpoint stays a rule the
        agent follows, offers no ``ask``, and no profile, ``trusting`` included, relaxes it; the argument keeps its own key
        (review finding F1 of increment C)."""
        commands = (("tool", ("go",), ("go",), (("go", ("ask", "none")),), (("go", "increment-verdict"),)),)
        key = levels.registry(self.CHECKPOINTS, commands)["increment-verdict"]
        self.assertEqual((("block", "delegated", "none"), "", ("run-increment",)), (key.offers, key.carried_by, key.stated_by))
        self.assertIn("wb run tool go", levels.registry(self.CHECKPOINTS, commands))
        for profile in settings.PROFILES:
            with self.subTest(profile=profile):
                self.put({"version": 3, "floor": [], "profile": profile})
                got = settings.effective(settings.load(self.store), self.CHECKPOINTS, (), commands)
                self.assertEqual("block", got.levels["increment-verdict"])
        self.put({"version": 3, "floor": [], "levels": {"increment-verdict": "ask"}})
        got = settings.effective(settings.load(self.store), self.CHECKPOINTS, (), commands)
        self.assertEqual("block", got.levels["increment-verdict"])

    def test_the_delegable_checkpoints_are_the_plan_approval_and_the_increment_verdict(self):
        self.assertEqual(("approve-plan", "increment-verdict"), settings.DELEGABLE)


class FloorIsNotInTheFileTest(SettingsBase):
    # Structural, not behavioural: effective_stops takes nothing from the file, which
    # test_floor checks by its imports. These tests keep that true if a caller is added,
    # and check that the loaded settings expose no stops to be misused.
    def test_the_loaded_settings_expose_no_stops(self):
        settings.initialize(self.store)
        loaded = settings.load(self.store)
        self.assertEqual(set(loaded._fields), {"checkpoints", "problems", "caps", "levels", "levels_blocked", "profile", "delegate_profiles", "status_line"})
        self.assertFalse(any("stop" in name.lower() and name != "checkpoint"
                             for name in dir(loaded) if not name.startswith("_")))
        self.assertNotIn("floor", loaded.checkpoints)

    def test_damaging_or_emptying_the_floor_copy_changes_nothing(self):
        before = floor.effective_stops()
        for document in ({"version": 1, "floor": []}, {"version": 1}, {"version": 1, "floor": ["x"]},
                         {"version": 1, "floor": "none"}):
            with self.subTest(document=document):
                self.put(document)
                loaded = settings.load(self.store)
                self.assertEqual(loaded.problems, [])
                self.assertEqual(floor.effective_stops(), before)
                self.assertEqual(floor.effective_stops(), floor.FLOOR)

    def test_deleting_the_file_changes_nothing(self):
        settings.initialize(self.store)
        os.unlink(os.path.join(self.root, "settings"))
        self.assertEqual(floor.effective_stops(), floor.FLOOR)


class ProfileTest(SettingsBase):
    """Named risk profiles (decision 10 of ``2026-11-03-delegated-for-an-action-key-and-named-risk-profiles``), version 3."""

    def key(self, klass, offers, default="block", name="k", agent=False):
        return types.SimpleNamespace(name=name, klass=klass, offers=("block",) + tuple(offers), default=default, agent=agent)

    def effective(self, document, checkpoints=("approve-plan", "beta")):
        self.put(document)
        loaded = settings.load(self.store)
        return loaded, settings.effective(loaded, checkpoints, ())

    def test_the_profiles_are_three_and_cautious_changes_nothing(self):
        self.assertEqual(("cautious", "balanced", "trusting"), settings.PROFILES)
        for klass in (levels.READS, levels.PROJECT, levels.GOVERNS):
            self.assertIsNone(settings.profile_level("cautious", self.key(klass, ("delegated", "ask", "none"))))

    def test_balanced_sets_a_project_key_to_ask_only_where_it_offers_ask(self):
        self.assertEqual("ask", settings.profile_level("balanced", self.key(levels.PROJECT, ("ask", "none"))))
        self.assertIsNone(settings.profile_level("balanced", self.key(levels.PROJECT, ("none",))))
        self.assertEqual("ask", settings.profile_level("balanced", self.key(levels.PROJECT, ("delegated", "ask"))))
        self.assertIsNone(settings.profile_level("balanced", self.key(levels.GOVERNS, ("ask", "none"))))
        self.assertIsNone(settings.profile_level("balanced", self.key(levels.READS, ("none",), default="none")))

    def test_trusting_prefers_delegated_for_project_and_stops_at_ask_for_governs(self):
        self.assertEqual("delegated", settings.profile_level("trusting", self.key(levels.PROJECT, ("delegated", "ask", "none"))))
        self.assertEqual("ask", settings.profile_level("trusting", self.key(levels.PROJECT, ("ask", "none"))))
        self.assertIsNone(settings.profile_level("trusting", self.key(levels.PROJECT, ("none",))))
        self.assertEqual("ask", settings.profile_level("trusting", self.key(levels.GOVERNS, ("delegated", "ask", "none"))))
        self.assertIsNone(settings.profile_level("trusting", self.key(levels.GOVERNS, ("none",))))
        self.assertIsNone(settings.profile_level("trusting", self.key(levels.READS, ("none",), default="none")))

    def test_no_profile_sets_none_or_a_level_stricter_than_the_keys_default(self):
        for profile in settings.PROFILES:
            for klass in (levels.READS, levels.PROJECT, levels.GOVERNS):
                with self.subTest(profile=profile, klass=klass):
                    got = settings.profile_level(profile, self.key(klass, ("delegated", "ask", "none")))
                    self.assertNotEqual("none", got)
                    self.assertIsNone(settings.profile_level(profile, self.key(klass, ("delegated", "ask", "none"),
                                                                              default="none")))

    def test_a_version_3_file_reads_its_profile_and_a_missing_one_is_none(self):
        loaded, _ = self.effective({"version": 3, "levels": {}, "profile": "balanced"})
        self.assertEqual("balanced", loaded.profile)
        self.assertEqual([], loaded.problems)
        loaded, _ = self.effective({"version": 3, "levels": {}})
        self.assertIsNone(loaded.profile)

    def test_the_older_versions_still_read_and_a_profile_in_them_is_an_unknown_entry(self):
        for version in (1, 2):
            with self.subTest(version=version):
                loaded, got = self.effective({"version": version, "floor": [], "profile": "trusting"})
                self.assertIsNone(loaded.profile)
                self.assertTrue(any("unknown entry" in text for text in loaded.problems))
                self.assertEqual("block", got.levels["approve-plan"])

    def test_a_version_3_file_reads_levels_like_version_2(self):
        loaded, got = self.effective({"version": 3, "levels": {"approve-plan": "delegated"}})
        self.assertEqual("delegated", got.levels["approve-plan"])

    def test_an_unknown_profile_reads_every_key_as_block_and_is_reported(self):
        for value in ("reckless", "Trusting", "", None, 3, ["trusting"]):
            with self.subTest(value=value):
                loaded, got = self.effective({"version": 3, "levels": {"approve-plan": "ask"}, "profile": value})
                self.assertIsNone(loaded.profile)
                self.assertTrue(loaded.levels_blocked)
                self.assertTrue(any("profile" in text for text in loaded.problems))
                agent = set(levels.agent_keys())
                self.assertEqual({"block"}, {level for name, level in got.levels.items() if name not in agent})
                self.assertEqual((), got.profiled)

    def test_trusting_sets_the_governs_keys_that_offer_ask_and_nothing_else(self):
        _, got = self.effective({"version": 3, "levels": {}, "profile": "trusting"})
        self.assertEqual("ask", got.levels["approve-plan"])
        self.assertEqual("ask", got.levels["wb release-approvals"])
        self.assertEqual("ask", got.levels["wb install"])  # a project key that offers ask since increment B
        self.assertEqual("ask", got.levels["wb attach"])  # a project key that offers ask since increment C of the successor plan
        self.assertEqual("block", got.levels["wb rerender"])
        self.assertIn(("approve-plan", "ask"), got.profiled)
        self.assertIn(("wb install", "ask"), got.profiled)
        self.assertNotIn("none", {level for _, level in got.profiled})
        self.assertEqual([], got.notes)

    def test_balanced_sets_the_project_keys_that_offer_ask_and_changes_nothing_else(self):
        _, got = self.effective({"version": 3, "levels": {}, "profile": "balanced"})
        _, plain = self.effective({"version": 3, "levels": {}})
        changed = {name for name in got.levels if got.levels[name] != plain.levels[name]}
        self.assertEqual({"wb install", "wb adopt", "wb upgrade", "wb add", "wb attach", "wb recover"}, changed)
        self.assertEqual({"ask"}, {got.levels[name] for name in changed})
        self.assertEqual({(name, "ask") for name in changed}, set(got.profiled))

    def test_a_key_entry_overrides_the_profile_in_either_direction(self):
        _, got = self.effective({"version": 3, "profile": "trusting",
                                 "levels": {"approve-plan": "delegated", "wb release-approvals": "block"}})
        self.assertEqual("delegated", got.levels["approve-plan"])
        self.assertEqual("block", got.levels["wb release-approvals"])
        self.assertNotIn("approve-plan", [name for name, _ in got.profiled])
        self.assertNotIn("wb release-approvals", [name for name, _ in got.profiled])

    def test_a_profile_does_not_touch_an_agent_safe_key_or_a_floor_action(self):
        _, got = self.effective({"version": 3, "levels": {}, "profile": "trusting"})
        for name in levels.agent_keys():
            self.assertEqual("none", got.levels[name])
        for stop in floor.FLOOR:
            self.assertNotIn(stop.id, got.levels)

    def test_a_profile_leaves_the_delegate_reading_of_a_checkpoint_at_stop_unless_the_level_is_delegated(self):
        _, got = self.effective({"version": 3, "levels": {}, "profile": "trusting"})
        self.assertEqual("stop", got.checkpoints["approve-plan"])

    def test_a_checkpoint_reading_beats_the_profile(self):
        """The order is table entry, then a version 1 style checkpoint word, then the profile, then the default."""
        for word, level in (("stop", "block"), ("delegate", "delegated")):
            with self.subTest(word=word):
                _, got = self.effective({"version": 3, "levels": {}, "profile": "trusting",
                                         "checkpoints": {"approve-plan": word}})
                self.assertEqual(level, got.levels["approve-plan"])
                self.assertNotIn("approve-plan", [name for name, _ in got.profiled])

    def test_the_seed_names_no_profile(self):
        settings.seed(self.store)
        self.assertNotIn("profile", json.loads(self.raw()))
        self.assertIsNone(settings.load(self.store).profile)


class KindTest(SettingsBase):
    def test_absent_file_dir_and_link(self):
        self.assertIsNone(self.store.kind("settings"))
        self.assertIsNone(self.store.kind("packages/none/record"))
        self.assertEqual(self.store.kind("packages"), "dir")
        self.put({})
        self.assertEqual(self.store.kind("settings"), "file")
        os.symlink(self.base, os.path.join(self.root, "last"))
        self.assertEqual(self.store.kind("last"), "symlink")

    def test_a_link_on_the_way_is_refused_not_followed(self):
        with open(os.path.join(self.base, "secret"), "wb") as handle:
            handle.write(b"x")
        os.symlink(self.base, os.path.join(self.root, "packages", "link"))
        with self.assertRaises(safefs.SafeFsError):
            self.store.kind("packages/link/secret")

    def test_a_file_on_the_way_is_refused(self):
        self.put({})
        with self.assertRaises(safefs.SafeFsError):
            self.store.kind("settings/inside")

    def test_bad_paths_are_refused(self):
        for rel in ("", "../x", "/x", "a/../b", ".git"):
            with self.subTest(rel=rel):
                with self.assertRaises(safefs.SafeFsError):
                    self.store.kind(rel)


if __name__ == "__main__":
    unittest.main()


class DelegateProfilesTest(SettingsBase):
    """``delegate_profiles``: version 4 of the file (plan `2026-11-04-review-profiles`, increment I)."""

    def load(self, value="absent", version=4, **more):
        document = {"version": version, "floor": []}
        if value != "absent":
            document["delegate_profiles"] = value
        document.update(more)
        self.put(document)
        return settings.load(self.store)

    def test_it_is_absent_by_default_and_a_new_file_is_still_seeded_at_version_3(self):
        self.assertIsNone(self.load().delegate_profiles)
        self.assertIsNone(self.load(version=3).delegate_profiles)
        self.assertEqual(3, settings.VERSION)
        self.assertEqual((1, 2, 3, 4, 5), settings.VERSIONS)

    def test_any_and_a_list_of_names_are_read(self):
        self.assertEqual("any", self.load("any").delegate_profiles)
        self.assertEqual(("quick",), self.load(["quick"]).delegate_profiles)
        self.assertEqual(("standard", "quick", "deep"), self.load(["standard", "quick", "deep"]).delegate_profiles)
        names = ["p%d" % n for n in range(8)]
        self.assertEqual(tuple(names), self.load(names).delegate_profiles)

    def test_every_other_value_is_invalid_with_a_problem_and_is_never_read_as_any(self):
        for value in ([], ["any"], ["quick", "any"], ["quick", "quick"], [1], ["quick", None], [["quick"]], "quick", "", "ANY", 1,
                      True, None, {}, {"quick": 1}, ["p%d" % n for n in range(9)], ["Quick"], [""], ["a b"], ["x" * 33], ["-x"]):
            with self.subTest(value=value):
                loaded = self.load(value)
                self.assertEqual(settings.INVALID, loaded.delegate_profiles)
                self.assertNotEqual("any", loaded.delegate_profiles)
                self.assertEqual(1, sum("delegate_profiles" in text for text in loaded.problems), loaded.problems)

    def test_the_entry_in_a_file_of_an_older_version_is_invalid_and_not_ignored(self):
        for version in (1, 2, 3):
            with self.subTest(version=version):
                loaded = self.load(["quick"], version=version)
                self.assertEqual(settings.INVALID, loaded.delegate_profiles)
                self.assertTrue(any("version 4" in text for text in loaded.problems), loaded.problems)
                self.assertEqual(1, len(loaded.problems), loaded.problems)  # no second note that calls the entry unknown

    def test_version_4_accepts_everything_version_3_accepts(self):
        extra = {"profile": "balanced", "levels": {"approve-plan": "ask"}, "caps": {"rounds": 4},
                 "checkpoints": {"approve-plan": "delegate"}}
        three, four = self.load(version=3, **extra), self.load(version=4, **extra)
        self.assertEqual((three.profile, three.levels, three.caps, three.checkpoints, three.problems),
                         (four.profile, four.levels, four.caps, four.checkpoints, four.problems))
        self.assertEqual("balanced", four.profile)

    def test_version_5_reads_it_as_version_4_does(self):
        self.assertEqual(("quick",), self.load(["quick"], version=5).delegate_profiles)
        self.assertEqual("any", self.load("any", version=5).delegate_profiles)
        self.assertEqual(settings.INVALID, self.load([], version=5).delegate_profiles)

    def test_a_version_after_5_is_still_unsupported_and_stops_everything(self):
        loaded = self.load(["quick"], version=6)
        self.assertTrue(loaded.problems and loaded.problems[0].startswith("settings have an unsupported version"))
        self.assertIsNone(loaded.delegate_profiles)

    def test_the_other_entries_do_not_set_it(self):
        loaded = self.load(levels={"delegate_profiles": "ask"}, checkpoints={"delegate_profiles": "delegate"})
        self.assertIsNone(loaded.delegate_profiles)

    def test_a_damaged_file_leaves_it_unset(self):
        self.put(b"{ not json")
        self.assertIsNone(settings.load(self.store).delegate_profiles)


class StatusLineOptInTest(SettingsBase):
    """``status_line``: version 5 of the file, the owner's opt-in to one module's status line (decision
    ``2026-12-22-modules-declare-advisory-hooks-and-a-status-line``, point 7)."""

    def load(self, value="absent", version=5, **more):
        document = {"version": version, "floor": []}
        if value != "absent":
            document["status_line"] = value
        document.update(more)
        self.put(document)
        return settings.load(self.store)

    def test_it_is_absent_by_default(self):
        loaded = self.load()
        self.assertIsNone(loaded.status_line)
        self.assertEqual([], loaded.problems)

    def test_a_package_and_module_name_is_read(self):
        loaded = self.load("workbench/safe-git")
        self.assertEqual("workbench/safe-git", loaded.status_line)
        self.assertEqual([], loaded.problems)

    def test_any_other_value_is_ignored_with_a_note(self):
        for value in ("", "safe-git", "workbench/", "/safe-git", "workbench/safe-git/x", "Workbench/safe-git", "a b/c",
                      "workbench/" + "x" * 65, 1, None, True, ["workbench/safe-git"], {}):
            with self.subTest(value=value):
                loaded = self.load(value)
                self.assertIsNone(loaded.status_line)
                self.assertEqual(1, sum("status_line" in text for text in loaded.problems), loaded.problems)
                self.assertFalse(loaded.levels_blocked)

    def test_in_a_file_of_version_4_or_older_it_is_an_unknown_entry(self):
        for version in (1, 2, 3, 4):
            with self.subTest(version=version):
                loaded = self.load("workbench/safe-git", version=version)
                self.assertIsNone(loaded.status_line)
                self.assertEqual(["settings have an unknown entry status_line, which is ignored"], loaded.problems)

    def test_version_5_reads_everything_version_4_holds_the_same_way(self):
        extra = {"profile": "balanced", "levels": {"approve-plan": "ask"}, "caps": {"rounds": 4},
                 "checkpoints": {"approve-plan": "delegate"}, "delegate_profiles": ["quick"]}
        four, five = self.load(version=4, **extra), self.load(version=5, **extra)
        self.assertEqual((four.profile, four.levels, four.caps, four.checkpoints, four.problems, four.delegate_profiles,
                          four.levels_blocked),
                         (five.profile, five.levels, five.caps, five.checkpoints, five.problems, five.delegate_profiles,
                          five.levels_blocked))
        self.assertEqual(("quick",), five.delegate_profiles)

    def test_a_new_file_is_still_seeded_at_version_3(self):
        self.assertEqual(3, settings.VERSION)


class ProfilesFileTest(SettingsBase):
    """``settings.read_profiles``: the owner's ``review-profiles.json`` read from the guarded store by the installer."""

    GOOD = {"format": 1, "profiles": {"quick": {"bridge": "bridge-a", "effort": "low"}},
            "ladders": {"first": ["quick"], "second": ["quick"]}}

    def put_profiles(self, data):
        with open(os.path.join(self.root, "review-profiles.json"), "wb") as handle:
            handle.write(data if isinstance(data, bytes) else json.dumps(data).encode())

    def test_a_good_file_is_read_with_the_engines_rules(self):
        self.put_profiles(self.GOOD)
        self.assertEqual({"quick"}, set(settings.read_profiles(self.store).profiles))

    def test_the_installer_takes_the_ladder_keys_from_the_file_and_knows_no_kind_of_review(self):
        keys = {"one": ["quick"], "two-three": ["quick"], "x": ["quick"]}
        self.put_profiles(dict(self.GOOD, ladders=keys))
        self.assertEqual(set(keys), set(settings.read_profiles(self.store).ladders))
        self.put_profiles(dict(self.GOOD, ladders={}))
        self.assertEqual({}, settings.read_profiles(self.store).ladders)

    def test_a_ladder_of_any_length_up_to_five_is_read_because_the_single_rung_belongs_to_an_engine(self):
        body = dict(self.GOOD, profiles={"quick": {"bridge": "bridge-a"}, "deep": {"bridge": "bridge-a"}},
                    ladders={"any-key": ["quick", "deep"]})
        self.put_profiles(body)
        self.assertEqual(("quick", "deep"), settings.read_profiles(self.store).ladders["any-key"])

    def test_the_rules_of_the_file_and_of_the_ladders_still_apply(self):
        for body in (dict(self.GOOD, ladders={"first": ["absent"]}), dict(self.GOOD, ladders={"first": []}),
                     dict(self.GOOD, ladders={"first": ["quick"] * 6}), dict(self.GOOD, ladders=[]), dict(self.GOOD, format=2),
                     dict(self.GOOD, extra=1)):
            with self.subTest(body=body):
                self.put_profiles(body)
                with self.assertRaises(profiles.ProfileError):
                    settings.read_profiles(self.store)

    def test_a_missing_file_a_damaged_one_and_one_that_is_not_a_regular_file_are_refused_naming_the_file(self):
        for prepare in (lambda: None, lambda: self.put_profiles(b"{"), lambda: self.put_profiles(b"\xff"),
                        lambda: (self.put_profiles(b"x"), os.unlink(os.path.join(self.root, "review-profiles.json")),
                                 os.mkdir(os.path.join(self.root, "review-profiles.json")))):
            with self.subTest():
                prepare()
                with self.assertRaises(profiles.ProfileError) as caught:
                    settings.read_profiles(self.store)
                self.assertIn("review-profiles.json", str(caught.exception))
                if os.path.isdir(os.path.join(self.root, "review-profiles.json")):
                    os.rmdir(os.path.join(self.root, "review-profiles.json"))
                elif os.path.exists(os.path.join(self.root, "review-profiles.json")):
                    os.unlink(os.path.join(self.root, "review-profiles.json"))

    def test_a_file_over_the_bound_is_refused_without_being_parsed(self):
        self.put_profiles(b" " * (profiles.MAX_BYTES + 1))
        with self.assertRaises(profiles.ProfileError):
            settings.read_profiles(self.store)

    def test_the_text_of_the_file_is_never_in_the_refusal(self):
        self.put_profiles(b'{"format": 1, "profiles": {"planted-text-in-the-file": 5}, "ladders": {}}')
        with self.assertRaises(profiles.ProfileError) as caught:
            settings.read_profiles(self.store)
        self.assertNotIn("planted-text", str(caught.exception))
