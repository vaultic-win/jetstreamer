"""Enroll the native fourth 143 retry while carrying forward the accepted replay roster."""
import ast
import json
from pathlib import Path
import re

from fourth143_operator import once
from fourth143_retry_packages import encode, mode_of
import fourth143_v3 as route
from following_prepare import need, read
from stage_next_hourly170_cadence import lift


def price_members(files, parent, destination, deployed, revision):
    result = {name: (raw.replace(bytes(parent), bytes(destination)) if name.endswith(".py") else raw, mode)
              for name, (raw, mode) in files.items() if name != "SHA256SUMS"}
    name = "fourth143_account.py"
    body = route.native_names(result[name][0].decode())
    body = once(body, 'ATTEMPT = BASE / "retry-v2"', 'ATTEMPT = BASE / "retry-v3"\nV2_DRAIN = ' + repr(route.V2_DRAIN))
    line, = [line for line in body.splitlines() if line.startswith("CONTRACT = ")]
    body = once(body, line, "CONTRACT = " + repr(deployed["contract"]))
    body = once(body, '    current = guarded_owner(manager(UNIT), ATTEMPT)', '''    rejected = read(V2_DRAIN)
    need(rejected["cgroup_drained"] and rejected["permit_absent"] and rejected["output_absent"]
         and not rejected["resource_credit_bytes"] and not (BASE / "retry-v2/barrier/allow").exists(),
         "unverified prior native guard refusal")
    current = guarded_owner(manager(UNIT), ATTEMPT)''')
    body = once(body, 'and booking["unreleased_predecessor"] == DRAIN,',
                '''and booking["unreleased_predecessor"] == DRAIN
             and booking["unreleased_guard_scope_failure"] == V2_DRAIN,''')
    line, = [line for line in body.splitlines() if 'need(ready["fourth_hourly143_retry_operator"]' in line]
    body = once(body, line, '        need(ready["fourth_hourly143_v3_operator"] == ' + repr(deployed["operator"])
                + '\n             and ready["fourth_hourly143_v3_contract"] == CONTRACT'
                + '\n             and ready["fourth_hourly143_v3_drain"] == V2_DRAIN')
    guard = Path(deployed["operator"]["path"]).with_name("fourth143_guard.py")
    changes = {name: body, "fourth143_guard.py": guard.read_text()}
    for label, text in changes.items():
        ast.parse(text, filename=label)
        result[label] = (text.encode(), mode_of(files, label))
    origin = json.loads(result["SOURCE.json"][0])
    origin["fourth_hourly143_v3"] = dict(source=revision, contract=deployed["contract"], operator=deployed["operator"],
                                         native=deployed["native"], drain=route.V2_DRAIN)
    result["SOURCE.json"] = (encode(origin), mode_of(files, "SOURCE.json"))
    return result


def observer(text, deployed):
    body = once(text, "from copy import copy", "from copy import copy\nfrom pathlib import Path")
    body = once(body, 'PROFILE.guard_directory = telemetry.RECEIPTS', f'''PROFILE.guard_directory = FIRST_PROFILE.guard_directory
RETRY_PROFILE = copy(PROFILE)
RETRY_PROFILE.base = Path({str(route.ATTEMPT)!r})
RETRY_PROFILE.unit = {route.UNIT!r}
RETRY_PROFILE.guard_timer = {route.GUARD + ".timer"!r}
RETRY_PROFILE.cgroup = "/system.slice/" + RETRY_PROFILE.unit
RETRY_PROFILE.contract = {deployed["contract"]!r}
RETRY_PROFILE.gate = Path({str(route.ATTEMPT / "tools-v1/hold-143")!r})
RETRY_PROFILE.guard_directory = telemetry.RECEIPTS
V2_DRAIN = {route.V2_DRAIN!r}


def profile_for(row):
    return RETRY_PROFILE if row and row["actor"]["unit"] == RETRY_PROFILE.unit else FIRST_PROFILE
''')
    body = once(body, '    if (PROFILE.base / "HELD_OWNER.json").exists():',
                '    if (RETRY_PROFILE.base / "HELD_OWNER.json").exists():')
    body = once(body, '        row = observe(context, PROFILE)', '        row = observe(context, RETRY_PROFILE)')
    body = once(body, '''        need(row and checked(row["actor"]["booking"])["unreleased_predecessor"] == DRAIN,
             "fourth 143 retry lacks the native predecessor")''', '''
        booking = checked(row["actor"]["booking"])
        need(booking["unreleased_predecessor"] == DRAIN and booking["unreleased_guard_scope_failure"] == V2_DRAIN
             and row["actor"]["producer_invocation_id"] not in (closure["invocation"], checked(V2_DRAIN)["invocation"]),
             "fourth 143 retry lacks the native predecessors")'''.lstrip("\n"))
    body = once(body, '    if row is not None:\n        contract = checked(PROFILE.contract)',
                '    if row is not None:\n        contract = checked(profile_for(row).contract)')
    body = once(body, '''    contract = checked(PROFILE.contract)
    need(actor["contract"] == PROFILE.contract and actor["closure"] == contract["prefix_acceptance"]
         and actor["unit"] == PROFILE.unit''', '''    profile = RETRY_PROFILE if actor["unit"] == RETRY_PROFILE.unit else FIRST_PROFILE
    contract = checked(profile.contract)
    need(actor["contract"] == profile.contract and actor["closure"] == contract["prefix_acceptance"]
         and actor["unit"] == profile.unit''')
    body = once(body, '    if row["actor"]["contract"] != PROFILE.contract:',
                '    profile = profile_for(row)\n    if row["actor"]["contract"] != profile.contract:')
    body = once(body, "second.forecast(context, row, state, PROFILE)", "second.forecast(context, row, state, profile)")
    return once(body, """    need(row['actor']['contract']==PROFILE.contract and checked(row['held_owner'])==row['actor']
         and row['unit']['Id']==PROFILE.unit and row['actor']['unit']==PROFILE.unit,""",
                """    profile = profile_for(row)
    need(row['actor']['contract']==profile.contract and checked(row['held_owner'])==row['actor']
         and row['unit']['Id']==profile.unit and row['actor']['unit']==profile.unit,""")


def transition(before, owner, package, ready, deployed):
    after = before + 1
    return f'''"""Keep the existing fleet census and enroll the successor epoch 143 native unit."""
from pathlib import Path
from evidence import BASE, bound, checked, need
from transition import clock
import transition_v{before} as prior
import fourth_hourly143 as route

V{before}_OWNER = {owner!r}
V{before}_PACKAGE = {package!r}
V{before}_SHA = V{before}_OWNER["sha256"]
V{before}_SEAL = V{before}_PACKAGE["sha256"]
PREDECESSOR_READY = {ready!r}
CONTRACT = {deployed["contract"]!r}
OPERATOR = {deployed["operator"]!r}
V2_DRAIN = {route.V2_DRAIN!r}
assembly = prior.assembly


def native_assignments(fleet):
    row = fleet.get(route.PROFILE.field)
    if not row or route.profile_for(row) is not route.RETRY_PROFILE:
        return prior.native_assignments(fleet)
    protected, closed = prior.native_assignments(route.legacy_fleet(fleet))
    profile = route.RETRY_PROFILE
    actor = checked(row["held_owner"])
    route.recheck(row, profile)
    unit = profile.unit
    iid = actor["producer_invocation_id"]
    need(unit not in protected and unit not in closed and actor == row["actor"]
         and actor["unit"] == unit and actor["contract"] == CONTRACT
         and checked(actor["booking"])["unreleased_guard_scope_failure"] == V2_DRAIN,
         "unknown fourth 143 retry owner")
    if row["phase"] == "terminal":
        need(row["native_terminal"]["invocation_id"] == iid, "foreign fourth 143 retry terminal")
        closed[unit] = iid
    else:
        need(row["unit"]["InvocationID"] == iid and row["guard"] and route.active(row),
             "foreign fourth 143 retry guard")
        protected[unit] = dict(unit=unit, iid=iid, pid=row["unit"]["MainPID"], intent=row["held_owner"])
    return protected, closed


def ready(api, head, seal):
    latest = max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda p: p.stat().st_mtime_ns)
    owner = checked(V{before}_OWNER)
    previous = checked(owner["ready"])
    old = Path(V{before}_PACKAGE["path"]).parent
    current = api["CURRENT"].parent
    need(head == bound(latest) and owner["ready"] == PREDECESSOR_READY
         and owner["new"]["program"] == str(old / "status_cycle.py")
         and previous["package"] == V{before}_PACKAGE and previous["sixth162_interface"],
         "different fourth 143 retry parent")
    contract = checked(CONTRACT)
    rejected = checked(V2_DRAIN)
    old_failure = checked(route.DRAIN)
    fleet = checked(head)
    live, closed = native_assignments(fleet)
    need(contract["operator"] == OPERATOR and contract["unit"] == route.RETRY_PROFILE.unit
         and contract["unreleased_guard_scope_failure"] == V2_DRAIN
         and previous["fourth_hourly143_prefix"] == contract["prefix_acceptance"]
         and rejected["cgroup_drained"] and rejected["permit_absent"] and rejected["output_absent"]
         and not rejected["resource_credit_bytes"] and closed.get(route.FIRST_PROFILE.unit) == old_failure["invocation"]
         and route.RETRY_PROFILE.unit not in live and route.RETRY_PROFILE.unit not in closed
         and not (route.RETRY_PROFILE.base / "HELD_OWNER.json").exists(),
         "fourth 143 predecessor still owns the interval")
    cfg, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample = clock(api, fleet, api["sealed"](cfg), timer, cfg)
    refs = {{key: bound(current / Path(value["path"]).name) for key, value in previous.items()
            if key != "package" and isinstance(value, dict) and "path" in value and Path(value["path"]).parent == old}}
    return previous | refs | dict(package=seal, old_owner=V{before}_OWNER, fleet=head, config=cfg, timer=timer,
        completed_sample=sample, protected_private_assignments=live, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), fourth_hourly143_v3_contract=CONTRACT,
        fourth_hourly143_v3_operator=OPERATOR, fourth_hourly143_v3_drain=V2_DRAIN)


def validate(api, proposed, seal):
    expected = ready(api, proposed["fleet"], seal)
    need(expected == proposed or proposed["completed_sample"] is None and expected["completed_sample"] is not None
         and dict(expected, completed_sample=None) == proposed, "V{after} guard or cadence changed")
'''


def cutover_script(files, owner, prior_ready, before, audit):
    after = before + 1
    package = prior_ready["package"]
    old = Path(package["path"]).parent
    dest = old.with_name(f"tools-cold168-retry5-failed166-v{after}-entry146")
    cut = files[f"cutover{before}.py"][0].decode()
    cut = re.sub(r"(cutover|[vV])(" + str(before - 1) + "|" + str(before) + ")",
                 lambda m: m[1] + str(int(m[2]) + 1), cut)
    for label, path in (("OLD", old), ("NEW", dest)):
        cut, count = re.subn("^" + label + r" = BASE / [^\n]+", label + " = BASE / " + repr(path.name), cut, flags=re.M)
        need(count == 1, "unknown " + label + " writer location")
    seal = next(line for line in cut.splitlines() if line.startswith("ORIGINAL_SEAL = "))
    cut = once(cut, seal, "ORIGINAL_SEAL = " + repr(package["sha256"]))
    cut = once(cut, prior_ready["old_owner"]["sha256"], owner["sha256"])
    line = next(line for line in cut.splitlines() if line.startswith("AUDIT_PROVIDER = "))
    cut = once(cut, line, "AUDIT_PROVIDER = " + repr(audit))
    return old, dest, cut


def writer_members(files, owner, active, prior_ready, before, audit, deployed):
    need(active["ready"]["path"].endswith(f"V{before}_READY.json"), "different fourth 143 writer lineage")
    after = before + 1
    old, dest, cut = cutover_script(files, owner, prior_ready, before, audit)
    hourly = once(files["hourly_population.py"][0].decode(),
                  "    rows.append((fourth.PROFILE,fourth.census(context,rows[-1][1])))",
                  "    fourth_row = fourth.census(context, rows[-1][1])\n    rows.append((fourth.profile_for(fourth_row), fourth_row))")
    guard = Path(deployed["operator"]["path"]).with_name("fourth143_guard.py")
    changes = {
        "status_cycle.py": lift(files["status_cycle.py"][0].decode(), before, after),
        f"transition_v{after}.py": transition(before, owner, prior_ready["package"], active["ready"], deployed),
        f"cutover{after}.py": cut,
        "fourth_hourly143.py": observer(files["fourth_hourly143.py"][0].decode(), deployed),
        "fourth143_guard.py": guard.read_text(),
        "hourly_population.py": hourly,
    }
    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        text = files[name][0].decode()
        anchor = repr(old.name) + ")"
        need(anchor in text, "missing accepted parent in " + name)
        changes[name] = text.replace(anchor, repr(old.name) + ", " + repr(dest.name) + ")")
    result = {name: contents for name, contents in files.items() if name != "SHA256SUMS"}
    for name, text in changes.items():
        ast.parse(text, filename=name)
        result[name] = (text.encode(), mode_of(files, name))
    return dest, result
