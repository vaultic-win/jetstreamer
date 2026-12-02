"""Bind the signed final tail to Anza's existing 169 compute loan."""
import json
import os
from pathlib import Path
import stat
import subprocess
import time

G = 1 << 30
CAP = 8 * G
CONTROL = 64 << 20
FIRST, LAST = 73_437_751, 73_439_999
NAME = "epoch169-signed-final-tail-20261202-v1"
RT = Path("/var/lib/jetstreamer/horizon_runtime_data")
BASE = RT / NAME
RUN = Path("/home/sol/.jetstreamer-private") / NAME
ALIAS = Path("/run/horizon-169-signed-final-tail-v1")
UNIT = "horizon-qualify-169-signed-final-tail-20261202-v1.service"
GROUP = "/system.slice/" + UNIT
GUARD_TIMER = "horizon-guard-169-signed-final-tail-20261202-v1.timer"
GUARD_SERVICE = GUARD_TIMER.removesuffix(".timer") + ".service"
OLD_BASE = RT / "epoch169-from-73430871-20261201-v1"
OLD_UNIT = "horizon-qualify-169-from-73430871-20261201-v1.service"
OLD_GUARD = "horizon-guard-169-from-73430871-20261201-v1"
OLD_IID = "bf15ea9dc56e439c8a6cf1bc7475286e"
OLD_FIELD = "current_private169_from_73430871"
FIELD = "current_private169_signed_final_tail"
KEY = "signed_tail169"
ACCOUNT = "signed_tail_169_accounting"
OLD_ACCOUNT = "checkpoint_169_73430871_accounting"
SUCCESS = "7ad2d189f7e94e70a38c781354912448"


def pin(path, sha256):
    return dict(path=str(path), sha256=sha256)


PREVIOUS = pin(OLD_BASE / "split-v1/TERMINAL.json",
               "17f4b4045f9a8f89fcb49c26b6430c2cd510fdaaa2dcf4aaa534e91c7db71ee1")
PREVIOUS_HELD = pin(OLD_BASE / "split-v1/HELD_OWNER.json",
                    "320ce1ff64d445f835f5ed5a2ed4f20c421196a4580fe4224e59cf8fa4718922")
PREVIOUS_GRANT = pin(OLD_BASE / "split-v1/GRANT.json",
                     "df78035f3e13b67ef581027ef39320a2afd602d2c3a5738984b652146d0affc1")
DONOR = pin(OLD_BASE / "split-v1/LEASE.json",
            "6da490f72f6fe02892e0d9b368e1d4c1da1b7fa0e2b1773151ef483717c7a9ad")
PREVIOUS_INTERFACE = pin(OLD_BASE / "INTERFACE_48.json",
                         "b99895830fcee4c163af971e35932db63c5f5cfb291cd6d4f1d5ae1f7aa276f6")
INTERFACE = pin(BASE / "LAUNCH_INPUTS.json",
                "e49fa4b3fbbb5c74119cb58b9301e258f0fc4f4744bbd1f2d5286498db5eee62")
GUARD_SHA = "148f67e7c6c10036b3b815eb08102241d98fe12b07f5da41bca1dc97ab8d7a63"
END_BANK = "6FaCX2TondsZRkJAH9HWdhsGhAC7dqguNSuTdL9DUUpM"
END_POH = "Hc5y2jk8Qtn2MPGvLg3ttWbq5F4ZpU2pDTSxJcJKceQw"


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def manager(unit):
    properties = ("Id", "ActiveState", "SubState", "MainPID", "ControlPID", "InvocationID",
                  "ControlGroup", "Job", "MemoryMax", "MemorySwapMax", "CPUQuotaPerSecUSec")
    return dict(line.split("=", 1) for line in subprocess.check_output(
        ("/usr/bin/systemctl", "show", unit, *("-p" + key for key in properties)),
        text=True, timeout=10).splitlines())


def idle(unit):
    row = manager(unit)
    need(row["Id"] == unit and row["ActiveState"] in ("inactive", "failed")
         and row.get("MainPID", "") in ("", "0") and row.get("ControlPID", "") in ("", "0")
         and not row["Job"] and not row.get("ControlGroup")
         and not (Path("/sys/fs/cgroup/system.slice") / unit).exists(),
         "169 producer or guard is undrained: " + unit)
    return row


def predecessor(checked, fleet, require_drain=True):
    row = fleet[OLD_FIELD]
    terminal, held, grant, lease, interface = map(
        checked, (PREVIOUS, PREVIOUS_HELD, PREVIOUS_GRANT, DONOR, PREVIOUS_INTERFACE))
    archive = terminal["archive"]
    image = Path(terminal["image_path"])
    m = image.lstat()
    need(row["phase"] == "terminal" and row["unit"]["Id"] == held["producer_unit"] == OLD_UNIT
         and row["producer_invocation_id"] == held["producer_invocation_id"] == grant["iid"] == OLD_IID
         and row["held_owner"] == terminal["held"] == grant["held"] == PREVIOUS_HELD
         and terminal["grant"] == PREVIOUS_GRANT and checked(held["intent"])["lease"] == DONOR
         and lease["unit"] == interface["unit"] == OLD_UNIT
         and lease["profile"] == grant["profile"] == row["profile"]
         and row["terminal"] == terminal["pid1"] and terminal["pid1"]["MESSAGE_ID"] == SUCCESS
         and terminal["private_checkpoint_matched"] and not terminal["complete_epoch"]
         and not terminal["canonical_writes"] and not terminal["resource_credit_bytes"]
         and image.resolve(strict=True) == image and stat.S_ISREG(m.st_mode)
         and m.st_uid == 0 and m.st_nlink == 1 and not m.st_mode & 0o222
         and [m.st_dev, m.st_ino, m.st_size] == terminal["image"] == held["mounts"]["image"]
         and m.st_size == 4 * G and archive["bytes"] == 1_923_636_392
         and archive["typed_manifest"]["terminal"]["slot"] == interface["last_slot"] == FIRST - 1,
         "epoch 169 predecessor or retained bank custody changed")
    if require_drain:
        for unit in (OLD_UNIT, OLD_GUARD + ".timer", OLD_GUARD + ".service"):
            idle(unit)
    return terminal


def launch_profile(checked, barrier=None):
    launch = checked(INTERFACE)
    source = checked(launch["source"])
    node_plan = checked(launch["plan"])
    need(launch["unit"] == UNIT and launch["range"] == source["range"] == [FIRST, LAST]
         and not launch["publication_authorized"] and not launch["replay_launch_authorized"]
         and launch["fresh_capacity_and_roster_required"]
         and launch["producer"] == dict(cpu_micros=2_000_000, memory_max=48 * G, swap_max=0)
         and launch["tmpfs"] == dict(bytes=44 * G, noswap=True, path=str(RUN / "scratch"))
         and launch["guard"] == dict(cpu_micros=1_000_000, memory_max=G, max_root_bytes=CAP,
                                    required_home_floor=node_plan["minimum_free_bytes"])
         and node_plan["predecessor"] == source["inputs"]["predecessor"]
         and node_plan["signed_endpoint"] == source["inputs"]["signed_endpoint"]
         and source["inputs"]["predecessor"]["sha256"] == PREVIOUS["sha256"]
         and launch["gate"] == [str(ALIAS / "hold"), launch["plan"]["sha256"]]
         and launch["executable"] == [str(ALIAS / "jetstreamer-node"), "169", str(RUN), "--verify",
                                      "--epoch169-tail-plan=" + str(ALIAS / "plan.json"),
                                      "--epoch169-tail-plan-sha256=" + launch["plan"]["sha256"]],
         "unexpected signed-tail software, limits or evidence")
    result = dict(launch, readonly_inputs=dict(launch["readonly_inputs"]))
    if barrier is not None:
        barrier = Path(barrier)
        meta = barrier.lstat()
        need(barrier.resolve(strict=True) == barrier and stat.S_ISDIR(meta.st_mode)
             and (meta.st_uid, meta.st_mode & 0o7777) == (0, 0o755)
             and not any(barrier.iterdir()),
             "signed-tail barrier must be an empty root-owned directory")
        result["readonly_inputs"][str(ALIAS / "barrier")] = str(barrier)
    return result


def retained_bytes(source):
    """Lower bound already charged by statvfs, separate from bind projections."""
    device = RUN.stat().st_dev
    need(device == BASE.stat().st_dev, "signed tail left the campaign filesystem")
    total = 0
    inodes = set()
    for role in ("prefix", "prefix_manifest", "snapshot"):
        path = Path(source["inputs"][role]["path"])
        m = path.lstat()
        need(path.resolve(strict=True) == path and path.parent == RUN / "retained"
             and stat.S_ISREG(m.st_mode) and m.st_dev == device
             and m.st_nlink == 1 and m.st_ino not in inodes,
             "retained signed-tail input changed filesystem or inode")
        total += m.st_blocks * 512
        inodes.add(m.st_ino)
    need(0 < total < CAP, "retained signed-tail input exceeds the complete tree cap")
    return total


def prechecked_reservation(whole):
    old = whole[OLD_ACCOUNT]
    native = whole["base_169"]["native"]
    cap = native["adjacent_169_effective_cap"]
    need(old["charged"] and old["phase"] == "terminal" and old["owner"]["lease"] == DONOR
         and old["owner"]["actor"] == PREVIOUS_HELD and old["owner"]["invocation_id"] == OLD_IID
         and old["additional_home"] == 4 * G + CONTROL
         and old["additional_ram"] == old["additional_cpu"] == old["resident_bytes"] == 0
         and cap["selected"] and cap["producer_max"] == 48 * G and cap["guard_max"] == G
         and not cap["resource_credit_bytes"] and not whole["resource_credit_bytes"]
         and not native["checkpoint_169_73430871_owner"]
         and native["checkpoint_169_73430871_resident_bytes"] == 0,
         "signed tail requires the drained compact compute loan and retained predecessor charge")


def charge(whole, sample, prospective):
    prechecked_reservation(whole)
    need(ACCOUNT not in whole, "signed-tail reservation already charged")
    charged = prospective or bool(sample["enrollment"])
    remaining = sample["remaining"]
    need(0 <= remaining <= CAP and (not sample["owner"] or charged and sample["enrolled"]),
         "unfunded signed-tail invocation")
    additional = remaining + CONTROL if charged else 0
    whole[ACCOUNT] = dict(sample, charged=charged, writer_enrolled=sample["enrolled"],
                          remaining_output=remaining, maximum_output=CAP, observed_floor=sample["floor"],
                          additional_home=additional, additional_cpu=0, additional_ram=0,
                          resident_bytes=0, predecessor=PREVIOUS)
    whole["required_home"] += additional
    whole["home_margin"] -= additional
    whole["fits"] = whole["fits"] and whole["home_margin"] >= 0


def ticks(pid):
    return int((Path("/proc") / str(pid) / "stat").read_text().rsplit(") ", 1)[1].split()[19])


def guard_sample(checked, frozen, actor):
    root = BASE / "guard-receipts"
    plan_pin = actor["guard_plan"]
    plan = checked(plan_pin)
    iid = actor["producer_invocation_id"]
    need(plan["unit"] == UNIT and plan["invocation_id"] == iid
         and plan["worker_root"] == str(RUN) and plan["filesystem"] == "/home/sol"
         and plan["receipt_directory"] == str(root) and plan["maximum_root_physical_bytes"] == CAP
         and plan["maximum_worker_vmas"] == 3_500_000,
         "foreign signed-tail guard plan")
    guard = manager(GUARD_TIMER)
    need(guard["ActiveState"] == "active" and guard["InvocationID"] == actor["guard_timer_invocation_id"],
         "signed-tail guard timer changed")
    candidates = sorted(root.glob("sample-*.json"), key=lambda p: p.stat().st_mtime_ns, reverse=True)
    for file in candidates[:6]:
        ref = frozen(file)
        evidence = checked(ref)
        if evidence["producer_invocation_id"] != iid:
            continue
        bound_guard = evidence["producer"]
        observed = evidence["root_physical_observation"]
        need(evidence["guard_sha256"] == GUARD_SHA and evidence["plan_sha256"] == plan_pin["sha256"]
             and bound_guard["invocation_id"] == iid and bound_guard["pid"] == actor["producer_pid"]
             and bound_guard["cgroup"] == GROUP and bound_guard["restarts"] == 0
             and evidence["producer_stop_enabled"] and evidence["trip_reason"] is None
             and not evidence["root_physical_observation_error"] and not evidence["worker_observation_error"]
             and observed["maximum_physical_bytes"] == CAP and not observed["exceeds_budget"]
             and evidence["available_bytes"] >= evidence["minimum_free_bytes"] == plan["minimum_free_bytes"]
             and 0 <= time.time() - evidence["recorded_unix_seconds"] <= 90,
             "signed tail lacks current invocation-bound protection")
        return evidence, ref, plan
    raise ValueError("signed tail lacks a matching guard sample")


def live_owner(checked, frozen, launch, actor, unit):
    iid, pid = actor["producer_invocation_id"], actor["producer_pid"]
    need(actor["producer_unit"] == UNIT and actor["boot_id"] == Path(
             "/proc/sys/kernel/random/boot_id").read_text().strip()
         and unit["Id"] == UNIT and unit["InvocationID"] == iid != OLD_IID and pid > 1
         and unit["MainPID"] == str(pid) and unit["ControlGroup"] == GROUP and not unit["Job"]
         and unit["ActiveState"] == "active" and unit["SubState"] == "running"
         and unit["MemoryMax"] == str(48 * G) and unit["MemorySwapMax"] == "0"
         and unit["CPUQuotaPerSecUSec"] == "2s" and ticks(pid) == actor["start_ticks"],
         "foreign signed-tail invocation or compute controls")
    proc = Path("/proc") / str(pid)
    argv = proc.joinpath("cmdline").read_bytes().decode().rstrip("\0").split("\0")
    need(argv in (launch["gate"], launch["executable"]), "signed-tail producer command changed")
    intent = checked(actor["intent"])
    lease = checked(intent["lease"])
    need(intent["unit"] == lease["unit"] == UNIT and intent["interface"] == INTERFACE
         and lease["donor"] == DONOR and lease["enrollment"] == intent["enrollment"],
         "different signed-tail compute lease or enrollment")
    barrier = Path(intent["barrier"])
    meta = barrier.lstat()
    projected = proc / "root" / ALIAS.relative_to("/") / "barrier"
    need(barrier.resolve(strict=True) == barrier and (meta.st_uid, stat.S_IMODE(meta.st_mode)) == (0, 0o755)
         and barrier.samefile(projected) and os.statvfs(projected).f_flag & os.ST_RDONLY,
         "live signed-tail release directory is not a read-only projection")
    scratch = proc / "root" / RUN.relative_to("/") / "scratch"
    scratch_meta = scratch.stat()
    mount = os.statvfs(scratch)
    mounts = dict(disk_device=RUN.stat().st_dev, scratch_device=scratch_meta.st_dev)
    need(mounts["disk_device"] != mounts["scratch_device"] and mount.f_frsize * mount.f_blocks == 44 * G,
         "signed tail lost its separated scratch budget")
    need(actor["mounts"] == mounts, "signed-tail scratch or backing device changed")
    guard, guard_pin, plan = guard_sample(checked, frozen, actor)
    allow = barrier / "allow"
    grant_path = BASE / "GRANT.json"
    grant_pin = None
    if os.path.lexists(allow):
        m = allow.lstat()
        need(stat.S_ISREG(m.st_mode) and (m.st_uid, stat.S_IMODE(m.st_mode), m.st_nlink) == (0, 0o444, 1)
             and allow.read_bytes() == iid.encode(), "foreign signed-tail barrier release")
        grant_pin = frozen(grant_path)
        grant = checked(grant_pin)
        post = checked(grant["postguard"])
        need(grant["held"] == frozen(BASE / "HELD_OWNER.json") and grant["iid"] == iid
             and grant["enrollment"] == lease["enrollment"] == post["enrollment"]
             and post["held_invocation"] == iid and post["fits"] and post["phase"] == "postguard"
             and not grant["canonical_publication_authorized"],
             "foreign signed-tail grant or held quote")
    else:
        need(argv == launch["gate"] and not guard["workers"] and not os.path.lexists(grant_path),
             "signed tail crossed its release barrier without a grant")
    worker = None
    if guard["workers"]:
        ((worker_pid, vmas),) = guard["workers"]
        exe = Path("/proc") / str(worker_pid) / "exe"
        path = str(exe.readlink())
        need(grant_pin and argv == launch["executable"] and 0 < vmas <= 3_500_000
             and Path(path).name == "historical-worker" and Path(path).is_relative_to(RUN / "scratch")
             and exe.stat().st_dev == scratch_meta.st_dev
             and (Path("/proc") / str(worker_pid) / "cgroup").read_text().strip() == "0::" + GROUP,
             "foreign signed-tail worker")
        worker = dict(pid=worker_pid, path=path, start_ticks=ticks(worker_pid))
    phase = "worker" if worker else "bootstrap" if grant_pin else "held"
    return dict(phase=phase, guard=guard_pin, guard_plan=actor["guard_plan"], release=grant_pin, worker=worker,
                lease=intent["lease"], enrollment=lease["enrollment"], mounts=mounts, floor=plan["minimum_free_bytes"])


def terminal_owner(checked, frozen, actor):
    ref = frozen(BASE / "TERMINAL.json")
    closure = checked(ref)
    iid = actor["producer_invocation_id"]
    intent = checked(actor["intent"])
    grant_ref = frozen(BASE / "GRANT.json")
    grant = checked(grant_ref)
    pid1 = closure["pid1"]
    manifest = checked(closure["manifest"])
    end = manifest["terminal"]
    need(closure["held"] == grant["held"] == frozen(BASE / "HELD_OWNER.json")
         and closure["grant"] == grant_ref and closure["invocation"] == grant["iid"] == iid
         and pid1["MESSAGE_ID"] == SUCCESS and closure["guard_drained"]
         and not closure["canonical_writes"] and not closure["resource_credit_bytes"]
         and end["slot"] == LAST and end["bank_hash"] == END_BANK and end["last_blockhash"] == END_POH
         and end["slot_complete"], "signed-tail terminal does not bind the finalized Bank and PoH")
    expected = subprocess.check_output(
        ("/usr/bin/journalctl", "-q", "--no-pager", "-o", "json", "_UID=0", "_PID=1",
         "_BOOT_ID=" + actor["boot_id"].replace("-", ""), "UNIT=" + UNIT, "INVOCATION_ID=" + iid,
         "MESSAGE_ID=" + SUCCESS), text=True, timeout=15)
    need(any(all(row.get(k) == v for k, v in pid1.items())
             for row in map(json.loads, expected.splitlines())), "signed-tail PID 1 exit is unproven")
    for unit in (UNIT, GUARD_TIMER, GUARD_SERVICE):
        idle(unit)
    return dict(phase="terminal", guard=None, guard_plan=actor["guard_plan"], release=grant_ref,
                worker=None, terminal=pid1, signed_terminal=ref, lease=intent["lease"],
                enrollment=intent["enrollment"], floor=0)


def current(checked, frozen):
    unit = manager(UNIT)
    held = BASE / "HELD_OWNER.json"
    if not os.path.lexists(held):
        idle(UNIT)
        idle(GUARD_TIMER)
        idle(GUARD_SERVICE)
        return None
    ref = frozen(held)
    actor = checked(ref)
    if unit["ActiveState"] in ("inactive", "failed"):
        state = terminal_owner(checked, frozen, actor)
    else:
        state = live_owner(checked, frozen, launch_profile(checked), actor, unit)
    need(manager(UNIT) == unit and frozen(held) == ref, "signed-tail producer changed during census")
    row = dict(epoch=169, unit=unit, actor=actor, held_owner=ref,
                producer_invocation_id=actor["producer_invocation_id"], terminal=None,
                native_diagnostic=None, observer_config=None, resource_credit_bytes=0,
                canonical_replay_claimed=False, archive_publication_authorized=False,
                transaction_replay_claimed=False)
    return row | state
