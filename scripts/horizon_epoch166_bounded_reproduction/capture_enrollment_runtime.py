"""Read-only lifecycle and capacity accounting for the private epoch 166 capture."""

import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess


OPERATOR = None
RUNTIME = Path("/var/lib/jetstreamer/horizon_runtime_data")
STATE = RUNTIME / "epoch166-write-capture-20261202-v1"
RUN = Path("/home/sol/.jetstreamer-private/epoch166-independent-cold-20261120-v1/bounded-write-capture-20261202-v1")
CGROUP = Path("/sys/fs/cgroup/system.slice")
ALIAS = Path("/run/horizon-166-write-capture-v1")
NODE = Path("/usr/local/lib/jetstreamer/horizon-independent166-singleton-package-20261109-v1/jetstreamer-node")
UNIT = "horizon-qualify-166-write-capture-20261202-v1.service"
GUARD = "horizon-guard-166-write-capture-20261202-v1.service"
TIMER = GUARD.removesuffix(".service") + ".timer"
FIELD = "current_private166_write_capture"
ACCOUNT = "epoch166_write_capture_accounting"
CAP = 288 << 30
MIN_FLOOR = 8_297_502_499_408
PRODUCER_RAM = 68 << 30
GUARD_RAM = 1 << 30
PRODUCER_CPU = 9_000_000
GUARD_CPU = 1_000_000
CONTROL = 64 << 20
WORKER_SHA = "11b085e79a86392be83ee05e39d415b561e521ae0598d7afedd1c68dd167f292"
ROOT_PIN = "8a4247c6bb1c45bc6b8575f264ea1771e88ed9998cb33a8deb841606bf18fcf4"
INPUT_PIN = "3d0c27c2ef30aa070618b946adf8e197d3985e8176c0832e475334164a43f4ac"
RETRY11_PIN = "d14e5b66958981056b8606e6354f08615c801ed9c1c5414747723c225d2c9bc0"
INTENT = STATE / "START_INTENT.json"
ADMISSION = STATE / "ACTUAL_ADMISSION_AND_PROTECTION.json"
BARRIER = STATE / "barrier/allow"
OLD_UNITS = (
    "horizon-qualify-166-write-version-reproduction-20261124-v1.service",
    "horizon-guard-166-write-version-reproduction-20261124-v1.service",
    "horizon-guard-166-write-version-reproduction-20261124-v1.timer",
)
OWNER_KEYS = ("Id", "ActiveState", "SubState", "MainPID", "ControlPID", "Job", "InvocationID",
              "ControlGroup", "ExecMainPID", "ExecMainCode", "ExecMainStatus", "MemoryMax",
              "MemorySwapMax", "CPUQuotaPerSecUSec", "FragmentPath", "DropInPaths", "Triggers")
START = "7d4958e842da4a758f6c1cdc7b36dcc5"
SUCCESS = "7ad2d189f7e94e70a38c781354912448"
EXIT = {SUCCESS, "d9b373ed55a64feb8242e02dbe79a49c",
        "98e322203f7a4ed290d09fe03c09fe15"}


def need(ok, cause):
    if not ok:
        raise ValueError(cause)


def stable(path, expected=None, *, executable=False):
    path = Path(path)
    info = path.lstat()
    fields = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_ctime_ns)
    need(path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode)
         and info.st_uid == 0 and info.st_nlink == 1 and not info.st_mode & 0o022
         and (not executable or info.st_mode & 0o777 == 0o555), "unsealed " + str(path))
    with path.open("rb") as f:
        need(fields(os.fstat(f.fileno())) == fields(info), "different open file " + str(path))
        contents = f.read()
        need(fields(os.fstat(f.fileno())) == fields(info), "file changed while reading " + str(path))
    sha = hashlib.sha256(contents).hexdigest()
    need(fields(path.lstat()) == fields(info) and (expected is None or sha == expected),
         "changed binding " + str(path))
    return dict(path=str(path), sha256=sha), contents


def read(pin):
    return json.loads(stable(pin["path"], pin["sha256"])[1])


def document(path, sha=None):
    pin, body = stable(path, sha)
    return pin, json.loads(body)


def selected(seal, name):
    root = Path(seal["path"]).parent
    manifest = read(seal)
    row, = (item for item in manifest["members"] if item["name"] == name)
    path = root / name
    need(manifest["destination"] == str(root) and path.parent == root and path.stat().st_size == row["bytes"],
         "different sealed member " + name)
    return stable(path, row["sha256"])[0]


def generation():
    root, value = document(STATE / "SUCCESSOR_ROOT.json", ROOT_PIN)
    seal, _ = document(STATE / "sealed/deployment-seal-receipt.json", INPUT_PIN)
    disk = RUN.lstat()
    need(value["root"] == str(RUN) and value["input_deployment"] == seal
         and (value["device"], value["inode"]) == (disk.st_dev, disk.st_ino)
         and RUN.resolve() == RUN and disk.st_uid == 0 and stat.S_IMODE(disk.st_mode) == 0o755
         and value["predecessor_terminal"]["sha256"] == RETRY11_PIN, "different capture or retry11 root")
    read(value["predecessor_terminal"])
    guard, qa = document(RUNTIME / "epoch166-write-capture-guard-20261202-v2/GUARD_QUALIFIED.json")
    need(qa["schema"] == "horizon-166-capture-raw-guard-qualification-v1"
         and qa["successor_root"] == root and qa["input_seal"] == seal
         and qa["contract"] is None and qa["resource_credit_bytes"] == 0,
         "capture must use the raw guard with zero DATA credit")
    template = read(qa["static_controls"]["positive"])
    need(template.get("data_fulfillment") is None and template["unit"] == UNIT
         and template["maximum_root_physical_bytes"] == CAP and template["maximum_worker_vmas"] == 3_500_000,
         "different capture guard plan")
    log, _ = document(STATE / "OBSERVER_LOG_PREPARED.json")
    worker = selected(seal, "historical-worker-v1-5-6")
    need(worker["sha256"] == WORKER_SHA, "different capture worker")
    return dict(successor_root=root, input_seal=seal, gate=selected(seal, "gate"),
                unit_file=selected(seal, UNIT), guard_qualification=guard, guard=qa["guard"],
                guard_contract=qa["contract"], append_log=log, retry11_terminal=value["predecessor_terminal"],
                worker=worker)


def manager(unit, *, periodic=False):
    fields = (*OWNER_KEYS, "TriggeredBy") if periodic else OWNER_KEYS
    cp = subprocess.run(["/usr/bin/systemctl", "show", "--all", "-p", ",".join(fields), "--", unit],
                        check=False, capture_output=True, text=True, timeout=12)
    row = dict(line.split("=", 1) for line in cp.stdout.splitlines())
    need(cp.returncode in (0, 4) and row["Id"] == unit and (periodic or not row["Job"]),
         "changing manager owner " + unit)
    return row


def drained(unit, row):
    return (row["ActiveState"] in ("inactive", "failed") and not row.get("ControlGroup")
            and row.get("MainPID", "0") == row.get("ControlPID", "0") == "0"
            and not (CGROUP / unit).exists())


def native(stage, fleet, *, observational=False):
    need(OPERATOR is not None, "capture native owner is not pinned")
    pin, _ = stable(OPERATOR["path"], OPERATOR["sha256"], executable=True)
    return json.loads(subprocess.check_output(
        [pin["path"], "observe" if observational else "owner", stage, fleet["path"], fleet["sha256"]], text=True, timeout=35))


def active_id(row):
    return row["ActiveState"] == "active" and row["SubState"] == "running" and int(row["MainPID"]) > 1


def finish(state, actor):
    raw = subprocess.check_output(
        ["/usr/bin/journalctl", "-q", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
         "_BOOT_ID=" + actor["boot_id"].replace("-", ""), "UNIT=" + UNIT], text=True, timeout=15)
    events = [json.loads(line) for line in raw.splitlines()]
    invocation = actor["invocation_id"]
    starts = [e for e in events if e.get("MESSAGE_ID") == START]
    ends = [e for e in events if e.get("MESSAGE_ID") in EXIT and e.get("INVOCATION_ID") == invocation]
    need(starts and starts[-1].get("INVOCATION_ID") == invocation and ends
         and int(ends[-1]["__MONOTONIC_TIMESTAMP"]) > int(starts[-1]["__MONOTONIC_TIMESTAMP"])
         and state["InvocationID"] in ("", invocation), "unbound capture terminal")
    end = ends[-1]
    code, status = state["ExecMainCode"], state["ExecMainStatus"]
    if (state["ExecMainPID"], code, status) == ("0", "0", "0"):
        need(state["InvocationID"] == "" and state["ActiveState"] == "inactive"
             and drained(UNIT, state) and end["MESSAGE_ID"] == SUCCESS,
             "collected capture lacks a clean PID 1 exit")
        code, status = "1", "0"
    else:
        need(state["ExecMainPID"] == str(actor["producer_pid"]) and code in ("1", "2", "3"),
             "unbound capture terminal")
    return dict(cursor=end["__CURSOR"], result=end["MESSAGE_ID"], code=code, status=status)


def released(intent_ref, fleet, evidence):
    grant_ref, grant = document(ADMISSION)
    post = read(grant["postguard"])
    actor = post["candidate"]
    prestart = read(actor["prestart"])
    need(grant["schema"] == "horizon-166-write-capture-native-release-v1"
         and grant["start_intent"] == intent_ref == actor["start_intent"]
         and actor["unit"] == UNIT and actor["fleet"] == fleet
         and actor["root"] == evidence["successor_root"] and actor["first_guard"]
         and post["schema"] == "horizon-166-write-capture-current-native-price-v1"
         and post["phase"] == "post-guard" and post["fits"] and post["fleet"] == fleet
         and post[ACCOUNT] == prestart[ACCOUNT] and post[ACCOUNT]["evidence"] == evidence
         and (post["provider"], post["writer"], post["capture_operator"])
         == (prestart["provider"], prestart["writer"], prestart["capture_operator"])
         and post["protected_raw_floor_bytes"] == actor["armed_floor"]
         and post["resource_credit_bytes"] == grant["resource_credit_bytes"] == 0
         and prestart["recorded_unix_seconds"] <= post["recorded_unix_seconds"]
         <= grant["recorded_unix_seconds"] <= min(prestart["expires_unix_seconds"], post["expires_unix_seconds"]),
         "different capture release evidence")
    first = actor["first_guard"]
    check_guard(actor, evidence)
    return actor, grant_ref


def check_guard(actor, evidence):
    first = actor["first_guard"]
    sample = read(first["sample"])
    plan = read(first["actual_guard_plan"])
    raw_floor = sample["raw_filesystem_floor"]
    need(first["actual_guard_plan"]["path"] == str(STATE / "ACTUAL_GUARD_PLAN.json")
         and sample["producer_invocation_id"] == plan["invocation_id"] == actor["invocation_id"]
         and sample["guard_invocation_id"] == first["guard_invocation_id"]
         and sample["minimum_free_bytes"] == plan["minimum_free_bytes"] == actor["armed_floor"]
         and plan["unit"] == UNIT and plan["maximum_root_physical_bytes"] == CAP
         and plan.get("data_fulfillment") is None and "DATA_fulfillment" not in sample
         and "DATA_fulfillment_observation_error" not in sample
         and raw_floor["resource_credit_bytes"] == 0
         and raw_floor["required_free_bytes"] == actor["armed_floor"]
         and raw_floor["successor_roots"]["receipts"] == [
             evidence[k] for k in ("successor_root", "input_seal", "retry11_terminal")]
         and sample["plan_sha256"] == first["actual_guard_plan"]["sha256"]
         and sample["guard_sha256"] == evidence["guard"]["sha256"] and sample["trip_reason"] is None,
         "different first guard in capture release")


def live_process(row, actor, evidence):
    pid = actor["producer_pid"]
    proc = Path("/proc") / str(pid)
    same = os.path.samestat
    names = (("exe", NODE), ("root" + str(ALIAS / "historical-worker-v1-5-6"), Path(evidence["worker"]["path"])),
             ("fd/1", RUN / "producer.log"), ("fd/2", RUN / "producer.log"))
    args = (proc / "cmdline").read_bytes().split(b"\0")
    need(row["MainPID"] == str(pid) and row["InvocationID"] == actor["invocation_id"]
         and row["ControlGroup"] == actor["cgroup"] == "/system.slice/" + UNIT
         and row["ControlPID"] == "0" and not row["DropInPaths"] and row["MemoryMax"] == str(PRODUCER_RAM)
         and row["MemorySwapMax"] == "0" and row["CPUQuotaPerSecUSec"] == "9s"
         and (proc / "cgroup").read_text().strip() == "0::" + actor["cgroup"]
         and int((proc / "stat").read_text().rsplit(")", 1)[1].split()[19]) == actor["start_ticks"]
         and all(same((proc / member).stat(), target.stat()) for member, target in names)
         and args[:3] == [os.fsencode(ALIAS / "jetstreamer-node"), b"166", os.fsencode(RUN / "ledger")]
         and b"--qualification-end-slot=72004310" in args, "different running capture image")


def guard_state(actor, timer, guard):
    iid = actor["first_guard"]["timer_invocation_id"]
    need(timer["ActiveState"] == "active" and timer["InvocationID"] == iid and timer["Triggers"] == GUARD
         and guard["MemoryMax"] == str(GUARD_RAM) and guard["MemorySwapMax"] == "0"
         and guard["CPUQuotaPerSecUSec"] == "1s", "capture guard ceased protecting the actor")


def select_phase(row, has_intent, has_grant, has_barrier):
    if not has_intent:
        need(not has_grant and not has_barrier and drained(UNIT, row), "unbooked capture owner or release")
        return "vacant"
    if active_id(row):
        need(has_grant == has_barrier, "capture release is in flight")
        return "running" if has_barrier else "held"
    need(drained(UNIT, row) and has_grant == has_barrier, "capture still transitioning or partially released")
    return "drained"


def capture_manager():
    return manager(UNIT), manager(TIMER), manager(GUARD, periodic=True)


def guard_lease(timer, guard):
    need(timer["ActiveState"] == "active" and timer["Id"] == TIMER and timer["InvocationID"]
         and timer["Triggers"] == guard["Id"] == GUARD and guard["TriggeredBy"] == TIMER
         and not timer["Job"] and guard["ActiveState"] in ("inactive", "active", "activating", "deactivating")
         and timer["FragmentPath"] == "/run/systemd/transient/" + TIMER
         and guard["FragmentPath"] == "/run/systemd/transient/" + GUARD
         and not timer["DropInPaths"] and not guard["DropInPaths"]
         and (guard["MemoryMax"], guard["MemorySwapMax"], guard["CPUQuotaPerSecUSec"]) ==
         (str(GUARD_RAM), "0", "1s"), "different capture guard lease")
    return timer["InvocationID"], guard["FragmentPath"]


def stable_capture_manager(before, after, phase):
    unit, timer, guard = before
    late_unit, late_timer, late_guard = after
    if unit != late_unit:
        return False
    if phase in ("held", "running") and timer["ActiveState"] == "active":
        # The same bound timer can start or reap its oneshot between observations.
        return guard_lease(timer, guard) == guard_lease(late_timer, late_guard)
    return timer == late_timer and guard == late_guard and not guard["Job"]


def observe(fleet=None):
    evidence = generation()
    fleet = fleet or latest_fleet()
    before = capture_manager()
    unit, timer, guard = before
    for name in OLD_UNITS:
        need(drained(name, manager(name)), "prior 166 reproduction is still booked")
    phase = select_phase(unit, *(os.path.lexists(path) for path in (INTENT, ADMISSION, BARRIER)))
    actor = grant = terminal = None
    if phase == "vacant":
        need(native("prestart", fleet, observational=True) is None, "the native capture lane is occupied")
    else:
        intent_ref, intent = document(INTENT)
        start_fleet = intent["fleet"]
        price = read(intent["prestart"])
        need(intent["producer_unit"] == UNIT and intent["timer_unit"] == TIMER
             and price[ACCOUNT]["evidence"] == evidence and price["fleet"] == start_fleet
             and price["fits"] and price["resource_credit_bytes"] == 0
             and intent["armed_floor"] == price["protected_raw_floor_bytes"], "foreign capture intent")
        if phase == "held":
            actor = native("held", start_fleet, observational=True)
        elif os.path.lexists(ADMISSION):
            actor, grant = released(intent_ref, start_fleet, evidence)
            barrier, contents = stable(BARRIER)
            need(contents == actor["invocation_id"].encode() and barrier["path"] == str(BARRIER),
                 "capture barrier belongs to a different invocation")
        else:
            _, actor = document(STATE / "HELD_OWNER.json")
            need(actor["start_intent"] == intent_ref and actor["fleet"] == start_fleet
                 and actor["unit"] == UNIT and actor["root"] == evidence["successor_root"],
                 "unbound unreleased terminal")
        if phase == "running":
            live_process(unit, actor, evidence)
            guard_state(actor, timer, guard)
        if phase == "drained":
            need(drained(TIMER, timer) and drained(GUARD, guard), "capture guard has not drained")
            terminal = finish(unit, actor)
    if phase == "held":
        # Guard installation can advance between census calls. A pending guard
        # consumes the same booking as an installed one.
        need(drained(GUARD, guard) or (guard["MemoryMax"], guard["CPUQuotaPerSecUSec"],
             guard["MemorySwapMax"]) == (str(GUARD_RAM), "1s", "0"), "different held guard limits")
    need(stable_capture_manager(before, capture_manager(), phase), "capture ownership changed during sampling")
    return dict(epoch=166, phase=phase, unit=unit, actor=actor, grant=grant, terminal=terminal,
                evidence=evidence, resource_credit_bytes=0)


def latest_fleet():
    path = max(RUNTIME.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
               key=lambda p: p.stat().st_mtime_ns)
    return stable(path)[0]


def identity(row):
    actor = row["actor"] or {}
    return (row["phase"], row["unit"]["Id"], actor.get("invocation_id"), actor.get("producer_pid"),
            actor.get("start_ticks"), actor.get("start_intent"), row["grant"], row["terminal"], row["evidence"])


def live(row):
    return row["phase"] in ("held", "running")


def install(fleet, row):
    fleet[FIELD] = row
    epoch, = (item for item in fleet["epochs"] if item["epoch"] == 166)
    if epoch["inventory_state"] == "missing":
        actions = {"held": "Complete admission and first guard for the private write-capture replay.",
                   "running": "Run the private write-capture replay through slot 72,004,310.",
                   "drained": "Check the capture terminal and compare its output before any archive work."}
        if row["phase"] in actions:
            epoch["next_action"] = actions[row["phase"]]


def check_population(roster, row):
    need(ACCOUNT not in roster and roster["resource_credit_bytes"] == 0
         and roster["available_ram"] - roster["required_ram"] == roster["ram_margin"]
         and not any(item["epoch"] == 166 or item["unit"] == UNIT
                     for item in roster["base_169"]["native"]["observed_actors"]),
         "duplicate or foreign 166 capacity claim")
    need(row["phase"] in ("vacant", "held", "running", "drained")
         and row["unit"]["Id"] == UNIT and row["resource_credit_bytes"] == 0,
         "unrecognized epoch 166 ownership")
    # The original 166 reservation remains lent to 162. The terminated first
    # interval alone does not close the successor chain or return that loan.
    loan = roster["prospective_162_interval_two"]
    need(loan["producer_and_guard_already_charged"] and loan["additional_compute"] == 0
         and loan["donor"] == roster["donor"] and loan["resource_credit_bytes"] == 0
         and roster["donor_compute"]["usable_166_ram"] == 63 << 30,
         "unresolved predecessor compute loan")


def amounts(row, resident=0):
    need(type(resident) is int and 0 <= resident <= CAP, "unmeasured capture resident bytes")
    if row["phase"] == "drained":
        need(row["terminal"] is not None, "cannot release the reservation before exact drain")
        return dict(home=0, ram=0, cpu=0)
    return dict(home=CAP - resident + CONTROL, ram=PRODUCER_RAM + GUARD_RAM,
                cpu=PRODUCER_CPU + GUARD_CPU)


def physical(auxiliaries, lanes):
    need(UNIT not in auxiliaries and all(lane.get("unit") != UNIT and lane.get("epoch") != 166 for lane in lanes),
         "capture capacity already counted in physical roster")
    row = observe()
    charge = amounts(row)
    if charge["home"]:
        auxiliaries[UNIT] = charge["home"]


def closed170_replay_allocation(roster):
    # The historical replay package remains charged even while the independent
    # assembler uses its own eight GiB booking.
    tail = roster.get("signed_tail170_accounting")
    if not tail or tail["owner"] is not None:
        return None
    old = roster["hourly170_from_73868047_accounting"]
    actor = old["actor"]
    iid = "a9b731e0cd3a466f9a022e6f97e95d67"
    producer = "horizon-qualify-170-from-73868047-ram-20261201-v1.service"
    guard = "horizon-guard-170-from-73868047-ram-20261201-v1.service"
    timer = guard.removesuffix(".service") + ".timer"
    need(tail["producer_booking_reused"] and tail["additional_ram"] == 0
         and tail["producer_memory"] == 56 << 30 and tail["guard_memory"] == 1 << 30
         and old["producer_booking_reused"] and old["producer_memory"] == tail["producer_memory"]
         and old["guard_memory"] == tail["guard_memory"] and old["additional_ram"] == 0
         and old["resident_credit"] == 0 and actor["phase"] == "terminal"
         and actor["unit"] == producer and actor["invocation"] == iid
         and not any(row["epoch"] == 170 for row in roster["base_169"]["native"]["observed_actors"]),
         "epoch 170 replay reservation differs or still has a live owner")
    drain_path = RUNTIME / "epoch170-from-73868047-ram-20261201-v1/retry-v1/HOURLY_GUARD_DRAIN.json"
    drain_pin, proof = document(drain_path, "7d5863020582f158bef425d5aa060553ee203a3497d47f3648957b801b31b7ab")
    custody = read(proof["custody"])
    event = custody["native_producer"]["producer"]
    need(tail["predecessor"] == drain_pin and proof["producer_drained"] and proof["guard_drained"]
         and proof["bindings"]["invocation"] == iid and proof["timer"] == timer
         and proof["resource_credit_bytes"] == 0 and not proof["publication_authorized"]
         and event["INVOCATION_ID"] == iid and event["UNIT"] == producer
         and event["_PID"] == "1" and event["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
         and all(drained(unit, manager(unit)) for unit in (producer, guard, timer)),
         "epoch 170 producer or guard drain is unproven")
    return dict(drain=drain_pin, custody=proof["custody"], prior_invocation=iid,
                previously_charged_ram=tail["producer_memory"] + tail["guard_memory"])


def account(roster, before=None):
    row = observe(roster["fleet"])
    need(before is None or identity(row) == identity(before), "capture owner changed during whole-roster pricing")
    check_population(roster, row)
    charge = amounts(row)
    retained = closed170_replay_allocation(roster)
    paid_ram = min(charge["ram"], retained["previously_charged_ram"]) if retained else 0
    additional_ram = charge["ram"] - paid_ram
    # The physical path may already price all auxiliary writes, including this
    # capture. The legacy scalar path needs the same write budget once.
    seen = [item for item in roster.values() if isinstance(item, dict)
            and item.get("required") == roster["required_home"]
            and UNIT in item.get("auxiliaries", {})]
    need(all(item["auxiliaries"][UNIT] == charge["home"] for item in seen),
         "different capture write budget between roster paths")
    home = 0 if seen else charge["home"]
    result = dict(roster, required_home=roster["required_home"] + home,
                  home_margin=roster["home_margin"] - home, required_ram=roster["required_ram"] + additional_ram,
                  ram_margin=roster["ram_margin"] - additional_ram)
    result[ACCOUNT] = dict(owner=row, charge=charge, applied_home=home, donor=roster["donor"],
                           retained_170_replay=retained, additional_ram=additional_ram,
                           donor_transfer=False, native_162_compute_remains_charged=True)
    result["fits"] = roster["fits"] and min(result["home_margin"], result["ram_margin"]) >= 0
    return result
