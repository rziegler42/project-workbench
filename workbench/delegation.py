"""``delegate-approve-plan``: a plan approved by a delegate, on the conditions the owner's setting and the plan allow.

An agent runs it; no harness denies it (``rules.AGENT_SAFE``). It writes the same ``plan-approvals`` record as
``approve-plan`` (``planapprovals.py``), with a ``delegate`` object that says which provider found the plan's review
converged. It checks, in this order, and stops at the first failure (``docs/specs/trust-and-approval.md``, "Delegated
plan approval records"):

1. the owner's personal setting for the checkpoint ``approve-plan`` reads ``delegate``, and nothing else sets it;
2. exactly one process module declares the approval command and exactly one module provides ``peer-review`` and declares
   ``convergence``, each held to the pin rules of ``wb run``;
3. the plan is read once, within the bound the helper's reader uses, and its SHA-256 is taken;
4. the region command reports the plan's region hash;
5. the process module says the plan is delegable;
6. the provider says the review of the plan converged, and that the bytes it reviewed are the bytes read in 3;
7. the plan is read and hashed again, the region command run again and both modules resolved again, and all are the
   same as before;
8. one entry is written and read back; nothing is written when an equal entry exists, whoever made it.

Before the entry is written (and only when one will be), the level log gets an attempt line, and afterwards an outcome
line (``levellog.py``). If the attempt cannot be written nothing is recorded; if the outcome cannot be written after the
approval was recorded, the approval stands, the command says so on standard error and exits 3.

The installer reads no section of a plan: the process module's declared, pinned commands do. It hashes the file,
because the provider names the file it reviewed by that hash. Everything the commands print is data: it is
validated and never followed. Every refusal writes nothing.
"""

import hashlib
import os

from . import __version__, approvalcmd, approvals, commands, identity, levellog, planapprovals, settings
from .planapprovals import PlanApprovalError
from .wbkit import display, profiles, safefs

USAGE = "usage: wb delegate-approve-plan <plan>\n"
MAX_PLAN = 1024 * 1024


def _refuse(err, text):
    err.write("refused: %s\n" % display.clean(text).replace("\n", " "))
    return 1


def _outcome(guarded, op, outcome, reason):
    """Write a refusal's outcome line. A failure to is not reported again: the command already refuses and the
    attempt stays listed as unfinished."""
    try:
        levellog.finish(guarded, op, outcome, reason)
    except levellog.OutcomeError:
        pass


def _setting(guarded):
    def check(process):
        if not planapprovals.delegating(guarded, process):
            raise approvalcmd.ApprovalError(
                "the checkpoint approve-plan is not set to delegate in the owner's personal settings, so the owner "
                "approves a plan with `wb approve-plan <plan>`; nothing was run")
    return check


def _quoted(text, limit=64):
    """`text` as a quoted ASCII string, cut at `limit` characters, for a name that the owner's file chose."""
    shown = repr(display.ascii_text(text))
    return shown if len(shown) <= limit + 2 else shown[:limit + 1] + "..." + shown[0]


def unusable(guarded, ident, modules, profile):
    """Why the bridge of `profile` could not be asked for a review with that profile, or ``None``: the bridge must be an installed,
    pinned module that provides ``model-bridge`` and has a command of its name; each option must be one the command declares for a
    review, with a value that fits the declared grammar; and no option may exclude the effort or another option that is present
    (``docs/specs/review-profiles.md``, "Where each check runs"). The review engine checks none of this at run time."""
    matches = [(item, command) for item in modules if "model-bridge" in item.module.provides
               for command in item.module.commands if command.name == profile.bridge]
    if not matches:
        return "its bridge %s is not an installed module that provides model-bridge" % _quoted(profile.bridge)
    if len(matches) > 1:
        return "more than one installed module provides model-bridge with a command named %s" % _quoted(profile.bridge)
    item, command = matches[0]
    declared = commands.Declared(item.package, item.module.name, command, item.declaration, tuple(item.module.provides))
    try:
        commands.check_pin(guarded, ident, declared)
    except commands.CommandError as exc:
        return "its bridge is not usable: %s" % display.clean(str(exc))[:160]
    allowed = {name: excludes for name, _, excludes in command.review_options}
    grammars = {name: grammar for name, grammar, _ in command.review_options}
    for name, value in sorted(profile.options.items()):
        if name not in allowed:
            return "the option %s is not one that its bridge declares for a review" % _quoted(name)
        if not profiles.fits(grammars[name], value):
            return "the value of the option %s does not fit the grammar its bridge declares" % _quoted(name)
    for name in sorted(profile.options):
        for other in allowed[name]:
            if (other == "effort" and profile.effort is not None) or (other != "effort" and other in profile.options):
                return "the option %s excludes %s, and both are set" % (_quoted(name), _quoted(other))
    return None


# What a refusal of the profile comparison tells the agent to do instead, for a plan: where the owner's setting is not valid, and
# otherwise.
PLAN_OWNER = ("the owner approves the plan with `wb approve-plan <plan>`", "the owner approves the plan themselves")


def _profile_gate(guarded, start, review, process):
    """The owner's ``delegate_profiles`` against the last round of the review of a plan. The settings are read once, here, and
    that one reading decides both questions: whether the checkpoint still reads ``delegate`` for the process module `process` (a
    file that was damaged, replaced or changed since the first read reads as not delegating and refuses) and what
    ``delegate_profiles`` holds (``profile_check``). A damaged file has no checkpoint, so its absent entry is never taken for
    ``any``. The level reading is this caller's; the comparison is shared with the increment check (plan
    ``2026-12-08-continue-increments-without-the-owner``, increment E)."""
    loaded = settings.load(guarded)
    if settings.effective(loaded, process.checkpoints, ()).checkpoints.get(settings.APPROVE_PLAN) != settings.DELEGATE:
        raise approvalcmd.ApprovalError(
            "the checkpoint approve-plan is not set to delegate in the owner's personal settings (it changed during the checks), so the "
            "owner approves a plan with `wb approve-plan <plan>`; nothing was recorded")
    profile_check(guarded, start, loaded, review, PLAN_OWNER)


def profile_check(guarded, start, loaded, review, owner):
    """The owner's ``delegate_profiles``, as the settings `loaded` hold it, against the last round of `review`: nothing for ``any``
    or no entry; for a list, a refusal (``ApprovalError``) unless every listed profile exists and can be used and the request the
    last round recorded equals one of them on the normal form of the record (bridge, model, effort and options; an absent model or
    effort equals a null one, absent options equal the empty map, the options compare as unordered maps; the name is not
    compared). An invalid entry, a profile file that cannot be used, an unknown request and no match each refuse. It is made once
    per caller (``2026-11-04-delegated-approval-checks-the-profile-of-the-last-round``). `owner` is the pair of texts that say what
    the owner does instead: where the entry is not valid, and otherwise. It reads no level: a caller that must, reads it first
    from the same `loaded`."""
    instead, themselves = owner
    reading = loaded.delegate_profiles
    if reading is None or reading == settings.ANY:
        return
    if reading == settings.INVALID:
        raise approvalcmd.ApprovalError("the owner's delegate_profiles setting is not valid (`wb settings` and `wb doctor` say why), so "
                                        "%s; nothing was recorded" % instead)
    try:
        found = settings.read_profiles(guarded)
    except profiles.ProfileError as exc:
        raise approvalcmd.ApprovalError("delegate_profiles lists profiles and %s; %s"
                                        % (display.clean(str(exc))[:200], themselves))
    for name in reading:
        if name not in found.profiles:
            raise approvalcmd.ApprovalError("the listed profile %s is not in review-profiles.json; %s" % (_quoted(name), themselves))
    _, ident, modules = approvalcmd.installed_modules(start)
    for name in reading:
        problem = unusable(guarded, ident, modules, found.profiles[name])
        if problem:
            raise approvalcmd.ApprovalError("the listed profile %s cannot be used: %s; %s" % (_quoted(name), problem, themselves))
    asked = review.last_requested
    if asked is None:
        raise approvalcmd.ApprovalError("the review did not record the request of its last round (an older round, or an engine that "
                                        "cannot report it), so no listed profile can be compared; %s" % themselves)
    now = (asked.bridge, asked.model, asked.effort, asked.options or {})
    if not any(now == (found.profiles[name].bridge, found.profiles[name].model, found.profiles[name].effort,
                       dict(found.profiles[name].options)) for name in reading):
        raise approvalcmd.ApprovalError("no listed profile asks for what the last round asked (a profile edited since, or a round on "
                                        "another one); run another round, or %s" % themselves)


def _bytes(root, plan):
    """The bytes of the plan, read once with no link followed, or ``PlanApprovalError``."""
    try:
        with safefs.Root(root, "project root") as held:
            return held.read_file(plan, MAX_PLAN)
    except safefs.SafeFsError as exc:
        raise PlanApprovalError("the plan %s cannot be read: %s" % (display.ascii_text(plan)[:80],
                                                                    display.clean(str(exc))[:200]))


def _facts(guarded, start, plan):
    """What the checks read, as a tuple that is compared whole the second time they run."""
    process, provider = approvalcmd.resolve_delegation(guarded, start)
    return (process.project_id, process.package, process.module, process.declaration, process.helper_sha256,
            provider.package, provider.module, provider.declaration, provider.helper_sha256,
            hashlib.sha256(_bytes(process.root, plan)).hexdigest(), approvalcmd.region(guarded, process, plan))


def delegate_approve_plan(guarded, tokens, out, err, *, cwd=None):
    """``delegate-approve-plan <plan>``. Exit 0 recorded or already recorded, 1 refused with nothing written, 2 usage, 3 the
    approval was recorded but its outcome could not be written to the level log."""
    argument = planapprovals.one_argument(tokens)
    if argument is None:
        err.write(USAGE)
        return 2
    try:
        start = cwd if cwd is not None else os.getcwd()
    except OSError as exc:
        return _refuse(err, "the working directory cannot be read: %s" % (exc.strerror or "unknown error"))
    try:
        process, provider = approvalcmd.resolve_delegation(guarded, start, check=_setting(guarded))
        who = identity.read().text  # after the setting is checked and before any helper runs: a missing one refuses early
        plan = planapprovals.plan_path(process.root, start, argument)
        shown = display.ascii_text(plan)
        first = hashlib.sha256(_bytes(process.root, plan)).hexdigest()
        report = approvalcmd.region(guarded, process, plan)
        verdict = approvalcmd.delegable(guarded, process, plan)
        if verdict.document_sha256 != first:
            return _refuse(err, "the plan %s changed while the checks ran; nothing was recorded" % shown)
        if not verdict.delegable:
            return _refuse(err, "the plan %s is not delegable: %s" % (shown, display.ascii_text(verdict.reason)))
        review = approvalcmd.convergence(guarded, provider, plan)
        if not review.converged:
            return _refuse(err, "the review of the plan %s has not converged (%d of %d rounds); run another round or "
                                "the owner approves it" % (shown, review.rounds_used, review.bound))
        if review.document_sha256 != first:
            return _refuse(err, "the plan %s differs from the one that was reviewed; run another round, or the owner "
                                "approves it" % shown)
        _profile_gate(guarded, start, review, process)
        now = (process.project_id, process.package, process.module, process.declaration, process.helper_sha256,
               provider.package, provider.module, provider.declaration, provider.helper_sha256, first, report)
        if _facts(guarded, start, plan) != now:
            return _refuse(err, "the plan, the approval command or the provider changed while the checks ran; "
                                "nothing was recorded")
        delegate = {"provider": provider.module, "provider_declaration_hash": provider.declaration,
                    "provider_helper_sha256": provider.helper_sha256, "bridge": review.bridge, "model": review.model,
                    "rounds_used": review.rounds_used, "bound": review.bound, "review": review.review,
                    "document_sha256": review.document_sha256}
        entry = planapprovals.Approval(plan, report.region_hash, process.declaration, process.helper_sha256,
                                       who, approvals.utc_now(), __version__, delegate,
                                       planapprovals.DELEGATED)
        op = None
        if not any(planapprovals._same(item, entry) for item in planapprovals.load(guarded, process.project_id)):
            try:
                op = levellog.begin(guarded, settings.APPROVE_PLAN, settings.DELEGATED,
                                    "converged-%d-of-%d" % (review.rounds_used, review.bound))
            except levellog.LogError as exc:
                return _refuse(err, "%s; nothing was recorded" % exc)
        written = False
        try:
            written = planapprovals.add(guarded, process.project_id, entry)
            if written and not any(planapprovals._same(item, entry) and item.delegate == delegate
                                   for item in planapprovals.load(guarded, process.project_id)):
                raise PlanApprovalError("the approval could not be read back from the record")
        except BaseException as exc:
            if op is not None:
                reason = str(exc) if isinstance(exc, Exception) else type(exc).__name__
                # A write that succeeded and could not be read back is not a refusal: the entry may be there.
                _outcome(guarded, op, "done" if written else "refused",
                         "written, but %s" % reason if written else reason)
            raise
    except (PlanApprovalError, approvalcmd.ApprovalError, identity.IdentityError) as exc:
        return _refuse(err, str(exc))
    if written:
        out.write("approved: %s%s, %d of %d rounds\n" % (shown, planapprovals.by(entry), review.rounds_used, review.bound))
    else:
        out.write("already approved: %s%s\n" % (
            shown, planapprovals.by(planapprovals.on_file(planapprovals.load(guarded, process.project_id), entry) or entry)))
    if op is not None:
        try:
            levellog.finish(guarded, op, "done", "recorded")
        except levellog.OutcomeError as exc:
            err.write("the approval was recorded, but its outcome was not logged: %s\n" % display.clean(str(exc)))
            return 3
    return 0
