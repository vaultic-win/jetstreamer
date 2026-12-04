"""Enroll the next epoch 166 checkpoint beside its retained capture closure."""

import argparse
import ast
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import capture_enrollment as capture
import capture_enrollment_runtime as prior
from next166_capacity import NEXT_UNIT
from following_prepare import git
from verification170_writer import bind_live_audits

STATE = prior.RUNTIME / "epoch166-from-72004310-20261202-v1"
MEMBER = "next166_runtime.py"
FIELD = "current_private166_from_72004310"
ACCOUNT = "epoch166_successor_accounting"
OWNER_SEAL = "a9a654d8892e67fff1e7a464ea2424c2f9972a6413b115f0f03b324a9428a176"
BRIDGE_EXIT = HERE.parent / "horizon_epoch169_bridge_73184041/bridge169_failed_exit.py"

need, once = capture.need, capture.once


@dataclass(frozen=True)
class Checkpoint:
    boot: int
    end: int
    member: str
    account: str
    owner_seal: str | None
    enrollment: str
    date: str = "20261202"

    @property
    def owner_tools(self):
        return "owner-tools-236g-v1" if self.boot == 72_050_466 else "owner-tools-v1"

    @property
    def admission_inputs(self):
        return "ADMISSION_INPUTS_236G.json" if self.boot == 72_050_466 else "ADMISSION_INPUTS.json"

    @property
    def state(self):
        return prior.RUNTIME / f"epoch166-from-{self.boot}-{self.date}-v1"

    @property
    def unit(self):
        return f"horizon-qualify-166-from-{self.boot}-{self.date}-v1.service"

    @property
    def field(self):
        return f"current_private166_from_{self.boot}"

    @property
    def ready_key(self):
        return f"epoch166_{self.enrollment}"


FIRST = Checkpoint(72_004_310, 72_010_490, MEMBER, ACCOUNT, OWNER_SEAL, "successor")
FOLLOWING = Checkpoint(72_010_490, 72_016_542, "following166_runtime.py", "epoch166_following_accounting",
                       "99e0f420c35ab92294053566d8efb1c85a723006bf42b0c6fa9dffa9ec093707", "following")
VERIFIED = Checkpoint(72_016_542, 72_022_913, "verified166_runtime.py", "epoch166_next_checkpoint_accounting",
                      "179571ea44cba5266493da9103e5d50f3f16423c1810046676212d64d008d146", "verified", "20261203")
AFTER_VERIFIED = Checkpoint(72_022_913, 72_029_823, "after_verified166_runtime.py",
                            "epoch166_after_72022913_accounting",
                            "18d289078d26ff626b6ef5ede41df37779e7c94610a326a4a515a50e53de7b8a",
                            "after_verified", "20261203")
AFTER_72029823 = Checkpoint(72_029_823, 72_036_831, "after_72029823_runtime.py",
                            "epoch166_after_72029823_accounting", None, "after_72029823", "20261203")
AFTER_72036831 = Checkpoint(72_036_831, 72_043_593, "after_72036831_runtime.py",
                            "epoch166_after_72036831_accounting", None, "after_72036831", "20261203")
AFTER_72043593 = Checkpoint(72_043_593, 72_050_466, "after_72043593_runtime.py",
                            "epoch166_after_72043593_accounting", None, "after_72043593", "20261203")
AFTER_72050466 = Checkpoint(72_050_466, 72_057_246, "after_72050466_runtime.py",
                            "epoch166_after_72050466_accounting", None, "after_72050466", "20261203")
AFTER_72057246 = Checkpoint(72_057_246, 72_064_215, "after_72057246_runtime.py",
                            "epoch166_after_72057246_accounting", None, "after_72057246", "20261204")
AFTER_72064215 = Checkpoint(72_064_215, 72_070_826, "after_72064215_runtime.py",
                            "epoch166_after_72064215_accounting", None, "after_72064215", "20261204")
CHECKPOINTS = (FIRST, FOLLOWING, VERIFIED, AFTER_VERIFIED, AFTER_72029823, AFTER_72036831,
               AFTER_72043593, AFTER_72050466, AFTER_72057246, AFTER_72064215)
PRIVATE166_STATUS = HERE.parent / "horizon_epoch169_status_recovery/private166_status.py"


def operator(scope=FIRST, expected_seal=None):
    need(expected_seal is None or scope.owner_seal is None, "existing checkpoint operator seal is already pinned")
    digest = scope.owner_seal or expected_seal
    need(digest is not None and re.fullmatch(r"[0-9a-f]{64}", digest), "exact checkpoint owner seal is required")
    seal, _ = prior.document(scope.state / scope.owner_tools / "deployment-seal-receipt.json", digest)
    pin = prior.selected(seal, "horizon-epoch166-reproduction-admission")
    if scope.boot >= AFTER_72029823.boot:
        evidence = prior.read(prior.selected(seal, "OWNER_BUILD.json"))
        inputs, _ = prior.document(scope.state / scope.admission_inputs)
        need(evidence["schema"] == "horizon-166-successor-owner-build-v1" and evidence["inputs"] == inputs
             and evidence["launched"] is False and evidence["pid1"]["MESSAGE_ID"] == prior.SUCCESS
             and evidence["pid1"]["INVOCATION_ID"] == evidence["invocation"]
             and evidence["commands"] and all(f"epoch166_after_{scope.boot}" in argv for argv in evidence["commands"]),
             "different prepared checkpoint owner build")
    return pin


def runtime(pin, scope=FIRST):
    # Derive a separately sealed copy of the common lifecycle. The existing
    # adapter still reads the actual capture invocation and terminal receipts.
    source = capture.adapter(pin).decode()
    generation = next(node for node in ast.parse(source).body
                      if isinstance(node, ast.FunctionDef) and node.name == "generation")
    lines = source.splitlines(keepends=True)
    lines[generation.lineno - 1:generation.end_lineno] = ['''def generation():
    pin, _ = stable(OPERATOR["path"], OPERATOR["sha256"], executable=True)
    return json.loads(subprocess.check_output(
        [pin["path"], "scope"], text=True, timeout=15))
''']
    source = "".join(lines)
    for old, new in (
        (str(prior.STATE.name), scope.state.name),
        (prior.FIELD, scope.field),
        (prior.ACCOUNT, scope.account),
        (prior.UNIT, scope.unit),
        (prior.GUARD, scope.unit.replace("-qualify-", "-guard-")),
        (prior.RUN.name, f"bounded-from-{scope.boot}-{scope.date}-v1"),
        (str(prior.ALIAS), f"/run/horizon-166-from-{scope.boot}-v1"),
        ("--qualification-end-slot=72004310", f"--qualification-end-slot={scope.end}"),
        ("Run the private write-capture replay through slot 72,004,310.",
         f"Run the private checkpoint replay through slot {scope.end:,}."),
        ("Check the capture terminal and compare its output before any archive work.",
         "Verify the checkpoint terminal and compare the retained overlap."),
    ):
        source = once(source, old, new)
    source = once(source, "OLD_UNITS = (", f"OLD_UNITS = (\n    {prior.UNIT!r},\n"
                  f"    {prior.GUARD!r},\n    {prior.TIMER!r},")
    if scope.boot >= AFTER_72050466.boot:
        source = once(source, "CAP = 288 << 30", "CAP = 236 << 30")
    predecessors = CHECKPOINTS[:CHECKPOINTS.index(scope)]
    for predecessor in predecessors:
        guard = predecessor.unit.replace("-qualify-", "-guard-")
        timer = guard.removesuffix(".service") + ".timer"
        source = once(source, "OLD_UNITS = (", f"OLD_UNITS = (\n    {predecessor.unit!r},\n    {guard!r},\n    {timer!r},")
    for name in ("ROOT_PIN", "INPUT_PIN", "RETRY11_PIN", "WORKER_SHA"):
        line = next(line for line in source.splitlines(keepends=True)
                    if line.startswith(name + " = "))
        source = once(source, line, "")
    source = once(source, "    first = actor[\"first_guard\"]\n    check_guard",
                  "    check_guard")
    return source.encode()


def derive_provider(parent, pin, revision, scope=FIRST):
    root = Path(parent["path"]).parent
    version = int(root.name.removeprefix("issued-price-v"))
    target = root.with_name(f"issued-price-v{version + 1}")
    source = capture.package(parent)
    original = {name: raw for name, (raw, _) in source.items() if name.endswith(".py")}
    previous, before, after = {
        FIRST: (capture.ADAPTER, "capture_before", "successor166_before"),
        FOLLOWING: (FIRST.member, "successor166_before", "following166_before"),
        VERIFIED: (FOLLOWING.member, "following166_before", "verified166_before"),
        AFTER_VERIFIED: (VERIFIED.member, "verified166_before", "after_verified166_before"),
        AFTER_72029823: (AFTER_VERIFIED.member, "after_verified166_before", "after_72029823_before"),
        AFTER_72036831: (AFTER_72029823.member, "after_72029823_before", "after_72036831_before"),
        AFTER_72043593: (AFTER_72036831.member, "after_72036831_before", "after_72043593_before"),
        AFTER_72050466: (AFTER_72043593.member, "after_72043593_before", "after_72050466_before"),
        AFTER_72057246: (AFTER_72050466.member, "after_72050466_before", "after_72057246_before"),
        AFTER_72064215: (AFTER_72057246.member, "after_72057246_before", "after_72064215_before"),
    }[scope]
    need(previous in original and scope.member not in original, "different checkpoint capacity parent")
    files = {name: (raw.replace(bytes(root), bytes(target)) if name.endswith(".py") else raw, mode)
             for name, (raw, mode) in source.items() if name != "SHA256SUMS"}
    old = f'runpy.run_path(str(Path(__file__).with_name("{previous}")))'
    new = f'runpy.run_path(str(Path(__file__).with_name("{scope.member}")))'

    def extend(name, line, extra):
        raw, mode = files[name]
        files[name] = once(raw.decode(), line, line + "\n" + extra).encode(), mode

    raw, mode = files["capacity.py"]
    files["capacity.py"] = once(raw.decode(), repr(previous) + ",", repr(previous) +
                               ", " + repr(scope.member) + ",").encode(), mode
    extend("capacity.py", f'    {before} = {old}["observe"]()', f'    {after} = {new}["observe"]()')
    extend("capacity.py", f'    whole = {old}["account"](whole, {before})',
           f'    whole = {new}["account"](whole, {after})')
    extend("physical170_price.py", f'    {old}["physical"](auxiliaries, lanes)',
           f'    {new}["physical"](auxiliaries, lanes)')
    if scope == AFTER_72064215:
        extend("successor_price.py", '        expected.add(next_checkpoint_owner["unit"]["Id"])', f'''    after_72064215 = {new}
    bounded_checkpoint_owner = after_72064215["observe"]()
    if after_72064215["live"](bounded_checkpoint_owner):
        need(not after_72057246["live"](next_checkpoint_owner) and not after_72050466["live"](successor_checkpoint_owner)
             and not after_72043593["live"](checkpoint_owner) and not after_72036831["live"](following_owner)
             and not after_72029823["live"](new_owner) and not after_verified166["live"](after_verified_owner)
             and not verified166["live"](verified_owner) and not following166["live"](next_owner166)
             and not successor166["live"](owner166) and not capture["live"](capture_owner)
             and bounded_checkpoint_owner["unit"]["Id"] not in expected, "duplicate epoch 166 checkpoint")
        expected.add(bounded_checkpoint_owner["unit"]["Id"])''')
        extend("after_stop.py", '        capture_units = {next_checkpoint_owner["unit"]["Id"]}', f'''    after_72064215 = {new}
    bounded_checkpoint_owner = after_72064215["observe"]()
    if after_72064215["live"](bounded_checkpoint_owner):
        core.need(not capture_units, "multiple epoch 166 checkpoints are running")
        capture_units = {{bounded_checkpoint_owner["unit"]["Id"]}}''')
    elif scope == AFTER_72057246:
        extend("successor_price.py", '        expected.add(successor_checkpoint_owner["unit"]["Id"])', f'''    after_72057246 = {new}
    next_checkpoint_owner = after_72057246["observe"]()
    if after_72057246["live"](next_checkpoint_owner):
        need(not after_72050466["live"](successor_checkpoint_owner) and not after_72043593["live"](checkpoint_owner)
             and not after_72036831["live"](following_owner) and not after_72029823["live"](new_owner)
             and not after_verified166["live"](after_verified_owner) and not verified166["live"](verified_owner)
             and not following166["live"](next_owner166) and not successor166["live"](owner166)
             and not capture["live"](capture_owner) and next_checkpoint_owner["unit"]["Id"] not in expected,
             "duplicate epoch 166 checkpoint")
        expected.add(next_checkpoint_owner["unit"]["Id"])''')
        extend("after_stop.py", '        capture_units = {successor_checkpoint_owner["unit"]["Id"]}', f'''    after_72057246 = {new}
    next_checkpoint_owner = after_72057246["observe"]()
    if after_72057246["live"](next_checkpoint_owner):
        core.need(not capture_units, "multiple epoch 166 checkpoints are running")
        capture_units = {{next_checkpoint_owner["unit"]["Id"]}}''')
    elif scope == AFTER_72050466:
        extend("successor_price.py", '        expected.add(checkpoint_owner["unit"]["Id"])', f'''    after_72050466 = {new}
    successor_checkpoint_owner = after_72050466["observe"]()
    if after_72050466["live"](successor_checkpoint_owner):
        need(not after_72043593["live"](checkpoint_owner) and not after_72036831["live"](following_owner)
             and not after_72029823["live"](new_owner) and not after_verified166["live"](after_verified_owner)
             and not verified166["live"](verified_owner) and not following166["live"](next_owner166)
             and not successor166["live"](owner166) and not capture["live"](capture_owner)
             and successor_checkpoint_owner["unit"]["Id"] not in expected, "duplicate epoch 166 checkpoint")
        expected.add(successor_checkpoint_owner["unit"]["Id"])''')
        extend("after_stop.py", '        capture_units = {checkpoint_owner["unit"]["Id"]}', f'''    after_72050466 = {new}
    successor_checkpoint_owner = after_72050466["observe"]()
    if after_72050466["live"](successor_checkpoint_owner):
        core.need(not capture_units, "multiple epoch 166 checkpoints are running")
        capture_units = {{successor_checkpoint_owner["unit"]["Id"]}}''')
    elif scope == AFTER_72043593:
        extend("successor_price.py", '        expected.add(following_owner["unit"]["Id"])', f'''    after_72043593 = {new}
    checkpoint_owner = after_72043593["observe"]()
    if after_72043593["live"](checkpoint_owner):
        need(not after_72036831["live"](following_owner) and not after_72029823["live"](new_owner)
             and not after_verified166["live"](after_verified_owner) and not verified166["live"](verified_owner)
             and not following166["live"](next_owner166) and not successor166["live"](owner166)
             and not capture["live"](capture_owner) and checkpoint_owner["unit"]["Id"] not in expected,
             "duplicate epoch 166 checkpoint")
        expected.add(checkpoint_owner["unit"]["Id"])''')
        extend("after_stop.py", '        capture_units = {following_owner["unit"]["Id"]}', f'''    after_72043593 = {new}
    checkpoint_owner = after_72043593["observe"]()
    if after_72043593["live"](checkpoint_owner):
        core.need(not capture_units, "multiple epoch 166 checkpoints are running")
        capture_units = {{checkpoint_owner["unit"]["Id"]}}''')
    elif scope == AFTER_72036831:
        extend("successor_price.py", '        expected.add(new_owner["unit"]["Id"])', f'''    after_72036831 = {new}
    following_owner = after_72036831["observe"]()
    if after_72036831["live"](following_owner):
        need(not after_72029823["live"](new_owner) and not after_verified166["live"](after_verified_owner)
             and not verified166["live"](verified_owner) and not following166["live"](next_owner166)
             and not successor166["live"](owner166) and not capture["live"](capture_owner)
             and following_owner["unit"]["Id"] not in expected, "duplicate epoch 166 checkpoint")
        expected.add(following_owner["unit"]["Id"])''')
        extend("after_stop.py", '        capture_units = {new_owner["unit"]["Id"]}', f'''    after_72036831 = {new}
    following_owner = after_72036831["observe"]()
    if after_72036831["live"](following_owner):
        core.need(not capture_units, "multiple epoch 166 checkpoints are running")
        capture_units = {{following_owner["unit"]["Id"]}}''')
    elif scope == AFTER_72029823:
        extend("successor_price.py", '        expected.add(after_verified_owner["unit"]["Id"])', f'''    after_72029823 = {new}
    new_owner = after_72029823["observe"]()
    if after_72029823["live"](new_owner):
        need(not after_verified166["live"](after_verified_owner) and not verified166["live"](verified_owner)
             and not following166["live"](next_owner166) and not successor166["live"](owner166)
             and not capture["live"](capture_owner) and new_owner["unit"]["Id"] not in expected,
             "duplicate epoch 166 checkpoint")
        expected.add(new_owner["unit"]["Id"])''')
        extend("after_stop.py", '        capture_units = {after_verified_owner["unit"]["Id"]}', f'''    after_72029823 = {new}
    new_owner = after_72029823["observe"]()
    if after_72029823["live"](new_owner):
        core.need(not capture_units, "multiple epoch 166 checkpoints are running")
        capture_units = {{new_owner["unit"]["Id"]}}''')
    elif scope == AFTER_VERIFIED:
        extend("successor_price.py", '        expected.add(verified_owner["unit"]["Id"])', f'''    after_verified166 = {new}
    after_verified_owner = after_verified166["observe"]()
    if after_verified166["live"](after_verified_owner):
        need(not verified166["live"](verified_owner) and not following166["live"](next_owner166)
             and not successor166["live"](owner166) and not capture["live"](capture_owner)
             and after_verified_owner["unit"]["Id"] not in expected, "duplicate epoch 166 checkpoint")
        expected.add(after_verified_owner["unit"]["Id"])''')
        extend("after_stop.py", '        capture_units = {verified_owner["unit"]["Id"]}', f'''    after_verified166 = {new}
    after_verified_owner = after_verified166["observe"]()
    if after_verified166["live"](after_verified_owner):
        core.need(not capture_units, "multiple epoch 166 checkpoints are running")
        capture_units = {{after_verified_owner["unit"]["Id"]}}''')
    elif scope == VERIFIED:
        extend("successor_price.py", '        expected.add(next_owner166["unit"]["Id"])', f'''    verified166 = {new}
    verified_owner = verified166["observe"]()
    if verified166["live"](verified_owner):
        need(not following166["live"](next_owner166) and not successor166["live"](owner166)
             and verified_owner["unit"]["Id"] not in expected, "duplicate epoch 166 checkpoint")
        expected.add(verified_owner["unit"]["Id"])''')
        extend("after_stop.py", '        capture_units = {next_owner166["unit"]["Id"]}', f'''    verified166 = {new}
    verified_owner = verified166["observe"]()
    if verified166["live"](verified_owner):
        core.need(not capture_units, "multiple epoch 166 checkpoints are running")
        capture_units = {{verified_owner["unit"]["Id"]}}''')
    elif scope == FOLLOWING:
        extend("successor_price.py", '        expected.add(owner166["unit"]["Id"])', f'''    following166 = {new}
    next_owner166 = following166["observe"]()
    if following166["live"](next_owner166):
        need(not successor166["live"](owner166) and next_owner166["unit"]["Id"] not in expected,
             "duplicate epoch 166 checkpoint")
        expected.add(next_owner166["unit"]["Id"])''')
        extend("after_stop.py", '        capture_units = {owner166["unit"]["Id"]}', f'''    following166 = {new}
    next_owner166 = following166["observe"]()
    if following166["live"](next_owner166):
        core.need(not capture_units, "multiple epoch 166 checkpoints are running")
        capture_units = {{next_owner166["unit"]["Id"]}}''')
    else:
        extend("successor_price.py", '        expected.add(capture_owner["unit"]["Id"])', f'''    successor166 = {new}
    owner166 = successor166["observe"]()
    if successor166["live"](owner166):
        need(owner166["unit"]["Id"] not in expected, "duplicate epoch 166 successor")
        expected.add(owner166["unit"]["Id"])''')
        extend("after_stop.py", '    capture_units = {capture_owner["unit"]["Id"]} if capture["live"](capture_owner) else set()',
           f'''    successor166 = {new}
    owner166 = successor166["observe"]()
    if successor166["live"](owner166):
        core.need(not capture_units, "both epoch 166 checkpoints are running")
        capture_units = {{owner166["unit"]["Id"]}}''')
    files[scope.member] = runtime(pin, scope), 0o444
    capture.propagate_member_hashes(original, files)
    ledger = json.loads(files["SOURCE.json"][0])
    ledger.update(revision=revision, prior_shared_price=parent, **{scope.ready_key + "_operator": pin})
    files["SOURCE.json"] = (json.dumps(ledger, indent=2, sort_keys=True) + "\n").encode(), 0o444
    return target, files


def transition(version, owner, active_ready, package, scope=FIRST):
    source = f'''"""Inherit the sole cadence with the exact next epoch 166 replay scope."""
from pathlib import Path

from evidence import bound, checked, need
from transition import clock
from sixteenth162_clock import inherit
import {scope.member.removesuffix(".py")} as next166
import transition_v{version} as prior

OWNER, READY, PACKAGE = {owner!r}, {active_ready!r}, {package!r}
V{version}_SHA, V{version}_SEAL = OWNER["sha256"], PACKAGE["sha256"]
assembly, adopt167_169, publisher172 = prior.assembly, prior.adopt167_169, prior.publisher172


def native_assignments(fleet):
    active, closed = prior.native_assignments(fleet)
    row = next166.observe()
    if not next166.live(row) and row["phase"] != "drained":
        return active, closed
    actor = row["actor"]
    unit, iid = row["unit"]["Id"], actor["invocation_id"]
    need(unit not in active and unit not in closed, "epoch 166 successor already accounted")
    if row["phase"] == "drained":
        return active, closed | {{unit: iid}}
    return active | {{unit: dict(iid=iid, pid=str(actor["producer_pid"]))}}, closed


def ready(api, head, seal):
    owner, previous, fleet = map(checked, (OWNER, READY, head))
    old, current = Path(PACKAGE["path"]).parent, api["CURRENT"].parent
    vacancy = next166.observe(head)
    inventory = checked(fleet["authenticated_inventory"])
    epoch, = (item for item in inventory["entries"] if item["epoch"] == 166)
    need(head == next166.latest_fleet() and owner["ready"] == READY and previous["package"] == PACKAGE
         and owner["new"]["program"] == str(old / "status_cycle.py") and not owner["producer_mutations"]
         and fleet["all_active_status_reports_authenticated_readback"] and epoch["state"] == "missing"
         and vacancy["phase"] == "vacant" and vacancy["actor"] is None,
         "different writer, accepted fleet or epoch 166 successor vacancy")
    config, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample, recovery = inherit(api, head, fleet, config, timer, clock)
    active, closed = native_assignments(fleet)
    copies = {{key: bound(current / Path(value["path"]).name) for key, value in previous.items()
              if key != "package" and isinstance(value, dict) and "path" in value
              and Path(value["path"]).parent == old}}
    return previous | copies | dict(package=seal, old_owner=OWNER, fleet=head, config=config, timer=timer,
        completed_sample=sample, sixteenth162_recovery_clock=recovery,
        {scope.ready_key}_observer=bound(current / "{scope.member}"), {scope.ready_key}_initial_vacancy=vacancy,
        protected_private_assignments=active, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), protected_167_publisher=adopt167_169.current(fleet),
        protected_172_publisher=publisher172())


def validate(api, proposed, seal):
    current = ready(api, proposed["fleet"], seal)
    need(current == proposed or proposed["completed_sample"] is None and current["completed_sample"] is not None
         and dict(current, completed_sample=None) == proposed, "epoch 166 vacancy or writer clock changed")
'''
    if scope == VERIFIED:
        source = once(source, "from evidence import bound, checked, need",
                      "from bridge169_failed_exit import reconcile\nfrom evidence import bound, checked, need")
        prior = "    active, closed = prior.native_assignments(fleet)"
        source = once(source, prior, prior + "\n    reconcile(fleet, active, closed)")
    return source


def derive_writer(owner, pin, revision, scope=FIRST):
    active = prior.read(owner)
    ready = prior.read(active["ready"])
    parent = ready["package"]
    root = Path(parent["path"]).parent
    version = int(re.fullmatch(r"FAILED166_CADENCE_V(\d+)_ACTIVE.json", Path(owner["path"]).name)[1])
    successor = version + 1
    target = root.with_name(f"tools-cold168-retry5-failed166-v{successor}-entry146")
    source = capture.package(parent)
    need(active["new"]["program"] == str(root / "status_cycle.py")
         and not active["producer_mutations"] and scope.member not in source, "different checkpoint writer parent")
    files = {name: item for name, item in source.items() if name not in ("SHA256SUMS", "SOURCE.json")}
    raw, mode = files["status_cycle.py"]
    cycle = capture.lift(raw.decode(), version, successor)

    def add(marker, extra):
        nonlocal cycle
        cycle = once(cycle, marker, marker + f"\n    if FAILED166_VERSION >= {successor}:\n" + extra)

    if scope.boot >= AFTER_72057246.boot:
        old_scope = CHECKPOINTS[CHECKPOINTS.index(scope) - 1]
        route, old_route = scope.enrollment, old_scope.enrollment
        prior_guard = "not after_72050466.live(c.after_72050466)"
        if old_scope == AFTER_72057246:
            prior_guard += " and not after_72057246.live(c.after_72057246)"
        anchor = f"    import {old_scope.member.removesuffix('.py')} as {old_route}"
        cycle = once(cycle, anchor, anchor + f"\nif FAILED166_VERSION >= {successor}:"
                     f"\n    import {scope.member.removesuffix('.py')} as {route}")
        add(f"            native_owners = dict(native_owners, {old_route}=c.{old_route})", f'''        c.{route} = {route}.observe(head)
        if {route}.live(c.{route}):
            need(166 not in c.new_rows and not capture166.live(c.capture166) and not next166.live(c.next166)
                 and not following166.live(c.following166) and not verified166.live(c.verified166)
                 and not after_verified166.live(c.after_verified166) and not after_72029823.live(c.after_72029823)
                 and not after_72036831.live(c.after_72036831) and not after_72043593.live(c.after_72043593)
                 and {prior_guard}, "duplicate epoch 166 checkpoint")
            native_owners = dict(native_owners, {route}=c.{route})''')
        add(f'             "private epoch 166 checkpoint after {old_scope.boot} changed during observation")',
            f'''        need({route}.identity(c.{route}) == {route}.identity({route}.observe(c.fleet_ref)),
             "private epoch 166 checkpoint after {scope.boot} changed during observation")''')
        add(f"        cap[{old_route}.FIELD] = c.{old_route}", f"        cap[{route}.FIELD] = c.{route}")
        add(f"        {old_route}.install(fleet, c.{old_route})", f"        {route}.install(fleet, c.{route})")
        anchor = f"            private166.append({old_route}.observe())"
        cycle = once(cycle, anchor, anchor + f"\n        if FAILED166_VERSION >= {successor}:"
                     f"\n            private166.append({route}.observe())")
        anchor, = re.findall(r"^        elif epoch == 166 and FAILED166_VERSION >= \d+ and "
                             rf"private166_status\.owns\(c\.{old_route}, old\):$", cycle, re.M)
        status = f'''        elif epoch == 166 and FAILED166_VERSION >= {successor} and private166_status.owns(c.{route}, old):
            after, extra = private166_status.forecast(c, c.{route}, prior, old,
                                                     scope=({route}.UNIT, {scope.boot + 1}, {scope.end}))
'''
        cycle = once(cycle, anchor, status + anchor)
    elif scope == AFTER_72050466:
        anchor = "    import after_72043593_runtime as after_72043593"
        cycle = once(cycle, anchor, anchor + f"\nif FAILED166_VERSION >= {successor}:"
                     "\n    import after_72050466_runtime as after_72050466")
        add("            native_owners = dict(native_owners, after_72043593=c.after_72043593)", '''        c.after_72050466 = after_72050466.observe(head)
        if after_72050466.live(c.after_72050466):
            need(166 not in c.new_rows and not capture166.live(c.capture166) and not next166.live(c.next166)
                 and not following166.live(c.following166) and not verified166.live(c.verified166)
                 and not after_verified166.live(c.after_verified166) and not after_72029823.live(c.after_72029823)
                 and not after_72036831.live(c.after_72036831) and not after_72043593.live(c.after_72043593),
                 "duplicate epoch 166 checkpoint")
            native_owners = dict(native_owners, after_72050466=c.after_72050466)''')
        add('             "private epoch 166 checkpoint after 72043593 changed during observation")',
            '''        need(after_72050466.identity(c.after_72050466) == after_72050466.identity(after_72050466.observe(c.fleet_ref)),
             "private epoch 166 checkpoint after 72050466 changed during observation")''')
        add("        cap[after_72043593.FIELD] = c.after_72043593", "        cap[after_72050466.FIELD] = c.after_72050466")
        add("        after_72043593.install(fleet, c.after_72043593)", "        after_72050466.install(fleet, c.after_72050466)")
        anchor = "            private166.extend((after_72036831.observe(), after_72043593.observe()))"
        cycle = once(cycle, anchor, anchor + f"\n        if FAILED166_VERSION >= {successor}:"
                     "\n            private166.append(after_72050466.observe())")
        anchor = "        elif epoch == 166 and private166_status.owns(c.after_72043593, old):"
        status = f'''        elif epoch == 166 and FAILED166_VERSION >= {successor} and private166_status.owns(c.after_72050466, old):
            after, extra = private166_status.forecast(c, c.after_72050466, prior, old,
                                                     scope=(after_72050466.UNIT, {scope.boot + 1}, {scope.end}))
'''
        cycle = once(cycle, anchor, status + anchor)
        _, status_mode = files[PRIVATE166_STATUS.name]
        files[PRIVATE166_STATUS.name] = PRIVATE166_STATUS.read_bytes(), status_mode
    elif scope == AFTER_72043593:
        anchor = "    import after_72036831_runtime as after_72036831"
        cycle = once(cycle, anchor, anchor + f"\nif FAILED166_VERSION >= {successor}:"
                     "\n    import after_72043593_runtime as after_72043593")
        add("            native_owners = dict(native_owners, after_72036831=c.after_72036831)", '''        c.after_72043593 = after_72043593.observe(head)
        if after_72043593.live(c.after_72043593):
            need(166 not in c.new_rows and not capture166.live(c.capture166) and not next166.live(c.next166)
                 and not following166.live(c.following166) and not verified166.live(c.verified166)
                 and not after_verified166.live(c.after_verified166) and not after_72029823.live(c.after_72029823)
                 and not after_72036831.live(c.after_72036831)
                 and not any(row["unit"]["Id"] == after_72043593.UNIT for row in native_owners.values()),
                 "duplicate epoch 166 checkpoint")
            native_owners = dict(native_owners, after_72043593=c.after_72043593)''')
        add('             "private epoch 166 checkpoint after 72036831 changed during observation")',
            '''        need(after_72043593.identity(c.after_72043593) == after_72043593.identity(after_72043593.observe(c.fleet_ref)),
             "private epoch 166 checkpoint after 72043593 changed during observation")''')
        add("        cap[after_72036831.FIELD] = c.after_72036831", "        cap[after_72043593.FIELD] = c.after_72043593")
        add("        after_72036831.install(fleet, c.after_72036831)", "        after_72043593.install(fleet, c.after_72043593)")
        anchor = "        original = next166_dashboard.register_observer(original, private166, checked)"
        cycle = once(cycle, anchor, f"        if FAILED166_VERSION >= {successor}:\n"
                     "            private166.extend((after_72036831.observe(), after_72043593.observe()))\n" + anchor)
    elif scope == AFTER_72036831:
        anchor = "    import after_72029823_runtime as after_72029823"
        cycle = once(cycle, anchor, anchor + f"\nif FAILED166_VERSION >= {successor}:"
                     "\n    import after_72036831_runtime as after_72036831")
        add("            native_owners = dict(native_owners, after_72029823=c.after_72029823)", '''        c.after_72036831 = after_72036831.observe(head)
        if after_72036831.live(c.after_72036831):
            need(166 not in c.new_rows and not capture166.live(c.capture166) and not next166.live(c.next166)
                 and not following166.live(c.following166) and not verified166.live(c.verified166)
                 and not after_verified166.live(c.after_verified166) and not after_72029823.live(c.after_72029823)
                 and not any(row["unit"]["Id"] == after_72036831.UNIT for row in native_owners.values()),
                 "duplicate epoch 166 checkpoint")
            native_owners = dict(native_owners, after_72036831=c.after_72036831)''')
        add('             "private epoch 166 checkpoint after 72029823 changed during observation")',
            '''        need(after_72036831.identity(c.after_72036831) == after_72036831.identity(after_72036831.observe(c.fleet_ref)),
             "private epoch 166 checkpoint after 72036831 changed during observation")''')
        add("        cap[after_72029823.FIELD] = c.after_72029823", "        cap[after_72036831.FIELD] = c.after_72036831")
        add("        after_72029823.install(fleet, c.after_72029823)", "        after_72036831.install(fleet, c.after_72036831)")
    elif scope == AFTER_72029823:
        anchor = "    import after_verified166_runtime as after_verified166"
        cycle = once(cycle, anchor, anchor + f"\nif FAILED166_VERSION >= {successor}:"
                     "\n    import after_72029823_runtime as after_72029823")
        add("            native_owners = dict(native_owners, after_verified166=c.after_verified166)", '''        c.after_72029823 = after_72029823.observe(head)
        if after_72029823.live(c.after_72029823):
            need(166 not in c.new_rows and not capture166.live(c.capture166) and not next166.live(c.next166)
                 and not following166.live(c.following166) and not verified166.live(c.verified166)
                 and not after_verified166.live(c.after_verified166)
                 and not any(row["unit"]["Id"] == after_72029823.UNIT for row in native_owners.values()),
                 "duplicate epoch 166 checkpoint")
            native_owners = dict(native_owners, after_72029823=c.after_72029823)''')
        add('             "private epoch 166 checkpoint after 72022913 changed during observation")',
            '''        need(after_72029823.identity(c.after_72029823) == after_72029823.identity(after_72029823.observe(c.fleet_ref)),
             "private epoch 166 checkpoint after 72029823 changed during observation")''')
        add("        cap[after_verified166.FIELD] = c.after_verified166", "        cap[after_72029823.FIELD] = c.after_72029823")
        add("        after_verified166.install(fleet, c.after_verified166)", "        after_72029823.install(fleet, c.after_72029823)")
    elif scope == AFTER_VERIFIED:
        anchor = "    import verified166_runtime as verified166"
        cycle = once(cycle, anchor, anchor + f"\nif FAILED166_VERSION >= {successor}:"
                     "\n    import after_verified166_runtime as after_verified166")
        add("            native_owners = dict(native_owners, verified166=c.verified166)", '''        c.after_verified166 = after_verified166.observe(head)
        if after_verified166.live(c.after_verified166):
            need(166 not in c.new_rows and not capture166.live(c.capture166) and not next166.live(c.next166)
                 and not following166.live(c.following166) and not verified166.live(c.verified166)
                 and not any(row["unit"]["Id"] == after_verified166.UNIT for row in native_owners.values()),
                 "duplicate epoch 166 checkpoint")
            native_owners = dict(native_owners, after_verified166=c.after_verified166)''')
        add('             "private epoch 166 verified checkpoint changed during observation")',
            '''        need(after_verified166.identity(c.after_verified166) == after_verified166.identity(after_verified166.observe(c.fleet_ref)),
             "private epoch 166 checkpoint after 72022913 changed during observation")''')
        add("        cap[verified166.FIELD] = c.verified166", "        cap[after_verified166.FIELD] = c.after_verified166")
        add("        verified166.install(fleet, c.verified166)", "        after_verified166.install(fleet, c.after_verified166)")
    elif scope == VERIFIED:
        anchor = "    import following166_runtime as following166"
        cycle = once(cycle, anchor, anchor + f"\nif FAILED166_VERSION >= {successor}:\n    import verified166_runtime as verified166")
        add("            native_owners = dict(native_owners, following166=c.following166)", '''        c.verified166 = verified166.observe(head)
        if verified166.live(c.verified166):
            need(166 not in c.new_rows and not capture166.live(c.capture166) and not next166.live(c.next166)
                 and not following166.live(c.following166)
                 and not any(row["unit"]["Id"] == verified166.UNIT for row in native_owners.values()),
                 "duplicate epoch 166 checkpoint")
            native_owners = dict(native_owners, verified166=c.verified166)''')
        add('             "private epoch 166 continuation changed during observation")',
            '''        need(verified166.identity(c.verified166) == verified166.identity(verified166.observe(c.fleet_ref)),
             "private epoch 166 verified checkpoint changed during observation")''')
        add("        cap[following166.FIELD] = c.following166", "        cap[verified166.FIELD] = c.verified166")
        add("        following166.install(fleet, c.following166)", "        verified166.install(fleet, c.verified166)")
    elif scope == FOLLOWING:
        anchor = "    import next166_runtime as next166"
        cycle = once(cycle, anchor, anchor + f"\nif FAILED166_VERSION >= {successor}:\n    import following166_runtime as following166")
        add("            native_owners = dict(native_owners, next166=c.next166)", '''        c.following166 = following166.observe(head)
        if following166.live(c.following166):
            need(166 not in c.new_rows and not capture166.live(c.capture166) and not next166.live(c.next166)
                 and not any(row["unit"]["Id"] == following166.UNIT for row in native_owners.values()),
                 "duplicate epoch 166 continuation")
            native_owners = dict(native_owners, following166=c.following166)''')
        add('             "private epoch 166 successor changed during observation")',
            '''        need(following166.identity(c.following166) == following166.identity(following166.observe(c.fleet_ref)),
             "private epoch 166 continuation changed during observation")''')
        add("        cap[next166.FIELD] = c.next166", "        cap[following166.FIELD] = c.following166")
        add("        next166.install(fleet, c.next166)", "        following166.install(fleet, c.following166)")
    else:
        anchor = "    import capture_enrollment_runtime as capture166"
        cycle = once(cycle, anchor, anchor + f"\nif FAILED166_VERSION >= {successor}:\n    import next166_runtime as next166")
        add("            native_owners = dict(native_owners, capture166=c.capture166)", '''        c.next166 = next166.observe(head)
        if next166.live(c.next166):
            need(166 not in c.new_rows and not capture166.live(c.capture166)
                 and not any(row["unit"]["Id"] == next166.UNIT for row in native_owners.values()),
                 "duplicate epoch 166 successor")
            native_owners = dict(native_owners, next166=c.next166)''')
        add("             'private epoch 166 capture changed during observation')",
        '''        need(next166.identity(c.next166) == next166.identity(next166.observe(c.fleet_ref)),
             "private epoch 166 successor changed during observation")''')
        add("        cap[capture166.FIELD] = c.capture166", "        cap[next166.FIELD] = c.next166")
        add("        capture166.install(fleet, c.capture166)", "        next166.install(fleet, c.next166)")
    files["status_cycle.py"] = cycle.encode(), mode
    files[scope.member] = runtime(pin, scope), 0o444
    if scope == VERIFIED:
        files[BRIDGE_EXIT.name] = BRIDGE_EXIT.read_bytes(), 0o444
    files[f"transition_v{successor}.py"] = transition(version, owner, active["ready"], parent, scope).encode(), 0o444
    if scope == AFTER_72029823 and "next166_dashboard.py" not in files:
        from next166_dashboard_enrollment import project_members
        files.update(project_members(files, successor))
    if scope.boot >= AFTER_72043593.boot:
        name = "next166_dashboard.py"
        _, mode = files[name]
        files[name] = (HERE / name).read_bytes(), mode
    elif scope == AFTER_72036831:
        name = "next166_dashboard.py"
        raw, mode = files[name]
        previous = '(72_029_823, 72_036_831, "20261203", "horizon-166-observer-log-prepared-v1"),'
        following = '(72_036_831, 72_043_593, "20261203", "horizon-166-observer-log-prepared-v1"),'
        files[name] = once(raw.decode(), previous, previous + "\n    " + following).encode(), mode

    raw, mode = files[f"cutover{version}.py"]
    cutoff = re.sub(rf"(cutover|[vV])({version - 1}|{version})(?!\d)",
                    lambda match: match[1] + str(int(match[2]) + 1), raw.decode())
    if scope == VERIFIED:
        anchor = "sys.path.insert(0, str(Path(__file__).resolve().parent))"
        if "sys.setrecursionlimit(" not in cutoff:
            cutoff = once(cutoff, anchor, anchor +
                          "\n# The sealed cutovers import their retained predecessors."
                          "\nsys.setrecursionlimit(max(sys.getrecursionlimit(), 3000))")
        cutoff = bind_live_audits(cutoff)
    former = prior.read(ready["old_owner"])
    cutoff = once(cutoff, prior.read(former["ready"])["package"]["sha256"], parent["sha256"])
    cutoff = once(cutoff, ready["old_owner"]["sha256"], owner["sha256"])
    from stage_next_hourly170_cadence import require_live_incumbent
    cutoff = require_live_incumbent(cutoff, ready)
    files[f"cutover{successor}.py"] = cutoff.encode(), mode
    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        raw, mode = files[name]
        marker = repr(root.name) + ")"
        body = raw.decode()
        need(marker in body, "missing predecessor in the writer allowlist for " + name)
        files[name] = body.replace(marker, repr(root.name) + ", " + repr(target.name) + ")").encode(), mode
    ledger = dict(source_commit=revision, preceding_writer=owner, preceding_package=parent,
                  **{scope.ready_key + "_operator": pin})
    files["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    return target, files


def admission_inputs(pair, ready, head, fleet, pin, route):
    scope = next((candidate for candidate in CHECKPOINTS if route.UNIT == candidate.unit), None)
    need(scope is not None, "unexpected epoch 166 admission route")
    provider, _ = pair
    writer_member = prior.selected(ready["package"], scope.member)
    provider_member = prior.selected(provider, scope.member)
    ledger = prior.read(prior.selected(provider, "SOURCE.json"))
    evidence = route.generation()
    vacancy = fleet.get(scope.field)
    if vacancy is None and ready["fleet"] == head:
        vacancy = ready[scope.ready_key + "_initial_vacancy"]
    if vacancy and vacancy["phase"] == "drained":
        _, retry = prior.document(route.STATE / "RETRY_READY.json")
        archived = prior.read(retry["retired"])
        unreleased = (retry["schema"] == "horizon-166-unreleased-capture-retry-v1"
                      and retry["unreleased_gate_only"] and not archived["release_existed"]
                      and vacancy["grant"] is None)
        scratch_failure = (scope == AFTER_72029823
                           and retry["schema"] == "horizon-166-released-scratch-start-retry-v1"
                           and not retry["unreleased_gate_only"] and archived["release_existed"]
                           and archived["barrier"] and vacancy["grant"] is not None
                           and archived["receipts"][route.ADMISSION.name] == vacancy["grant"]
                           and vacancy["terminal"]["code"] == "1" and vacancy["terminal"]["status"] == "1")
        need((unreleased or scratch_failure)
             and retry["fleet"] == head and route.identity(retry["drained_projection"]) == route.identity(vacancy)
             and route.identity(archived["actor"]) == route.identity(vacancy),
             "different retired successor attempt")
        vacancy = retry["vacancy"]
    unit = route.manager(route.UNIT)
    need(ledger[scope.ready_key + "_operator"] == pin
         and ready[scope.ready_key + "_observer"] == writer_member
         and writer_member["sha256"] == provider_member["sha256"] == capture.sha256(runtime(pin, scope)).hexdigest()
         and vacancy and vacancy["phase"] == "vacant" and vacancy["actor"] is None
         and vacancy["evidence"] == evidence and head == prior.latest_fleet()
         and not unit["DropInPaths"] and Path(unit["FragmentPath"]).resolve(strict=True) == Path(evidence["unit_file"]["path"]),
         "the current provider, writer and fleet do not admit this epoch 166 successor")
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("provider", "writer"))
    parser.add_argument("scratch", type=Path)
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "read access to the sealed checkpoint receipts is required")
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for path in (Path(__file__).resolve(), HERE / capture.ADAPTER, HERE / "capture_enrollment.py"):
        need(git(repo, "show", f"{revision}:{path.relative_to(repo)}") == path.read_bytes(),
             "unpublished epoch 166 enrollment source")
    pair = capture.parents()
    derive = derive_provider if args.kind == "provider" else derive_writer
    target, files = derive(pair[args.kind == "writer"], operator(), revision)
    print(json.dumps(capture.stage_files(pair, args.scratch, target, files), sort_keys=True))


if __name__ == "__main__":
    main()
