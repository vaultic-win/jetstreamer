"""Derive isolated 166 provider/writer sources and read the current native fit."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from capture_enrollment_runtime import (
    ACCOUNT, GUARD_RAM, INTENT, MIN_FLOOR, PRODUCER_RAM, RUN, RUNTIME, UNIT,
    amounts, check_population, document, generation, latest_fleet, native, need, observe, read, selected, stable,
)

sys.path[:0] = [str(HERE.parent / "horizon_epoch147_bounded_entry"),
                str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]
from registration_provider import once, package, propagate_member_hashes
from stage_next_hourly170_cadence import lift
from mixed_assembly170_enrollment import cpu_headroom, native_limits


ADAPTER = "capture_enrollment_runtime.py"
PRICE_ROOT = RUNTIME / "epoch162-first-hourly-completion-20261127-v2"
WRITER_ROOT = RUNTIME / "survivor172-cadence-20261122-v1"
WRITER_UNIT = "horizon-archive-status-cadence-after172-20261120-v1.service"



def latest(directory, pattern, member=None):
    _, path = max((int(m[1]), p) for p in directory.iterdir()
                  if (m := re.fullmatch(pattern, p.name)) and (p / member if member else p).is_file())
    return stable(path / member if member else path)[0]


def parents():
    import capture_enrollment_runtime as route

    provider = latest(PRICE_ROOT, r"issued-price-v([1-9][0-9]*)", "deployment-seal-receipt.json")
    owner = latest(WRITER_ROOT, r"FAILED166_CADENCE_V([1-9][0-9]*)_ACTIVE.json")
    active = read(owner)
    ready = read(active["ready"])
    seal = ready["package"]
    program = selected(seal, "status_cycle.py")
    actor = active["new"]
    shown = route.manager(WRITER_UNIT)
    pid = actor["pid"]
    proc = Path("/proc") / str(pid)
    fd = actor["lock"]
    inode = (proc / "fd" / str(fd["fd"])).stat()
    ticks = int((proc / "stat").read_text().rsplit(")", 1)[1].split()[19])
    fdinfo = (proc / "fdinfo" / str(fd["fd"])).read_text().splitlines()
    need(read(provider)["destination"] == str(Path(provider["path"]).parent)
         and not active["producer_mutations"] and actor["unit"] == WRITER_UNIT
         and actor["program"] == program["path"]
         and route.active_id(shown) and shown["MainPID"] == str(pid)
         and shown["InvocationID"] == actor["invocation_id"]
         and program["path"].encode() in (proc / "cmdline").read_bytes().split(b"\0")
         and (inode.st_dev, inode.st_ino, ticks) == (fd["device"], fd["inode"], actor["start_ticks"])
         and any(line.startswith("lock:") and "FLOCK" in line and "WRITE" in line for line in fdinfo)
         and shown == route.manager(WRITER_UNIT), "different sole active cadence owner or consumer lock")
    return provider, owner



def active_capture_pair():
    import capture_enrollment_runtime as route

    enrolled, _ = stable(route.STATE / "capture-enrollment-v2/ACTIVE_CHECKED.json")
    activation = read(enrolled)
    provider, writer = parents()
    setup = read(selected(provider, "SOURCE.json"))
    if writer != activation["active"]:
        ready = read(read(writer)["ready"])
        old_package = read(read(activation["active"])["ready"])["package"]
        new_adapter = selected(ready["package"], ADAPTER)
        prior_owner = ready["old_owner"]
        if prior_owner != activation["active"]:
            paired = read(stable(route.STATE / "P184_V192_ACTIVE_CHECKED.json")[0])
            paired_provider = (paired["provider"] == provider
                               or (setup.get("bridge169_physical_pricing_parent") == paired["provider"]
                                   and setup.get("bridge169_physical_pricing_revision")))
            need(paired_provider and paired["writer"] == prior_owner and ready.get("expired146_recovery"),
                 "different recovery of the paired capture writer")
            prior_owner = read(read(prior_owner)["ready"])["old_owner"]
        need(prior_owner == activation["active"] and setup.get("capture166_guard_lease_revision")
             and ready["epoch166_capture_observer"] == new_adapter
             and selected(provider, ADAPTER)["sha256"] == new_adapter["sha256"]
             and selected(old_package, ADAPTER)["sha256"] != new_adapter["sha256"],
             "capture writer changed outside its paired guard update")
    if provider != activation["provider"]:
        receipt = setup.get("retired170_guard")
        need(setup.get("retired170_prior_provider") == activation["provider"]
             and receipt and receipt["path"] == str(route.STATE / "RETIRED_ORPHAN_170_GUARD.json")
             and read(receipt)["producer_invocation"] == "c3ab30cfeb05428bb8f5c48a5a44822c",
             "capture capacity provider changed outside its guard retirement")
    return provider, writer


def adapter(operator):
    return once((HERE / ADAPTER).read_text(), "OPERATOR = None", "OPERATOR = " + repr(operator)).encode()


def derive_provider(parent, operator, revision):
    root = Path(parent["path"]).parent
    version = int(root.name.removeprefix("issued-price-v"))
    destination = root.with_name(f"issued-price-v{version + 1}")
    files = package(parent)
    need(ADAPTER not in files, "capture is already in the sealed provider")
    original = {name: raw for name, (raw, _) in files.items() if name.endswith(".py")}
    out = {name: (raw.replace(bytes(root), bytes(destination)) if name.endswith(".py") else raw, mode)
           for name, (raw, mode) in files.items() if name != "SHA256SUMS"}
    loader = f'runpy.run_path(str(Path(__file__).with_name("{ADAPTER}")))'

    def replace(name, old, new):
        raw, mode = out[name]
        out[name] = once(raw.decode(), old, new).encode(), mode

    marker = "'assembly_reservation.py', 'mixed_assembly170_cadence.py'}"
    replace("capacity.py", marker, marker[:-1] + ", " + repr(ADAPTER) + "}")
    marker = "    reservation = runpy.run_path(str(STOPPED.parent / 'third143_account.py'))"
    replace("capacity.py", marker, f'    capture_before = {loader}["observe"]()\n' + marker)
    marker = '    return runpy.run_path(str(Path(__file__).with_name("mixed_assembly170_cadence.py")))["account"](whole)'
    replace("capacity.py", marker, "    whole = " + marker.removeprefix("    return ")
            + f'\n    return {loader}["account"](whole, capture_before)')
    marker = "    native_minimum = inventory['minimum']"
    replace("physical170_price.py", marker, f'    {loader}["physical"](auxiliaries, lanes)\n' + marker)
    marker = '    need(units == expected, "replay owner changed: "+repr(units ^ expected))'
    replace("successor_price.py", marker, f'''    capture = {loader}
    capture_owner = capture["observe"]()
    if capture["live"](capture_owner):
        need(capture_owner["unit"]["Id"] not in expected, "duplicate capture producer")
        expected.add(capture_owner["unit"]["Id"])
''' + marker)
    marker = "    actual = {line.split()[0] for line in core.cmd("
    replace("after_stop.py", marker, f'''    capture = {loader}
    capture_owner = capture["observe"]()
    capture_units = {{capture_owner["unit"]["Id"]}} if capture["live"](capture_owner) else set()
''' + marker)
    marker = "    core.need(actual == {v['Id'] for v in native.values()}, 'survivors differ from native replay owners')"
    replace("after_stop.py", marker, '''    core.need(not capture_units.intersection(v['Id'] for v in native.values())
              and actual == capture_units | {v['Id'] for v in native.values()},
              'survivors differ from native replay owners')''')
    out[ADAPTER] = adapter(operator), 0o444
    propagate_member_hashes(original, out)
    ledger = json.loads(out["SOURCE.json"][0])
    ledger.update(revision=revision, prior_shared_price=parent, epoch166_capture_operator=operator)
    out["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    return destination, out


def derive_writer(owner, operator, revision):
    old = read(owner)
    inherited = read(old["ready"])
    parent = inherited["package"]
    root = Path(parent["path"]).parent
    version = int(re.fullmatch(r"FAILED166_CADENCE_V(\d+)_ACTIVE.json", Path(owner["path"]).name)[1])
    successor = version + 1
    files = package(parent)
    need(old["new"]["program"] == str(root / "status_cycle.py") and not old["producer_mutations"]
         and ADAPTER not in files, "different sealed cadence predecessor")
    destination = root.with_name(f"tools-cold168-retry5-failed166-v{successor}-entry146")
    out = {name: member for name, member in files.items() if name not in ("SHA256SUMS", "SOURCE.json")}
    source = lift(files["status_cycle.py"][0].decode(), version, successor)
    condition = f"    if FAILED166_VERSION >= {successor}:\n"
    import_adapter = f"if FAILED166_VERSION >= {successor}:\n    import capture_enrollment_runtime as capture166\n\n\n"
    source = once(source, "def now():", import_adapter + "def now():")
    point = "    if getattr(cold_workers, 'cold168', None):\n        cold_workers.cold168.census"
    source = once(source, point, condition +
                  "        c.capture166 = capture166.observe(head)\n"
                  "        if capture166.live(c.capture166):\n"
                  "            need(166 not in c.new_rows and not any(row['unit']['Id'] == capture166.UNIT for row in native_owners.values()),\n"
                  "                 'duplicate private epoch 166 capture')\n"
                  "            native_owners = dict(native_owners, capture166=c.capture166)\n" + point)
    for point, extra in (
        ("        final170.recheck(c.signed_tail170)\n", condition +
         "        need(capture166.identity(c.capture166) == capture166.identity(capture166.observe(c.fleet_ref)),\n"
         "             'private epoch 166 capture changed during observation')\n"),
        ("        cap[final170.FIELD] = c.signed_tail170\n", condition +
         "        cap[capture166.FIELD] = c.capture166\n"),
        ("        final170.install(fleet,c.signed_tail170)\n", condition +
         "        capture166.install(fleet, c.capture166)\n"),
    ):
        source = once(source, point, point + extra)
    out["status_cycle.py"] = source.encode(), files["status_cycle.py"][1]
    transition = f'''"""Transfer the existing clock with the exact private epoch 166 observer."""
from pathlib import Path
from evidence import bound, checked, need
from transition import clock
from sixteenth162_clock import inherit
import transition_v{version} as prior
import capture_enrollment_runtime as capture

OWNER = {owner!r}
PACKAGE = {parent!r}
READY = {old["ready"]!r}
V{version}_SHA = OWNER["sha256"]
V{version}_SEAL = PACKAGE["sha256"]
assembly, adopt167_169, publisher172 = prior.assembly, prior.adopt167_169, prior.publisher172


def native_assignments(fleet):
    active, closed = prior.native_assignments(fleet)
    row = capture.observe()
    unit = capture.UNIT
    need(unit not in active and unit not in closed, "duplicate capture assignment during turnover")
    if capture.live(row):
        previous = fleet.get(capture.FIELD)
        need(previous and capture.identity(previous) == capture.identity(row),
             "capture changed since the accepted cadence")
        actor = row["actor"]
        active[unit] = dict(unit=unit, iid=actor["invocation_id"],
                            pid=row["unit"]["MainPID"], intent=actor["start_intent"])
    if row["phase"] == "drained":
        closed[unit] = row["actor"]["invocation_id"]
    return active, closed


def ready(api, head, seal):
    owner, inherited, fleet = map(checked, (OWNER, READY, head))
    old, current = Path(PACKAGE["path"]).parent, api["CURRENT"].parent
    vacant = capture.observe(head)
    need(head == capture.latest_fleet() and owner["ready"] == READY and inherited["package"] == PACKAGE
         and owner["new"]["program"] == str(old / "status_cycle.py") and not owner["producer_mutations"]
         and vacant["phase"] == "vacant", "different incumbent writer, fleet or capture vacancy")
    inventory = checked(fleet["authenticated_inventory"])
    row, = [item for item in inventory["entries"] if item["epoch"] == 166]
    need(fleet["all_active_status_reports_authenticated_readback"] and row["state"] == "missing",
         "epoch 166 no longer has authenticated missing inventory")
    active, closed = native_assignments(fleet)
    config, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample, recovery = inherit(api, head, fleet, config, timer, clock)
    copies = {{key: bound(current / Path(value["path"]).name) for key, value in inherited.items()
              if key != "package" and isinstance(value, dict) and "path" in value
              and Path(value["path"]).parent == old}}
    return inherited | copies | dict(package=seal, old_owner=OWNER, fleet=head, config=config, timer=timer,
        completed_sample=sample, sixteenth162_recovery_clock=recovery,
        epoch166_capture_observer=bound(current / "{ADAPTER}"), epoch166_capture_initial_vacancy=vacant,
        protected_private_assignments=active, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), protected_167_publisher=adopt167_169.current(fleet),
        protected_172_publisher=publisher172())


def validate(api, proposed, seal):
    fresh = ready(api, proposed["fleet"], seal)
    need(fresh == proposed or proposed["completed_sample"] is None and fresh["completed_sample"] is not None
         and dict(fresh, completed_sample=None) == proposed, "capture writer clock or owner changed")
'''
    out[f"transition_v{successor}.py"] = transition.encode(), 0o444
    out[ADAPTER] = adapter(operator), 0o444
    cutover = files[f"cutover{version}.py"][0].decode()
    cutover = re.sub(rf"(cutover|[vV])({version-1}|{version})(?!\d)",
                    lambda m: m[1] + str(int(m[2]) + 1), cutover)
    former = read(inherited["old_owner"])
    cutover = once(cutover, read(former["ready"])["package"]["sha256"], parent["sha256"])
    cutover = once(cutover, inherited["old_owner"]["sha256"], owner["sha256"])
    point = "    still_old = old_process(old)\n"
    cutover = once(cutover, point, point + '    need(still_old, "use the current stopped-writer recovery before capture cutover")\n')
    point = f"    import transition_v{successor}\n"
    cutover = once(cutover, point, point + "    import capture_enrollment_runtime as capture166\n")
    point = f"        publication172=transition_v{successor}.publisher172(),"
    cutover = once(cutover, point, "        capture166=capture166.identity(capture166.observe()),\n" + point)
    out[f"cutover{successor}.py"] = cutover.encode(), files[f"cutover{version}.py"][1]
    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        raw, mode = out[name]
        last = repr(root.name) + ")"
        need(last in raw.decode(), "missing exact prior writer lineage in " + name)
        out[name] = raw.replace(last.encode(), (repr(root.name) + ", " + repr(destination.name) + ")").encode()), mode
    ledger = dict(source_commit=revision, preceding_writer=owner, preceding_package=parent, epoch166_capture_operator=operator)
    out["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    return destination, out


def stage(deriver, scratch, operator, revision):
    pair = parents()
    predecessor = pair[0] if deriver is derive_provider else pair[1]
    destination, files = deriver(predecessor, operator, revision)
    return stage_files(pair, scratch, destination, files)


def stage_files(pair, scratch, destination, files):
    for name, (raw, _) in files.items():
        if name.endswith(".py"):
            compile(raw, str(destination / name), "exec")
    need(parents() == pair and scratch.resolve() == scratch and not scratch.exists()
         and scratch.is_relative_to(Path("/home/sol/.jetstreamer-private")), "authority moved or invalid isolated staging")
    scratch.mkdir(mode=0o700)
    out = []
    for name, (raw, mode) in sorted(files.items()):
        local = scratch / name
        with local.open("xb") as target:
            target.write(raw)
        out.append(dict(name=name, source=str(local), sha256=sha256(raw).hexdigest(), mode=mode))
    return dict(schema="jetstreamer-sealed-deployment-plan-v1", destination=str(destination), members=out)


def census(pair):
    provider, writer = pair
    capacity = selected(provider, "capacity.py")
    physical = selected(provider, "compiler_funding_146.py")
    code = """
import json, runpy, sys
from pathlib import Path
capacity, physical = map(Path, sys.argv[1:])
sys.path.insert(0, str(capacity.parent))
from following_prepare import need, read, reference
whole = runpy.run_path(str(capacity))["complete_roster"](False, active143_for_retry=True)
disk = runpy.run_path(str(physical))["compiler_disk"]({"read": read, "ref": reference, "need": need}, capacity.parent, whole)
print(json.dumps((whole, disk)))
"""
    result = subprocess_output(code, capacity["path"], physical["path"])
    whole, disk = json.loads(result.strip().splitlines()[-1])
    need((whole["package"], whole["writer"]) == (provider, writer) and not whole["preparation_only"],
         "incomplete or foreign native price")
    return whole, disk


def subprocess_output(code, *args):
    return subprocess.check_output(["/usr/bin/python3", "-IB", "-c", code, *args], text=True, timeout=280)


def sys_availability():
    fs = os.statvfs(RUN)
    ram = next(int(line.split()[1]) * 1024 for line in Path("/proc/meminfo").read_text().splitlines()
               if line.startswith("MemAvailable:"))
    return fs.f_bavail * fs.f_frsize, ram


def margins(whole, disk, cpu, charge, charged, *, available_home, available_ram,
            armed=None, precharged_ram=0, producer=UNIT):
    reservation = disk["writes"].get(producer, 0)
    need(reservation == (charge["home"] if charged else 0), "capture physical booking counted twice or absent")
    other_floor = disk["required"] - reservation
    need(other_floor >= disk["live_floor"] > 0, "invalid sibling physical floor")
    floor = max(MIN_FLOOR, other_floor)
    if armed is not None:
        need(armed >= floor, "held guard floor cannot cover current sibling growth")
        floor = armed
    home = min(whole["available_home"], available_home) - floor - charge["home"]
    need(0 <= precharged_ram <= charge["ram"], "different prepaid capture RAM")
    additional_ram = charge["ram"] - precharged_ram
    ram = min(whole["available_ram"], available_ram) - whole["required_ram"] - (0 if charged else additional_ram)
    cpu_margin = (cpu["logical_cpus"] * 1_000_000
                  - max(cpu["worst_busy_micros"], cpu["guarded_and_prepared_micros"]) - charge["cpu"])
    return dict(home=home, ram=ram, cpu=cpu_margin), floor


def periodic_guards(disk, own_guard, stage_name):
    """Bind the installed timer and quota without counting ephemeral cgroup inodes."""
    guards = {}
    for row in disk["lanes"]:
        unit = row["unit"]
        need(unit.startswith("horizon-qualify-") and unit.endswith(".service"), "unknown guarded lane")
        plan = read(row["guard"])
        iid = plan.get("invocation_id", plan.get("producer_invocation_id"))
        need(plan.get("unit", plan.get("producer_unit")) == unit and iid == row["invocation"],
             "different guard plan in the CPU census")
        guards[unit.replace("horizon-qualify-", "horizon-guard-", 1)] = None
    if stage_name == "post-guard":
        guards[own_guard] = 1_000_000

    def properties(unit, fields):
        raw = subprocess.check_output(
            ["/usr/bin/systemctl", "show", "--all", "-p", ",".join(fields), "--", unit],
            text=True, timeout=10)
        return dict(line.split("=", 1) for line in raw.splitlines())

    result = {}
    for guard, expected in guards.items():
        timer = guard.removesuffix(".service") + ".timer"
        clock = properties(timer, ("Id", "ActiveState", "InvocationID", "Triggers"))
        service = properties(guard, ("Id", "TriggeredBy", "CPUQuotaPerSecUSec", "MemorySwapMax", "MemoryMax"))
        quota = {"1s": 1_000_000, "500ms": 500_000}.get(service["CPUQuotaPerSecUSec"])
        need(clock["Id"] == timer and clock["ActiveState"] == "active" and clock["InvocationID"]
             and clock["Triggers"] == service["Id"] == guard and service["TriggeredBy"] == timer
             and service["MemoryMax"] == str(GUARD_RAM) and service["MemorySwapMax"] == "0"
             and quota and (expected is None or quota == expected), "different periodic guard " + guard)
        result[guard] = dict(timer=timer, invocation=clock["InvocationID"], quota=quota)
    return result


def stable_cpu_owners(caps, periodic):
    for unit, guard in periodic.items():
        if unit in caps:
            need(caps[unit][1] == guard["quota"], "guard CPU cap changed: " + unit)
    return {unit: value for unit, value in caps.items() if unit not in periodic}


def quote(stage_name, operator=None, *, released=False, successor=None, bind_guard=None):
    need(bind_guard is None or successor is not None and stage_name == "post-guard",
         "late guard binding is restricted to a held successor")
    import capture_enrollment_runtime as route

    if successor is not None:
        need(not released, "the successor has its own retained capture predecessor")
        route = successor
    account, producer = route.ACCOUNT, route.UNIT

    pair = parents()
    provider, writer = pair
    ready = read(read(writer)["ready"])
    fleet_ref = latest_fleet()
    fleet = read(fleet_ref)
    item, = (row for row in read(fleet["authenticated_inventory"])["entries"] if row["epoch"] == 166)
    need(item["state"] == "missing" and fleet["all_active_status_reports_authenticated_readback"],
         "capture is outside authenticated missing inventory")
    enrolled = stage_name != "projection"
    actor = evidence = None
    retry = None
    if enrolled:
        if successor is None:
            route.OPERATOR = operator
        else:
            need(route.OPERATOR == operator, "different sealed epoch 166 successor operator")
        if successor is not None:
            from next166_enrollment import admission_inputs
            evidence = admission_inputs(pair, ready, fleet_ref, fleet, operator, route)
        elif released:
            from released_capture_enrollment import admission_inputs
            retry, evidence = admission_inputs(pair, ready, fleet_ref, fleet, operator)
        else:
            writer_adapter = selected(ready["package"], ADAPTER)
            provider_adapter = selected(provider, ADAPTER)
            evidence = generation()
            vacant = fleet.get(route.FIELD)
            if vacant is None and ready["fleet"] == fleet_ref:
                vacant = ready.get("epoch166_capture_initial_vacancy")
            if vacant and vacant["phase"] == "drained":
                _, recovery = document(route.STATE / "RETRY_READY.json")
                need(recovery["schema"] == "horizon-166-unreleased-capture-retry-v1"
                     and recovery["fleet"] == fleet_ref and recovery["drained_projection"] == vacant
                     and vacant["grant"] is None and recovery["unreleased_gate_only"],
                     "different retired capture attempt")
                vacant = recovery["vacancy"]
            need(ready["epoch166_capture_observer"] == writer_adapter
                 and writer_adapter["sha256"] == provider_adapter["sha256"] == sha256(adapter(operator)).hexdigest()
                 and vacant and vacant["phase"] == "vacant" and vacant["unit"]["Id"] == producer
                 and vacant["evidence"] == evidence and not vacant["actor"],
                 "capture capacity and cadence have not jointly accepted the vacant route")
        actor = route.native("held" if bind_guard else stage_name, fleet_ref)
    else:
        need(not released, "released retirement is only applicable to an enrolled capture")
    whole, disk = census(pair)
    need(whole["fleet"] == fleet_ref and 0 <= time.time() - whole["recorded_unix_seconds"] <= 90,
         "stale native capture roster")
    retained = route.closed170_replay_allocation(whole)
    precharged_ram = retained["previously_charged_ram"] if retained else 0
    already_booked = account in whole
    if already_booked and not enrolled:
        vacant = fleet.get(route.FIELD)
        if vacant is None and successor is not None:
            vacant = route.observe(fleet_ref)
        booked_owner = whole[account]["owner"]
        need(vacant["phase"] == booked_owner["phase"] == "vacant"
             and route.identity(vacant) == route.identity(booked_owner),
             "projection requires the same vacant capture owner in the roster and fleet")
        evidence = vacant["evidence"]
    if enrolled or already_booked:
        booked = whole[account]
        need(booked["owner"]["evidence"] == evidence and not booked["donor_transfer"]
             and booked["owner"]["phase"] == ("vacant" if actor is None else "held")
             and booked["owner"]["actor"] == (None if actor is None else {k: v for k, v in actor.items() if k != "first_guard"}),
             "different capture actor in whole roster")
        charge = booked["charge"]
        need(booked["retained_170_replay"] == retained and booked["additional_ram"] == charge["ram"] - precharged_ram,
             "different prepaid capture RAM across providers")
        if actor:
            _, intent = document(route.INTENT)
            prestart = read(intent["prestart"])
            need((prestart["provider"], prestart["writer"], prestart["fleet"]) == (*pair, fleet_ref)
                 and prestart["capture_operator"] == operator and prestart[account]["charge"] == charge
                 and prestart.get("released_retry") == retry
                 and prestart[account]["retained_170_replay"] == retained
                 and intent["recorded_unix_seconds"] <= time.time() <= prestart["expires_unix_seconds"],
                 "capture crossed its provider, writer or reservation")
    else:
        vacant = dict(phase="vacant", unit=dict(Id=producer), resource_credit_bytes=0)
        route.check_population(whole, vacant)
        charge = route.amounts(vacant)
    cpu = cpu_headroom(whole, candidate_unit="capture166-booking", candidate_micros=charge["cpu"])
    periodic = periodic_guards(disk, route.GUARD, stage_name)
    stable_caps = stable_cpu_owners(cpu["native_caps"], periodic)
    for unit, guard in periodic.items():
        if unit != route.GUARD:
            cpu["guarded_and_prepared_micros"] += guard["quota"] - cpu["native_caps"].get(unit, (0, 0))[1]
    cpu["periodic_guard_bindings"] = periodic
    observed_cpu = cpu["native_caps"].get(producer)
    need((observed_cpu is not None) == bool(actor), "capture native CPU census disagrees with its gate")
    if observed_cpu:
        need(observed_cpu[1] == route.PRODUCER_CPU, "different capture producer CPU quota")
        cpu["guarded_and_prepared_micros"] -= observed_cpu[1]
    guard_cpu = cpu["native_caps"].get(route.GUARD)
    if guard_cpu:
        need(actor and guard_cpu[1] == route.GUARD_CPU, "different capture guard CPU quota")
        cpu["guarded_and_prepared_micros"] -= guard_cpu[1]
    if bind_guard is not None:
        # Bind a recent periodic guard after the full roster scan. The actor was
        # held and charged throughout the scan, and the native gate checks it again.
        bind_guard()
        guarded = route.native(stage_name, fleet_ref)
        need(actor == {key: value for key, value in guarded.items() if key != "first_guard"},
             "held capture changed before its guard was bound")
        actor = guarded
    home, ram = sys_availability()
    if stage_name == "post-guard":
        home = min(home, actor["first_guard"]["available_bytes"])
    result, floor = margins(whole, disk, cpu, charge, already_booked, available_home=home, available_ram=ram,
                            armed=None if actor is None else actor["armed_floor"],
                            precharged_ram=precharged_ram, producer=producer)
    if enrolled:
        need(actor == route.native(stage_name, fleet_ref), "capture owner or first guard changed during pricing")
    late_caps = stable_cpu_owners(native_limits(), periodic)
    changed = sorted(unit for unit in stable_caps.keys() | late_caps.keys() if stable_caps.get(unit) != late_caps.get(unit))
    need(parents() == pair and latest_fleet() == fleet_ref
         and periodic_guards(disk, route.GUARD, stage_name) == periodic and not changed,
         "fleet, provider, writer or CPU owners changed while pricing: " + repr(changed))
    now = int(time.time())
    # Hold setup and a second native roster scan must fit the gate's 180-second limit.
    valid_seconds = 175 if stage_name == "prestart" else 120
    return dict(schema="horizon-166-write-capture-current-native-price-v1", epoch=166,
                provider=provider, writer=writer, fleet=fleet_ref, inventory=fleet["authenticated_inventory"],
                capture_operator=operator, phase=stage_name, candidate=actor, protected_raw_floor_bytes=floor,
                margin=result, fits=min(result.values()) >= 0, resource_credit_bytes=0,
                replay_launch_authorized=False, recorded_unix_seconds=now, expires_unix_seconds=now + valid_seconds,
                bookings={"166": dict(run=str(route.RUN), cap_bytes=route.CAP, remaining_bytes=route.CAP,
                                      control_bytes=route.CONTROL)},
                **{account: dict(evidence=evidence, charge=charge, donor=whole["donor"],
                                 retained_170_replay=retained, additional_ram=charge["ram"] - precharged_ram,
                                 donor_transfer=False, native_162_compute_remains_charged=True)},
                **({"released_retry": retry} if retry else {}),
                observations=dict(disk=disk, cpu=cpu, roster_home_required=whole["required_home"],
                                  roster_ram_required=whole["required_ram"], candidate_ram=PRODUCER_RAM+GUARD_RAM,
                                  available_home=home, available_ram=ram))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("derive-provider", "derive-writer"):
        cmd = sub.add_parser(name)
        cmd.add_argument("scratch", type=Path)
        cmd.add_argument("operator", type=Path)
        cmd.add_argument("revision")
    cmd = sub.add_parser("quote")
    cmd.add_argument("stage", choices=("projection", "prestart", "held", "post-guard"))
    cmd.add_argument("--operator", type=Path)
    cmd.add_argument("--released-retry", action="store_true")
    args = parser.parse_args()
    need(os.geteuid() == 0, "run with read access to the sealed native receipts")
    operator = None
    if args.operator:
        operator, _ = stable(args.operator, executable=True)
    if args.cmd == "quote":
        need((operator is None) == (args.stage == "projection"), "enrolled quote requires exact native operator")
        result = quote(args.stage, operator, released=args.released_retry)
    else:
        deriver = derive_provider if args.cmd == "derive-provider" else derive_writer
        result = stage(deriver, args.scratch, operator, args.revision)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
