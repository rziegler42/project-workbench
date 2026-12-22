"""The owner's personal settings, kept in the guarded store as the file ``settings``.

The document is strict JSON::

    {"caps": {"<name>": <integer>}, "checkpoints": {"<name>": "stop" | "delegate"},
     "floor": ["<id>", ...], "levels": {"<key>": "block" | "ask" | "delegated" | "none"},
     "profile": "cautious" | "balanced" | "trusting", "delegate_profiles": "any" | ["<profile name>", ...],
     "status_line": "<package>/<module>", "version": 1 | 2 | 3 | 4 | 5}

``levels`` exists in versions 2 to 5, ``profile`` in versions 3 to 5, ``delegate_profiles`` in versions 4 and 5 and
``status_line`` only in version 5 (``docs/specs/command-permissions.md``). The reader accepts versions 1 to 5; a new file is seeded at version 3 as ``{"floor": [...], "levels": {}, "version": 3}``, with no ``checkpoints``
object and no ``profile`` (no profile reads as ``cautious``). A ``checkpoints`` object is read for a file seeded earlier and is never
written.

* ``checkpoints`` names the checkpoints the owner has set. A checkpoint that is missing,
  malformed or set to anything but ``delegate`` reads as ``stop``, so with no settings
  every checkpoint stops. Checkpoint names are defined by a way of working, not here.
* ``levels`` is optional. It maps a key to the level the owner chose. A value that is not one of the four levels,
  a key that is not valid, or a ``levels`` that is not an object reads as ``block``. In this version a key is a
  checkpoint the process module declares; ``stop`` reads as ``block`` and ``delegate`` as ``delegated``, a key set
  in both takes the table entry, and a checkpoint is only a fallback for a key the table does not name. ``delegated``, ``ask`` and ``none`` are offered by ``approve-plan``;
  ``delegated`` and ``none`` by ``increment-verdict``; ``none`` is also offered
  by an agent-safe action and a declared module argument that is not owner-run (``levels``); an owner-run argument of a
  module's command offers the levels its declaration names in ``levels`` (``ask`` and ``none``); any other key reads a
  level it does not offer as ``block`` with a note.
* ``profile`` is optional (version 3). It names a risk appetite for a class of keys (decision 10 of
  ``2026-11-03-delegated-for-an-action-key-and-named-risk-profiles``): ``profile_level`` says what it sets for a key. A key's
  entry in ``levels`` wins over it in either direction. A name that is not one of ``PROFILES`` reads every key as ``block``, like a
  damaged table, and is reported.
* ``delegate_profiles`` is optional (versions 4 and 5). It limits a delegated plan approval to a review whose last round asked for the
  request of a listed profile of the owner's ``review-profiles.json`` (decision
  ``2026-11-04-delegated-approval-checks-the-profile-of-the-last-round``). Absent, or ``"any"``, it limits nothing. Otherwise it is a
  list of 1 to 8 distinct names. Every other value, and the entry in a file of an older version, is ``INVALID``: a delegated approval
  is refused and the entry is reported, and it is never read as ``any``.
* ``status_line`` is optional (version 5 only). It names, as ``<package>/<module>``, the module whose declared status line a
  clone receives at attach and at a rerender (decision ``2026-12-22-modules-declare-advisory-hooks-and-a-status-line``, point
  7). Absent, no status line is rendered. Any other value is reported and ignored, so no status line is rendered, and it sets
  no level. In a file of an older version it is an unknown entry, ignored with a note. It is not in the table digest.
* ``caps`` is optional. It holds the owner's value for each loop cap a process module declares.
  The loader keeps a valid name with an integer value; ``effective`` judges the value against
  the module's ceiling and falls back to the module's default with a note.
* ``floor`` is a copy of the compiled floor's ids, written at seeding so the owner and a
  harness can read it. It is informational: nothing reads it to decide what applies,
  and deleting or emptying it changes nothing (see ``floor.py``).

A missing file is seeded. A damaged file is never overwritten: it is reported and every
checkpoint behaves as ``stop`` until the owner repairs it.

Limit, accepted on purpose: between the check that the file is absent and the atomic write
of the seed, a file created in that moment is replaced. Only the owner's own account can
create it, and the loss is a hand edit made in the same instant.
"""

import collections
import json
import re

from . import declarations, floor, levels as keyset
from .wbkit import jsonstrict, profiles, safefs

SETTINGS = "settings"
VERSION = 3  # the version written at seeding: the table and the profile, not the version 1 checkpoints object
VERSIONS = (1, 2, 3, 4, 5)  # the versions the reader accepts
LEVELS_VERSIONS = (2, 3, 4, 5)  # the versions that hold a ``levels`` table
PROFILE_VERSIONS = (3, 4, 5)  # the versions that hold a risk ``profile``
DELEGATE_PROFILES_VERSION = 4  # the first version that holds ``delegate_profiles``
DELEGATE_PROFILES_VERSIONS = (4, 5)  # the versions that hold it
DELEGATE_PROFILES = "delegate_profiles"
STATUS_LINE_VERSION = 5  # the one version that holds ``status_line``
STATUS_LINE = "status_line"
_STATUS_LINE_RE = re.compile(r"([a-z][a-z0-9-]{0,63})/([a-z][a-z0-9-]{0,63})\Z")
MAX_DELEGATE_PROFILES = 8
ANY = "any"
INVALID = "invalid"  # what ``Settings.delegate_profiles`` holds for an entry that is damaged: not ``None``, and never ``any``
PROFILES = ("cautious", "balanced", "trusting")
# What a profile asks for, by danger class, most relaxed offered level first. ``none`` is never asked for, ``delegated`` is never
# asked for a ``governs`` key, and the floor is not a key (decision 10 of the record named above).
_PROFILE_WANTS = {
    "balanced": {keyset.PROJECT: (keyset.ASK,)},
    "trusting": {keyset.PROJECT: (keyset.DELEGATED, keyset.ASK), keyset.GOVERNS: (keyset.ASK,)},
}
STOP, DELEGATE = "stop", "delegate"
BLOCK, ASK, DELEGATED, NONE = keyset.BLOCK, keyset.ASK, keyset.DELEGATED, keyset.NONE
LEVELS = keyset.LEVELS  # strictest first
# A key is a checkpoint name or a command in the ``wb`` spelling, for example ``wb install``.
_KEY_RE = re.compile(r"[a-z][a-z0-9-]*( [a-z][a-z0-9-]*)*\Z")
MAX_KEY = 96
_FLOOR_IDS = frozenset(stop.id for stop in floor.FLOOR)
# The checkpoints for which ``delegate`` has an effect: the plan approval (``wb delegate-approve-plan``) and, since decision
# ``2026-12-08-the-increment-verdict-is-a-checkpoint-the-owner-may-relax``, the increment verdict; any other name stops.
APPROVE_PLAN = keyset.APPROVE_PLAN
INCREMENT_VERDICT = keyset.INCREMENT_VERDICT
DELEGABLE = (APPROVE_PLAN, INCREMENT_VERDICT)

# `delegate_profiles` is ``None`` (no entry: reads as ``any``), ``ANY``, a tuple of names, or ``INVALID``.
# `status_line` is ``None`` (no opt-in, or one that is not valid) or ``"<package>/<module>"``.
_Settings = collections.namedtuple("_Settings",
                                   "checkpoints problems caps levels levels_blocked profile delegate_profiles status_line",
                                   defaults=(None, None, None))
# `profiled` is ``(key, level)`` for each key the profile moved from its shipped default, in registry order.
Effective = collections.namedtuple("Effective", "checkpoints caps notes levels translated profiled", defaults=((), ()))


strictest = keyset.strictest


class Settings(_Settings):
    def checkpoint(self, name):
        """"delegate" only when the owner set exactly that; otherwise "stop"."""
        if not isinstance(name, str):
            return STOP
        return DELEGATE if self.checkpoints.get(name) == DELEGATE else STOP


def profile_level(profile, key):
    """The level `profile` sets for the registry `key`, or ``None`` when it sets nothing: the first level it asks for that the key
    offers, and only when that is less strict than the key's shipped default (a profile never tightens a key or sets ``none``)."""
    for level in _PROFILE_WANTS.get(profile, {}).get(key.klass, ()):
        if level in key.offers:
            return level if LEVELS.index(level) > LEVELS.index(key.default) else None
    return None


def _seed_document():
    return {"floor": [stop.id for stop in floor.FLOOR], "levels": {}, "version": VERSION}


def seed(store):
    """Write the settings if there is nothing at their path. True when written."""
    if store.kind(SETTINGS) is not None:
        return False
    text = json.dumps(_seed_document(), sort_keys=True, indent=2) + "\n"
    store.write(SETTINGS, text.encode("utf-8"))
    return True


def _default(problem):
    return Settings({}, [problem], {}, {}, True)


def load(store):
    """Read the settings. Never raises for a bad file: the problems are returned."""
    try:
        kind = store.kind(SETTINGS)
        if kind is None:
            return Settings({}, [], {}, {}, False)
        if kind != "file":
            return _default("settings are not a regular file (%s); every checkpoint stops" % kind)
        data = store.read(SETTINGS)
    except safefs.SafeFsError as exc:
        return _default("settings cannot be read (%s); every checkpoint stops" % exc)
    try:
        document = declarations.parse_json(data)
    except ValueError as exc:
        return _default("settings are damaged (%s); every checkpoint stops" % exc)

    problems = []
    version = document.get("version")
    if isinstance(version, bool) or version not in VERSIONS:
        return _default("settings have an unsupported version; every checkpoint stops")
    known = ("caps", "checkpoints", "floor", "version") + (("levels",) if version in LEVELS_VERSIONS else ()) \
        + (("profile",) if version in PROFILE_VERSIONS else ()) \
        + ((DELEGATE_PROFILES,) if version in DELEGATE_PROFILES_VERSIONS else ()) \
        + ((STATUS_LINE,) if version == STATUS_LINE_VERSION else ())
    for key in sorted(document):
        if key not in known and key != DELEGATE_PROFILES:  # in an older file that entry has its own, stronger problem (below)
            problems.append("settings have an unknown entry %s, which is ignored"
                            % declarations._shown(key))
    checkpoints = {}
    given = document.get("checkpoints", {})
    if not isinstance(given, dict):
        problems.append("settings 'checkpoints' is not an object; every checkpoint stops")
        given = {}
    for name in sorted(given):
        value = given[name]
        if not declarations.NAME_RE.match(name) or len(name) > 64:
            problems.append("settings name a checkpoint that is not valid: %s"
                            % declarations._shown(name))
        elif value not in (STOP, DELEGATE) or not isinstance(value, str):
            problems.append("settings checkpoint %r must be 'stop' or 'delegate'; it stops" % name)
        else:
            checkpoints[name] = value
    caps = {}
    given = document.get("caps", {})
    if not isinstance(given, dict):
        problems.append("settings 'caps' is not an object; every cap uses its default")
        given = {}
    for name in sorted(given):
        value = given[name]
        if not declarations.NAME_RE.match(name) or len(name) > 64:
            problems.append("settings name a cap that is not valid: %s" % declarations._shown(name))
        elif type(value) is not int:
            problems.append("settings cap %s must be an integer; its default applies" % name)
        else:
            caps[name] = value
    levels, levels_blocked = {}, False
    profile = None
    if version in PROFILE_VERSIONS and "profile" in document:
        given = document["profile"]
        if isinstance(given, str) and given in PROFILES:
            profile = given
        else:
            problems.append("settings name a profile that is not one of %s: %s; every key reads as block"
                            % (", ".join(PROFILES), declarations._shown(given) if isinstance(given, str) else "a value that is not text"))
            levels_blocked = True
    if "levels" in document and version in LEVELS_VERSIONS:
        given = document["levels"]
        if not isinstance(given, dict):
            problems.append("settings 'levels' is not an object; every key reads as block")
            levels_blocked = True
            given = {}
        for key in sorted(given):
            value = given[key]
            if len(key) > MAX_KEY or not _KEY_RE.match(key):
                problems.append("settings name a level key that is not valid: %s; every key reads as block"
                                % declarations._shown(key))
                levels_blocked = True
            elif key in _FLOOR_IDS:
                problems.append("settings name a floor action, %s, which the table cannot set; it is refused"
                                % declarations._shown(key))
            elif not isinstance(value, str) or value not in LEVELS:
                problems.append("settings level for %s must be one of %s; it reads as block"
                                % (declarations._shown(key), ", ".join(LEVELS)))
                levels[key] = BLOCK
            else:
                levels[key] = value
    delegate = None
    if DELEGATE_PROFILES in document:
        delegate = _delegate_profiles(document[DELEGATE_PROFILES], version, problems)
    status_line = None
    if version == STATUS_LINE_VERSION and STATUS_LINE in document:
        given = document[STATUS_LINE]
        if isinstance(given, str) and _STATUS_LINE_RE.match(given):
            status_line = given
        else:
            problems.append("settings hold a status_line that is not <package>/<module>; it is ignored and no status line "
                            "is rendered")
    return Settings(checkpoints, problems, caps, levels, levels_blocked, profile, delegate, status_line)


def _delegate_profiles(given, version, problems):
    """The reading of the ``delegate_profiles`` entry: ``ANY``, a tuple of 1 to 8 distinct profile names, or ``INVALID`` with one problem
    added. An entry in a file older than version 4 is invalid and not ignored, so that a list written into the wrong file does not read
    as ``any``."""
    if version not in DELEGATE_PROFILES_VERSIONS:
        problems.append("settings hold delegate_profiles in a file of version %d; it needs version 4, so a delegated approval is "
                        "refused until it is fixed" % version)
        return INVALID
    if isinstance(given, str) and given == ANY:
        return ANY
    if (isinstance(given, list) and 1 <= len(given) <= MAX_DELEGATE_PROFILES and len(set(map(repr, given))) == len(given)
            and all(isinstance(name, str) and name != ANY and re.fullmatch(profiles.PROFILE_NAME, name) for name in given)):
        return tuple(given)
    problems.append("settings hold a delegate_profiles that is not any or a list of 1 to %d distinct profile names (and not any); a "
                    "delegated approval is refused until it is fixed" % MAX_DELEGATE_PROFILES)
    return INVALID


def _ladder_keys(data):
    """The keys the file's ``ladders`` object holds, or none when the bytes are not a strict JSON object with one (``profiles.parse``
    then refuses them with its own words). The installer knows no kind of review (``docs/specs/module-boundary.md``), so it cannot name the
    keys an engine accepts: it takes them from the file, and each engine holds the file to its own keys and to its single rung."""
    try:
        ladders = jsonstrict.parse_object(data, profiles.MAX_BYTES).get("ladders")
    except ValueError:
        return ()
    return tuple(ladders) if isinstance(ladders, dict) else ()


def read_profiles(store):
    """The owner's ``review-profiles.json`` from the guarded `store`, parsed with the kit's rules for the file and its profiles and for
    the names a ladder uses, or ``profiles.ProfileError`` naming the file and a fixed rule and never repeating its text. A file that is
    missing, is not a regular file, cannot be read, is over the bound or breaks a rule is refused. The ladder keys are the file's own
    (see ``_ladder_keys``), so the installer accepts a key an engine would refuse; it uses only the profiles."""
    try:
        kind = store.kind(profiles.FILE)
        if kind is None:
            raise profiles.fail("is missing; `wb install` writes it, or write it by hand (docs/specs/review-profiles.md)")
        if kind != "file":
            raise profiles.fail("is not a regular file")
        data = store.read(profiles.FILE)
    except safefs.SafeFsError:
        raise profiles.fail("cannot be read") from None
    return profiles.parse(data, _ladder_keys(data), ())


def effective(loaded, checkpoints, caps, commands=(), agent=True):
    """The values that apply to a process module that declares ``checkpoints`` (names) and ``caps``.

    A checkpoint is ``delegate`` only when declared, set to exactly that and one of ``DELEGABLE`` (``approve-plan`` and
    ``increment-verdict``): delegation takes effect for no other checkpoint, which stops with a note. A cap is the owner's
    value when it is an integer from 1 to the ceiling, otherwise the default. Each ignored or
    replaced entry adds a note; the loader's own problems are not repeated here.

    ``levels`` holds a level for every key of ``levels.registry(checkpoints, commands)``, where `commands` is a
    sequence of ``(command name, owner-run arguments)`` or ``(command name, owner-run arguments, all declared
    arguments)`` of the installed commands; with `agent` false the keys of the agent-safe actions are left out (the table
    a harness renders holds none until one is rendered). A key's level is its table entry,
    else its checkpoint reading, else its default; an entry for a level the key does not offer reads as ``block`` with
    a note, and an entry for a key that is not in the registry is noted and ignored.
    """
    notes = []
    declared = set(checkpoints)
    for name in sorted(loaded.checkpoints):
        if name not in declared:
            notes.append("settings set a checkpoint the process module does not declare: %s; it is ignored"
                         % declarations._shown(name))
    values = {}
    for name in checkpoints:
        values[name] = loaded.checkpoint(name)
        if values[name] == DELEGATE and name not in DELEGABLE:
            values[name] = STOP
            notes.append("settings set the checkpoint %s to delegate; delegation has no effect for it, so it stops"
                         % declarations._shown(name))
    keys = keyset.registry(checkpoints, commands, agent)
    levels, translated, profiled = {}, [], []
    for name, key in keys.items():
        levels[name] = _level(loaded, key, values, notes, translated, profiled)
        if name in values:
            values[name] = DELEGATE if levels[name] == DELEGATED else STOP
    for name in sorted(loaded.levels):
        if name not in keys:
            notes.append("settings set a level for a key this version does not know: %s; it is ignored"
                         % declarations._shown(name))
    known = {cap.name for cap in caps}
    for name in sorted(loaded.caps):
        if name not in known:
            notes.append("settings set a cap the process module does not declare: %s; it is ignored"
                         % declarations._shown(name))
    numbers = {}
    for cap in caps:
        given = loaded.caps.get(cap.name)
        if given is None:
            numbers[cap.name] = cap.default
        elif 1 <= given <= cap.ceiling:
            numbers[cap.name] = given
        else:
            numbers[cap.name] = cap.default
            notes.append("settings cap %s is %s; it must be from 1 to %d, so the default %d applies"
                         % (cap.name, given if abs(given) < 10 ** 12 else "out of range", cap.ceiling, cap.default))
    return Effective(values, numbers, notes, levels, tuple(translated), tuple(profiled))


def _level(loaded, key, checkpoint_values, notes, translated, profiled):
    """The level of the registry `key`: its table entry if it has one, else its checkpoint reading, else its default.

    The table is the single source of a level (``docs/specs/command-permissions.md``): an entry wins in either direction,
    whatever the key's checkpoint says. A checkpoint set in a version 1 file is only a fallback for a key the table does
    not name, and its word is read as a level, ``stop`` as block and ``delegate`` as delegated; the reading is added to
    `translated` as ``(key, word, level)``, which ``wb settings`` prints, and is not a note because it is not a problem.
    A level the key does not offer reads as block with a note. A damaged file or table reads every key as block except the
    keys of what an agent may run today (``key.agent``), which keep their default: the agent must still be able to run
    ``wb settings`` and ``wb check`` to report the damage (the owner's decision for increment C of the plan).

    A key with no entry and no checkpoint reading takes the level its profile sets (``profile_level``), which is added to
    `profiled` as ``(key, level)``, else its default. The table entry wins over the profile in either direction.
    """
    name = key.name
    if key.agent and loaded.levels_blocked:
        return key.default
    reading = None
    if name in loaded.checkpoints and name in checkpoint_values:
        reading = DELEGATED if checkpoint_values[name] == DELEGATE else BLOCK
    entry = BLOCK if loaded.levels_blocked else loaded.levels.get(name)
    if entry is not None:
        if entry not in key.offers:
            notes.append("settings set the level of %s to %s; that level is not offered for it in this version, "
                         "so it reads as block" % (declarations._shown(name), entry))
            entry = BLOCK
        if reading is not None and reading != entry:
            notes.append("settings give %s the checkpoint reading %s and the level %s; the level applies"
                         % (declarations._shown(name), reading, entry))
        return entry
    if reading is not None:
        word = loaded.checkpoints[name]
        if not (word == DELEGATE and reading == BLOCK):  # a delegate that cannot take effect has its own note
            translated.append((name, word, reading))
        return reading
    chosen = profile_level(loaded.profile, key)
    if chosen is not None:
        profiled.append((name, chosen))
        return chosen
    return key.default


def initialize(store):
    """Seed the settings if missing, then load them. Returns the loaded settings."""
    seed(store)
    return load(store)
