"""Turn neutral harness items into the exact files a harness receives, and render its permissions.

``translate`` is a pure function: it reads nothing and writes nothing. Its input is the items of
``neutral.read_items``, a layout that ``layout.problems`` accepts, the hand-written overrides of
``harness/<name>/`` and the exclusions of its manifest. Its output is the files to write, with
their bytes, mode and hash, and a list of reports for the owner.

It fails closed. An agent is only installed with an explicit allowlist the layout can express;
a harness that omits ``tools`` from an agent gives it every tool, so an agent that cannot be
restricted is skipped and never written, and so is one none of whose tools the layout can grant.
Dropping a field, or one tool from an allowlist, only loses convenience and is reported.

Every front-matter value is written as a double-quoted string, so a name such as ``null`` or a
description such as ``a: b`` stays the text the author wrote. A neutral value is printable ASCII
(``neutral``), which a JSON string quotes into the same text as a YAML double-quoted one.

``render_permissions`` (below) builds the local settings file from the neutral rules, the floor and
the owner-run commands of ``rules``, and, when asked, the one hook the installer renders, the edit gate's
(``render_hook``), and a deny for the files that carry another hook, the one a confined agent's own file holds
(``_agent_hook``).

An override replaces the translation of one item, by kind and name, with files the module author
wrote in the harness's own format. Apart from an agent, which must still name a tools allowlist
(``_unrestricted``), they are not inspected: the owner approves them with the module, and every
override is reported. A confined agent takes no override, because the file that carries its hook is the
one an override would replace.
"""

import collections
import hashlib
import json
import re

from . import declarations, floor, layout, neutral, rendering
from .wbkit import display, safefs
from . import rules as rules_module

_PLAIN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._,()/=+-]*\Z")
_TOOL_LIST = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(, ?[A-Za-z][A-Za-z0-9_]*)*\Z")
_YAML_WORDS = ("null", "true", "false", "yes", "no", "on", "off", "y", "n", "nan", "inf")
_FRONT_LINE = re.compile(r"^([a-z][a-z-]*): (\S.*)\Z")
FILE_MODE = 0o644
CAPABILITY = {"skill": "skills", "agent": "agents", "command": "commands"}
FIELD_ORDER = {"skill": ("name", "description"),
               "command": ("name", "description", "args"),
               "agent": ("name", "description", "tools", "model")}

Planned = collections.namedtuple("Planned", "path data mode sha256 source")
Report = collections.namedtuple("Report", "level item message")
# `confined` are the paths of the agent files that carry a hook, which the deny of `render_permissions` protects.
Result = collections.namedtuple("Result", "files reports confined")


class PlanError(ValueError):
    """The input cannot be translated at all; nothing is planned."""


def quote(value):
    """Return ``value`` as a double-quoted string that YAML and JSON read back unchanged."""
    return json.dumps(value)


# The text a confined agent's body writes where its scratch directory goes.
SCRATCH_TOKEN = "{scratch}"


def _item_id(kind, name):
    return "%s/%s" % (kind, name)


def translate(items, harness_layout, overrides, excludes, provides=declarations.HARNESS_CAPABILITIES,
              harness_name=None, uid=None, project=None):
    """Plan the files for ``items``.

    ``overrides`` maps ``(kind, name)`` to ``{relative path: bytes}``: for a skill the files below
    its directory (``SKILL.md`` is required), for an agent or a command the one ``<name>.md``.
    ``excludes`` maps ``(kind, name)`` to the reason it is not installed. ``provides`` is the
    set of capabilities the harness module declares. A hook has no neutral form, so an item that
    needs hooks is skipped even when the harness provides the installer's own hook. A confined agent
    (``writes`` or ``run``) is rendered with the hook that runs the agent gate, which names
    `harness_name`; without a name the command can take, it is skipped. Where a confined agent's body writes
    ``{scratch}``, it is given the directory the gate fills for `uid`, the project whose ID is `project` and the agent
    (``layout.project_key``, ``layout.fill_scratch``); with no uid or no project ID, such an agent is skipped. `uid` and
    `project` are passed in, never read here. Raises ``PlanError``.
    """
    if uid is not None and (isinstance(uid, bool) or not isinstance(uid, int) or uid < 0):
        raise PlanError("the user id is not a whole number")
    scratch_key = None
    if project is not None:
        try:
            scratch_key = layout.project_key(project)
        except ValueError as exc:
            raise PlanError(str(exc))
    provides = tuple(name for name in provides if name != "hooks")
    found = layout.problems(harness_layout)
    if found:
        raise PlanError("the layout is refused: " + "; ".join(found))
    items = list(items)
    for key, reason in excludes.items():
        if not isinstance(reason, str):
            raise PlanError("%s: the reason for an exclusion must be text" % _item_id(*key))
    known = {(item.kind, item.name): item for item in items}
    if len(known) != len(items):
        raise PlanError("two items have the same kind and name")
    for key in sorted(excludes):
        if key not in known:
            raise PlanError("%s: excluded, but the module has no such neutral item"
                            % _item_id(*key))
    for key in sorted(overrides):
        if key not in known:
            raise PlanError("%s: has an override, but the module has no such neutral item"
                            % _item_id(*key))
        if key in excludes:
            raise PlanError("%s is both overridden and excluded" % _item_id(*key))
    kinds = harness_layout.get("kinds", {})
    files = []
    reports = []
    confined = []
    for key in sorted(known):
        item = known[key]
        ident = _item_id(*key)
        if key in excludes:
            reports.append(Report("excluded", ident, excludes[key]))
            continue
        reason = _unavailable(item, kinds, provides)
        if reason:
            reports.append(Report("skipped", ident, reason))
            continue
        spec = kinds[item.kind]
        hook = None
        if _confined(item):
            reason = _confinable(item, harness_name, key in overrides)
            if reason:
                reports.append(Report("skipped", ident, reason))
                continue
            hook = _agent_hook(spec, harness_name, item.name)
            if SCRATCH_TOKEN in item.body:
                if uid is None or scratch_key is None:
                    reports.append(Report("skipped", ident, "its text names its scratch directory, and no %s was "
                                                            "given to fill it, so it is not installed"
                                          % ("user id" if uid is None else "project ID")))
                    continue
                item = item._replace(body=item.body.replace(
                    SCRATCH_TOKEN, "/" + "/".join(layout.fill_scratch(spec["scratch"], uid, scratch_key, item.name))))
        if key in overrides:
            made = _override(item, spec, overrides[key])
            problem = _unrestricted(spec, made[0][1]) if item.kind == "agent" else None
            if problem:
                reports.append(Report("skipped", ident, problem))
                continue
            reports.append(Report("overridden", ident,
                                  "replaced by the module's own files for this harness"))
        else:
            made = _render(item, spec, reports, hook)
            if made is None:
                continue
        if hook:
            confined.append(made[0][0])
        files.extend(Planned(path, data, FILE_MODE, hashlib.sha256(data).hexdigest(), ident)
                     for path, data in made)
    _no_collision(files)
    files.sort()
    reports.sort()
    return Result(tuple(files), tuple(reports), tuple(sorted(confined)))


def render_root(harness_layout):
    """The root file of the layout as a ``Planned``, or None when it has none.

    It holds the one import line of the layout and nothing else: guidance generated into a root
    file waits for a module that supplies it.
    """
    found = layout.problems(harness_layout)
    if found:
        raise PlanError("the layout is refused: " + "; ".join(found))
    root = harness_layout.get("root", "none")
    if root == "none":
        return None
    data = ("@%s\n" % root["import"]).encode("utf-8")
    return Planned(root["file"], data, FILE_MODE, hashlib.sha256(data).hexdigest(), "root")


def _unavailable(item, kinds, provides):
    if CAPABILITY[item.kind] not in provides:
        return "this harness does not provide %s" % CAPABILITY[item.kind]
    if item.kind not in kinds:
        return "this harness has no %s" % item.kind
    if item.kind == "agent" and (item.writes or item.run):
        # Fail closed, as for an agent whose tools cannot be restricted: a limit nothing enforces is no limit.
        if "hook" not in kinds["agent"] or "scratch" not in kinds["agent"]:
            return ("it declares limits on what it writes and runs, and this harness has no per-agent hook "
                    "and scratch directory to enforce them, so it is not installed")
        if "permissions" not in provides:
            return ("it declares limits on what it writes and runs, and this harness provides no permissions, "
                    "so the file that carries the hook that enforces them could not be protected from an edit, "
                    "so it is not installed")
    lacking = [need for need in item.needs if need not in provides]
    if lacking:
        return "needs %s, which this harness does not provide" % ", ".join(lacking)
    return None


def _confined(item):
    return item.kind == "agent" and bool(item.writes or item.run)


def _confinable(item, harness_name, overridden):
    """Why a confined agent cannot be given its hook, or None. Both names go into a command, so each must be one
    the gate command takes (``_HARNESS_NAME``); and the file that carries the hook is not the module's to replace."""
    if not (isinstance(harness_name, str) and _HARNESS_NAME.match(harness_name)):
        return ("it declares limits on what it writes and runs, and the harness name %r is not one the agent gate "
                "command takes, so it is not installed" % (harness_name,))
    if not _HARNESS_NAME.match(item.name):
        return ("it declares limits on what it writes and runs, and the agent name %r is not one the agent gate "
                "command takes, so it is not installed" % item.name)
    if overridden:
        return ("it declares limits on what it writes and runs, and the module also gives its own file for this "
                "harness, which would replace the file that carries the hook that enforces them, so it is not "
                "installed")
    return None


def _agent_hook(spec, harness_name, agent_name):
    """The lines of the front matter that hold a confined agent's hook, in the layout's key, event, time limit and
    block code. The matcher is every tool name the layout gives ``edit`` and ``shell``, the same table the agent's
    ``tools`` line is built from, so a tool the agent is granted for either is a tool the hook sees. The command is
    ``wb agent-gate <harness> <agent> || exit <code>``: the ``|| exit`` turns a missing program or any other failure
    into the code the harness takes as a block."""
    hook, table = spec["hook"], spec["tools"]
    matcher = "|".join(sorted(set(table["edit"]) | set(table["shell"])))
    command = "wb agent-gate %s %s || exit %d" % (harness_name, agent_name, hook["block_code"])
    return ["%s:" % hook["key"],
            "  %s:" % hook["event"],
            "    - matcher: %s" % quote(matcher),
            "      hooks:",
            "        - type: command",
            "          command: %s" % quote(command),
            "          timeout: %d" % hook["timeout"]]


def _directory(kind, spec, name):
    tail = "/{name}/SKILL.md" if kind == "skill" else "/{name}.md"
    return spec["path"][:-len(tail)]


def _item_path(item, spec):
    return spec["path"].replace("{name}", item.name)


def _render(item, spec, reports, hook=None):
    ident = _item_id(item.kind, item.name)
    fields = spec["fields"]
    values = {"name": item.name, "description": item.description, "args": item.args,
              "model": item.model}
    lines = []
    dropped = []
    for field in FIELD_ORDER[item.kind]:
        if field == "tools":
            tools = _agent_tools(item, spec, reports)
            if tools is None:
                return None
            lines.append("%s: %s" % (fields["tools"], quote(tools)))
            continue
        if not values[field]:
            continue
        if field not in fields:
            dropped.append(field)
            continue
        lines.append("%s: %s" % (fields[field], quote(values[field])))
    if dropped:
        reports.append(Report("warning", ident, "the harness has no field for %s; dropped"
                              % ", ".join(dropped)))
    head = "---\n" + "".join(line + "\n" for line in lines + (hook or [])) + "---\n"
    made = [(_item_path(item, spec), (head + item.body).encode("utf-8"))]
    base = _directory(item.kind, spec, item.name) + "/" + item.name
    made.extend((base + "/" + bundled.rel, bundled.data) for bundled in item.files)
    return made


def _agent_tools(item, spec, reports):
    ident = _item_id(item.kind, item.name)
    table = spec.get("tools")
    if "tools" not in spec["fields"] or not table:
        reports.append(Report("skipped", ident, "this harness cannot restrict an agent's tools, "
                                                "so the agent cannot be restricted and is not "
                                                "installed"))
        return None
    granted = set()
    missing = []
    for tool in item.tools:
        if tool in table:
            granted.update(table[tool])
        else:
            missing.append(tool)
    if not granted:
        reports.append(Report("skipped", ident, "none of its tools (%s) can be granted by this "
                                                "harness, so it is not installed"
                              % ", ".join(item.tools)))
        return None
    if missing:
        reports.append(Report("warning", ident, "this harness cannot grant %s; the agent gets "
                                                "less than it asked for" % ", ".join(missing)))
    return ", ".join(sorted(granted))


def _override(item, spec, given):
    ident = _item_id(item.kind, item.name)
    if not isinstance(given, dict) or not given:
        raise PlanError("%s: the override has no files" % ident)
    for rel, data in given.items():
        if not isinstance(rel, str) or not isinstance(data, bytes):
            raise PlanError("%s: an override is {path: bytes}" % ident)
    try:
        safefs.check_tree_paths(sorted(given))
    except safefs.SafeFsError as exc:
        raise PlanError("%s: override: %s" % (ident, exc))
    if sum(len(data) for data in given.values()) > neutral.MAX_TOTAL_BYTES \
            or any(len(data) > neutral.MAX_FILE_BYTES for data in given.values()):
        raise PlanError("%s: the override is too large" % ident)
    if len(given) > neutral.MAX_BUNDLED + 1:
        raise PlanError("%s: the override has too many files" % ident)
    if item.kind == "skill":
        if "SKILL.md" not in given:
            raise PlanError("%s: the override has no SKILL.md" % ident)
        base = _directory("skill", spec, item.name) + "/" + item.name
        return [(base + "/" + rel, data) for rel, data in sorted(given.items())]
    if sorted(given) != [item.name + ".md"]:
        raise PlanError("%s: the override must be the one file %s.md" % (ident, item.name))
    return [(_item_path(item, spec), given[item.name + ".md"])]


def _unrestricted(spec, data):
    """Return why an agent override is refused, or None when it names a tools allowlist.

    The harness gives an agent every tool when the field is missing, so an override is held to
    the same rule as a translated agent: the layout must be able to restrict, and the file's
    front matter must carry a non-empty tools line.
    """
    if "tools" not in spec["fields"] or not spec.get("tools"):
        return ("this harness cannot restrict an agent's tools, so the agent cannot be "
                "restricted and its override is not installed")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return "the agent override is not UTF-8; not installed"
    if "\r" in text:
        return "the agent override has a carriage return; not installed"
    lines = text.split("\n")
    if lines[0] != "---" or "---" not in lines[1:]:
        return "the agent override has no complete front matter, so it names no tools; not installed"
    key = spec["fields"]["tools"]
    allowed = {name for names in spec["tools"].values() for name in names}
    mapped = set(spec["fields"].values())
    found = []
    seen = set()
    for line in lines[1:lines.index("---", 1)]:
        if not all(" " <= c <= "~" for c in line):
            return ("the agent override's front matter has a character other than printable "
                    "ASCII, which a YAML reader may take as a line break; not installed")
        match = _FRONT_LINE.match(line)
        if not match:
            return ("the agent override has a front-matter line that is not a plain "
                    "'key: value'; not installed")
        name, value = match.groups()
        if name in seen:
            return "the agent override gives %r twice; not installed" % name
        seen.add(name)
        if name not in mapped:
            return ("the agent override sets %r, which this harness's layout does not map; "
                    "not installed" % name)
        value = _scalar(value)
        if value is None:
            return ("the agent override has a value that is not a plain or a double-quoted "
                    "single-line string; not installed")
        if name == key:
            found.append(value)
    if len(found) != 1:
        return "the agent override must name its tools exactly once; not installed"
    if not _TOOL_LIST.match(found[0]) or not all(
            part in allowed for part in re.split(r", ?", found[0])):
        return ("the agent override lists tools this harness's layout does not define, "
                "so it is not installed")
    return None


def _scalar(value):
    """The text of a front-matter value that is one self-contained string, or None.

    Two shapes only: a complete double-quoted string (what ``quote`` writes), or a plain scalar
    of letters, digits and a few marks that YAML reads as text and not as a number, a boolean or
    null. Anything else could be read across lines or as another type.
    """
    if value.startswith('"'):
        try:
            text = json.loads(value)
        except ValueError:
            return None
        return text if isinstance(text, str) and "---" not in text else None
    if not _PLAIN.match(value) or "---" in value or value.casefold() in _YAML_WORDS:
        return None
    for convert in (int, float):
        try:
            convert(value.replace("_", "x"))
            return None
        except ValueError:
            pass
    try:
        int(value, 0)
        return None
    except ValueError:
        return value


def _no_collision(files):
    seen = {}
    for planned in files:
        if planned.path in seen:
            raise PlanError("%s and %s map to the same path %s"
                            % (seen[planned.path], planned.source, planned.path))
        seen[planned.path] = planned.source
    try:
        safefs.check_tree_paths(sorted(seen))
    except safefs.SafeFsError as exc:
        raise PlanError(str(exc))


# --- permission rendering ----------------------------------------------------

_PATH_CHARS = set(neutral.PATTERN_CHARS) - {"*"}


def _absolute(prefix, path, home):
    """Spell the absolute `path` as the layout's `prefix` requires, or raise PlanError."""
    if not path.startswith("/") or any(c not in neutral.PATTERN_CHARS for c in path):
        raise PlanError("cannot write the path %r as a permission rule" % path)
    if prefix == "~/":
        base = home.rstrip("/") + "/"
        if not path.startswith(base):
            raise PlanError("%s is outside the home directory, which this harness cannot "
                            "write as a rule" % path)
        return "~/" + path[len(base):]
    return "//" + path.lstrip("/")


def _path_pattern(prefix, pattern, home):
    """A neutral path pattern: `~/x` is under home, `/x` is absolute, anything else is kept."""
    if pattern.startswith("~") and not pattern.startswith("~/"):
        raise PlanError("%r: only '~/...' names the home directory" % pattern)
    if pattern.startswith("~/"):
        return _absolute(prefix, home.rstrip("/") + "/" + pattern[2:], home)
    if pattern.startswith("/"):
        return _absolute(prefix, pattern, home)
    return pattern


_HARNESS_NAME = layout.NAME_PATTERN
# The file git reads the clone's own ignore lines from, which the edit gate's hook is protected along with.
GIT_EXCLUDE = ".git/info/exclude"


def hook_described(harness_layout):
    """Whether the layout carries the whole description of the one hook the installer renders."""
    hooks = harness_layout.get("hooks", "none")
    return isinstance(hooks, dict) and all(key in hooks for key in ("targets",) + layout.HOOK_RENDER)


def command_gate_described(harness_layout):
    """Whether the layout describes the command gate: the hook description (event, timeout, block code) and a
    ``command_gate`` with a tool, a field and a time limit."""
    hooks = harness_layout.get("hooks", "none")
    return isinstance(hooks, dict) and isinstance(hooks.get("command_gate"), dict) \
        and all(key in hooks for key in layout.HOOK_RENDER)


def render_command_gate(harness_layout, harness_name):
    """``(settings key, value)`` of the command gate's hook for the harness named `harness_name`: the layout's event, the
    layout's tool as the matcher and ``wb gate-command <harness> || exit <code>``. Raises ``PlanError``."""
    found = layout.problems(harness_layout)
    if found:
        raise PlanError("the layout is refused: " + "; ".join(found))
    if not command_gate_described(harness_layout):
        raise PlanError("this layout does not describe the command gate")
    if not isinstance(harness_name, str) or not _HARNESS_NAME.match(harness_name):
        raise PlanError("the harness name %r is not one the gate command takes" % (harness_name,))
    hooks = harness_layout["hooks"]
    gate = hooks["command_gate"]
    command = "wb gate-command %s || exit %d" % (harness_name, hooks["block_code"])
    entry = {"matcher": gate["tool"], "hooks": [{"type": "command", "command": command, "timeout": gate["timeout"]}]}
    return hooks["settings_key"], {hooks["event"]: [entry]}


def render_hook(harness_layout, harness_name):
    """``(settings key, value)`` of the edit gate's hook for the harness named `harness_name`.

    The event, the tools whose calls it covers, the time limit and the exit code that blocks all come from the
    layout; the command is ``wb gate <harness> || exit <code>``. The ``|| exit`` turns a missing program or any
    other failure of the gate into the code the harness takes as a block. Raises ``PlanError``."""
    found = layout.problems(harness_layout)
    if found:
        raise PlanError("the layout is refused: " + "; ".join(found))
    if not hook_described(harness_layout):
        raise PlanError("this layout does not describe a hook (it needs targets, event, timeout and block_code)")
    if not isinstance(harness_name, str) or not _HARNESS_NAME.match(harness_name):
        raise PlanError("the harness name %r is not one the gate command takes" % (harness_name,))
    hooks = harness_layout["hooks"]
    command = "wb gate %s || exit %d" % (harness_name, hooks["block_code"])
    entry = {"matcher": "|".join(sorted(hooks["targets"])),
             "hooks": [{"type": "command", "command": command, "timeout": hooks["timeout"]}]}
    return hooks["settings_key"], {hooks["event"]: [entry]}


# An entry a module declares, for one harness (decision ``2026-12-22-modules-declare-advisory-hooks-and-a-status-line``):
# `module` is ``<package>/<module>``, `kind` is ``hook`` or ``status_line``; `event`, `matcher` and `timeout` are None for a
# status line, and `matcher` may be None for a hook. `capability` is the first unprefixed capability the module provides,
# which the command line names, so that only a module that provides it can answer (decision
# ``2026-12-22-rendered-module-entries-name-their-capability-and-stop-only-the-helper``, point 1).
ModuleEntry = collections.namedtuple("ModuleEntry", "module kind event matcher timeout command argument capability",
                                     defaults=(None,))
MODULE_ENTRY_KINDS = ("hook", "status_line")
LAUNCH = "env -u CLAUDE_ENV_FILE wb run --provides %s %s %s"
_ENTRY_CAPABILITY = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}\Z")  # an unprefixed capability (``commands._CAPABILITY``, no ``:``)
_ENTRY_COMMAND = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,63}\Z")  # a declared command name (``declarations._HELPER``)
_ENTRY_ARGUMENT = re.compile(r"^[a-z][a-z0-9-]{0,63}\Z")  # a declared argument (``declarations._ARGUMENT``)


def _token(item):
    return "%s/%s" % (item.package, item.name)


def _plain_capability(provides):
    """The first, in sorted order, of `provides` that carries no package prefix, or None."""
    plain = sorted(cap for cap in provides if isinstance(cap, str) and ":" not in cap)
    return plain[0] if plain else None


def _capability(item):
    """The first, in sorted order, of the capabilities `item` provides that carry no package prefix, or ``PlanError``."""
    plain = _plain_capability(getattr(item.module, "provides", ()))
    if plain is None:
        raise PlanError("the module %s declares a hook or a status line, and provides no capability without a package "
                        "prefix, which its entry must name" % shown_token(_token(item)))
    return plain


# What each display says an entry's output reaches (plan ``2026-12-22-module-hook-rendering``, increment D).
HOOK_OUTPUT = "its output reaches the agent"
STATUS_OUTPUT = ("its output is shown in the status line, not to the agent, and it is rendered only where the owner's "
                 "settings opt in to it")


def declared_entries(package, declaration):
    """``(harness, ModuleEntry)`` for each hook and status line that `declaration` (a parsed ``module.json`` of the package
    named `package`) declares, in the order declared, hooks first, each naming the capability its command line would name
    (None when the module provides no unprefixed one, which attach refuses)."""
    token = "%s/%s" % (package, declaration.name)
    capability = _plain_capability(getattr(declaration, "provides", ()))
    found = [(hook.harness, ModuleEntry(token, "hook", hook.event, hook.matcher, hook.timeout, hook.command,
                                        hook.argument, capability))
             for hook in getattr(declaration, "hooks", ())]
    found.extend((line.harness, ModuleEntry(token, "status_line", None, None, None, line.command, line.argument,
                                            capability))
                 for line in getattr(declaration, "status_line", ()))
    return found


def entry_key(entry):
    """What the rendering record keeps of an entry: its module, kind, event and matcher."""
    return (entry.module, entry.kind, entry.event, entry.matcher)


def describe_entry(entry, harness=None):
    """One line of printable ASCII naming `entry`: a hook or a status line, its module, the harness when given, a hook's
    event, matcher and timeout, the command it runs, and what its output reaches. An entry that cannot be rendered says
    why instead of a command."""
    head = "%s of %s" % ("hook" if entry.kind == "hook" else "status line", shown_token(entry.module))
    if harness is not None:
        head += " for %s" % shown_token(harness)
    if entry.kind == "hook":
        head += ": %s, %s, timeout %s s" % (
            shown_token(entry.event), "no matcher" if entry.matcher is None else "matcher %s" % shown_token(entry.matcher),
            shown_token(entry.timeout))
    if entry.capability is None:
        return head + "; not rendered: the module provides no capability without a package prefix"
    try:
        command = _entry_command(entry)
    except PlanError as exc:
        return head + "; not rendered: %s" % shown_token(exc)
    # Shown whole: nothing a package controls is shortened in a display (``request.py``); verified parts are ASCII.
    return "%s; runs %s; %s" % (head, display.ascii_text(command).replace("\\", "\\\\"),
                                HOOK_OUTPUT if entry.kind == "hook" else STATUS_OUTPUT)


def describe_recorded(item):
    """One line naming an entry that a rendering record lists (``rendering.module_entries``): only its module, kind, event
    and matcher are recorded."""
    head = "%s of %s" % ("hook" if item.get("kind") == "hook" else "status line", shown_token(item.get("module")))
    if item.get("kind") == "hook":
        head += ": %s, %s" % (shown_token(item.get("event")), "no matcher" if item.get("matcher") is None
                              else "matcher %s" % shown_token(item.get("matcher")))
    return head


def shown_token(text):
    """`text` as it may be printed: printable ASCII, at most 129 characters."""
    return "".join(c if " " <= c <= "~" else "?" for c in str(text))[:129]


def module_entries(harness_name, harness_layout, provides, modules, first_party, opt_in):
    """``(entries, notes)``: the ``ModuleEntry`` items the harness named `harness_name` receives from the declarations of
    `modules` (verified modules, each with ``package``, ``name``, ``type`` and ``module``), and the notes to print.

    Hooks come first, from the modules in the order of their names, each module's in the order it declares them; the status
    line is the one of the module that `opt_in` (the owner's ``<package>/<module>``, or None) names, last. An entry declared
    for another harness is not read, and neither is a harness module's own declaration.

    A harness that does not provide ``hooks``, or whose layout takes no module entry (neither ``module_events`` nor
    ``status_line``), receives none, with a note naming the modules whose entries are left out. Otherwise a declared hook
    whose event the layout does not list, and a declared status line when the layout names no key for one, are refused
    (``PlanError``). So is an entry of a module whose package is not in `first_party`, whatever the harness. An opt-in naming
    a module that this project lacks, or one that declares no status line for this harness, is a note. A declaring module that provides no capability without a package
    prefix is refused (``PlanError``): the entry's command names the first of them."""
    declared = []
    for item in sorted(modules, key=lambda m: (m.name, m.package)):
        if item.type == "harness":
            continue
        hooks = [hook for hook in item.module.hooks if hook.harness == harness_name]
        lines = [line for line in item.module.status_line if line.harness == harness_name]
        if hooks or lines:
            declared.append((item, hooks, lines))
    for item, _, _ in declared:
        if item.package not in first_party:
            raise PlanError("the module %s declares a hook or a status line, and only a first-party module may"
                            % shown_token(_token(item)))
    facts = layout.module_hook_facts(harness_layout)
    notes = []
    if not ("hooks" in provides and (facts["module_events"] or facts["status_line"])):
        if declared:
            notes.append("this harness takes no hook or status line from a module, so what %s declare%s is not rendered"
                         % (", ".join(shown_token(_token(item)) for item, _, _ in declared),
                            "s" if len(declared) == 1 else ""))
        if opt_in is not None:
            notes.append("the settings choose the status line of %s, and this harness takes none from a module; no status "
                         "line is rendered" % shown_token(opt_in))
        return [], notes
    entries = []
    for item, hooks, lines in declared:
        for hook in hooks:
            if hook.event not in facts["module_events"]:
                raise PlanError("the module %s declares a hook for the event %s, which this harness does not take from a "
                                "module (it takes %s)" % (shown_token(_token(item)), shown_token(hook.event),
                                                          ", ".join(facts["module_events"]) or "none"))
            entries.append(ModuleEntry(_token(item), "hook", hook.event, hook.matcher, hook.timeout, hook.command,
                                       hook.argument, _capability(item)))
        if lines and not facts["status_line"]:
            raise PlanError("the module %s declares a status line, and this harness names no settings key for one"
                            % shown_token(_token(item)))
    if opt_in is not None:
        chosen = [(item, lines) for item, _, lines in declared if _token(item) == opt_in and lines]
        if chosen:
            item, lines = chosen[0]
            entries.append(ModuleEntry(_token(item), "status_line", None, None, None, lines[0].command, lines[0].argument,
                                       _capability(item)))
        else:
            notes.append("the settings choose the status line of %s, which this project does not have or which declares "
                         "none for this harness; no status line is rendered" % shown_token(opt_in))
    # What the rendering record can hold, so that an attach never writes a record its reader refuses.
    for entry in entries:
        if not rendering.module_token(entry.module):
            raise PlanError("the module %s declares a hook or a status line, and only a module whose package and name are "
                            "each at most 64 characters may" % shown_token(entry.module))
    if len(entries) > rendering.MAX_MODULE_ENTRIES:
        raise PlanError("the modules declare %d hooks and status lines for this harness, and at most %d are rendered"
                        % (len(entries), rendering.MAX_MODULE_ENTRIES))
    return entries, notes


def _entry_command(entry):
    """The command line an entry runs, after its parts are checked again, since they reach a shell."""
    if not (isinstance(entry, ModuleEntry) and entry.kind in MODULE_ENTRY_KINDS
            and isinstance(entry.command, str) and _ENTRY_COMMAND.match(entry.command)
            and isinstance(entry.argument, str) and _ENTRY_ARGUMENT.match(entry.argument)
            and isinstance(entry.capability, str) and _ENTRY_CAPABILITY.match(entry.capability)):
        raise PlanError("not a module entry that can be rendered: %r" % (entry,))
    if entry.kind == "hook":
        if not (isinstance(entry.event, str) and entry.event in layout.ADVISORY_EVENTS):
            raise PlanError("a module hook's event must be one of %s" % ", ".join(layout.ADVISORY_EVENTS))
        if entry.matcher is not None and not (isinstance(entry.matcher, str) and declarations._MATCHER.match(entry.matcher)):
            raise PlanError("a module hook's matcher is not one that can be rendered: %r" % (entry.matcher,))
        if type(entry.timeout) is not int or not 1 <= entry.timeout <= declarations.MAX_MODULE_HOOK_TIMEOUT:
            raise PlanError("a module hook's timeout must be 1 to %d seconds" % declarations.MAX_MODULE_HOOK_TIMEOUT)
    return LAUNCH % (entry.capability, entry.command, entry.argument)


def _render_entries(harness_layout, entries):
    """``(settings key, {event: [entry, ...]})`` of the hooks among `entries`, or None, and ``(key, value)`` of the status
    line, or None. Raises ``PlanError``."""
    facts = layout.module_hook_facts(harness_layout)
    hooks, status = {}, None
    for entry in entries:
        command = _entry_command(entry)
        if entry.kind == "hook":
            if entry.event not in facts["module_events"]:
                raise PlanError("this layout takes no module hook for the event %s" % entry.event)
            item = {"hooks": [{"type": "command", "command": command, "timeout": entry.timeout}]}
            if entry.matcher is not None:
                item["matcher"] = entry.matcher
            hooks.setdefault(entry.event, []).append(item)
        else:
            if not facts["status_line"]:
                raise PlanError("this layout names no settings key for a status line")
            if status is not None:
                raise PlanError("only one status line can be rendered")
            status = (facts["status_line"], {"type": "command", "command": command})
    return ((harness_layout["hooks"]["settings_key"], hooks) if hooks else None), status


def _spelled(paths, root):
    """The patterns of the files at `paths`, relative to the project: from the directory the harness starts in, from
    any directory below it, and by the absolute path in the project at `root`."""
    return ([spelled + path for path in paths for spelled in ("", "**/")]
            + [root.rstrip("/") + "/" + path for path in paths])


def _protected(settings, root):
    """The patterns of the files the hook is kept in: the settings file and git's exclude file, spelled from the
    directory the harness starts in, from any directory below it, and by their absolute path in the project at
    `root`. A relative pattern is matched from where the session started, so only the absolute one holds when the
    session starts below the root. The agent may not write them; the owner edits them by hand. This is the one rule
    beyond the hook itself, and it is rendered here and nowhere else."""
    shared = [settings["shared"]] if settings.get("shared") else []
    return _spelled((settings["path"], *shared, GIT_EXCLUDE), root)


def _plain_relative(path):
    """`path` when it names a file below the project in a way a permission rule can spell, or raise PlanError."""
    if not isinstance(path, str) or not path or path.startswith(("/", "~")) \
            or any(part in ("", ".", "..") for part in path.split("/")) or any(c not in _PATH_CHARS for c in path):
        raise PlanError("cannot protect %r: it is not a plain path below the project that a permission rule can "
                        "name" % (path,))
    return path


def _plain_root(root):
    """`root` when it is an absolute path that can be written as a permission rule, or raise PlanError."""
    if not isinstance(root, str) or not root.startswith("/") or root.rstrip("/") == "" \
            or any(part in ("", ".", "..") for part in root.rstrip("/").split("/")[1:]):
        raise PlanError("the project directory %r is not a plain absolute path" % (root,))
    if any(c not in _PATH_CHARS for c in root):
        raise PlanError("cannot write the path %r as a permission rule" % root)
    return root


def render_permissions(rules, harness_layout, store_root, home, hook_for=None, root=None, protect=(),
                       ask_patterns=(), open_patterns=(), command_gate_for=None, module_entries=()):
    """Return the bytes of the local settings file for ``rules`` plus what is always rendered.

    Always rendered: a deny for writes to the guarded store at ``store_root``, a deny for every
    owner-run command in each spelling, and the ask rules of every hard stop of the floor. ``rules``
    are the module's own ``neutral.Rule`` tuples. Nothing here can produce an ``allow``: the
    layout validator ties the two output keys to ``deny`` and ``ask``, and only those are built.
    ``home`` and ``store_root`` are absolute paths; the output has no clock and no ordering
    that depends on the input.

    ``hook_for`` is the name of the harness to render the edit gate's hook for, or None for no hook. A hook
    comes with a deny for the files it is kept in (``_protected``), which names them by their path in the project
    at `root`, an absolute real path; a hook cannot be rendered without it.

    ``protect`` are paths below the project, of files that carry a hook of their own (a confined agent's); each
    gets the same deny in the same three spellings, with or without the edit gate's hook, and needs `root` too.

    ``ask_patterns`` and ``open_patterns`` are shell patterns of owner-run commands whose level is not ``block``
    (``rendering.py``): an open pattern is not denied, and an ask pattern is asked instead, also through the guarded
    store's own ``bin/wb`` (a path-qualified spelling no other pattern names). ``command_gate_for`` is the name of the
    harness to render the command gate's hook for (``render_command_gate``), or None; with either hook the files the hooks
    are kept in are protected. Nothing here builds an ``allow``.

    ``module_entries`` are the ``ModuleEntry`` items that ``module_entries`` selected: a hook goes under its event in the
    layout's hooks key, after the gates' entries, and the status line under the layout's status-line key. Any entry protects
    the files the hooks are kept in, as a gate does. With none, the bytes are the ones rendered without them.
    """
    found = layout.problems(harness_layout)
    if found:
        raise PlanError("the layout is refused: " + "; ".join(found))
    settings = harness_layout.get("local_settings", "none")
    if settings == "none":
        raise PlanError("this layout has no local settings to render permissions into")
    for rule in rules:
        if not isinstance(rule, neutral.Rule) or rule.action not in neutral.RULE_ACTIONS \
                or rule.tool not in neutral.RULE_TOOLS:
            raise PlanError("not a neutral rule: %r" % (rule,))
        try:
            neutral.read_rules([{"action": rule.action, "tool": rule.tool,
                                 "pattern": rule.pattern}])
        except neutral.NeutralError as exc:
            raise PlanError(str(exc))
    if not (isinstance(home, str) and isinstance(store_root, str) and home.startswith("/")
            and store_root.startswith("/")):
        raise PlanError("the home directory and the guarded store must be absolute paths")
    for base in (home, store_root):
        if (any(c not in _PATH_CHARS for c in base) or base.rstrip("/") == ""
                or any(part in ("", ".", "..") for part in base.rstrip("/").split("/")[1:])):
            raise PlanError("cannot write the path %r as a permission rule" % base)
    templates, prefix = settings["rules"], settings["absolute"]

    def render(tool, pattern):
        if tool not in templates:
            raise PlanError("this layout has no rule template for %s, which a rule needs" % tool)
        slot = "{path}" if tool in ("read", "write") else "{pattern}"
        value = _path_pattern(prefix, pattern, home) if slot == "{path}" else pattern
        return templates[tool].replace(slot, value)

    wanted = {"deny": set(), "ask": set()}
    store = store_root.rstrip("/")
    for pattern in (store, store + "/**"):
        wanted["deny"].add(render("write", pattern))
    opened = set(open_patterns)
    for pattern in rules_module.owner_run_patterns():
        if pattern not in opened:
            wanted["deny"].add(render("shell", pattern))
    for pattern in ask_patterns:
        wanted["ask"].add(render("shell", pattern))
        if pattern.startswith("wb "):
            wanted["ask"].add(render("shell", store + "/bin/wb" + pattern[2:]))
    floor_ids = {stop.id for stop in floor.FLOOR}
    for stop_id in sorted(floor_ids):
        for action, tool, pattern in rules_module.FLOOR_RULES[stop_id]:
            wanted[action].add(render(tool, pattern))
    for rule in rules:
        if rule.action == "deny" and rule.tool == "shell" and rule.pattern in opened:
            continue
        wanted[rule.action].add(render(rule.tool, rule.pattern))
    hook = render_hook(harness_layout, hook_for) if hook_for is not None else None
    gate = render_command_gate(harness_layout, command_gate_for) if command_gate_for is not None else None
    declared, status = _render_entries(harness_layout, module_entries) if module_entries else (None, None)
    if hook or gate or declared or status:
        if root is None:
            raise PlanError("the project directory is needed to render a hook")
        wanted["deny"].update(render("write", pattern) for pattern in _protected(settings, _plain_root(root)))
    if hook and gate:
        hook = (hook[0], {event: hook[1].get(event, []) + gate[1].get(event, []) for event in {*hook[1], *gate[1]}})
    elif gate:
        hook = gate
    if declared:
        if hook:
            hook = (hook[0], {event: hook[1].get(event, []) + declared[1].get(event, [])
                              for event in {*hook[1], *declared[1]}})
        else:
            hook = declared
    if protect:
        if root is None:
            raise PlanError("the project directory is needed to protect the files that carry a hook")
        paths = sorted({_plain_relative(path) for path in protect})
        wanted["deny"].update(render("write", pattern) for pattern in _spelled(paths, _plain_root(root)))
    wanted["ask"] -= wanted["deny"]
    document = {}
    for action in ("deny", "ask"):
        node = document
        *parents, last = settings["actions"][action].split(".")
        for part in parents:
            node = node.setdefault(part, {})
        node[last] = sorted(wanted[action])
    if hook:
        document[hook[0]] = hook[1]
    if status:
        if status[0] in document:
            raise PlanError("the status line's settings key %s is already used in this file" % status[0])
        document[status[0]] = status[1]
    return (json.dumps(document, indent=2, sort_keys=True) + "\n").encode("utf-8")
