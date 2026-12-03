"""Enroll the short repair without replacing the failed epoch 169 bridge custody."""

import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "horizon_epoch166_bounded_reproduction"),
                str(HERE.parent / "horizon_epoch168_private_verify/publication")]
import capture_enrollment as shared
import derive_closed167_serial_return as closed_serial
from following_prepare import read
from stage_next_hourly170_cadence import require_live_incumbent

ADAPTER = "repair169_cadence.py"
KEY = "epoch169_short_repair_observer"
STATE = shared.RUNTIME / "epoch169-repair-73231504-20261203-v1"
TOOL = STATE / "guard-tools-v3/epoch169-bridge-admission"
TOOL_SHA = "a5b548697b9347931a8bbb9e380d66085a34cb760785fa6297b14206f17be762"
SEAL_SHA = "12423a2875eaf1e24c39edf4162bac49569b2c715d4305a2e42c804e211e9906"
RETRY_ADAPTER = "repair169_retry_cadence.py"
RETRY_KEY = "epoch169_short_repair_retry_observer"
RETRY_UNIT = "horizon-qualify-169-repair-73231504-20261203-v2.service"
RETRY_PIN = {
    "path": str(STATE.with_name("epoch169-repair-73231504-20261203-v2") /
                "guard-tools-v3/epoch169-bridge-admission"),
    "sha256": "41cce04422ef00b835dd9461eef96cf8caebbcb9a2bf00d71f05a4af7c9cdb5c",
}
need, once = shared.need, shared.once


def native_operator():
    seal = shared.stable(TOOL.with_name("deployment-seal-receipt.json"), SEAL_SHA)[0]
    pin = shared.selected(seal, TOOL.name)
    need(pin == dict(path=str(TOOL), sha256=TOOL_SHA), "different sealed epoch 169 repair tool")
    return pin


def runtime(pin):
    need(pin == native_operator(), "different short repair operator")
    return once((HERE / ADAPTER).read_text(), "OPERATOR = None", f"OPERATOR = {pin!r}").encode()


def replace(files, name, before, after):
    raw, mode = files[name]
    files[name] = once(raw.decode(), before, after).encode(), mode


def ledger(files, **fields):
    files["SOURCE.json"] = (json.dumps(fields, sort_keys=True, indent=2) + "\n").encode(), 0o444


def derive_provider(parent, pin, revision):
    root = Path(parent["path"]).parent
    version = int(root.name.removeprefix("issued-price-v"))
    target = root.with_name(f"issued-price-v{version + 1}")
    members = shared.package(parent)
    need("bridge169_cadence.py" in members and ADAPTER not in members, "different short repair price parent")
    original = {name: raw for name, (raw, _) in members.items() if name.endswith(".py")}
    files = {name: (raw.replace(bytes(root), bytes(target)) if name.endswith(".py") else raw, mode)
             for name, (raw, mode) in members.items() if name != "SHA256SUMS"}
    bridge = 'runpy.run_path(str(Path(__file__).with_name("bridge169_cadence.py")))'
    repair = f'runpy.run_path(str(Path(__file__).with_name("{ADAPTER}")))'
    marker = "'bridge169_cadence.py'}"
    replace(files, "capacity.py", marker, "'bridge169_cadence.py', 'repair169_cadence.py'}")
    marker = f'    whole = {bridge}["account"](whole)'
    replace(files, "capacity.py", marker, marker + f'\n    whole = {repair}["account"](whole)')
    marker = f'    auxiliaries.update({bridge}["physical"](auxiliaries))'
    replace(files, "physical170_price.py", marker, marker + f'\n    auxiliaries.update({repair}["physical"](auxiliaries))')
    marker = '        expected.add(bridge["unit"])'
    replace(files, "successor_price.py", marker, marker + f'''
    repair = {repair}["observe"]()
    if repair["phase"] in ("held", "replaying"):
        need(bridge["phase"] not in ("held", "replaying") and repair["unit"] not in expected,
             "multiple epoch 169 producers")
        expected.add(repair["unit"])''')
    marker = '    actual = {line.split()[0] for line in core.cmd('
    replace(files, "after_stop.py", marker, f'''    repair = {repair}["observe"]()
    if repair["phase"] in ("held", "replaying"):
        core.need(not bridge_units and repair["unit"] not in {{row["Id"] for row in native.values()}},
                  "multiple epoch 169 producers")
        bridge_units.add(repair["unit"])
''' + marker)
    marker = f'    fleet = {bridge}["prior_fleet"](fleet)'
    replace(files, "signed_tail169_peer.py", marker, marker + f'\n    fleet = {repair}["prior_fleet"](fleet)')
    files[ADAPTER] = runtime(pin), 0o444
    prepared = json.loads(files["SOURCE.json"][0])
    closed_serial.register(files, prepared)
    shared.propagate_member_hashes(original, files)
    prepared.update(revision=revision, prior_shared_price=parent, epoch169_short_repair_operator=pin)
    ledger(files, **prepared)
    return target, files


def transition(version, owner, old_ready, parent, *, retry=False):
    adapter, key = (RETRY_ADAPTER, RETRY_KEY) if retry else (ADAPTER, KEY)
    vacancy_key = key.removesuffix("_observer") + "_initial_vacancy"
    retained_retry = """
    old_repair = retained_repair.observe()
    need(old_repair["phase"] == "awaiting-terminal"
         and retained_repair.identity(old_repair) == retained_repair.identity(fleet[retained_repair.FIELD]),
         "different drained first short repair before retry enrollment")""" if retry else ""
    retained_import = f"import {ADAPTER.removesuffix('.py')} as retained_repair" if retry else ""
    return f'''"""Inherit the current cadence and register the exact short epoch 169 repair."""
from pathlib import Path

from evidence import bound, checked, need
from transition import clock
from sixteenth162_clock import inherit
import bridge169_cadence as bridge
import {adapter.removesuffix(".py")} as repair
{retained_import}
import transition_v{version} as prior

OWNER, READY, PACKAGE = {owner!r}, {old_ready!r}, {parent!r}
V{version}_SHA, V{version}_SEAL = OWNER["sha256"], PACKAGE["sha256"]
assembly, adopt167_169, publisher172 = prior.assembly, prior.adopt167_169, prior.publisher172


def native_assignments(fleet):
    active, closed = prior.native_assignments(repair.prior_fleet(fleet))
    row = repair.observe()
    unit = repair.UNIT
    need(unit not in active and unit not in closed, "duplicate short epoch 169 replay")
    if row["phase"] in ("held", "replaying"):
        sampled = fleet.get(repair.FIELD)
        need(sampled and repair.identity(sampled) == repair.identity(row),
             "short epoch 169 owner changed after observation")
        active[unit] = dict(unit=unit, iid=row["invocation"], pid=row["native_unit"]["MainPID"], intent=row["booking"])
    if row["phase"] == "closed":
        closed[unit] = checked(row["terminal"])["invocation"]
    return active, closed


def ready(api, head, seal):
    owner, previous, fleet = map(checked, (OWNER, READY, head))
    old, current = Path(PACKAGE["path"]).parent, api["CURRENT"].parent
    latest = max(old.parent.parent.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
                 key=lambda path: path.stat().st_mtime_ns)
    vacancy = repair.observe()
    retained = bridge.observe(){retained_retry}
    inventory = checked(fleet["authenticated_inventory"])
    epoch, = (item for item in inventory["entries"] if item["epoch"] == 169)
    need(head == bound(latest) and owner["ready"] == READY and previous["package"] == PACKAGE
         and owner["new"]["program"] == str(old / "status_cycle.py") and not owner["producer_mutations"]
         and fleet["all_active_status_reports_authenticated_readback"] and epoch["state"] == "missing"
         and vacancy["phase"] == "vacant" and retained["phase"] == "awaiting-terminal",
         "different writer, accepted fleet or short epoch 169 vacancy")
    config, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample, recovery = inherit(api, head, fleet, config, timer, clock)
    active, closed = native_assignments(fleet)
    copies = {{key: bound(current / Path(value["path"]).name) for key, value in previous.items()
              if key != "package" and isinstance(value, dict) and "path" in value
              and Path(value["path"]).parent == old}}
    return previous | copies | dict(package=seal, old_owner=OWNER, fleet=head, config=config, timer=timer,
        completed_sample=sample, sixteenth162_recovery_clock=recovery,
        {key}=bound(current / "{adapter}"), {vacancy_key}=vacancy,
        protected_private_assignments=active, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), protected_167_publisher=adopt167_169.current(fleet),
        protected_172_publisher=publisher172())


def validate(api, proposed, seal):
    current = ready(api, proposed["fleet"], seal)
    need(current == proposed or proposed["completed_sample"] is None and current["completed_sample"] is not None
         and dict(current, completed_sample=None) == proposed, "short epoch 169 owner or cadence changed")
'''


def derive_writer(owner, pin, revision):
    incumbent = read(owner)
    old_ready = read(incumbent["ready"])
    parent = old_ready["package"]
    root = Path(parent["path"]).parent
    version = int(re.fullmatch(r"FAILED166_CADENCE_V(\d+)_ACTIVE.json", Path(owner["path"]).name)[1])
    successor = version + 1
    target = root.with_name(f"tools-cold168-retry5-failed166-v{successor}-entry146")
    members = shared.package(parent)
    need(incumbent["new"]["program"] == str(root / "status_cycle.py") and not incumbent["producer_mutations"]
         and "bridge169_cadence.py" in members and ADAPTER not in members, "different short repair writer parent")
    files = {name: member for name, member in members.items() if name not in ("SHA256SUMS", "SOURCE.json")}
    raw, mode = files["status_cycle.py"]
    cycle = shared.lift(raw.decode(), version, successor)
    marker = "    import bridge169_cadence as bridge169"
    cycle = once(cycle, marker, marker + f"\nif FAILED166_VERSION >= {successor}:\n    import repair169_cadence as repair169")
    additions = (
        ("            native_owners = dict(native_owners, bridge169=bridge_owner)", '''        c.repair169 = repair169.observe()
        if repair_owner := repair169.census_owner(c.repair169):
            need(169 not in c.new_rows and not any(row.get("epoch") == 169 or row["unit"]["Id"] == repair169.UNIT
                 for row in native_owners.values()), "multiple epoch 169 producers")
            native_owners = dict(native_owners, repair169=repair_owner)'''),
        ("             'private epoch 169 bridge changed during observation')", '''        need(repair169.identity(c.repair169) == repair169.identity(repair169.observe()),
             "short epoch 169 owner changed during observation")'''),
        ("        cap[bridge169.FIELD] = c.bridge169", "        cap[repair169.FIELD] = c.repair169"),
        ("        bridge169.install(fleet, getattr(c, 'sampled_bridge169', c.bridge169))",
         "        repair169.install(fleet, getattr(c, 'sampled_repair169', c.repair169))"),
        ("        c.sampled_bridge169 = observed['capacity'][bridge169.FIELD]",
         "        c.sampled_repair169 = observed['capacity'].get(repair169.FIELD, c.repair169)"),
    )
    for marker, addition in additions:
        cycle = once(cycle, marker, marker + f"\n    if FAILED166_VERSION >= {successor}:\n" + addition)
    marker = "        elif epoch == 169 and FAILED166_VERSION >= 194 and bridge169_status.applies(c.sampled_bridge169, old):"
    cycle = once(cycle, marker,
                 f"        elif epoch == 169 and FAILED166_VERSION >= {successor} and c.sampled_repair169[\"phase\"] != \"vacant\":\n"
                 "            after,extra=repair169.forecast(c, c.repair169, c.sampled_repair169, old)\n" + marker)
    files["status_cycle.py"] = cycle.encode(), mode
    marker = '    from bridge169_cadence import prior_fleet as bridge_fleet\n    fleet = bridge_fleet(fleet)'
    replace(files, "signed_tail169_peer.py", marker, marker + '''
    from repair169_cadence import prior_fleet as repair_fleet
    fleet = repair_fleet(fleet)''')
    files[ADAPTER] = runtime(pin), 0o444
    files[f"transition_v{successor}.py"] = transition(version, owner, incumbent["ready"], parent).encode(), 0o444
    raw, mode = members[f"cutover{version}.py"]
    cutover = re.sub(rf"(cutover|[vV])({version - 1}|{version})(?!\d)",
                     lambda match: match[1] + str(int(match[2]) + 1), raw.decode())
    predecessor = read(old_ready["old_owner"])
    cutover = once(cutover, read(predecessor["ready"])["package"]["sha256"], parent["sha256"])
    cutover = once(cutover, old_ready["old_owner"]["sha256"], owner["sha256"])
    cutover = require_live_incumbent(cutover, old_ready)
    marker = "    import bridge169_cadence as bridge_route"
    cutover = once(cutover, marker, marker + "\n    import repair169_cadence as repair_route")
    marker = "        bridge169=bridge_route.identity(bridge_route.observe()),"
    cutover = once(cutover, marker, marker + "\n        repair169=repair_route.identity(repair_route.observe()),")
    files[f"cutover{successor}.py"] = cutover.encode(), mode
    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        raw, mode = files[name]
        marker = repr(root.name) + ")"
        need(marker.encode() in raw, "missing writer allowlist predecessor in " + name)
        files[name] = raw.replace(marker.encode(), (repr(root.name) + ", " + repr(target.name) + ")").encode()), mode
    ledger(files, source_commit=revision, preceding_writer=owner, preceding_package=parent,
           epoch169_short_repair_operator=pin)
    return target, files


def retry_runtime(pin):
    need(pin == RETRY_PIN and shared.stable(pin["path"], pin["sha256"], executable=True)[0] == pin,
         "different sealed epoch 169 retry admission")
    source = (HERE / ADAPTER).read_text()
    source = once(source, "OPERATOR = None", f"OPERATOR = {pin!r}")
    source = once(source, 'FIELD = "current_private169_short_repair"',
                  'FIELD = "current_private169_short_repair_retry"')
    return once(source, 'UNIT = "horizon-qualify-169-repair-73231504-20261203-v1.service"',
                f"UNIT = {RETRY_UNIT!r}").encode()


def derive_retry_provider(parent, pin, revision):
    root = Path(parent["path"]).parent
    version = int(root.name.removeprefix("issued-price-v"))
    target = root.with_name(f"issued-price-v{version + 1}")
    members = shared.package(parent)
    need(ADAPTER in members and RETRY_ADAPTER not in members, "different short repair retry price parent")
    original = {name: raw for name, (raw, _) in members.items() if name.endswith(".py")}
    files = {name: (raw.replace(bytes(root), bytes(target)) if name.endswith(".py") else raw, mode)
             for name, (raw, mode) in members.items() if name != "SHA256SUMS"}
    retained = f'runpy.run_path(str(Path(__file__).with_name("{ADAPTER}")))'
    retry = f'runpy.run_path(str(Path(__file__).with_name("{RETRY_ADAPTER}")))'
    marker = f"'{ADAPTER}'}}"
    replace(files, "capacity.py", marker, f"'{ADAPTER}', '{RETRY_ADAPTER}'}}")
    marker = f'    whole = {retained}["account"](whole)'
    replace(files, "capacity.py", marker, marker + f'\n    whole = {retry}["account"](whole)')
    marker = f'    auxiliaries.update({retained}["physical"](auxiliaries))'
    replace(files, "physical170_price.py", marker, marker + f'\n    auxiliaries.update({retry}["physical"](auxiliaries))')
    marker = '        expected.add(repair["unit"])'
    replace(files, "successor_price.py", marker, marker + f'''
    retry = {retry}["observe"]()
    if retry["phase"] in ("held", "replaying"):
        need(repair["phase"] == "awaiting-terminal"
             and bridge["phase"] == "awaiting-terminal" and retry["unit"] not in expected,
             "short epoch 169 retry overlaps a previous owner")
        expected.add(retry["unit"])''')
    marker = '        bridge_units.add(repair["unit"])'
    replace(files, "after_stop.py", marker, marker + f'''
    retry = {retry}["observe"]()
    if retry["phase"] in ("held", "replaying"):
        core.need(not bridge_units and repair["phase"] == "awaiting-terminal"
                  and bridge["phase"] == "awaiting-terminal"
                  and retry["unit"] not in {{row["Id"] for row in native.values()}},
                  "short epoch 169 retry overlaps a previous owner")
        bridge_units.add(retry["unit"])''')
    marker = f'    fleet = {retained}["prior_fleet"](fleet)'
    replace(files, "signed_tail169_peer.py", marker, marker + f'\n    fleet = {retry}["prior_fleet"](fleet)')
    files[RETRY_ADAPTER] = retry_runtime(pin), 0o444
    shared.propagate_member_hashes(original, files)
    metadata = json.loads(files["SOURCE.json"][0])
    metadata.update(revision=revision, prior_shared_price=parent, epoch169_short_repair_retry_operator=pin)
    ledger(files, **metadata)
    return target, files


def derive_retry_writer(owner, pin, revision):
    incumbent = read(owner)
    old_ready = read(incumbent["ready"])
    parent = old_ready["package"]
    root = Path(parent["path"]).parent
    version = int(re.fullmatch(r"FAILED166_CADENCE_V(\d+)_ACTIVE.json", Path(owner["path"]).name)[1])
    successor = version + 1
    target = root.with_name(f"tools-cold168-retry5-failed166-v{successor}-entry146")
    members = shared.package(parent)
    need(incumbent["new"]["program"] == str(root / "status_cycle.py") and not incumbent["producer_mutations"]
         and ADAPTER in members and RETRY_ADAPTER not in members and KEY in old_ready,
         "different short repair retry writer parent")
    files = {name: item for name, item in members.items() if name not in ("SHA256SUMS", "SOURCE.json")}
    raw, mode = files["status_cycle.py"]
    cycle = shared.lift(raw.decode(), version, successor)
    marker = "    import repair169_cadence as repair169"
    cycle = once(cycle, marker, marker + f"\nif FAILED166_VERSION >= {successor}:\n    import repair169_retry_cadence as retry169")
    additions = (
        ("             'private assembly overlaps the signed final replay')", '''        c.retry169 = retry169.observe()
        if retry_owner := retry169.census_owner(c.retry169):
            need(169 not in c.new_rows and c.repair169["phase"] == c.bridge169["phase"] == "awaiting-terminal"
                 and not any(row.get("epoch") == 169 or row["unit"]["Id"] == retry169.UNIT
                             for row in native_owners.values()), "multiple epoch 169 producers")
            native_owners = dict(native_owners, retry169=retry_owner)'''),
        ('             "short epoch 169 owner changed during observation")', '''        need(retry169.identity(c.retry169) == retry169.identity(retry169.observe()),
             "short epoch 169 retry owner changed during observation")'''),
        ("        cap[repair169.FIELD] = c.repair169", "        cap[retry169.FIELD] = c.retry169"),
        ("        repair169.install(fleet, getattr(c, 'sampled_repair169', c.repair169))",
         """        fleet.pop(retry169.FIELD, None)
        retry169.install(fleet, getattr(c, 'sampled_retry169', c.retry169))"""),
        ("        c.sampled_repair169 = observed['capacity'].get(repair169.FIELD, c.repair169)",
         "        c.sampled_retry169 = observed['capacity'].get(retry169.FIELD, c.retry169)"),
    )
    for marker, addition in additions:
        cycle = once(cycle, marker, marker + f"\n    if FAILED166_VERSION >= {successor}:\n" + addition)
    marker = '        elif epoch == 169 and FAILED166_VERSION >= 217 and c.sampled_repair169["phase"] != "vacant":'
    cycle = once(cycle, marker,
                 f'        elif epoch == 169 and FAILED166_VERSION >= {successor} and c.sampled_retry169["phase"] != "vacant":\n'
                 '            after,extra=retry169.forecast(c, c.retry169, c.sampled_retry169, old)\n' + marker)
    files["status_cycle.py"] = cycle.encode(), mode
    marker = "    from repair169_cadence import prior_fleet as repair_fleet\n    fleet = repair_fleet(fleet)"
    replace(files, "signed_tail169_peer.py", marker, marker + """
    from repair169_retry_cadence import prior_fleet as retry_fleet
    fleet = retry_fleet(fleet)""")
    files[RETRY_ADAPTER] = retry_runtime(pin), 0o444
    files[f"transition_v{successor}.py"] = transition(version, owner, incumbent["ready"], parent, retry=True).encode(), 0o444
    raw, mode = members[f"cutover{version}.py"]
    cutover = re.sub(rf"(cutover|[vV])({version - 1}|{version})(?!\d)",
                     lambda match: match[1] + str(int(match[2]) + 1), raw.decode())
    predecessor = read(old_ready["old_owner"])
    cutover = once(cutover, read(predecessor["ready"])["package"]["sha256"], parent["sha256"])
    cutover = once(cutover, old_ready["old_owner"]["sha256"], owner["sha256"])
    cutover = require_live_incumbent(cutover, old_ready)
    marker = "    import repair169_cadence as repair_route"
    cutover = once(cutover, marker, marker + "\n    import repair169_retry_cadence as retry_route")
    marker = "        repair169=repair_route.identity(repair_route.observe()),"
    cutover = once(cutover, marker, marker + "\n        retry169=retry_route.identity(retry_route.observe()),")
    files[f"cutover{successor}.py"] = cutover.encode(), mode
    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        raw, mode = files[name]
        marker = repr(root.name) + ")"
        need(marker.encode() in raw, "missing writer allowlist predecessor in " + name)
        files[name] = raw.replace(marker.encode(), (repr(root.name) + ", " + repr(target.name) + ")").encode()), mode
    ledger(files, source_commit=revision, preceding_writer=owner, preceding_package=parent,
           epoch169_short_repair_retry_operator=pin)
    return target, files
