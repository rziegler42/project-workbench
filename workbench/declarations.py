"""Parsing and validation of ``package.json`` and ``module.json``.

Declarations are data. They are read through ``safefs`` as bytes, decoded as
UTF-8, parsed by a strict JSON loader and never evaluated. The loader refuses a
duplicate key, a non-object top level, NaN, Infinity, any float, and a
declaration over ``MAX_DECLARATION_BYTES`` or nested deeper than ``MAX_DEPTH``. Unknown fields are refused.

Every refusal is a ``DeclarationError`` that names its scope: the package, or one
module of it, and the field or rule that failed.

Formats (proposals until the specs record them):

name        ``^[a-z][a-z0-9-]*$``, at most 64 characters. ``local``, ``neutral``
            and anything beginning ``manifest`` are reserved.
version     one to four dot-separated non-negative integers, no leading zeros.
contract    an integer from 1 up to ``SUPPORTED_CONTRACT``.
capability  printable ASCII, at most 64 characters, in one of three forms:
            ``name`` (core), ``<package>:name`` (third party) or ``slot:name``.
            A name part is the ``name`` format above; dotted sub-names are not
            defined yet and are refused.
requires    each entry a capability, or ``{"capability": ..., "soft": bool}``.
fills       each entry ``{"slot": "slot:<name>", "source": "<relative path>"}``.
slots       the names of the slots the module owns; the module provides
            ``slot:<name>`` for each, so ``provides`` may not list one.
helpers     tool names to look up on ``PATH``: letters, digits and ``._+-``.
writes,
ships       lists of relative paths, checked by ``safefs.validate_relpath``.
commands    an object of at most ``MAX_COMMANDS`` entries, each a command name in the
            helper-name form mapped to ``{"helper", "runtime", "kit", "arguments"}``
            and optionally ``"owner"`` (``module-boundary.md``, "Declaration schema"). The
            helper is an item of ``ships`` or a file below one. ``owner`` is a list of
            that command's ``arguments`` that only the owner runs; a harness that provides
            permissions denies the agent each one (``module-contract.md``). ``describes`` is a
            list of at most ``MAX_DESCRIBES`` actions, each in the form of an argument; it needs
            ``describe`` among the arguments, and ``describe`` is never owner-run. ``levels`` is an
            object that maps an ``owner`` argument to the non-empty list of levels, from ``ask`` and
            ``none``, that it offers beyond ``block``, or an agent-run argument that the command also ``describes`` (it is one of
            its ``arguments`` and is neither ``describe`` nor in ``asks``) to ``["delegated"]``, the only level an agent-run
            argument may name (``2026-11-03-delegated-for-an-action-key-and-named-risk-profiles``; the installer cannot see the
            rule of a bridge, which is the hook's concern); ``preview`` names the declared argument, neither
            owner-run nor ``describe``, that previews them, and goes exactly with a command that
            offers ``ask`` (``2026-10-27-owner-run-arguments-take-a-level``). ``asks`` is a non-empty
            list of that command's ``arguments``, none of them owner-run, before which a harness that
            provides permissions asks the owner (``2026-10-29-workbench-asks-for-remove-submit-and-fetch``).
            ``checkpoint_of`` is an object that maps an ``owner`` argument that appears in ``levels`` to the name of a
            checkpoint, the key that argument then uses when a process module declares it; no two arguments claim one
            name (``2026-10-29-accept-decision-at-ask``). ``review_options`` is an object of at most
            ``MAX_REVIEW_OPTIONS`` options that a review may pass from an owner profile, each ``{"grammar", "excludes"}``:
            the grammar one word of ``REVIEW_GRAMMARS``, and ``excludes`` an optional list of ``effort`` or other options of
            the same command; the names of a profile's fixed fields and of the engine, and every prefix of them, are refused
            (``2026-11-04-review-profiles-in-the-guarded-store``).
checks     a list of at most ``MAX_CHECKS`` objects ``{"helper", "kit"}``, both required. The
            helper is an item of ``ships`` or a file below one, and its last path segment, the
            check's pin name, is in the helper-name form (``module-boundary.md``).
approval    process modules only: ``{"command", "argument"}``, the key of one of the module's
            ``commands`` and one of that command's ``arguments``, and optionally ``active`` and
            ``delegable``, each another of that command's arguments, all different. It names
            the command the installer runs to learn a plan's hashed region and, with ``active``,
            the plans under way and, with ``delegable``, whether a plan may be approved by a
            delegate (``trust-and-approval.md``).
convergence a module that provides ``peer-review``: ``{"command", "argument"}``, the key of one of the
            module's ``commands`` and one of that command's ``arguments``. It names the argument that
            reports whether the last review of a plan converged (``trust-and-approval.md``).
checkpoints process modules only: a list of at most ``MAX_CHECKPOINTS`` checkpoint names, each
            lowercase kebab-case of at most 64 characters, none repeated.
caps        process modules only: a list of at most ``MAX_CAPS`` objects ``{"name", "default",
            "ceiling"}``; the name as for a checkpoint, none repeated, the numbers JSON
            integers with ``1 <= default <= ceiling <= MAX_CEILING``.
ask_reads   a non-empty list of at most ``MAX_ASK_READS`` patterns, each ``~/`` and a path under the home
            directory, before a read of which a harness that provides permissions asks the owner. Each
            is at most ``MAX_ASK_READ_CHARS`` characters of a neutral rule, with no empty, ``.`` or ``..``
            segment, no trailing slash, no edge space, and a first segment that holds a character other than
            ``*`` and ``.``.
hooks       first-party, non-harness modules only: a non-empty list of at most ``MAX_MODULE_HOOKS`` advisory hooks
            ``{"harness", "event", "matcher"?, "timeout", "command", "argument"}``: an event of
            ``layout.ADVISORY_EVENTS``, a matcher of ``_MATCHER``, a timeout of 1 to ``MAX_MODULE_HOOK_TIMEOUT`` seconds, and a
            plain argument of one of the module's commands (in none of its ``owner``, ``asks``, ``levels`` and ``describes``);
            no two with the same harness, event and matcher.
status_line the same rule: ``{"harness", "command", "argument"}``, at most one per harness.
layout      present exactly for a harness module: an object whose keys come from
            ``LAYOUT_KEYS``. Its values are not checked beyond being JSON data;
            that belongs to the harness specification.

Optional fields (``type``, ``provides``, ``requires``, ``blocks``, ``helpers``,
``slots``, ``fills``, ``writes``, ``ships``, ``commands``, ``checks``, ``approval``, ``convergence``, ``checkpoints``,
``caps``, ``ask_reads``, ``hooks``, ``status_line``) default to ``module`` and empty. The
declaration hash covers the declaration as written, never the defaults.

A ``writes`` path may not name the guarded store and may not enter ``.workbench/``
except under the module's own namespace ``.workbench/<package>/<module>/``. That is
stricter than "another module's namespace": another package's tree is also
another module's namespace.
"""

import collections
import re
import unicodedata

from . import layout as _layout
from .wbkit import jsonstrict, profiles, safefs

SUPPORTED_CONTRACT = 1
MAX_DECLARATION_BYTES = 1024 * 1024
MAX_NAME_CHARS = 64
MAX_DESCRIPTION_CHARS = 200
MAX_DEPTH = jsonstrict.MAX_DEPTH

TYPES = ("harness", "process", "module")
HARNESS_CAPABILITIES = ("instructions", "skills", "agents", "commands", "hooks", "permissions")
LAYOUT_KEYS = ("root", "kinds", "local_settings", "hooks", "exclude", "tolerated", "notes")

PACKAGE_FIELDS = ("name", "version", "contract", "modules")
MODULE_FIELDS = ("name", "version", "type", "description", "provides", "requires", "blocks",
                 "helpers", "slots", "fills", "writes", "ships", "commands", "checks", "approval", "checkpoints",
                 "caps", "layout", "convergence", "ask_reads", "hooks", "status_line")

_NAME = re.compile(r"^[a-z][a-z0-9-]*\Z")
_VERSION = re.compile(r"^(0|[1-9][0-9]*)(\.(0|[1-9][0-9]*)){0,3}\Z")
NAME_RE = _NAME
_HELPER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]*\Z")
_ARGUMENT = re.compile(r"^[a-z][a-z0-9-]*\Z")

MAX_COMMANDS = 16
MAX_CHECKS = 16
MAX_ASK_READS = 16
MAX_ASK_READ_CHARS = 200
# The characters a rule's pattern may hold (``neutral.PATTERN_CHARS``, which this module cannot import: a test keeps them equal).
ASK_READ_CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 _./*~@=+-"
MAX_ARGUMENTS = 16
MAX_DESCRIBES = 16
MAX_CHECKPOINTS = 16
MAX_CAPS = 16
MAX_CEILING = 100
MAX_ARGUMENT_CHARS = 32
MAX_REVIEW_OPTIONS = 8
REVIEW_GRAMMARS = tuple(profiles.GRAMMARS)
MAX_KIT = 999999
RUNTIMES = ("python", "exec")

Package = collections.namedtuple("Package", "name version contract modules declaration")
Module = collections.namedtuple(
    "Module", "name version type description provides requires blocks helpers slots fills "
              "writes ships commands checks layout declaration approval checkpoints caps convergence ask_reads "
              "hooks status_line",
    defaults=(None, (), (), None, (), (), ()))
Command = collections.namedtuple("Command", "name helper runtime kit arguments owner describes levels preview asks "
                                             "checkpoint_of review_options",
                                 defaults=((), (), (), None, (), (), ()))
# The levels, beyond ``block``, that a declaration may give an owner-run argument (``module-contract.md``).
ARGUMENT_LEVELS = ("ask", "none")
Cap = collections.namedtuple("Cap", "name default ceiling")
# A hook and a status line that a first-party module declares and the installer renders (decision
# ``2026-12-22-modules-declare-advisory-hooks-and-a-status-line``): ``matcher`` is None when the entry has none.
ModuleHook = collections.namedtuple("ModuleHook", "harness event matcher timeout command argument")
StatusLine = collections.namedtuple("StatusLine", "harness command argument")
MAX_MODULE_HOOKS = 8
MAX_MODULE_HOOK_TIMEOUT = 60
_MATCHER = re.compile(r"^[A-Za-z0-9_|-]{1,64}\Z")


class Check(collections.namedtuple("Check", "helper kit")):
    """A check helper and the kit API number it needs. It is pinned under the last segment of its path."""

    @property
    def pin_name(self):
        return self.helper.rsplit("/", 1)[-1]


Loaded = collections.namedtuple("Loaded", "package modules problems")


class DeclarationError(Exception):
    """A declaration is refused. `scope` is "package" or "module"."""

    def __init__(self, scope, subject, rule, message, package=None):
        self.scope = scope
        self.subject = subject
        self.rule = rule
        self.message = message
        self.package = package
        super().__init__(str(self))

    def __str__(self):
        if self.scope == "module" and self.package:
            who = "module '%s' (package '%s')" % (self.subject, self.package)
        else:
            who = "%s '%s'" % (self.scope, self.subject)
        return "%s: %s: %s" % (who, self.rule, self.message)


# --- strict loader -------------------------------------------------------------


def parse_json(data):
    """Parse declaration bytes into a JSON object; raise ValueError with a reason."""
    return jsonstrict.parse_object(data, MAX_DECLARATION_BYTES)


# --- value checks -------------------------------------------------------------------


class _Checker:
    def __init__(self, scope, subject, package=None):
        self.scope = scope
        self.subject = subject
        self.package = package

    def fail(self, rule, message):
        raise DeclarationError(self.scope, self.subject, rule, message, self.package)

    def name(self, value, field, what="name"):
        if (not isinstance(value, str) or len(value) > MAX_NAME_CHARS
                or not _NAME.match(value)):
            self.fail(field, "%s %r must be lowercase kebab-case, starting with a letter, "
                             "at most %d characters" % (what, value, MAX_NAME_CHARS))
        if value in ("local", "neutral") or value.startswith("manifest"):
            self.fail("reserved-name", "%r is a reserved name" % value)
        return value

    def version(self, value, field="version"):
        if (not isinstance(value, str) or len(value) > MAX_NAME_CHARS
                or not _VERSION.match(value)):
            self.fail(field, "%r is not one to four dot-separated integers without leading zeros"
                      % (value,))
        return tuple(int(part) for part in value.split("."))

    def string_list(self, value, field):
        if not isinstance(value, list):
            self.fail(field, "must be a list")
        return value

    def unique(self, items, field):
        seen = set()
        for item in items:
            if not isinstance(item, str):
                self.fail(field, "each entry must be a string")
            if item in seen:
                self.fail(field, "%r is listed twice" % (item,))
            seen.add(item)

    def capability(self, value, field):
        """Return (prefix, name) for a valid capability; prefix is None for a core name."""
        if (not isinstance(value, str) or not value or len(value) > MAX_NAME_CHARS
                or not all(33 <= ord(c) <= 126 for c in value)):
            self.fail(field, "capability %r must be printable ASCII without spaces, "
                             "at most %d characters" % (value, MAX_NAME_CHARS))
        prefix, sep, rest = value.partition(":")
        if not sep:
            prefix, rest = None, value
        if (prefix is not None and not _NAME.match(prefix)) or not _NAME.match(rest):
            self.fail(field, "capability %r must be 'name', '<package>:name' or 'slot:name'"
                      % value)
        return prefix, rest

    def path(self, value, field):
        try:
            return safefs.validate_relpath(value)
        except safefs.SafeFsError as exc:
            self.fail(field, "path %r refused: %s" % (value, exc))

    def exact_keys(self, value, field, required, optional=()):
        if not isinstance(value, dict):
            self.fail(field, "each entry must be an object")
        for key in value:
            if key not in required and key not in optional:
                self.fail(field, "unknown key %r" % key)
        for key in required:
            if key not in value:
                self.fail(field, "missing key %r" % key)


def fold_name(name):
    """A pin name as it is compared: the same fold as a path segment, so case and Unicode variants meet."""
    return _fold(name)


def _shown(text):
    """Text from a declaration, escaped and shortened for a message."""
    text = repr(text)[1:-1]
    return text if len(text) <= 64 else text[:61] + "..."


def _fold(segment):
    return unicodedata.normalize("NFC", segment).rstrip(" .").casefold()


# --- package ---------------------------------------------------------------------------


def parse_package(data, shown="package"):
    """Validate the bytes of ``package.json``; return a ``Package``."""
    check = _Checker("package", shown)
    try:
        declaration = parse_json(data)
    except ValueError as exc:
        check.fail("package.json", str(exc))
    for key in declaration:
        if key not in PACKAGE_FIELDS:
            check.fail(_shown(key), "unknown field")
    for key in PACKAGE_FIELDS:
        if key not in declaration:
            check.fail(key, "missing field")
    name = check.name(declaration["name"], "name", "package name")
    check = _Checker("package", name)
    version = check.version(declaration["version"])
    contract = declaration["contract"]
    if isinstance(contract, bool) or not isinstance(contract, int) or contract < 1:
        check.fail("contract", "%r is not a positive integer" % (contract,))
    if contract > SUPPORTED_CONTRACT:
        check.fail("contract", "contract %d is newer than the highest supported (%d)"
                   % (contract, SUPPORTED_CONTRACT))
    modules = check.string_list(declaration["modules"], "modules")
    for entry in modules:
        check.name(entry, "modules", "module name")
    check.unique(modules, "modules")
    return Package(name, version, contract, tuple(modules), declaration)


# --- module ------------------------------------------------------------------------------


def _commands(check, value, ships):
    """The ``commands`` field as a tuple of ``Command``, or a refusal naming the field."""
    if not isinstance(value, dict):
        check.fail("commands", "must be an object")
    if len(value) > MAX_COMMANDS:
        check.fail("commands", "at most %d commands, not %d" % (MAX_COMMANDS, len(value)))
    commands = []
    helpers = set()
    for name, entry in value.items():
        if not isinstance(name, str) or len(name) > MAX_NAME_CHARS or not _HELPER.match(name):
            check.fail("commands", "command name %s must be letters, digits and ._+-, starting "
                                   "with a letter or digit, at most %d characters"
                       % (_shown(name), MAX_NAME_CHARS))
        check.exact_keys(entry, "commands", ("helper",), ("runtime", "kit", "arguments", "owner", "describes", "levels", "preview",
                                                           "asks", "checkpoint_of", "review_options"))
        helper = check.path(entry["helper"], "commands")
        helper = "/".join(helper)
        if not any("/".join(helper.split("/")[:n]) in ships
                   for n in range(1, len(helper.split("/")) + 1)):
            check.fail("commands", "command %s: helper %s is not an item of 'ships' or below one"
                       % (name, _shown(helper)))
        folded = "/".join(_fold(part) for part in helper.split("/"))
        if folded in helpers:
            check.fail("commands", "two commands name the helper %s (or one that differs only in "
                                   "letter case)" % _shown(helper))
        helpers.add(folded)
        runtime = entry.get("runtime", "exec")
        if runtime not in RUNTIMES:
            check.fail("commands", "command %s: runtime %s is not one of %s"
                       % (name, _shown(runtime), ", ".join(RUNTIMES)))
        kit = entry.get("kit")
        if runtime == "python":
            if type(kit) is not int or not 1 <= kit <= MAX_KIT:
                check.fail("commands", "command %s: a python command needs 'kit', an integer "
                                       "from 1 to %d" % (name, MAX_KIT))
        elif "kit" in entry:
            check.fail("commands", "command %s: 'kit' goes only with runtime 'python'" % name)
        arguments = entry.get("arguments", [])
        if not isinstance(arguments, list) or len(arguments) > MAX_ARGUMENTS:
            check.fail("commands", "command %s: 'arguments' must be a list of at most %d"
                       % (name, MAX_ARGUMENTS))
        check.unique(arguments, "commands")
        for argument in arguments:
            if len(argument) > MAX_ARGUMENT_CHARS or not _ARGUMENT.match(argument):
                check.fail("commands", "command %s: argument %s must be lowercase letters, digits "
                                       "and dashes, starting with a letter, at most %d characters"
                           % (name, _shown(argument), MAX_ARGUMENT_CHARS))
        owner = entry.get("owner", [])
        if not isinstance(owner, list) or any(not isinstance(item, str) for item in owner):
            check.fail("commands", "command %s: 'owner' must be a list of strings" % name)
        check.unique(owner, "commands")
        for argument in owner:
            if argument not in arguments:
                check.fail("commands", "command %s: the owner-run argument %s is not one of its 'arguments'"
                           % (name, _shown(argument)))
        describes = entry.get("describes", [])
        if not isinstance(describes, list) or len(describes) > MAX_DESCRIBES \
                or any(not isinstance(item, str) for item in describes):
            check.fail("commands", "command %s: 'describes' must be a list of at most %d strings"
                       % (name, MAX_DESCRIBES))
        check.unique(describes, "commands")
        for action in describes:
            if len(action) > MAX_ARGUMENT_CHARS or not _ARGUMENT.match(action):
                check.fail("commands", "command %s: the action %s in 'describes' must be lowercase letters, "
                                       "digits and dashes, starting with a letter, at most %d characters"
                           % (name, _shown(action), MAX_ARGUMENT_CHARS))
        if "describe" in owner:
            check.fail("commands", "command %s: 'describe' may not be owner-run" % name)
        if describes and "describe" not in arguments:
            check.fail("commands", "command %s: 'describes' needs 'describe' among its 'arguments'" % name)
        offered, preview = _argument_levels(check, name, entry, arguments, owner, describes)
        asks = _asks(check, name, entry, arguments, owner)
        mapped = _checkpoint_of(check, name, entry, offered, owner)
        review = _review_options(check, name, entry)
        commands.append(Command(name, helper, runtime, kit, tuple(arguments), tuple(owner), tuple(describes), offered,
                                preview, asks, mapped, review))
    return tuple(commands)


def _checkpoint_of(check, name, entry, offered, owner):
    """The ``checkpoint_of`` field of a command entry as ``((argument, checkpoint), ...)`` in the order written. Each key is an
    owner-run argument that offers a level (it is a key of `offered`), each value has the form of a checkpoint name, and no two
    arguments claim one name. Whether a process module declares the checkpoint cannot be known from one declaration, so only the
    form is checked here; ``levels.registry`` applies the mapping when one does
    (``2026-10-29-accept-decision-at-ask``)."""
    if "checkpoint_of" not in entry:
        return ()
    given = entry["checkpoint_of"]
    if not isinstance(given, dict):
        check.fail("commands", "command %s: 'checkpoint_of' must be an object of owner-run arguments" % name)
    leveled = {argument for argument, _ in offered if argument in owner}
    mapped = []
    for argument, checkpoint in given.items():
        if argument not in leveled:
            check.fail("commands", "command %s: 'checkpoint_of' names %s, which is not an owner-run argument that offers a level"
                       % (name, _shown(argument)))
        if not isinstance(checkpoint, str) or len(checkpoint) > MAX_NAME_CHARS or not _NAME.match(checkpoint):
            check.fail("commands", "command %s: the checkpoint of %s must be lowercase letters, digits and dashes, starting with "
                                   "a letter, at most %d characters" % (name, _shown(argument), MAX_NAME_CHARS))
        mapped.append((argument, checkpoint))
    check.unique([checkpoint for _, checkpoint in mapped], "commands")
    return tuple(mapped)


def _review_options(check, name, entry):
    """The ``review_options`` field of a command entry as ``((option, grammar, (excluded, ...)), ...)`` in the order
    written: at most ``MAX_REVIEW_OPTIONS`` options a review may pass from an owner profile. An option has the form of an
    argument and is not a name that belongs to a profile's fixed fields or to the engine; its grammar is one word of the
    closed list ``REVIEW_GRAMMARS``, so a declaration cannot supply an expression; ``excludes`` is an optional list of
    different names, each ``effort`` or another option of this command, never the option itself
    (``2026-11-04-review-profiles-in-the-guarded-store``)."""
    if "review_options" not in entry:
        return ()
    given = entry["review_options"]
    if not isinstance(given, dict):
        check.fail("commands", "command %s: 'review_options' must be an object of options" % name)
    if len(given) > MAX_REVIEW_OPTIONS:
        check.fail("commands", "command %s: 'review_options' holds at most %d options" % (name, MAX_REVIEW_OPTIONS))
    found = []
    for option, body in given.items():
        if len(option) > MAX_ARGUMENT_CHARS or not _ARGUMENT.match(option):
            check.fail("commands", "command %s: the review option %s must be lowercase letters, digits and dashes, starting "
                                   "with a letter, at most %d characters" % (name, _shown(option), MAX_ARGUMENT_CHARS))
        if profiles.reserved_or_prefix(option):
            check.fail("commands", "command %s: the review option %s is, or begins, the name of a fixed field of a profile or of an option "
                                   "the engine sets, and cannot be declared" % (name, _shown(option)))
        check.exact_keys(body, "commands", ("grammar",), ("excludes",))
        grammar = body["grammar"]
        if not isinstance(grammar, str) or grammar not in REVIEW_GRAMMARS:
            check.fail("commands", "command %s: the grammar of the review option %s must be one of %s"
                       % (name, _shown(option), ", ".join(REVIEW_GRAMMARS)))
        excludes = body.get("excludes", [])
        if not isinstance(excludes, list):
            check.fail("commands", "command %s: 'excludes' of the review option %s must be a list of names"
                       % (name, _shown(option)))
        check.unique(excludes, "commands")
        found.append((option, grammar, tuple(excludes)))
    declared = {option for option, _, _ in found}
    for option, _, excludes in found:
        for other in excludes:
            if other == option or (other != "effort" and other not in declared):
                check.fail("commands", "command %s: the review option %s excludes %s, which is neither 'effort' nor another "
                                       "review option of the command" % (name, _shown(option), _shown(other)))
    return tuple(found)


def _asks(check, name, entry, arguments, owner):
    """The ``asks`` field of a command entry as a tuple, in the order written: a non-empty list of different arguments the
    command declares, none of them owner-run. The harness asks before each, whatever follows it
    (``2026-10-29-workbench-asks-for-remove-submit-and-fetch``); the rule is restrictive and is not a level."""
    if "asks" not in entry:
        return ()
    value = entry["asks"]
    if not isinstance(value, list) or not value or any(not isinstance(item, str) for item in value):
        check.fail("commands", "command %s: 'asks' must be a non-empty list of strings" % name)
    check.unique(value, "commands")
    for argument in value:
        if argument not in arguments:
            check.fail("commands", "command %s: the asked argument %s is not one of its 'arguments'"
                       % (name, _shown(argument)))
        if argument in owner:
            check.fail("commands", "command %s: the argument %s is owner-run and cannot also be asked, because a rule is "
                                   "a prompt or a wall and not both" % (name, _shown(argument)))
    return tuple(value)


def _ask_reads(check, value):
    """The ``ask_reads`` field as a tuple, in the order written: a non-empty list of different patterns under the home
    directory, each ``~/`` and a path of non-empty segments (none ``.`` or ``..``, no trailing slash) whose first segment holds a
    character other than ``*`` and ``.``, so that a pattern cannot ask about most of the home directory and a rendered pattern
    is one a harness can match as written. The harness asks before its read tool reads a path that matches; the rule is
    restrictive."""
    if not isinstance(value, list) or not value or any(not isinstance(item, str) for item in value):
        check.fail("ask_reads", "must be a non-empty list of strings")
    if len(value) > MAX_ASK_READS:
        check.fail("ask_reads", "at most %d patterns, not %d" % (MAX_ASK_READS, len(value)))
    check.unique(value, "ask_reads")
    for pattern in value:
        segments = pattern[2:].split("/")
        if (not pattern.startswith("~/") or len(pattern) > MAX_ASK_READ_CHARS or pattern != pattern.strip()
                or any(c not in ASK_READ_CHARS for c in pattern)
                or any(part in ("", ".", "..") for part in segments)
                or not segments[0].strip("*.")):
            check.fail("ask_reads", "%s must start with ~/ and name a path of non-empty segments (no '.', '..' or empty one, "
                                    "no trailing slash) whose first segment holds a character other than '*' and '.', with no "
                                    "edge space, at most %d characters from %r"
                       % (_shown(pattern), MAX_ASK_READ_CHARS, ASK_READ_CHARS))
    return tuple(value)


def _argument_levels(check, name, entry, arguments, owner, describes=()):
    """``(levels, preview)`` of a command entry: the ``levels`` field as ``((argument, (level, ...)), ...)`` in the order
    written, and the ``preview`` argument or ``None``. Each key is an owner-run argument and each value a non-empty list of
    different levels from ``ARGUMENT_LEVELS``; ``ask`` needs a ``preview``, a declared argument that is neither owner-run
    nor ``describe``, and a ``preview`` needs ``ask`` (``2026-10-27-owner-run-arguments-take-a-level``). An agent-run argument
    that the command also `describes` (a declared argument, not ``describe``, not in ``asks``) may be named too, with exactly
    ``["delegated"]``."""
    given = entry.get("levels", {})
    if not isinstance(given, dict):
        check.fail("commands", "command %s: 'levels' must be an object of owner-run arguments" % name)
    asked = entry.get("asks")
    asked = [item for item in asked if isinstance(item, str)] if isinstance(asked, list) else []
    offered = []
    for argument, wanted in given.items():
        if argument not in owner:
            if argument in describes and argument in arguments and argument != "describe" and argument not in asked:
                if wanted != ["delegated"]:
                    check.fail("commands", "command %s: the levels of %s, an argument that the command describes, must be "
                                           "[\"delegated\"], the only level an agent-run argument may name" % (name, _shown(argument)))
                offered.append((argument, ("delegated",)))
                continue
            check.fail("commands", "command %s: 'levels' names %s, which is not one of its 'owner' arguments or an argument it "
                                   "describes (and not 'describe' or one of its 'asks')" % (name, _shown(argument)))
        if not isinstance(wanted, list) or not wanted:
            check.fail("commands", "command %s: the levels of %s must be a non-empty list" % (name, _shown(argument)))
        for level in wanted:
            if level not in ARGUMENT_LEVELS:
                check.fail("commands", "command %s: the level %s of %s must be one of %s ('delegated' needs a gate "
                                       "that only a checkpoint has)"
                           % (name, _shown(level), _shown(argument), ", ".join(ARGUMENT_LEVELS)))
        check.unique(wanted, "commands")
        offered.append((argument, tuple(wanted)))
    asks = any("ask" in wanted for _, wanted in offered)
    preview = entry.get("preview")
    if "preview" in entry:
        if not isinstance(preview, str) or preview not in arguments or preview in owner or preview == "describe":
            check.fail("commands", "command %s: 'preview' must name a declared argument that is neither owner-run nor "
                                   "'describe'" % name)
        if not asks:
            check.fail("commands", "command %s: 'preview' goes only with a command that offers 'ask'" % name)
    elif asks:
        check.fail("commands", "command %s: a command that offers 'ask' needs a 'preview' argument" % name)
    return tuple(offered), preview


def _checks(check, value, ships, commands):
    """The ``checks`` field as a tuple of ``Check``, or a refusal naming the field."""
    if not isinstance(value, list):
        check.fail("checks", "must be a list")
    if len(value) > MAX_CHECKS:
        check.fail("checks", "at most %d checks, not %d" % (MAX_CHECKS, len(value)))
    taken = {"/".join(_fold(part) for part in c.helper.split("/")): "a command" for c in commands}
    names = {_fold(c.name): "a command name" for c in commands}
    checks = []
    for entry in value:
        check.exact_keys(entry, "checks", ("helper", "kit"), ())
        helper = "/".join(check.path(entry["helper"], "checks"))
        if not any("/".join(helper.split("/")[:n]) in ships
                   for n in range(1, len(helper.split("/")) + 1)):
            check.fail("checks", "helper %s is not an item of 'ships' or below one" % _shown(helper))
        folded = "/".join(_fold(part) for part in helper.split("/"))
        if folded in taken:
            check.fail("checks", "the helper %s is already named by %s of this module (or one that "
                                 "differs only in letter case)" % (_shown(helper), taken[folded]))
        taken[folded] = "another check"
        pin_name = helper.rsplit("/", 1)[-1]
        if len(pin_name) > MAX_NAME_CHARS or not _HELPER.match(pin_name):
            check.fail("checks", "the pin name %s (the last part of helper %s) must be letters, digits "
                                 "and ._+-, starting with a letter or digit, at most %d characters"
                       % (_shown(pin_name), _shown(helper), MAX_NAME_CHARS))
        if _fold(pin_name) in names:
            check.fail("checks", "the pin name %s is already used by %s of this module"
                       % (_shown(pin_name), names[_fold(pin_name)]))
        names[_fold(pin_name)] = "another check"
        kit = entry["kit"]
        if type(kit) is not int or not 1 <= kit <= MAX_KIT:
            check.fail("checks", "'kit' must be an integer from 1 to %d" % MAX_KIT)
        checks.append(Check(helper, kit))
    return tuple(checks)


def _approval(check, value, mtype, commands):
    """The ``approval`` field as ``{"command", "argument"}``, or a refusal naming the field."""
    if mtype != "process":
        check.fail("approval", "only a process module declares an approval command")
    check.exact_keys(value, "approval", ("command", "argument"), ("active", "delegable"))
    command, argument = value["command"], value["argument"]
    if not isinstance(command, str) or not isinstance(argument, str):
        check.fail("approval", "'command' and 'argument' must be strings")
    found = {c.name: c for c in commands}.get(command)
    if found is None:
        check.fail("approval", "the command %s is not one of this module's commands" % _shown(command))
    if argument not in found.arguments:
        check.fail("approval", "%s is not an argument of the command %s" % (_shown(argument), _shown(command)))
    approval = {"command": command, "argument": argument}
    if "active" in value:
        active = value["active"]
        if not isinstance(active, str):
            check.fail("approval", "'active' must be a string")
        if active not in found.arguments:
            check.fail("approval", "%s is not an argument of the command %s" % (_shown(active), _shown(command)))
        if active == argument:
            check.fail("approval", "'active' must differ from 'argument'")
        approval["active"] = active
    if "delegable" in value:
        delegable = value["delegable"]
        if not isinstance(delegable, str):
            check.fail("approval", "'delegable' must be a string")
        if delegable not in found.arguments:
            check.fail("approval", "%s is not an argument of the command %s" % (_shown(delegable), _shown(command)))
        if delegable == argument or delegable == approval.get("active"):
            check.fail("approval", "'delegable' must differ from 'argument' and 'active'")
        approval["delegable"] = delegable
    return approval


def _convergence(check, value, provides, commands):
    """The ``convergence`` field as ``{"command", "argument"}``, or a refusal naming the field."""
    if "peer-review" not in provides:
        check.fail("convergence", "only a module that provides peer-review declares a convergence argument")
    check.exact_keys(value, "convergence", ("command", "argument"))
    command, argument = value["command"], value["argument"]
    if not isinstance(command, str) or not isinstance(argument, str):
        check.fail("convergence", "'command' and 'argument' must be strings")
    found = {c.name: c for c in commands}.get(command)
    if found is None:
        check.fail("convergence", "the command %s is not one of this module's commands" % _shown(command))
    if argument not in found.arguments:
        check.fail("convergence", "%s is not an argument of the command %s" % (_shown(argument), _shown(command)))
    return {"command": command, "argument": argument}


def _owned_name(check, value, field, what):
    """A checkpoint or cap name: the form the personal settings accept."""
    if not isinstance(value, str) or len(value) > MAX_NAME_CHARS or not _NAME.match(value):
        check.fail(field, "%s %s must be lowercase kebab-case, starting with a letter, at most %d "
                          "characters" % (what, _shown(value), MAX_NAME_CHARS))
    return value


def _checkpoints(check, value, mtype):
    """The ``checkpoints`` field as a tuple of names, or a refusal naming the field."""
    if mtype != "process":
        check.fail("checkpoints", "only a process module declares checkpoints")
    if not isinstance(value, list):
        check.fail("checkpoints", "must be a list")
    if len(value) > MAX_CHECKPOINTS:
        check.fail("checkpoints", "at most %d checkpoints, not %d" % (MAX_CHECKPOINTS, len(value)))
    for name in value:
        _owned_name(check, name, "checkpoints", "checkpoint name")
    check.unique(value, "checkpoints")
    return tuple(value)


def _caps(check, value, mtype):
    """The ``caps`` field as a tuple of ``Cap``, or a refusal naming the field."""
    if mtype != "process":
        check.fail("caps", "only a process module declares caps")
    if not isinstance(value, list):
        check.fail("caps", "must be a list")
    if len(value) > MAX_CAPS:
        check.fail("caps", "at most %d caps, not %d" % (MAX_CAPS, len(value)))
    caps = []
    for entry in value:
        check.exact_keys(entry, "caps", ("name", "default", "ceiling"))
        name = _owned_name(check, entry["name"], "caps", "cap name")
        default, ceiling = entry["default"], entry["ceiling"]
        if type(default) is not int or type(ceiling) is not int:
            check.fail("caps", "cap %s: 'default' and 'ceiling' must be integers" % name)
        if not 1 <= default <= ceiling <= MAX_CEILING:
            check.fail("caps", "cap %s: need 1 <= default <= ceiling <= %d" % (name, MAX_CEILING))
        caps.append(Cap(name, default, ceiling))
    check.unique([cap.name for cap in caps], "caps")
    return tuple(caps)


def _plain_argument(check, field, commands, entry):
    """The command and argument an entry names, checked: a command the module declares, one of its arguments, and a plain
    one, in none of the command's ``owner``, ``asks``, ``levels`` and ``describes`` lists."""
    name, argument = entry["command"], entry["argument"]
    found = [command for command in commands if command.name == name] if isinstance(name, str) else []
    if not found:
        check.fail(field, "names the command %s, which the module does not declare" % _shown(name))
    command = found[0]
    if not isinstance(argument, str) or argument not in command.arguments:
        check.fail(field, "names %s, which is not one of the arguments of command %s" % (_shown(argument), name))
    if (argument in command.owner or argument in command.asks or argument in dict(command.levels)
            or argument in command.describes):
        check.fail(field, "names %s of command %s, which is owner-run, asks, carries a level or is described; only a plain "
                          "argument may be declared" % (_shown(argument), name))
    return name, argument


def _harness_name(check, field, value):
    if not isinstance(value, str) or len(value) > MAX_NAME_CHARS or not _NAME.match(value):
        check.fail(field, "harness %s must be a module name: lowercase kebab-case, starting with a letter, at most %d "
                          "characters" % (_shown(value), MAX_NAME_CHARS))
    return value


def _entries(check, field, value, mtype, first_party):
    if not first_party:
        check.fail(field, "only a module of the first-party package may declare %s" % field)
    if mtype == "harness":
        check.fail(field, "a harness module declares no %s; the installer renders a harness's own hooks" % field)
    if not isinstance(value, list) or not value or len(value) > MAX_MODULE_HOOKS:
        check.fail(field, "must be a non-empty list of at most %d entries" % MAX_MODULE_HOOKS)
    return value


def _module_hooks(check, value, mtype, first_party, commands):
    """The ``hooks`` field as a tuple of ``ModuleHook``: advisory hooks only (``layout.ADVISORY_EVENTS``)."""
    hooks, seen = [], set()
    for entry in _entries(check, "hooks", value, mtype, first_party):
        check.exact_keys(entry, "hooks", ("harness", "event", "timeout", "command", "argument"), ("matcher",))
        harness = _harness_name(check, "hooks", entry["harness"])
        event = entry["event"]
        if not isinstance(event, str) or event not in _layout.ADVISORY_EVENTS:
            check.fail("hooks", "event %s is not one of the advisory events %s"
                       % (_shown(event), ", ".join(_layout.ADVISORY_EVENTS)))
        matcher = entry.get("matcher")
        if "matcher" in entry and (not isinstance(matcher, str) or not _MATCHER.match(matcher)):
            check.fail("hooks", "matcher %s must be 1 to 64 ASCII letters, digits and _ - |" % _shown(matcher))
        timeout = entry["timeout"]
        if isinstance(timeout, bool) or not isinstance(timeout, int) or not 1 <= timeout <= MAX_MODULE_HOOK_TIMEOUT:
            check.fail("hooks", "timeout must be a whole number of seconds from 1 to %d" % MAX_MODULE_HOOK_TIMEOUT)
        command, argument = _plain_argument(check, "hooks", commands, entry)
        key = (harness, event, matcher)
        if key in seen:
            check.fail("hooks", "two entries for harness %s, event %s and the same matcher" % (harness, event))
        seen.add(key)
        hooks.append(ModuleHook(harness, event, matcher, timeout, command, argument))
    return tuple(hooks)


def _status_lines(check, value, mtype, first_party, commands):
    """The ``status_line`` field as a tuple of ``StatusLine``, at most one per harness."""
    lines, seen = [], set()
    for entry in _entries(check, "status_line", value, mtype, first_party):
        check.exact_keys(entry, "status_line", ("harness", "command", "argument"))
        harness = _harness_name(check, "status_line", entry["harness"])
        command, argument = _plain_argument(check, "status_line", commands, entry)
        if harness in seen:
            check.fail("status_line", "two entries for harness %s" % harness)
        seen.add(harness)
        lines.append(StatusLine(harness, command, argument))
    return tuple(lines)


def parse_module(data, package_name, expected_name, first_party=False):
    """Validate the bytes of one ``module.json``; return a ``Module``."""
    check = _Checker("module", expected_name, package_name)
    try:
        declaration = parse_json(data)
    except ValueError as exc:
        check.fail("module.json", str(exc))
    for key in declaration:
        if key not in MODULE_FIELDS:
            check.fail(_shown(key), "unknown field")
    for key in ("name", "version", "description"):
        if key not in declaration:
            check.fail(key, "missing field")

    name = check.name(declaration["name"], "name", "module name")
    if name != expected_name:
        check.fail("name", "declared name %r differs from the package list entry and "
                           "directory %r" % (name, expected_name))
    version = check.version(declaration["version"])

    description = declaration["description"]
    if (not isinstance(description, str) or not description.strip()
            or len(description) > MAX_DESCRIPTION_CHARS
            or not description.isprintable()):
        check.fail("description", "must be one printable line of at most %d characters"
                   % MAX_DESCRIPTION_CHARS)

    mtype = declaration.get("type", "module")
    if mtype not in TYPES:
        check.fail("type", "%r is not one of %s" % (mtype, ", ".join(TYPES)))

    provides = check.string_list(declaration.get("provides", []), "provides")
    check.unique(provides, "provides")
    for cap in provides:
        prefix, rest = check.capability(cap, "provides")
        if prefix == "slot":
            check.fail("provides", "%r: declare a slot in 'slots', not in 'provides'" % cap)
        if prefix is None:
            if cap in HARNESS_CAPABILITIES and mtype != "harness":
                check.fail("provides", "harness capability %r may be provided only by a "
                                       "harness module" % cap)
            if not first_party:
                check.fail("provides", "unprefixed capability %r is reserved for the "
                                       "first-party package" % cap)
        elif prefix != package_name:
            check.fail("provides", "capability %r must be prefixed with the package name %r"
                       % (cap, package_name))

    requires = []
    raw_requires = check.string_list(declaration.get("requires", []), "requires")
    for entry in raw_requires:
        soft = False
        if isinstance(entry, dict):
            check.exact_keys(entry, "requires", ("capability",), ("soft",))
            cap = entry["capability"]
            soft = entry.get("soft", False)
            if not isinstance(soft, bool):
                check.fail("requires", "'soft' must be true or false")
        else:
            cap = entry
        check.capability(cap, "requires")
        requires.append((cap, soft))
    check.unique([cap for cap, _ in requires], "requires")

    blocks = check.string_list(declaration.get("blocks", []), "blocks")
    for cap in blocks:
        check.capability(cap, "blocks")
    check.unique(blocks, "blocks")

    helpers = check.string_list(declaration.get("helpers", []), "helpers")
    for helper in helpers:
        if (not isinstance(helper, str) or len(helper) > MAX_NAME_CHARS
                or not _HELPER.match(helper)):
            check.fail("helpers", "%r is not a plain tool name" % (helper,))
    check.unique(helpers, "helpers")

    slots = check.string_list(declaration.get("slots", []), "slots")
    for slot in slots:
        check.name(slot, "slots", "slot name")
    check.unique(slots, "slots")

    fills = []
    for entry in check.string_list(declaration.get("fills", []), "fills"):
        check.exact_keys(entry, "fills", ("slot", "source"))
        prefix, rest = check.capability(entry["slot"], "fills")
        if prefix != "slot":
            check.fail("fills", "%r is not a slot; write 'slot:<name>'" % (entry["slot"],))
        check.path(entry["source"], "fills")
        fills.append((entry["slot"], entry["source"]))
    check.unique([slot for slot, _ in fills], "fills")

    ships = check.string_list(declaration.get("ships", []), "ships")
    for rel in ships:
        check.path(rel, "ships")
    check.unique(ships, "ships")

    writes = check.string_list(declaration.get("writes", []), "writes")
    own = (".workbench", _fold(package_name), _fold(name))
    for rel in writes:
        parts = [_fold(part) for part in check.path(rel, "writes")]
        if parts[:2] == [".config", "project-workbench"]:
            check.fail("writes", "%r names the guarded store" % rel)
        if parts[0] == ".workbench" and (len(parts) <= 3 or tuple(parts[:3]) != own):
            check.fail("writes", "%r enters .workbench/ outside this module's own namespace "
                                 ".workbench/%s/%s/" % (rel, package_name, name))
    try:
        safefs.check_tree_paths(writes)
    except safefs.SafeFsError as exc:
        check.fail("writes", str(exc))

    commands = _commands(check, declaration.get("commands", {}), ships)
    checks = _checks(check, declaration.get("checks", []), ships, commands)
    approval = _approval(check, declaration["approval"], mtype, commands) if "approval" in declaration else None
    convergence = (_convergence(check, declaration["convergence"], provides, commands)
                   if "convergence" in declaration else None)
    checkpoints = _checkpoints(check, declaration["checkpoints"], mtype) if "checkpoints" in declaration else ()
    caps = _caps(check, declaration["caps"], mtype) if "caps" in declaration else ()
    ask_reads = _ask_reads(check, declaration["ask_reads"]) if "ask_reads" in declaration else ()
    hooks = (_module_hooks(check, declaration["hooks"], mtype, first_party, commands)
             if "hooks" in declaration else ())
    status_line = (_status_lines(check, declaration["status_line"], mtype, first_party, commands)
                   if "status_line" in declaration else ())

    layout = declaration.get("layout")
    if mtype == "harness":
        if "layout" not in declaration:
            check.fail("layout", "a harness module must declare a layout")
        if not isinstance(layout, dict):
            check.fail("layout", "must be an object")
        for key in layout:
            if key not in LAYOUT_KEYS:
                check.fail("layout", "unknown key %r (expected one of %s)"
                           % (key, ", ".join(LAYOUT_KEYS)))
    elif "layout" in declaration:
        check.fail("layout", "only a harness module declares a layout")

    return Module(name, version, mtype, description, tuple(provides), tuple(requires),
                  tuple(blocks), tuple(helpers), tuple(slots), tuple(fills), tuple(writes),
                  tuple(ships), commands, checks, layout, declaration, approval, checkpoints, caps,
                  convergence, ask_reads, hooks, status_line)


# --- from a directory ------------------------------------------------------------------------


def load_package(path, first_party=False):
    """Read and validate a package directory; return ``Loaded``.

    Problems are collected, not raised. A package-level failure leaves no modules.
    """
    shown = path
    try:
        with safefs.Root(path, "package") as root:
            entries = root.walk()
            kinds = {entry.rel: entry.kind for entry in entries}
            data = _read(root, "package.json", kinds)
            package = parse_package(data, shown)
            problems = []
            modules = []
            for name in package.modules:
                try:
                    modules.append(_load_module(root, kinds, package, name, first_party))
                except DeclarationError as exc:
                    problems.append(exc)
                except safefs.SafeFsError as exc:
                    problems.append(DeclarationError("module", name, "module.json", str(exc),
                                                     package.name))
            listed = set(package.modules)
            for rel, kind in sorted(kinds.items()):
                if "/" in rel or kind != "dir" or rel in listed:
                    continue
                if kinds.get(rel + "/module.json") == "file":
                    problems.append(DeclarationError(
                        "package", package.name, "modules",
                        "directory %r holds a module.json but is not listed in 'modules'" % rel))
            return Loaded(package, modules, problems)
    except DeclarationError as exc:
        return Loaded(None, [], [exc])
    except safefs.SafeFsError as exc:
        return Loaded(None, [], [DeclarationError("package", shown, "package.json", str(exc))])


def _read(root, rel, kinds):
    if kinds.get(rel) != "file":
        raise safefs.SafeFsError("%s is missing or is not a regular file" % rel)
    return root.read_file(rel, limit=MAX_DECLARATION_BYTES)


def _load_module(root, kinds, package, name, first_party):
    if kinds.get(name) != "dir":
        raise DeclarationError("module", name, "directory",
                               "listed in 'modules' but there is no directory of that name",
                               package.name)
    data = _read(root, name + "/module.json", kinds)
    return parse_module(data, package.name, name, first_party)
