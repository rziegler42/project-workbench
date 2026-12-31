"""The command line: ``python3 -m workbench verify``.

Exit codes: 0 accepted, 1 refused, 2 usage error. The command reads the package and
writes nothing there; every command first creates the guarded store if it is missing.
"""

import argparse
import io
import os
import re
import stat
import sys

from . import (acknowledge, agent_gate, approvalcmd, approve, attach, check, command_gate, delegation, doctor, enroll, firstparty,
               gate_hook, gatelog, harnesses, incrementcheck, install, launch, levelrun, levels, pins, planapprovals, preview,
               recover, rendering, rerender, settings, settingscmd, sources, store, target, upgrade, verify)
from . import commands as module_commands
from .layout import NAME_PATTERN
from .wbkit import digest as kitdigest, display, safefs

PROG = "python3 -m workbench"
USAGE = ("usage: python3 -m workbench verify [<package> | --dir <path>] "
         "[--select <module> ...] [--no-harness-required]\n"
         "       python3 -m workbench preview approve <package> [--module <name>]   (read-only; no --source: a download has no preview)\n"
         "       python3 -m workbench approve (<package> | --source <url> [--ref <ref>]) [--module <name>] [--digest <32 hex>]\n"
         "                                                    (owner-run, terminal only)\n"
         "       python3 -m workbench preview pin <project-id> <name> <helper> --root <dir> [--kit N]   (read-only)\n"
         "       python3 -m workbench pin <project-id> <name> <helper> --root <dir> [--kit N] [--digest <32 hex>]\n"
         "                                                 (owner-run, terminal only; at the level ask, with the digest of the preview)\n"
         "       python3 -m workbench launch <project-id> <name> --root <dir> -- <args>\n"
         "       python3 -m workbench run [--provides <capability>] <command> [<argument> ...]\n"
         "       python3 -m workbench release-approvals [--digest <32 hex>]   (--digest: at the level ask, without a terminal)\n"
         "       python3 -m workbench preview release-approvals   (read-only; what a release would write, with a digest)\n"
         "       python3 -m workbench preview install [<target> | --dir <path>] --package <source> [--ref <ref>] ...\n"
         "                                            [--package ...] --select <module> ...   (read-only)\n"
         "       python3 -m workbench install <same arguments as preview install>   (owner-run, terminal only)\n"
         "       python3 -m workbench adopt <same arguments as preview install>   (owner-run, terminal only)\n"
         "       python3 -m workbench preview adopt <same arguments as preview install>   (read-only;\n"
         "                                            a repository that has content, nothing in it is changed)\n"
         "       python3 -m workbench preview upgrade [<target> | --dir <path>] [--package <source> [--ref <ref>]] ...\n"
         "                                            (read-only; no --select, no download)\n"
         "       python3 -m workbench upgrade <same arguments as preview upgrade>   (owner-run, terminal only)\n"
         "       python3 -m workbench preview rerender [<target> | --dir <path>] [--package <source> [--ref <ref>]] ...\n"
         "       python3 -m workbench rerender <same arguments as preview rerender>   (owner-run, terminal only)\n"
         "       python3 -m workbench preview add [<target> | --dir <path>] --package <source> [--ref <ref>] ...\n"
         "                                        --select <module> ...   (read-only; no download)\n"
         "       python3 -m workbench add <same arguments as preview add>   (owner-run, terminal only)\n"
         "       python3 -m workbench preview acknowledge [<target> | --dir <path>]   (read-only)\n"
         "       python3 -m workbench acknowledge [<target> | --dir <path>] [--digest <32 hex>]   (owner-run, terminal only;\n"
         "                                        at the level ask, without a terminal, with the digest of the preview)\n"
         "       python3 -m workbench preview enroll [<target> | --dir <path>]   (read-only; a clone on a machine that does not know it)\n"
         "       python3 -m workbench enroll [<target> | --dir <path>]   (owner-run, terminal only at every level)\n"
         "       python3 -m workbench preview recover [<target> | --dir <path>]   (read-only)\n"
         "       python3 -m workbench recover [<target> | --dir <path>] [--digest <32 hex>]   (owner-run, terminal only;\n"
         "                                        at the level ask, without a terminal, with the digest of the preview)\n"
         "       python3 -m workbench preview attach [<target> | --dir <path>] --harness <package>/<module>\n"
         "                                           [--package <source> [--ref <ref>]] ...   (read-only)\n"
         "       python3 -m workbench attach [<target> | --dir <path>] --harness <package>/<module>\n"
         "                                   [--package <source> [--ref <ref>]] ... [--digest <32 hex>]   (owner-run; at the level\n"
         "                                   ask, without a terminal, with the digest of the preview)\n"
         "       python3 -m workbench check [<target> | --dir <path>]   (read-only)\n"
         "       python3 -m workbench doctor [<target> | --dir <path>]   (read-only; what the permission settings do not do as\n"
         "                                   they say, and what they allow that is dangerous)\n"
         "       python3 -m workbench approve-plan <plan>   (owner-run, terminal only)\n"
         "       python3 -m workbench plan-status <plan>   (read-only)\n"
         "       python3 -m workbench delegate-approve-plan <plan>\n"
         "       python3 -m workbench increment-check <plan>#<label> --head <hash> -- <path>...   (read-only)\n"
         "       python3 -m workbench settings   (read-only)\n"
         "       python3 -m workbench gate <harness>   (read-only; the harness's hook runs it)\n"
         "       python3 -m workbench agent-gate <harness> <agent>   (a confined agent's hook runs it; it makes only the levels of the agent's scratch directory and a run folder)\n"
         "       python3 -m workbench gate-command <harness>   (read-only; the harness's Bash hook runs it)\n"
         "The package goes before --select, or use --dir. Options are not abbreviated.\n")


class _Usage(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise _Usage(message)


def _parser():
    parser = _Parser(prog=PROG, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", parser_class=_Parser)
    check = commands.add_parser("verify", help="verify a package and, optionally, a selection",
                                allow_abbrev=False)
    check.add_argument("package", nargs="?", help="the package directory (default: .)")
    check.add_argument("--dir", dest="dir", metavar="PATH",
                       help="the package directory, same as the positional argument")
    check.add_argument("--select", nargs="+", metavar="MODULE",
                       help="check these modules as one install: <module> or <package>/<module>")
    check.add_argument("--no-harness-required", action="store_true",
                       help="do not require a harness module in the selection")
    owner = commands.add_parser("approve", allow_abbrev=False,
                                help="owner-run, from a terminal: approve a package or one module")
    owner.add_argument("package", nargs="?", help="the package directory")
    owner.add_argument("--source", metavar="URL",
                       help="download the package into the cache first: an https, ssh or file URL, "
                            "or a local repository")
    owner.add_argument("--ref", metavar="REF", help="the branch, tag or commit to download "
                                                    "(default: HEAD); only with --source")
    owner.add_argument("--module", metavar="NAME", help="approve only this module")
    owner.add_argument("--digest", metavar="HEX", action="append",
                       help="at the level ask without a terminal: the digest `preview approve` printed (once)")
    pin = commands.add_parser("pin", allow_abbrev=False,
                              help="owner-run, from a terminal: pin a helper's content")
    pin.add_argument("project_id", help="the project id (64 hex digits)")
    pin.add_argument("name", help="the helper's name")
    pin.add_argument("helper", help="the helper file, inside the project root")
    pin.add_argument("--root", required=True, metavar="DIR", help="the project directory")
    pin.add_argument("--kit", type=int, metavar="N", help="run the helper through the kit runner "
                                                         "with this kit API number")
    pin.add_argument("--digest", metavar="HEX", action="append",
                     help="at the level ask without a terminal: the digest `preview pin` printed (once)")
    run_cmd = commands.add_parser("launch", allow_abbrev=False,
                                  help="run a pinned helper if it still matches its pin")
    run_cmd.add_argument("project_id", help="the project id (64 hex digits)")
    run_cmd.add_argument("name", help="the helper's name")
    run_cmd.add_argument("--root", required=True, metavar="DIR", help="the project directory")
    release = commands.add_parser("release-approvals", allow_abbrev=False,
                                  help="release time: write the approvals shipped for first-party packages")
    release.add_argument("--digest", metavar="HEX", action="append",
                         help="at the level ask without a terminal: the digest `preview release-approvals` printed (once)")
    return parser


_clean = display.clean


def _target(args):
    given = [value for value in (args.package, args.dir) if value is not None]
    if not all(given):
        raise _Usage("the package path is empty")
    # Same directory means the same place on disk: symlinks and .. are resolved.
    if len(given) == 2 and os.path.realpath(given[0]) != os.path.realpath(given[1]):
        raise _Usage("two different packages were given: %r and --dir %r" % tuple(given))
    return given[0] if given else "."


NOT_A_PACKAGE = "has no package.json, so it is not a package directory; give the package directory, as in wb verify <package>"


def _lacks_package_json(path):
    """True when `path` is a real directory (a link is not followed) in which nothing is named ``package.json``.

    A link, a directory or anything else of that name, an unreadable place and a path that is not there are left to the
    verifier, which refuses each in its own words."""
    try:
        is_directory = stat.S_ISDIR(os.lstat(path).st_mode)
    except OSError:
        return False
    if not is_directory:
        return False
    try:
        os.lstat(os.path.join(path, "package.json"))
    except FileNotFoundError:
        return True
    except OSError:
        return False
    return False


RELEASE_KEY = "wb release-approvals"
_RELEASE_DIGEST = re.compile(r"[0-9a-f]{32}\Z")


def _owner_level(guarded, key):
    """What the owner's own settings, in the guarded store, say of the key `key`: ``"ask"`` or ``"none"`` when they give it that level
    (its risk profile's included), ``"damaged"`` when they cannot be read (then every checkpoint stops and the key is read as ``ask``
    by the commands that use this), ``None`` otherwise."""
    loaded = settings.load(guarded)
    if loaded.levels_blocked:
        return "damaged"
    entry = loaded.levels.get(key)
    if entry is None:  # no entry of its own: the level the owner's risk profile sets for the key, if any
        entry = settings.profile_level(loaded.profile, levels.registry()[key])
    return entry if entry in (levels.ASK, levels.NONE) else None


def _owner_reading(guarded, key=None):
    """What the owner's own settings, in the guarded store, say of the key `key` (default ``wb release-approvals``): ``"ask"`` when they give it the
    level ``ask``, ``"damaged"`` when they cannot be read (a file that is not JSON, a ``levels`` that is not an object, an invalid
    key name, an unsupported version, a profile that is not one of ``settings.PROFILES``) and the key therefore reads as ``block`` and
    every checkpoint stops, ``None`` otherwise. A key with no entry of its own takes the level its risk profile sets for it. The
    store is not written by an edit tool, and a project file, a harness file or the working directory cannot change it, unlike the
    verified level, which reads ``block`` when the rendering record, the local manifest or the harness file disagree and cannot be
    read from a directory that is no project (security review of Increments B to D). A damaged file is read as ``ask`` for this
    key, so the check does not turn itself off when the owner's own settings cannot be read (the owner's decision)."""
    found = _owner_level(guarded, key or RELEASE_KEY)
    return "damaged" if found == "damaged" else ("ask" if found == levels.ASK else None)


def _release(guarded, stdin, distribution, out, err, digests=None):
    """``release-approvals`` (``docs/specs/command-permissions.md``, "`wb release-approvals` at `ask`"). At a terminal it runs as it
    always did and takes no digest. Without a terminal and at a verified ``none`` it runs and is logged, and takes no digest.
    At ``ask`` it builds the release plan once, compares the digest of that plan's preview with the one given and writes that
    plan and no second reading of the packages. ``ask`` is the verified level or, where the level cannot be verified (the
    rendering record, the local manifest or the harness file no longer agree, or the directory is no project), the owner's own
    setting. Where the level cannot be verified and the owner's setting is not ``ask``, or at a verified ``block``, it goes on
    as it always did; the harness's own rule is the barrier there. `digests` is the list of ``--digest`` values given."""
    def refuse(stream, text):
        err.write("refused: %s\n" % _clean(text))
        return 1

    if digests is not None and len(digests) > 1:
        return refuse(err, "give --digest once: the prompt shows the whole command, and the command checks one digest")
    digest = digests[0] if digests else None
    terminal = approve.is_terminal(stdin) and approve.is_terminal(out)
    if digest is not None and terminal:
        return refuse(err, "a digest is for a run without a terminal at the level ask; at a terminal run %s without --digest"
                      % RELEASE_KEY)
    try:
        route = levelrun.unattended(guarded, os.getcwd(), RELEASE_KEY, stdin, out)
    except OSError:
        route = None
    reading = None
    if route is None and not terminal:
        reading = _owner_reading(guarded)
        if reading is not None:
            route = levelrun.Route(False, levels.ASK, None, None)
    if route is None:
        return _release_approvals(distribution, out, err)
    if route.level == levels.NONE:
        if digest is not None:
            return refuse(err, "%s is at the level none, which takes no digest: a digest needs the level ask; run it without "
                               "--digest" % RELEASE_KEY)
        return levelrun.apply_logged(guarded, route, RELEASE_KEY, "", lambda: _release_approvals(distribution, out, err),
                                     err, refuse)
    if digest is None or not _RELEASE_DIGEST.match(digest):
        why = ("%s is at the level ask" % RELEASE_KEY if reading != "damaged" else
               "the owner's settings are damaged, so %s is read as ask until they are repaired (run `wb settings`)" % RELEASE_KEY)
        return refuse(err, "%s: run `wb preview release-approvals` and give the digest it prints as --digest followed by 32 "
                           "lowercase hexadecimal characters" % why)
    try:
        plan = firstparty.plan_release(distribution)
    except firstparty.ReleaseError as exc:
        return refuse(err, str(exc))
    if firstparty.digest_of(firstparty.preview_text(plan)) != digest:
        return refuse(err, "the digest is not the one of the release plan built now; run `wb preview release-approvals` again, "
                           "read it, and give the digest it prints")

    def write():
        try:
            done = firstparty.write_release(plan, distribution)
        except firstparty.ReleaseError as exc:
            return _release_failed(exc, err)
        return _release_report(done, out)

    return levelrun.apply_logged(guarded, route, RELEASE_KEY, digest, write, err, refuse)


def _release_failed(exc, err):
    """The exit code of a release that failed: 1 when nothing was written, 4 when some records were (they are valid and a rerun is
    idempotent; ``levelrun.apply_logged`` then logs `stopped after writing`, not `refused before writing`)."""
    if exc.written:
        err.write("refused: %s; records written before the failure remain, and a rerun with a new preview repeats the "
                  "release\n" % _clean(str(exc)))
        return 4
    err.write("refused: %s\n" % _clean(str(exc)))
    return 1


def _release_report(done, out):
    if not done.packages:
        out.write("no first-party packages\n")
    else:
        out.write("wrote %d approvals for %d first-party packages\n" % (done.records, done.packages))
    for warning in done.warnings:
        out.write("warning: %s\n" % _clean(warning))
    return 0


def _release_approvals(distribution, out, err):
    try:
        done = firstparty.release_approvals(distribution)
    except firstparty.ReleaseError as exc:
        return _release_failed(exc, err)
    return _release_report(done, out)


def _levelled(guarded, key, terminal_only, stdin, out, err, project_id=None, root=None, ask=None, digest=None):
    """``(log, code)`` for an owner-run command whose level the owner may set to ``none`` (``levelrun.route``, read for the
    project the working directory is in). `log` is None at a terminal, and the command goes on as always; at a verified
    ``none`` it is ``log(digest, apply)``, which runs `apply` between the attempt and the outcome. `code` is an exit code
    when the command must stop here. `project_id` and `root` are the project the command acts on, which must be the one the
    level was read for. `ask` is the word of the preview (``recover``) of a command that offers the level ``ask``: it then goes
    on at ``ask`` as well, with the `digest` it was given (``levelrun.digest_refusal``)."""
    def refuse(text):
        err.write("refused: %s\n" % _clean(text))
        return None, 1

    try:
        route = (levelrun.route if ask is None else levelrun.route_ask)(guarded, os.getcwd(), key, stdin, out, terminal_only)
    except levelrun.Refusal as exc:
        return refuse(str(exc) if str(exc) == terminal_only else "%s (%s)" % (terminal_only, exc))
    except OSError as exc:
        return refuse("%s (the working directory cannot be read: %s)" % (terminal_only, exc.strerror or "unknown error"))
    if ask is not None:
        refusal = levelrun.digest_refusal(route, "wb " + ask, ask, digest)
        if refusal:
            return refuse(refusal)
    if route.terminal:
        return None, None
    if project_id is not None and project_id != route.project_id:
        return refuse("the project the level was read for is not the project %s; nothing was recorded" % project_id)
    # The root is read as the command spells it (`pins.run` takes its absolute path, `..` collapsed before links are followed),
    # so it must name the project the same way with or without following links.
    if root is not None and not (os.path.abspath(root) == os.path.realpath(root) == os.path.realpath(route.root)):
        return refuse("the project the level was read for is not the one at the root given; nothing was recorded")

    def log(digest, apply):
        return levelrun.apply_logged(guarded, route, key, digest, apply, err, lambda stream, text: refuse(text)[1])

    log.project_id = route.project_id
    log.level = route.level
    return log, None


def _refuse_without_store(store_root, stdin, out, err, terminal_only):
    """True, after refusing, when there is no terminal and no guarded store yet. The level cannot be read from a store that is
    not there, so it reads ``block``, and a refused run must not create the store (it reads and writes nothing)."""
    if approve.is_terminal(stdin) and approve.is_terminal(out):
        return False
    if os.path.lexists(store_root if store_root is not None else store.default_root()):
        return False
    err.write("refused: %s\n" % _clean(terminal_only))
    return True


def _open_store(store_root, err):
    """Make sure the guarded store exists, for a command that uses it, once the command's arguments and any refusal that must
    not create the store (a terminal test, `_refuse_without_store`) have passed (``agent-gate`` and
    ``preview release-approvals`` open none).

    The personal settings are seeded when missing and reported when damaged; a damaged file is
    never overwritten and every checkpoint then stops. Returns ``(store, notes)`` or None.
    """
    try:
        guarded = store.Store(store_root if store_root is not None else store.default_root())
        guarded.ensure()
        return guarded, ["settings: " + problem for problem in settings.initialize(guarded).problems]
    except safefs.SafeFsError as exc:
        err.write("refused: %s\n" % _clean(str(exc)))
        return None


def _report_elsewhere(notes, err):
    """Write only the note that the launcher was left naming another workbench, as a warning on standard error."""
    for note in notes:
        if note.startswith(launch.ELSEWHERE):
            err.write("warning: %s\n" % _clean(note))


def _setup_notes(notes):
    """The launcher's notes for a command that sets up a project, before it runs: without the one that says the launcher
    was left naming another workbench, since the command moves it once it succeeds (``_moved``)."""
    return [note for note in notes if not note.startswith(launch.ELSEWHERE)]


def _project_command(tokens, out, err, store_root, distribution, upgrading=False, digest_ok=False, setup=False):
    """Parse and open for ``preview install``, ``preview upgrade`` and ``install``:
    ``(command, guarded)`` or an exit code. `setup` is true for a command that moves the launcher once it succeeds."""
    try:
        parsed = sources.parse_install(tokens, upgrade=upgrading, digest_ok=digest_ok)
        command = sources.Command(target.choose(parsed.positional, parsed.dir_option),
                                  parsed.packages, parsed.select, parsed.digest)
    except (sources.UsageError, target.TargetUsage) as exc:
        err.write("%s\n%s" % (_clean(str(exc)), USAGE))
        return 2
    opened = _open_store(store_root, err)
    if opened is None:
        return 1
    guarded, notes = opened
    wrapper = launch.install_wrapper(guarded, distribution or firstparty.default_distribution())
    notes += _setup_notes(wrapper) if setup else wrapper
    for note in notes:
        err.write("warning: %s\n" % _clean(note))
    return command, guarded


def _preview_rerender(tokens, out, err, store_root, distribution, home=None):
    try:
        command = rerender.parse(tokens)
    except sources.UsageError as exc:
        err.write("%s\n%s" % (_clean(str(exc)), USAGE))
        return 2
    opened = _open_store(store_root, err)
    if opened is None:
        return 1
    guarded, notes = opened
    notes += launch.install_wrapper(guarded, distribution or firstparty.default_distribution())
    for note in notes:
        err.write("warning: %s\n" % _clean(note))
    return rerender.run_preview(guarded, command, out, err, distribution, home=home)


def _rerender(tokens, out, err, store_root, distribution, stdin, home=None):
    try:
        command = rerender.parse(tokens)
    except sources.UsageError as exc:
        err.write("%s\n%s" % (_clean(str(exc)), USAGE))
        return 2
    stdin = stdin if stdin is not None else sys.stdin
    # The key offers `block` only, so there is no level to read: without a terminal it refuses, and a refused run must not
    # create the guarded store.
    if not (approve.is_terminal(stdin) and approve.is_terminal(out)):
        err.write("refused: %s\n" % _clean(rerender.TERMINAL_ONLY))
        return 1
    opened = _open_store(store_root, err)
    if opened is None:
        return 1
    guarded, notes = opened
    notes += _setup_notes(launch.install_wrapper(guarded, distribution or firstparty.default_distribution()))
    for note in notes:
        err.write("warning: %s\n" % _clean(note))
    return rerender.run(guarded, command, stdin, out, err, distribution, home=home)


def _preview_release(tokens, out, err, store_root, distribution):
    """``preview release-approvals``: what a release would write, read-only, ending with a digest of that text."""
    if tokens:
        err.write("preview release-approvals takes no argument\n%s" % USAGE)
        return 2
    try:
        plan = firstparty.plan_release(distribution)
    except firstparty.ReleaseError as exc:
        err.write("refused: %s\n" % _clean(str(exc)))
        return 1
    text = firstparty.preview_text(plan)
    out.write(text)
    out.write("digest: %s\n" % firstparty.digest_of(text))
    return 0


def _preview_examination(verb, tokens, out, err, store_root, distribution):
    """``preview acknowledge``, ``preview recover`` and ``preview enroll``: the examination of the project the command would act on, read-only."""
    try:
        spelling = {"acknowledge": acknowledge, "recover": recover, "enroll": enroll}[verb].parse(tokens)
    except sources.UsageError as exc:
        err.write("%s\n%s" % (_clean(str(exc)), USAGE))
        return 2
    opened = _open_store(store_root, err)
    if opened is None:
        return 1
    notes = opened[1] + launch.install_wrapper(opened[0], distribution or firstparty.default_distribution())
    for note in notes:
        err.write("warning: %s\n" % _clean(note))
    if verb == "acknowledge":
        return acknowledge.run_preview(opened[0], spelling, out, err)
    if verb == "enroll":
        return enroll.run_preview(opened[0], spelling, out, err)
    return recover.run_preview(opened[0], spelling, out, err)


def _trust_arguments(verb, tokens):
    """The parsed arguments of ``pin`` or ``approve`` with the checks `main` makes, for ``preview pin`` and ``preview approve``; the
    previews take no ``--digest`` and ``preview approve`` no ``--source``. ``_Usage`` otherwise."""
    args = _parser().parse_args([verb] + tokens)
    if args.digest is not None:
        raise _Usage("the previews do not take --digest")
    if verb == "pin":
        if "" in (args.project_id, args.name, args.root) or not args.helper:
            raise _Usage("the project id, name, root and helper may not be empty")
    else:
        if args.source is not None or args.ref is not None:
            raise _Usage("preview approve takes a package directory: a download has no preview")
        if args.package is None or "" in (args.package, args.module):
            raise _Usage("give the package directory")
    return args


def _preview_trust(verb, tokens, out, err, store_root, distribution):
    """``preview pin`` and ``preview approve``: what the command would record, read-only."""
    try:
        args = _trust_arguments(verb, tokens)
    except _Usage as exc:
        err.write("%s\n%s" % (_clean(str(exc)), USAGE))
        return 2
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2
    opened = _open_store(store_root, err)
    if opened is None:
        return 1
    guarded, notes = opened
    notes += launch.install_wrapper(guarded, distribution or firstparty.default_distribution())
    for note in notes:
        err.write("warning: %s\n" % _clean(note))
    if verb == "pin":
        return pins.run_preview(guarded, args.project_id, args.name, args.helper, args.root, out, err, kit=args.kit)
    return approve.run_preview(args.package, args.module, out, err, distribution)


def _preview(argv, out, err, store_root, distribution, home=None):
    if len(argv) < 2 or argv[1] not in ("install", "adopt", "upgrade", "add", "attach", "rerender", "enroll", "acknowledge",
                                        "recover", "approve", "pin", "release-approvals"):
        err.write("preview takes install, adopt, upgrade, add, attach, rerender, enroll, acknowledge, recover, approve, pin or "
                  "release-approvals\n%s" % USAGE)
        return 2
    if argv[1] == "attach":
        return _preview_attach(argv[2:], out, err, store_root, distribution, home)
    if argv[1] in ("approve", "pin"):
        return _preview_trust(argv[1], argv[2:], out, err, store_root, distribution)
    if argv[1] in ("acknowledge", "recover", "enroll"):
        return _preview_examination(argv[1], argv[2:], out, err, store_root, distribution)
    if argv[1] == "release-approvals":
        return _preview_release(argv[2:], out, err, store_root, distribution)
    if argv[1] == "rerender":
        return _preview_rerender(argv[2:], out, err, store_root, distribution, home)
    upgrading = argv[1] == "upgrade"
    opened = _project_command(argv[2:], out, err, store_root, distribution, upgrading)
    if isinstance(opened, int):
        return opened
    if argv[1] in ("upgrade", "add"):
        return upgrade.run_preview(opened[1], opened[0], out, err, distribution, mode=argv[1])
    return preview.run(opened[1], opened[0], out, err, distribution, home=home,
                       adopt=argv[1] == "adopt")


def _upgrade(tokens, out, err, store_root, distribution, stdin, mode="upgrade"):
    stdin = stdin if stdin is not None else sys.stdin
    if _refuse_without_store(store_root, stdin, out, err, upgrade.terminal_only(mode)):
        return 1
    opened = _project_command(tokens, out, err, store_root, distribution,
                              upgrading=mode == "upgrade", digest_ok=True, setup=mode == "upgrade")
    if isinstance(opened, int):
        return opened
    return upgrade.run(opened[1], opened[0], stdin, out, err, distribution, mode=mode)


def _install(tokens, out, err, store_root, distribution, stdin, home=None):
    opened = _project_command(tokens, out, err, store_root, distribution, digest_ok=True, setup=True)
    if isinstance(opened, int):
        return opened
    return install.run(opened[1], opened[0], stdin if stdin is not None else sys.stdin, out, err,
                       distribution, home=home)


def _adopt(tokens, out, err, store_root, distribution, stdin):
    opened = _project_command(tokens, out, err, store_root, distribution, digest_ok=True, setup=True)
    if isinstance(opened, int):
        return opened
    return install.run(opened[1], opened[0], stdin if stdin is not None else sys.stdin, out, err,
                       distribution, adopt=True)


def _acknowledge(tokens, err, out, store_root, stdin, distribution=None):
    try:
        spelling, digest = acknowledge.parse_args(tokens, digest_ok=True)
    except sources.UsageError as exc:
        err.write("%s\n%s" % (_clean(str(exc)), USAGE))
        return 2
    stdin = stdin if stdin is not None else sys.stdin
    if _refuse_without_store(store_root, stdin, out, err, acknowledge.TERMINAL_ONLY):
        return 1
    opened = _open_store(store_root, err)
    if opened is None:
        return 1
    log, code = _levelled(opened[0], levels.CHECKPOINT_ACKNOWLEDGE, acknowledge.TERMINAL_ONLY, stdin, out, err,
                          ask="acknowledge", digest=digest)
    if code is not None:
        return code
    notes = opened[1] + launch.install_wrapper(opened[0], distribution or firstparty.default_distribution())
    for note in notes:
        err.write("warning: %s\n" % _clean(note))
    return acknowledge.run(opened[0], spelling, stdin, out, err, log=log, digest=digest)


def _enroll(tokens, out, err, store_root, stdin, distribution=None):
    try:
        spelling = enroll.parse(tokens)
    except sources.UsageError as exc:
        err.write("%s\n%s" % (_clean(str(exc)), USAGE))
        return 2
    stdin = stdin if stdin is not None else sys.stdin
    # The key offers `block` only, so there is no level to read: without a terminal it refuses, and a refused run must not create the guarded store.
    if not (approve.is_terminal(stdin) and approve.is_terminal(out)):
        err.write("refused: %s\n" % _clean(enroll.TERMINAL_ONLY))
        return 1
    opened = _open_store(store_root, err)
    if opened is None:
        return 1
    notes = opened[1] + launch.install_wrapper(opened[0], distribution or firstparty.default_distribution())
    for note in notes:
        err.write("warning: %s\n" % _clean(note))
    return enroll.run(opened[0], spelling, stdin, out, err)


def _recover(tokens, err, out, store_root, stdin, distribution=None):
    try:
        spelling, digest = recover.parse_args(tokens, digest_ok=True)
    except sources.UsageError as exc:
        err.write("%s\n%s" % (_clean(str(exc)), USAGE))
        return 2
    stdin = stdin if stdin is not None else sys.stdin
    if _refuse_without_store(store_root, stdin, out, err, recover.TERMINAL_ONLY):
        return 1
    opened = _open_store(store_root, err)
    if opened is None:
        return 1
    log, code = _levelled(opened[0], "wb recover", recover.TERMINAL_ONLY, stdin, out, err, ask="recover", digest=digest)
    if code is not None:
        return code
    notes = opened[1] + launch.install_wrapper(opened[0], distribution or firstparty.default_distribution())
    for note in notes:
        err.write("warning: %s\n" % _clean(note))
    return recover.run(opened[0], spelling, stdin, out, err, log=log, digest=digest)


ATTACH_KEY = "wb attach"


def _attach(tokens, out, err, store_root, distribution, home, stdin=None):
    """``attach`` (``docs/specs/command-permissions.md``, "``attach`` at ``ask``"). It has no terminal test. At a terminal it runs as it
    always did. Without one, the verified level of the project the working directory is in decides when it is ``ask`` or ``none``; when
    it is neither (a project with no rendering record reads ``block``), the owner's own setting in the guarded store decides: ``ask``,
    or settings that cannot be read, require the digest of ``wb preview attach``; ``none`` takes no digest; anything else goes on as it
    always did, and the harness's ``deny`` is the barrier."""
    try:
        command = attach.parse(tokens, digest_ok=True)
    except sources.UsageError as exc:
        err.write("%s\n%s" % (_clean(str(exc)), USAGE))
        return 2
    opened = _open_store(store_root, err)
    if opened is None:
        return 1
    guarded, notes = opened
    notes += _setup_notes(launch.install_wrapper(guarded, distribution or firstparty.default_distribution()))
    for note in notes:
        err.write("warning: %s\n" % _clean(note))
    stdin = stdin if stdin is not None else sys.stdin
    terminal = approve.is_terminal(stdin) and approve.is_terminal(out)

    def refuse(stream, text):
        err.write("refused: %s\n" % _clean(text))
        return 1

    def go(digest=None, log=None):
        return attach.run(guarded, command, out, err, distribution, home=home, digest=digest, log=log)

    if command.digest is not None and terminal:
        return refuse(err, "a digest is for a run without a terminal at the level ask; at a terminal run %s without --digest"
                      % ATTACH_KEY)
    try:
        route = levelrun.unattended(guarded, os.getcwd(), ATTACH_KEY, stdin, out)
    except OSError:
        route = None
    owner = None
    if route is None and not terminal:
        owner = _owner_level(guarded, ATTACH_KEY)
        if owner in (levels.ASK, "damaged"):
            route = levelrun.Route(False, levels.ASK, None, None)
        elif owner == levels.NONE and command.digest is not None:
            route = levelrun.Route(False, levels.NONE, None, None)  # only to refuse the digest below
    if route is None:
        return go()
    refusal = levelrun.digest_refusal(route, ATTACH_KEY, "attach", command.digest)
    if refusal:
        if owner == "damaged":
            refusal = ("the owner's settings are damaged, so %s is read as ask until they are repaired (run `wb settings`): %s"
                       % (ATTACH_KEY, refusal))
        return refuse(err, refusal)
    if owner == levels.NONE:
        return go()  # the owner's own none with no digest: the project has no rendering record to log under; as it always did
    if route.level == levels.NONE:
        return levelrun.apply_logged(guarded, route, ATTACH_KEY, "", go, err, refuse)

    def log(evidence, write):
        return levelrun.apply_logged(guarded, route, ATTACH_KEY, evidence, write, err, refuse)

    return go(command.digest, log)


def _preview_attach(tokens, out, err, store_root, distribution, home=None):
    """``preview attach``: what ``attach`` would write, read-only, with the digest a run at the level ``ask`` takes."""
    try:
        command = attach.parse(tokens)
    except sources.UsageError as exc:
        err.write("%s\n%s" % (_clean(str(exc)), USAGE))
        return 2
    opened = _open_store(store_root, err)
    if opened is None:
        return 1
    guarded, notes = opened
    notes += launch.install_wrapper(guarded, distribution or firstparty.default_distribution())
    for note in notes:
        err.write("warning: %s\n" % _clean(note))
    return attach.run_preview(guarded, command, out, err, distribution, home=home)


def _check(tokens, out, err, store_root, distribution):
    try:
        command = check.parse(tokens)
    except sources.UsageError as exc:
        err.write("%s\n%s" % (_clean(str(exc)), USAGE))
        return 2
    opened = _open_store(store_root, err)
    if opened is None:
        return 1
    guarded, notes = opened
    notes += launch.install_wrapper(guarded, distribution or firstparty.default_distribution())
    for note in notes:
        err.write("warning: %s\n" % _clean(note))
    return check.run(guarded, command, out, err, distribution)


def _doctor(tokens, out, err, store_root, distribution):
    """``doctor``: the same arguments as ``check``; read-only."""
    try:
        command = check.parse(tokens)
    except sources.UsageError as exc:
        err.write("%s\n%s" % (_clean(str(exc)), USAGE))
        return 2
    opened = _open_store(store_root, err)
    if opened is None:
        return 1
    guarded, notes = opened
    for note in notes:  # the launcher is not rewritten here: the report reads, and `wb check` is the command that does
        err.write("warning: %s\n" % _clean(note))
    return doctor.run(guarded, command, out, err, distribution)


def _run(tokens, out, err, store_root, distribution):
    """``run``: the arguments are the helper's and are never parsed as options here."""
    if module_commands.split(tokens) is None:
        err.write(module_commands.USAGE)
        return 2
    opened = _open_store(store_root, err)
    if opened is None:
        return 1
    # Only the wrapper is checked. Of its notes only a launcher left naming another workbench is reported, on standard
    # error, so the helper's standard output stays clean.
    _report_elsewhere(launch.install_wrapper(opened[0], distribution or firstparty.default_distribution()), err)
    return module_commands.run(opened[0], tokens, err)


def _plan_command(name, tokens, out, err, store_root, distribution, stdin):
    """``approve-plan``, ``plan-status`` and ``delegate-approve-plan``: one argument, never parsed as an option here."""
    grammar = {"approve-plan": planapprovals.approve_arguments, "plan-status": planapprovals.status_arguments}.get(
        name, planapprovals.one_argument)
    if grammar(tokens) is None:
        err.write({"approve-plan": planapprovals.APPROVE_USAGE, "plan-status": planapprovals.STATUS_USAGE}.get(
            name, delegation.USAGE))
        return 2
    opened = _open_store(store_root, err)
    if opened is None:
        return 1
    # Only the wrapper is checked; nothing else is printed, so a status line stays alone on its stream.
    launch.install_wrapper(opened[0], distribution or firstparty.default_distribution())
    if name == "plan-status":
        return planapprovals.plan_status(opened[0], tokens, out, err)
    if name == "delegate-approve-plan":
        return delegation.delegate_approve_plan(opened[0], tokens, out, err)
    return planapprovals.approve_plan(opened[0], tokens, stdin if stdin is not None else sys.stdin, out, err)


def _increment_check(tokens, out, err, store_root, distribution):
    """``increment-check``: the arguments are checked by ``incrementcheck`` and never parsed as options here. Only the wrapper is
    checked; nothing else is printed, so the one line stays alone on its stream."""
    if incrementcheck.arguments(tokens) is None:
        err.write(incrementcheck.USAGE)
        return 2
    opened = _open_store(store_root, err)
    if opened is None:
        return 1
    launch.install_wrapper(opened[0], distribution or firstparty.default_distribution())
    return incrementcheck.increment_check(opened[0], tokens, out, err)


def _settings(tokens, out, err, store_root, distribution):
    """``settings``: no argument. Only the wrapper is checked, and only a launcher left naming another workbench
    directory is reported, on standard error, so standard output holds only the settings lines."""
    if tokens:
        err.write(settingscmd.USAGE)
        return 2
    opened = _open_store(store_root, err)
    if opened is None:
        return 1
    _report_elsewhere(launch.install_wrapper(opened[0], distribution or firstparty.default_distribution()), err)
    return settingscmd.run(opened[0], tokens, out, err)


def _gate(tokens, err, store_root, distribution, stdin):
    """``gate <harness>``: the harness's hook command. Exit 0 allows, 2 refuses with one line on standard error and
    nothing else, and a usage error is 2 as well, because 2 is the only code the harness takes for a block."""
    if len(tokens) != 1 or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", tokens[0]):
        err.write(gate_hook.USAGE)
        return 2

    def prepare():
        said = io.StringIO()
        opened = _open_store(store_root, said)
        if opened is None:
            raise gate_hook.Refusal(said.getvalue().strip().removeprefix("refused: ") or "the store cannot be used")
        launch.install_wrapper(opened[0], distribution or firstparty.default_distribution())
        facts = harnesses.known(distribution).get(tokens[0])
        if not facts or not facts["hook_targets"]:
            raise gate_hook.Refusal(harnesses.refusal_text(tokens[0], distribution,
                                                           "whose layout declares the tools its hook covers", bool(facts)))
        return opened[0], dict(facts["hook_targets"])

    return gate_hook.run(stdin if stdin is not None else sys.stdin, err, prepare)


def _gate_command(tokens, err, store_root, distribution, stdin):
    """``gate-command <harness>``: the harness's Bash hook command. Exit 0 allows, 2 refuses with one line on standard
    error and nothing else, and a usage error is 2 as well, as for ``gate``."""
    if len(tokens) != 1 or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", tokens[0]):
        err.write(command_gate.USAGE)
        return 2

    def prepare(cwd):
        facts = harnesses.known(distribution).get(tokens[0])
        gate = facts["command_gate"] if facts else ()
        if not gate:
            raise gate_hook.Refusal(harnesses.refusal_text(tokens[0], distribution, "whose layout describes the command gate",
                                                           bool(facts)))
        said = io.StringIO()
        opened = _open_store(store_root, said)
        if opened is None:
            raise gate_hook.Refusal(said.getvalue().strip().removeprefix("refused: ") or "the store cannot be used")
        launch.install_wrapper(opened[0], distribution or firstparty.default_distribution())
        try:
            table, _, ident = rendering.current_table(opened[0], cwd)
        except (approvalcmd.ApprovalError, levels.RegistryError) as exc:
            raise gate_hook.Refusal(str(exc))
        # The harness file keeps the ask rule and no deny until it is attached again, so what was rendered is guarded even
        # if the table has since gone back to block.
        record = rendering.read(opened[0], ident)
        if record is not None:
            for key, rule in record["keys"].items():
                if rule in command_gate.RELAXED and table.get(key) not in command_gate.RELAXED:
                    table[key] = rule
        # The fifth item appends each refusal to the refusal log of the guarded store (``gatelog``); it never changes a result.
        return (gate[0], gate[1], table, os.path.join(os.path.realpath(opened[0].root), "bin", "wb"),
                gatelog.writer(opened[0].root))

    return command_gate.run(stdin if stdin is not None else sys.stdin, err, prepare)


def _agent_gate(tokens, err, distribution, stdin):
    """``agent-gate <harness> <agent>``: a confined agent's hook command. Exit 0 allows, 2 refuses with one line on
    standard error and nothing else, and a usage error is 2 as well, as for ``gate``. It opens no store: the limits
    come from the installed module and the layout of the harness."""
    if len(tokens) != 2 or not all(isinstance(token, str) and NAME_PATTERN.match(token) for token in tokens):
        err.write(agent_gate.USAGE)
        return 2
    return agent_gate.run(stdin if stdin is not None else sys.stdin, err,
                          lambda: agent_gate.known(distribution, tokens[0]), tokens[1])


def _moved(code, err, store_root, distribution):
    """After a command that sets up a project succeeds, move the `wb` launcher to this workbench directory if it named
    another (``launch.install_wrapper``); a refused or failed run leaves it as it is. Returns `code`."""
    if code != 0:
        return code
    opened = _open_store(store_root, io.StringIO())
    if opened is not None:
        for note in launch.install_wrapper(opened[0], distribution or firstparty.default_distribution(), moves=True):
            err.write("%s: %s\n" % ("note" if note.startswith(launch.MOVED) else "warning", _clean(note)))
    return code


def main(argv, out=None, err=None, *, store_root=None, distribution=None, stdin=None, home=None):
    """Run a command. `store_root`, `distribution`, `stdin` and `home` are for tests; the command
    line cannot set them."""
    if out is None and err is None:
        for stream in (sys.stdout, sys.stderr):
            if hasattr(stream, "reconfigure"):
                # A path the terminal's encoding cannot show must not become a traceback.
                stream.reconfigure(errors="backslashreplace")
    out = out or sys.stdout
    err = err or sys.stderr
    # The helper's arguments follow the first `--` and are never parsed as options.
    passthrough = []
    if argv and argv[0] == "launch" and "--" in argv:
        split = argv.index("--")
        argv, passthrough = argv[:split], argv[split + 1:]
    if argv and argv[0] == "run":
        return _run(argv[1:], out, err, store_root, distribution)
    if argv and argv[0] == "gate":
        return _gate(argv[1:], err, store_root, distribution, stdin)
    if argv and argv[0] == "agent-gate":
        return _agent_gate(argv[1:], err, distribution, stdin)
    if argv and argv[0] == "gate-command":
        return _gate_command(argv[1:], err, store_root, distribution, stdin)
    if argv and argv[0] == "settings":
        return _settings(argv[1:], out, err, store_root, distribution)
    if argv and argv[0] in ("approve-plan", "plan-status", "delegate-approve-plan"):
        return _plan_command(argv[0], argv[1:], out, err, store_root, distribution, stdin)
    if argv and argv[0] == "increment-check":
        return _increment_check(argv[1:], out, err, store_root, distribution)
    if argv and argv[0] == "preview":
        return _preview(argv, out, err, store_root, distribution, home)
    if argv and argv[0] == "acknowledge":
        return _acknowledge(argv[1:], err, out, store_root, stdin, distribution)
    if argv and argv[0] == "recover":
        return _recover(argv[1:], err, out, store_root, stdin, distribution)
    if argv and argv[0] == "enroll":
        return _enroll(argv[1:], out, err, store_root, stdin, distribution)
    if argv and argv[0] == "attach":
        return _moved(_attach(argv[1:], out, err, store_root, distribution, home, stdin), err, store_root, distribution)
    if argv and argv[0] == "check":
        return _check(argv[1:], out, err, store_root, distribution)
    if argv and argv[0] == "doctor":
        return _doctor(argv[1:], out, err, store_root, distribution)
    if argv and argv[0] == "rerender":
        return _moved(_rerender(argv[1:], out, err, store_root, distribution, stdin, home), err, store_root, distribution)
    if argv and argv[0] in ("upgrade", "add"):
        code = _upgrade(argv[1:], out, err, store_root, distribution, stdin, argv[0])
        return _moved(code, err, store_root, distribution) if argv[0] == "upgrade" else code
    if argv and argv[0] == "adopt":
        return _moved(_adopt(argv[1:], out, err, store_root, distribution, stdin), err, store_root, distribution)
    if argv and argv[0] == "install":
        return _moved(_install(argv[1:], out, err, store_root, distribution, stdin, home), err, store_root, distribution)
    try:
        args = _parser().parse_args(argv)
        if args.command == "launch":
            args.args = passthrough
        if args.command not in ("verify", "release-approvals", "approve", "pin", "launch"):
            raise _Usage("a command is required")
        if args.command in ("pin", "launch") and "" in (args.project_id, args.name, args.root):
            raise _Usage("the project id, name and root may not be empty")
        if args.command == "pin" and not args.helper:
            raise _Usage("the helper path may not be empty")
        if args.command in ("pin", "approve") and args.digest is not None:
            if len(args.digest) > 1:
                raise _Usage("--digest was given twice")
            if not kitdigest.well_formed(args.digest[0]):
                raise _Usage(kitdigest.SHAPE)
        if args.command == "approve":
            if (args.package is None) == (args.source is None):
                raise _Usage("give either a package directory or --source, not both and not neither")
            if args.ref is not None and args.source is None:
                raise _Usage("--ref goes with --source")
            if "" in (args.package, args.source, args.ref, args.module):
                raise _Usage("the package, source, ref and module may not be empty")
        path = _target(args) if args.command == "verify" else None
    except _Usage as exc:
        err.write("%s\n%s" % (_clean(str(exc)), USAGE))
        return 2
    except SystemExit as exc:  # --help
        return exc.code if isinstance(exc.code, int) else 2

    opened = _open_store(store_root, err)
    if opened is None:
        return 1
    guarded, notes = opened

    if args.command == "launch":
        # Only the wrapper is checked here; nothing else is printed, so the helper's own
        # streams stay clean.
        launch.install_wrapper(guarded, distribution or firstparty.default_distribution())
        reason = module_commands.launch_refusal(guarded, args.project_id, args.name, args.root, args.args,
                                                stdin if stdin is not None else sys.stdin, sys.stdout)
        if reason:
            err.write("refused: %s\n" % _clean(reason))
            return 1
        return launch.run(guarded, args.project_id, args.name, args.root, args.args, err)
    notes += launch.install_wrapper(guarded, distribution or firstparty.default_distribution())
    stdin = stdin if stdin is not None else sys.stdin
    if args.command == "pin":
        for note in notes:
            err.write("warning: %s\n" % _clean(note))
        log, code = _levelled(guarded, "wb pin", pins.TERMINAL_ONLY, stdin, out, err, args.project_id,
                               args.root, ask="pin", digest=args.digest[0] if args.digest else None)
        if code is not None:
            return code
        return pins.run(guarded, args.project_id, args.name, args.helper, args.root, stdin, out, err, kit=args.kit,
                        log=log, digest=args.digest[0] if args.digest else None)
    if args.command == "release-approvals":
        return _release(guarded, stdin if stdin is not None else sys.stdin, distribution, out, err, args.digest)
    if args.command == "approve":
        for note in notes:
            err.write("warning: %s\n" % _clean(note))
        log, code = _levelled(guarded, "wb approve", approve.TERMINAL_ONLY, stdin, out, err, ask="approve",
                              digest=args.digest[0] if args.digest else None)
        if code is not None:
            return code
        return approve.run(guarded, args.package, args.module, stdin, out, err, distribution,
                           args.source, args.ref or "HEAD", log=log, digest=args.digest[0] if args.digest else None)

    if _lacks_package_json(path):
        err.write("refused: %s %s\n" % (_clean(path), NOT_A_PACKAGE))
        return 1
    result = verify.verify_package(path, select=args.select,
                                   harness_required=not args.no_harness_required,
                                   first_party=firstparty.is_first_party(path, distribution))
    if result.accepted:
        for module in result.modules:
            out.write("%s/%s %s declaration %s tree %s\n" % (
                module.package, module.name, module.version,
                module.declaration_hash[:12], module.tree_hash[:12]))
        if result.order:
            out.write("install order: %s\n" % " ".join("%s/%s" % key for key in result.order))
    else:
        for problem in result.problems:
            err.write("refused: %s\n" % _clean(str(problem)))
    for warning in notes + list(result.warnings):
        (out if result.accepted else err).write("warning: %s\n" % _clean(warning))
    return 0 if result.accepted else 1
