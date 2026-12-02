"""Bind epoch 170's final private replay to its sealed inputs and running guard."""

import json
import os
from pathlib import Path
import re
import stat
import subprocess
import time

G = 1 << 30
CONTROL = 64 << 20
CAP = 8 * G - CONTROL
RT = Path("/var/lib/jetstreamer/horizon_runtime_data")
NAME = "epoch170-signed-final-tail-20261202-v1"
BASE = RT / NAME
RUN = Path("/home/sol/.jetstreamer-private") / NAME
ALIAS = Path("/run/horizon-170-signed-final-tail-v1")
UNIT = f"horizon-qualify-{NAME.removeprefix('epoch')}.service"
GUARD = UNIT.replace("-qualify-", "-guard-")
TIMER = GUARD.removesuffix(".service") + ".timer"
GROUP = "/system.slice/" + UNIT
KEY = "signed_tail170"
FIELD = "current_private170_signed_final_tail"
ACCOUNT = KEY + "_accounting"
OLD_KEY = "hourly170_from_73868047"
OLD_FIELD = "current_private170_from_73868047"
OLD_UNIT = "horizon-qualify-170-from-73868047-ram-20261201-v1.service"
OLD_IID = "a9b731e0cd3a466f9a022e6f97e95d67"
OLD = RT / "epoch170-from-73868047-ram-20261201-v1/retry-v1"
OLD_SCOPE = dict(path=str(OLD / "RETRY_WRITER_INTERFACE.json"),
                 sha256="3de2848a41a72a5f130795cbd77561bec3561bee3847a7cd4103d7c244913de7")
OLD_ACTOR = dict(path=str(OLD / "SUCCESSOR_ACTOR.json"),
                 sha256="f81ea76e38a5bb7ce7a289cd60af051e7086d10339ecf19bb279de7211308557")
DRAIN = dict(path=str(OLD / "HOURLY_GUARD_DRAIN.json"),
             sha256="7d5863020582f158bef425d5aa060553ee203a3497d47f3648957b801b31b7ab")
CUSTODY = dict(path=str(OLD / "HOURLY_TERMINAL_AND_CUSTODY.json"),
               sha256="c46a7e07fc037f00af7cd8bed5a7b1eb781586da1c76286829d603f4a2f1c5b4")
INTERFACE = dict(path=str(BASE / "signed-tail-native-qa-6D3nvMI3/LAUNCH_INPUTS.json"),
                 sha256="bc7fe88f2a9a2ca16d5a1d5b4955e90de75c6c5144b172dcf39a758994d01757")
GUARD_SHA = "58df6caeb52cb7bd73acdf0fef250496653ba0320fcff82e619f9383f3a60090"
NODE_SHA = "fa3f7bf5fea60b4d0545fb4a2f4963dcde722bf7f004271596d82550787547c2"
FIRST, LAST = 73_871_797, 73_871_999
END_BANK = "8KwWYZ5W7vLVPrW9UyLdk8wN7xWTWk5o8Rgq5Rd9U8az"
END_POH = "8TjaBurKTd1UA9pZ6rToZFAMLH211EnSy61o4ydiQ4ts"
SUCCESS = "7ad2d189f7e94e70a38c781354912448"
HELD = BASE / "HELD_OWNER.json"
INTENT = BASE / "START_INTENT.json"
PLAN = BASE / "ACTUAL_GUARD_PLAN.json"
RECEIPTS = BASE / "guard-receipts"
BARRIER = BASE / "barrier"
GRANT = BASE / "GRANT.json"
ENROLLMENT = BASE / "WRITER_ENROLLMENT.json"
ARCHIVE = RUN / "ledger/epoch-170.signed-final-tail.jet"
MANIFEST = ARCHIVE.with_suffix(".jet.segment.json")
LOG = RUN / "producer.log"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def identity(path):
    st = path.lstat()
    need(path.resolve(strict=True) == path, "indirect path " + str(path))
    return [st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns]


def manager(unit):
    properties = ("Id,ActiveState,SubState,InvocationID,MainPID,ControlPID,ControlGroup,Job,"
                  "MemoryHigh,MemoryMax,MemorySwapMax,CPUQuotaPerSecUSec,TasksMax,Result,Triggers")
    observed = subprocess.run(("/usr/bin/systemctl", "show", "--all", "--no-pager",
                               "-p", properties, "--", unit), capture_output=True, text=True, timeout=12)
    row = dict(line.split("=", 1) for line in observed.stdout.splitlines())
    need(observed.returncode in (0, 4) and row.get("Id") == unit, "cannot read exact PID 1 unit " + unit)
    return row


def idle(unit):
    row = manager(unit)
    need(row["ActiveState"] in ("inactive", "failed") and not row.get("Job") and not row.get("ControlGroup")
         and row.get("MainPID", "0") == row.get("ControlPID", "0") == "0"
         and not (Path("/sys/fs/cgroup/system.slice") / unit).exists(), "unit has not drained " + unit)


def predecessor(read, fleet):
    old = fleet[OLD_FIELD]
    custody, drain = read(CUSTODY), read(DRAIN)
    need(old["unit"]["Id"] == OLD_UNIT and old["phase"] == "terminal"
         and old["interface"] == OLD_SCOPE and old["actor_ref"] == OLD_ACTOR
         and old["native_terminal"]["INVOCATION_ID"] == OLD_IID
         and custody["bindings"] == drain["bindings"] and custody["bindings"]["actor"] == OLD_ACTOR
         and old["release"] == custody["bindings"]["release"]
         and drain["custody"] == CUSTODY and drain["bindings"]["invocation"] == OLD_IID
         and all(drain[k] for k in ("guard_drained", "producer_drained", "scratch_released", "reader_capacity_released"))
         and not drain["resource_credit_bytes"] and not custody["archive_publication_authorized"]
         and custody["actual_terminal"]["slot"] == FIRST - 1, "different retained epoch 170 retry")
    return custody


def profile(read, *, recheck=True):
    data = read(INTERFACE)
    namespace = read(data["namespace"])
    native = read(data["native"])
    node = read(data["node"])
    evidence = read(data["evidence"])
    static = read(data["guard_static_preview"])
    guard = dict(path=str(Path(native["destination"]) / "guard"), sha256=GUARD_SHA)
    def member(receipt, name):
        row, = (row for row in receipt["members"] if row["name"] == name)
        return row["sha256"]
    readonly = data["readonly_inputs"]
    need(data["unit"] == UNIT and data["range"] == [FIRST, LAST]
         and not any(data[k] for k in ("production_started", "replay_launch_authorized", "publication_authorized"))
         and namespace["release_was_absent"] and not namespace["producer_started"]
         and namespace["scratch_bytes"] == 40 * G
         and namespace["limits"] == {"cpu.max":"600000 100000", "memory.high":str(52*G), "memory.max":str(56*G),
                                     "memory.swap.max":"0", "pids.max":"1024"}
         and str(ALIAS / "barrier") not in readonly
         and member(native, "guard") == GUARD_SHA and member(node, "jetstreamer-node") == NODE_SHA
         and member(native, "hold") == readonly[str(ALIAS / "hold")]["sha256"]
         and member(evidence, "plan.json") == data["native_plan"]["sha256"]
         and static["maximum_root_physical_bytes"] == CAP and static["unit"] == UNIT
         and static["worker_root"] == str(RUN) and static["receipt_directory"] == str(RECEIPTS),
         "different signed-tail namespace, native artifacts or guard scope")
    if recheck:
        need(all(identity(Path(row["source"])) == row["identity"] for row in readonly.values()),
             "sealed signed-tail projection identity changed")
    digest = data["native_plan"]["sha256"]
    command = [str(ALIAS / "jetstreamer-node"), "170", str(RUN), "--verify",
               f"--epoch170-tail-plan={ALIAS}/plan.json", f"--epoch170-tail-plan-sha256={digest}"]
    return dict(data, guard=guard, static=static, gate=[str(ALIAS / "hold"),digest], executable=command)


def active(row):
    return bool(row and row["phase"] != "terminal")


def ticks(pid):
    return int((Path("/proc") / str(pid) / "stat").read_text().rsplit(") ", 1)[1].split()[19])


def process(actor, launch, unit=None, *, verify_mounts=False):
    if unit is None:
        unit = manager(UNIT)
    iid, pid = actor["producer_invocation_id"], actor["producer_pid"]
    need(actor["unit"] == UNIT and actor["interface"] == INTERFACE
         and actor["boot_id"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip()
         and re.fullmatch("[0-9a-f]{32}", iid) and iid != OLD_IID and pid > 1
         and unit["InvocationID"] == iid and unit["MainPID"] == str(pid)
         and unit["ControlGroup"] == GROUP and unit["ActiveState"] == "active" and unit["SubState"] == "running"
         and not unit["Job"] and unit["MemoryMax"] == str(56 * G) and unit["MemoryHigh"] == str(52 * G)
         and unit["MemorySwapMax"] == "0" and unit["TasksMax"] == "1024" and unit["CPUQuotaPerSecUSec"] == "6s"
         and ticks(pid) == actor["start_ticks"], "foreign signed-tail process or resource controls")
    proc = Path("/proc") / str(pid)
    root = proc / "root"
    argv = proc.joinpath("cmdline").read_bytes().decode().rstrip("\0").split("\0")
    need(argv in (launch["gate"], launch["executable"])
         and proc.joinpath("exe").samefile(root / Path(argv[0]).relative_to("/")),
         "different signed-tail gate or node command")
    if verify_mounts:
        bound = root / ALIAS.relative_to("/") / "barrier"
        need(BARRIER.samefile(bound) and os.statvfs(bound).f_flag & os.ST_RDONLY,
             "signed-tail permit directory is not the exact read-only projection")
        for alias, row in launch["readonly_inputs"].items():
            projected = root / Path(alias).relative_to("/")
            need(Path(row["source"]).samefile(projected) and os.statvfs(projected).f_flag & os.ST_RDONLY,
                 "signed-tail read-only projection changed " + alias)
        scratch = root / RUN.relative_to("/") / "scratch"
        mount = os.statvfs(scratch)
        mountinfo = proc.joinpath("mountinfo").read_text().splitlines()
        mounts = [line.split(" - ", 1)[1].split() for line in mountinfo
                  if line.split()[4] == str(RUN / "scratch")]
        need(mount.f_frsize * mount.f_blocks == 40 * G and scratch.stat().st_dev != RUN.stat().st_dev
             and len(mounts) == 1 and mounts[0][0] == "tmpfs" and "noswap" in mounts[0][2].split(","),
             "signed-tail scratch changed")
    return argv


def guard_sample(read, ref, actor, plan_pin):
    plan = read(plan_pin)
    iid = actor["producer_invocation_id"]
    need(plan["unit"] == UNIT and plan["invocation_id"] == iid and plan["filesystem"] == "/home/sol"
         and plan["worker_root"] == str(RUN) and plan["receipt_directory"] == str(RECEIPTS)
         and plan["maximum_worker_vmas"] == 3_500_000 and plan["maximum_root_physical_bytes"] == CAP,
         "foreign signed-tail guard plan")
    timer = manager(TIMER)
    need(timer["ActiveState"] == "active" and not timer["Job"] and timer["InvocationID"] and timer["Triggers"] == GUARD
         and not (RECEIPTS / "stop-intent.json").exists(), "signed-tail guard is not armed")
    candidates = sorted(RECEIPTS.glob("sample-*.json"), key=lambda p:p.stat().st_mtime_ns, reverse=True)
    for path in candidates[:6]:
        evidence_pin = ref(path)
        report = read(evidence_pin)
        if report["producer_invocation_id"] != iid:
            continue
        producer = report["producer"]
        allocated = report["root_physical_observation"]
        need(report["guard_sha256"] == GUARD_SHA and report["plan_sha256"] == plan_pin["sha256"]
             and producer["invocation_id"] == iid and producer["pid"] == actor["producer_pid"]
             and producer["cgroup"] == GROUP and producer["restarts"] == 0
             and report["producer_stop_enabled"] and not report["trip_reason"]
             and not report["root_physical_observation_error"] and not report["worker_observation_error"]
             and allocated["maximum_physical_bytes"] == CAP and not allocated["exceeds_budget"]
             and report["available_bytes"] >= report["minimum_free_bytes"] == plan["minimum_free_bytes"]
             and 0 <= time.time() - report["recorded_unix_seconds"] <= 75, "invalid signed-tail guard sample")
        return report, evidence_pin, timer["InvocationID"]
    raise ValueError("signed-tail guard has not sampled the exact invocation")


def terminal(actor, *, good=True):
    iid = actor["producer_invocation_id"]
    idle(UNIT)
    filters = ["_PID=1", "_UID=0", "UNIT=" + UNIT, "INVOCATION_ID=" + iid,
               "_BOOT_ID=" + actor["boot_id"].replace("-", "")]
    if good:
        filters.append("MESSAGE_ID=" + SUCCESS)
    output = subprocess.check_output(("/usr/bin/journalctl", "-q", "--no-pager", "-o", "json", *filters),
                                     text=True, timeout=12)
    rows = [row for row in map(json.loads, output.splitlines())
            if row["MESSAGE_ID"] in (SUCCESS, "98e322203f7a4ed290d09fe03c09fe15")]
    need(len(rows) == 1, "no unique signed-tail PID 1 terminal event")
    return rows[0]


def row(read, ref):
    unit = manager(UNIT)
    if not HELD.exists():
        idle(UNIT)
        idle(TIMER)
        idle(GUARD)
        need(not any(p.exists() for p in (PLAN, ENROLLMENT, GRANT, BARRIER / "allow")),
             "signed-tail authority exists without a held owner")
        return None
    actor_pin = ref(HELD)
    actor = read(actor_pin)
    intent = read(actor["intent"])
    iid = actor["producer_invocation_id"]
    launch = profile(read, recheck=False)
    need(intent["interface"] == INTERFACE and read(intent["quote"])["fits"], "signed tail has no funded intent")
    data = dict(epoch=170, unit=unit, actor=actor, actor_ref=actor_pin, interface=INTERFACE,
                producer_invocation_id=iid, worker=None, release=None, guard=None, guard_plan=None,
                observer_config=None, resource_credit_bytes=0, canonical_replay_claimed=False,
                archive_publication_authorized=False, transaction_replay_claimed=False)
    armed = PLAN.exists()
    permit = BARRIER / "allow"
    if permit.exists():
        st = permit.lstat()
        grant_pin = ref(GRANT)
        grant = read(grant_pin)
        need(stat.S_ISREG(st.st_mode) and (st.st_uid, stat.S_IMODE(st.st_mode), st.st_nlink) == (0, 0o444, 1)
             and permit.read_bytes() == iid.encode() and grant["iid"] == iid and grant["held"] == actor_pin
             and grant["plan"] == ref(PLAN) and grant["enrollment"] == ref(ENROLLMENT)
             and read(grant["postguard"])["fits"], "foreign signed-tail release permit")
        data["release"] = grant_pin
    if unit["ActiveState"] in ("inactive", "failed"):
        return dict(data, phase="terminal", native_terminal=terminal(actor, good=False))
    argv = process(actor, launch, unit)
    need((argv == launch["gate"] or data["release"]) and (armed or not data["release"]),
         "signed-tail producer crossed its barrier")
    if not armed:
        return dict(data, phase="held")
    plan_pin = ref(PLAN)
    report, sample, timer = guard_sample(read, ref, actor, plan_pin)
    if data["release"]:
        need(read(data["release"])["timer_invocation"] == timer, "guard identity changed after release")
    data.update(phase="held" if not data["release"] else "bootstrap", guard=sample, guard_plan=plan_pin,
                floor=report["minimum_free_bytes"], timer_invocation=timer)
    if report["workers"]:
        ((pid, vmas),) = report["workers"]
        proc = Path("/proc") / str(pid)
        worker = proc.joinpath("exe")
        path = worker.readlink()
        scratch = proc / "root" / RUN.relative_to("/") / "scratch"
        need(data["release"] and argv == launch["executable"] and 0 < vmas <= 3_500_000
             and path.name == "historical-worker" and path.is_relative_to(RUN / "scratch")
             and worker.stat().st_dev == scratch.stat().st_dev
             and proc.joinpath("cgroup").read_text().strip() == "0::" + GROUP,
             "foreign signed-tail historical worker")
        data.update(phase="worker", worker=dict(pid=pid, path=str(path), start_ticks=ticks(pid)))
    return data


def price_owner(core, fleet):
    predecessor(core.bound, fleet)
    current = row(core.bound, lambda path: core.read(path)[1])
    if not active(current):
        return None
    return dict(unit=UNIT, invocation=current["producer_invocation_id"], pid=current["actor"]["producer_pid"],
                floor=current.get("floor"), **{k:current[k] for k in ("phase", "guard", "guard_plan", "release")},
                actor=current["actor_ref"], interface=INTERFACE)


def stable(owner):
    return {k:v for k,v in owner.items() if k != "guard"} if owner else None


def booked(whole):
    old = whole[OLD_KEY + "_accounting"]
    row = old["actor"]
    native = whole["base_169"]["native"]
    cost = native["ram_retry_cost"]
    need(old["scope"] == OLD_SCOPE and old["producer_booking_reused"]
         and row["phase"] == "terminal" and row["actor"] == OLD_ACTOR
         and row["unit"] == OLD_UNIT and row["invocation"] == OLD_IID
         and old["additional_home"] == old["additional_ram"] == old["resident_credit"] == 0
         and old["home_growth"] == cost["home_growth"] == 8 * G
         and old["producer_memory"] == cost["producer_memory_max"] == 56 * G
         and old["guard_memory"] == G and cost["original_guard_still_budgeted"]
         and cost["scratch_tmpfs"] == 40 * G and not whole["resource_credit_bytes"],
         "signed tail requires the exact drained 8 GiB HOME and 56 GiB producer booking")


def register(core, whole):
    booked(whole)
    native = whole["base_169"]["native"]
    observed = native[KEY]
    ready = core.bound(core.bound(whole["writer"])["ready"])
    enrolled = ready.get(KEY + "_interface") == INTERFACE
    need(not observed or enrolled, "signed-tail producer has no enrolled writer")
    whole[ACCOUNT] = dict(owner=observed, writer_enrolled=enrolled, producer_booking_reused=True,
                          home_growth=8 * G, additional_home=0, additional_ram=0,
                          producer_memory=56 * G, guard_memory=G, predecessor=DRAIN)
    return whole


def disk_lane(api, whole, actors, guards):
    account = whole.get(ACCOUNT)
    owner = (account or {}).get("owner")
    if not owner:
        return None
    iid, pin = owner["invocation"], owner["guard_plan"]
    lane = dict(epoch=170, unit=UNIT, invocation_id=iid)
    need(actors.count(lane) == 1 and account["writer_enrolled"] and account["producer_booking_reused"],
         "duplicate or unfunded signed-tail allocation")
    observed = guards.get(UNIT)
    if pin is None:
        need(owner["phase"] == "held" and not observed, "unguarded signed-tail worker")
        floor = api["read"](api["read"](api["ref"](INTENT))["quote"])["guard_floor"]
    else:
        plan = api["read"](pin)
        floor = plan["minimum_free_bytes"]
        need(observed and (observed["epoch"], observed["invocation"], observed["installed"]) == (170, iid, floor)
             and owner["floor"] == floor and plan["maximum_root_physical_bytes"] == CAP,
             "signed-tail physical guard changed")
    return dict(epoch=170, unit=UNIT, invocation=iid, minimum_free=floor, cap=8 * G,
                resident=0, remaining_cap=8 * G, overlap_growth=8 * G,
                guard=pin, held=owner["actor"], sample=owner["guard"], history=None)
