"""Derive isolated bridge price/cadence candidates and request native fit evidence."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / name) for name in
                ("horizon_epoch170_checkpoint_suffix", "horizon_epoch166_bounded_reproduction")]
import capture_enrollment as capture
import mixed_assembly170_enrollment as deployed

from following_prepare import need, read, reference
from registration_provider import once, package, propagate_member_hashes
from stage_next_hourly170_cadence import lift

ADAPTER = "bridge169_cadence.py"
KEY = "epoch169_bridge_observer"
STATE = deployed.RT / "epoch169-bridge-73184041-20261202-v1"
TOOL = STATE / "guard-tools-v2/epoch169-bridge-admission"
UNIT = "horizon-qualify-169-bridge-73184041-20261202-v1.service"


def adapter(operator):
    return once((HERE / ADAPTER).read_text(), "OPERATOR = None", "OPERATOR = " + repr(operator)).encode()


def revise(files, name, point, body):
    raw, mode = files[name]
    files[name] = once(raw.decode(), point, body).encode(), mode


def refresh_capture(files, result):
    if capture.ADAPTER not in files:
        return None
    source = json.loads(files["SOURCE.json"][0])
    operator = source["epoch166_capture_operator"]
    need(capture.stable(operator["path"], operator["sha256"], executable=True)[0] == operator,
         "different capture operator in the incumbent package")
    raw = capture.adapter(operator)
    result[capture.ADAPTER] = raw, files[capture.ADAPTER][1]
    return operator


def derive_provider(parent, destination, operator, revision):
    origin = Path(parent["path"]).parent
    version = int(origin.name.removeprefix("issued-price-v"))
    need(version >= 180 and destination == origin.with_name(f"issued-price-v{version + 1}"),
         "use the next successor of the accepted capacity provider")
    files = package(parent)
    need(ADAPTER not in files and "mixed_assembly170_cadence.py" in files,
         "bridge already enrolled or P180 assembly accounting is missing")
    original = {name: body for name, (body, _) in files.items() if name.endswith(".py")}
    result = {name: (body.replace(bytes(origin), bytes(destination)) if name.endswith(".py") else body, mode)
              for name, (body, mode) in files.items() if name != "SHA256SUMS"}
    helper = f'runpy.run_path(str(Path(__file__).with_name("{ADAPTER}")))'
    enrolled_capture = "capture_enrollment_runtime.py" in files
    final_adapter = "capture_enrollment_runtime.py" if enrolled_capture else "mixed_assembly170_cadence.py"
    anchor = repr(final_adapter) + "}"
    revise(result, "capacity.py", anchor, f"{final_adapter!r}, {ADAPTER!r}" + "}")
    anchor = ('    return runpy.run_path(str(Path(__file__).with_name("capture_enrollment_runtime.py")))["account"](whole, capture_before)'
              if enrolled_capture else
              '    return runpy.run_path(str(Path(__file__).with_name("mixed_assembly170_cadence.py")))["account"](whole)')
    revise(result, "capacity.py", anchor, anchor.replace("return ", "whole = ") + f'\n    return {helper}["account"](whole)')
    observe = f'    bridge = {helper}["observe"]()\n'
    anchor = '    need(units == expected, "replay owner changed: "+repr(units ^ expected))'
    revise(result, "successor_price.py", anchor, observe +
           '    if bridge["phase"] in ("held", "replaying"):\n'
           '        need(bridge["unit"] not in expected, "duplicate bridge replay owner")\n'
           '        expected.add(bridge["unit"])\n' + anchor)
    anchor = "    actual = {line.split()[0] for line in core.cmd("
    revise(result, "after_stop.py", anchor, observe +
           '    bridge_units = {bridge["unit"]} if bridge["phase"] in ("held", "replaying") else set()\n'
           '    core.need(not bridge_units.intersection(row["Id"] for row in native.values()), "duplicate bridge replay owner")\n'
           + anchor)
    if enrolled_capture:
        anchor = "and actual == capture_units | {v['Id'] for v in native.values()}"
        revise(result, "after_stop.py", anchor, anchor.replace("actual == ", "actual == bridge_units | "))
    else:
        anchor = "actual == {v['Id'] for v in native.values()}"
        revise(result, "after_stop.py", anchor, "actual == bridge_units | {v['Id'] for v in native.values()}")
    anchor = '    runpy.run_path(str(Path(__file__).with_name("mixed_assembly170_cadence.py")))["physical"](auxiliaries)'
    revise(result, "physical170_price.py", anchor, anchor + f'\n    auxiliaries.update({helper}["physical"](auxiliaries))')
    anchor = '    registered = [r for r in fleet["actual_active_private_diagnostics"] if r["epoch"] == 169]'
    revise(result, "signed_tail169_peer.py", anchor,
           f'    fleet = {helper}["prior_fleet"](fleet)\n' + anchor)
    result[ADAPTER] = adapter(operator), 0o444
    refreshed = refresh_capture(files, result)
    propagate_member_hashes(original, result)
    source = json.loads(result["SOURCE.json"][0])
    source.update(revision=revision, prior_shared_price=parent, epoch169_bridge_operator=operator)
    if refreshed:
        source["capture166_guard_lease_revision"] = revision
    result["SOURCE.json"] = (json.dumps(source, sort_keys=True, indent=2) + "\n").encode(), 0o444
    return result



def repair_physical_provider(parent, destination, operator, revision):
    origin = Path(parent["path"]).parent
    need(origin.name == "issued-price-v184" and destination == origin.with_name("issued-price-v185"),
         "different enrolled bridge provider")
    files = package(parent)
    setup = json.loads(files["SOURCE.json"][0])
    need(ADAPTER in files and capture.ADAPTER in files and setup["epoch169_bridge_operator"] == operator,
         "different admitted bridge or capture adapter")
    original = {name: body for name, (body, _) in files.items() if name.endswith(".py")}
    result = {name: (body.replace(bytes(origin), bytes(destination)) if name.endswith(".py") else body, mode)
              for name, (body, mode) in files.items() if name != "SHA256SUMS"}
    helper = f'runpy.run_path(str(Path(__file__).with_name("{ADAPTER}")))["physical"](auxiliaries)'
    revise(result, "physical170_price.py", f"    auxiliaries = {helper}", f"    auxiliaries.update({helper})")
    propagate_member_hashes(original, result)
    setup.update(bridge169_physical_pricing_parent=parent, bridge169_physical_pricing_revision=revision)
    result["SOURCE.json"] = (json.dumps(setup, sort_keys=True, indent=2) + "\n").encode(), 0o444
    return result

def derive_writer(owner, destination, operator, revision):
    active = read(owner)
    ready = read(active["ready"])
    parent = ready["package"]
    origin = Path(parent["path"]).parent
    match = re.fullmatch(r"FAILED166_CADENCE_V([1-9][0-9]*)_ACTIVE.json", Path(owner["path"]).name)
    version = int(match[1])
    successor = version + 1
    files = package(parent)
    need(version >= 189 and ADAPTER not in files and "epoch170_assembly_observer" in ready
         and active["new"]["program"] == str(origin / "status_cycle.py") and not active["producer_mutations"]
         and destination == origin.with_name(f"tools-cold168-retry5-failed166-v{successor}-entry146"),
         "use the next successor of the accepted cadence writer")
    result = {name: value for name, value in files.items() if name not in ("SHA256SUMS", "SOURCE.json")}
    source = lift(files["status_cycle.py"][0].decode(), version, successor)
    route = f"if FAILED166_VERSION >= {successor}:\n"
    source = once(source, "def now():", route + "    import bridge169_cadence as bridge169\n\n\ndef now():")
    additions = (
        ("        c.assembly170 = assembly170.observe()\n",
         "        c.bridge169 = bridge169.observe()\n"
         "        if bridge_owner := bridge169.census_owner(c.bridge169):\n"
         "            need(169 not in c.new_rows and not any(row.get('epoch') == 169 or row['unit']['Id'] == bridge169.UNIT for row in native_owners.values()),\n"
         "                 'bridge overlaps an admitted epoch 169 producer')\n"
         "            native_owners = dict(native_owners, bridge169=bridge_owner)\n"),
        ("             'private epoch 170 assembly owner changed during observation')\n",
         "        need(bridge169.identity(c.bridge169) == bridge169.identity(bridge169.observe()),\n"
         "             'private epoch 169 bridge changed during observation')\n"),
        ("        cap[assembly170.FIELD] = c.assembly170\n", "        cap[bridge169.FIELD] = c.bridge169\n"),
        ("        assembly170.install(fleet, c.assembly170)\n", "        bridge169.install(fleet, c.bridge169)\n"),
    )
    for point, addition in additions:
        source = once(source, point, point + "    " + route + addition)
    result["status_cycle.py"] = source.encode(), files["status_cycle.py"][1]
    reader = "signed_tail169_peer.py"
    anchor = '    registered = [r for r in fleet["actual_active_private_diagnostics"] if r["epoch"] == 169]'
    if reader in result and anchor in result[reader][0].decode():
        revise(result, reader, anchor,
               '    from bridge169_cadence import prior_fleet as bridge_fleet\n'
               '    fleet = bridge_fleet(fleet)\n' + anchor)

    transition = f'''"""Register the epoch 169 bridge on the existing cadence."""
from pathlib import Path

from evidence import bound, checked, need
from transition import clock
from sixteenth162_clock import inherit
import transition_v{version} as prior
import bridge169_cadence as route

OWNER = {owner!r}
PACKAGE = {parent!r}
READY = {active["ready"]!r}
V{version}_SHA = OWNER["sha256"]
V{version}_SEAL = PACKAGE["sha256"]
assembly, adopt167_169, publisher172 = prior.assembly, prior.adopt167_169, prior.publisher172


def native_assignments(fleet):
    active, closed = prior.native_assignments(route.prior_fleet(fleet))
    row = route.observe()
    unit = route.UNIT
    need(unit not in active and unit not in closed, "duplicate epoch 169 bridge assignment")
    if row["phase"] in ("held", "replaying"):
        prior_row = fleet.get(route.FIELD)
        need(prior_row and route.identity(prior_row) == route.identity(row),
             "epoch 169 bridge changed after the accepted fleet")
        active[unit] = dict(unit=unit, iid=row["invocation"], pid=row["native_unit"]["MainPID"],
                            intent=row["booking"])
    if row["phase"] == "closed":
        closed[unit] = checked(row["terminal"])["invocation"]
    return active, closed


def ready(api, head, seal):
    owner, previous, fleet = map(checked, (OWNER, READY, head))
    old, current = Path(PACKAGE["path"]).parent, api["CURRENT"].parent
    latest = max(old.parent.parent.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
                 key=lambda path: path.stat().st_mtime_ns)
    need(head == bound(latest) and owner["ready"] == READY and previous["package"] == PACKAGE
         and owner["new"]["program"] == str(old / "status_cycle.py") and not owner["producer_mutations"]
         and route.observe()["phase"] == "vacant"
         and fleet["current_private169_signed_final_tail"]["phase"] == "terminal",
         "different incumbent writer, fleet or epoch 169 bridge vacancy")
    inventory = checked(fleet["authenticated_inventory"])
    row, = (entry for entry in inventory["entries"] if entry["epoch"] == 169)
    need(fleet["all_active_status_reports_authenticated_readback"] and row["state"] == "missing",
         "epoch 169 bridge requires authenticated missing inventory")
    active, closed = native_assignments(fleet)
    config, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample, recovery = inherit(api, head, fleet, config, timer, clock)
    local = {{key: bound(current / Path(value["path"]).name) for key, value in previous.items()
              if key != "package" and isinstance(value, dict) and "path" in value
              and Path(value["path"]).parent == old}}
    return previous | local | dict(
        package=seal, old_owner=OWNER, fleet=head, config=config, timer=timer, completed_sample=sample,
        sixteenth162_recovery_clock=recovery, {KEY}=bound(current / "{ADAPTER}"),
        protected_private_assignments=active, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), protected_167_publisher=adopt167_169.current(fleet),
        protected_172_publisher=publisher172())


def validate(api, proposed, seal):
    latest = ready(api, proposed["fleet"], seal)
    need(latest == proposed or proposed["completed_sample"] is None and latest["completed_sample"] is not None
         and dict(latest, completed_sample=None) == proposed, "epoch 169 bridge writer clock or owner changed")
'''
    result[f"transition_v{successor}.py"] = transition.encode(), 0o444

    cutover = files[f"cutover{version}.py"][0].decode()
    cutover = re.sub(rf"(cutover|[vV])({version-1}|{version})(?!\d)",
                    lambda m: m[1] + str(int(m[2])+1), cutover)
    previous = read(ready["old_owner"])
    cutover = once(cutover, read(previous["ready"])["package"]["sha256"], parent["sha256"])
    cutover = once(cutover, ready["old_owner"]["sha256"], owner["sha256"])
    anchor = "        assembly170=route.identity(route.observe()),\n"
    cutover = once(cutover, anchor, anchor + "        bridge169=bridge_route.identity(bridge_route.observe()),\n")
    anchor = "    import mixed_assembly170_cadence as route\n"
    cutover = once(cutover, anchor, anchor + "    import bridge169_cadence as bridge_route\n")
    result[f"cutover{successor}.py"] = cutover.encode(), files[f"cutover{version}.py"][1]

    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        body, mode = result[name]
        end = repr(origin.name) + ")"
        need(end in body.decode(), "missing incumbent version in " + name)
        result[name] = body.replace(end.encode(), (repr(origin.name) + ", " + repr(destination.name) + ")").encode()), mode
    result[ADAPTER] = adapter(operator), 0o444
    ledger = dict(source_commit=revision, preceding_writer=owner, preceding_package=parent,
                  epoch169_bridge_operator=operator)
    refreshed = refresh_capture(files, result)
    if refreshed:
        ledger.update(epoch166_capture_operator=refreshed, capture166_guard_lease_revision=revision)
    result["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    return result


def quote(tool, scope, enrolled, held):
    provider, owner = deployed.current()
    head = deployed.latest_fleet()
    if enrolled:
        ready = read(read(owner)["ready"])
        provider_adapter = reference(deployed.sealed_member(provider, ADAPTER))
        observer = reference(deployed.sealed_member(ready["package"], ADAPTER))
        seal = reference(TOOL.with_name("deployment-seal-receipt.json"))
        need(tool == TOOL == deployed.sealed_member(seal, TOOL.name)
             and ready[KEY] == observer and observer["sha256"] == provider_adapter["sha256"],
             "bridge capacity and cadence enrollment disagree")
    need(not held or enrolled, "a held quote requires enrolled capacity and cadence")
    native = deployed.native_quote(provider)
    whole, disk = native["whole"], native["disk"]
    need(whole["package"] == provider and whole["writer"] == owner and whole["fleet"] == head,
         "different native capacity, cadence or fleet")
    cpu = deployed.cpu_headroom(whole, candidate_unit=UNIT if not held else "already-capped",
                                candidate_micros=0 if held else 3_000_000)
    guard_unit = UNIT.replace("horizon-qualify-", "horizon-guard-", 1)
    stage = "post-guard" if held else "projection"
    periodic = capture.periodic_guards(disk, guard_unit, stage)
    stable_caps = capture.stable_cpu_owners(cpu["native_caps"], periodic)
    for unit, guard in periodic.items():
        cpu["guarded_and_prepared_micros"] += guard["quota"] - cpu["native_caps"].get(unit, (0, 0))[1]
    cpu["periodic_guard_bindings"] = periodic
    action = "quote-held" if held else "quote"
    raw = deployed.subprocess.check_output(
        [str(tool), action, scope], input=json.dumps(dict(roster=whole, physical=disk, cpu=cpu,
         scope=dict(path=str(STATE / "SCOPE.json"), sha256=scope))), text=True, timeout=40)
    need(deployed.current() == (provider, owner) and deployed.latest_fleet() == head
         and capture.periodic_guards(disk, guard_unit, stage) == periodic
         and capture.stable_cpu_owners(deployed.native_limits(), periodic) == stable_caps,
         "native fleet, writer, provider or quota changed")
    return json.loads(raw)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    preview = sub.add_parser("quote")
    preview.add_argument("tool", type=Path)
    preview.add_argument("scope_sha256")
    preview.add_argument("--enrolled", action="store_true")
    preview.add_argument("--held", action="store_true")
    for action in ("derive-provider", "derive-writer", "repair-physical-provider"):
        stage = sub.add_parser(action)
        stage.add_argument("parent", type=Path)
        stage.add_argument("target", type=Path)
        stage.add_argument("output", type=Path)
        stage.add_argument("native", type=Path)
        stage.add_argument("revision")
    args = cli.parse_args()
    if args.action == "quote":
        print(json.dumps(quote(args.tool, args.scope_sha256, args.enrolled, args.held), indent=2))
        return
    need(args.output.resolve() == args.output and args.output.is_relative_to(deployed.PRIVATE)
         and not args.output.exists(), "stage to a new private campaign directory")
    driver = {"derive-provider": derive_provider, "derive-writer": derive_writer,
              "repair-physical-provider": repair_physical_provider}[args.action]
    members = driver(reference(args.parent), args.target, reference(args.native), args.revision)
    for name, (body, _) in members.items():
        if name.endswith(".py"):
            compile(body, str(args.target / name), "exec")
    args.output.mkdir(mode=0o700)
    records = []
    for name, (body, mode) in sorted(members.items()):
        with (args.output / name).open("xb") as file:
            file.write(body)
        records.append(dict(name=name, sha256=sha256(body).hexdigest(), mode=oct(mode)))
    print(json.dumps(dict(parent=reference(args.parent), destination=str(args.target), files=records), indent=2))


if __name__ == "__main__":
    main()
