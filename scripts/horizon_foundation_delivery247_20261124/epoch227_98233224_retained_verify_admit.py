"""Admit and reconcile private verification of the exact retained epoch 227 replay."""

import fcntl
import json
import os
from pathlib import Path
import runpy
import sys
import time

BASE = Path("/var/lib/jetstreamer")
KIT = BASE / "horizon227-98233224-retained-poh-prep-v1"
STATE = BASE / "horizon227-checkpoint-98233224-retained-production-v1"
RUN = STATE / "verification-run-v1"
VERIFY = KIT / "verify.py"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
CADENCE = "foundation-publication-cadence-v222.service"
VERIFIER = "qa-foundation-227-98233224-private-verification-v1.service"
DISPATCH = "checkpoint-foundation-227-98233224-retained-poh-admission-v1.service"
WATCHER = "qa-227-checkpoint-98233224-retained-controller-v1.service"
SOURCES = (
    BASE / "horizon227-98233224-retained-observer-v3/acceptance.json",
    BASE / "horizon-foundation-v856-native-recovery-v1/acceptance.json",
    BASE / "horizon-foundation-v856-native-recovery-v2/acceptance.json",
    BASE / "horizon266-window-115114663-retained-fleet-v1/acceptance.json",
    BASE / "horizon229-98977566-trace-fleet-v1/acceptance.json",
    BASE / "horizon264-114079612-retained-split-fleet-v2/acceptance.json",
)
INVOCATION = "f8d008845b574f0ca4c0bfd2f296273c"
WATCHER_IID = "7d2ab9578d6646e5be136d868fcdbd2d"
CPU = {46, 47}
SIBLINGS = {46, 47, 110, 111}
RAM = 8 << 30
HOME = 64 << 20
FIELDS = "Id,ActiveState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax"
STATUS = "ActiveState,Job,Result,ExecStart,InvocationID"


def release_for(command, ref, bound):
    for path in SOURCES:
        if not path.is_file():
            continue
        binding = ref(path)
        release = bound(binding)
        if release["binding"]["path"] + " run ;" not in command:
            continue
        assert release["publication_authorized"] is False
        assert release["admission_authorized"] is False
        assert ref(release["binding"]["path"]) == release["binding"]
        assert ref(release["roster"]["path"]) == release["roster"]
        qualification = bound(release["qualification"])
        if release["schema"] in {
            "foundation-v856-native-recovery-release-v1", "foundation-v856-native-recovery-v2-release-v1",
        }:
            assert qualification["schema"] == "foundation-v856-native-recovery-qualification-v1"
            assert qualification["same_cutoff_recovered"]
            assert qualification["admission_issued"] is qualification["publication_authorized"] is False
            assert qualification["roster"] == release["roster"]
        else:
            assert qualification["same_cutoff_equivalent"]
        return binding, release
    raise RuntimeError("installed cadence entry has no verified retained verifier binding")


def current_window(ops, deadline=150):
    # Only the census, fit recheck and launch need the quiet cadence window.
    # The private verifier itself has disjoint CPUs and a separate bounded unit.
    props, run = ops["props"], ops["run"]
    cadence = props(CADENCE, STATUS)
    if cadence["ActiveState"] != "inactive" or cadence["Job"] or cadence["Result"] != "success":
        return None
    assert props(ops["TIMER"], "ActiveState,InvocationID,Unit") == {
        "ActiveState":"active", "InvocationID":ops["TIMER_IID"], "Unit":CADENCE,
    }
    tick = run("busctl", "get-property", "org.freedesktop.systemd1",
        "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
        "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic")
    monotonic = int(tick.split()[1])
    return (cadence, monotonic) if monotonic / 1e6 - time.monotonic() > deadline else None


def suffix_226_closed(roster, fleet):
    cap = roster["capacity"]
    if cap["protected_226_suffix_state"] == "verified-closed":
        return True
    if (cap["protected_226_suffix_state"] != "outside-quote"
            or cap["pending_suffix226_disk_bytes"] != 0 or cap["pending_suffix226_memory_bytes"] != 0
            or any(roster[name] is not None for name in (
                "active_delivery_226_claim", "active_suffix_226_registration", "active_assembly_226_registration",
                "active_verification_226_launch", "active_holding_226_launch",
            ))):
        return False
    rows = [row for row in fleet["inventory"]["entries"] if row["epoch"] == 226]
    if len(rows) != 1:
        return False
    pair, = rows
    digest = pair["sidecar_sha256"]
    return (pair["state"] == "ready-pair" and isinstance(digest, str) and len(digest) == 64
            and pair["archive_metadata_sha256"] == digest)


def admit(ops):
    ref, bound, props, run, seal, cpus = (ops[k] for k in ("ref","bound","props","run","seal","cpus"))
    launch_path = RUN / "launch.json"
    if launch_path.is_file():
        return ref(launch_path)
    first = current_window(ops)
    if first is None:
        return None
    release_ref, release = release_for(first[0]["ExecStart"], ref, bound)
    preparation = ref(KIT / "verification-preparation.json")
    prepared = bound(preparation)
    assert prepared["schema"] == "foundation-epoch227-98233224-private-verification-preparation-v1"
    assert prepared["publication_authorized"] is False
    assert prepared["terminal"] == ref(STATE / "terminal.json")
    terminal = bound(prepared["terminal"])
    assert terminal["invocation_id"] == INVOCATION and terminal["exit_status"] == 0
    assert terminal["guard_drained"] and terminal["producer_drained"] and terminal["terminal_checkpoint_verified"]
    _, watcher_exit = ops["closed"](WATCHER, WATCHER_IID)
    assert watcher_exit == prepared["watcher_pid1"]
    assert prepared["expected_positions"] == 15_869 and prepared["expected_blocks"] == 14_800
    assert prepared["reader"] == ref(prepared["reader"]["path"])
    assert prepared["reader_equivalence"]["private_verification_only"] is True

    request = BASE / f"horizon262-foundation-roster-227-98233224-poh-{time.time_ns()}"
    census = json.loads(run(release["roster"]["path"], str(request), "--active-census", timeout=75))
    assert census == ref(request / "roster.json")
    roster = bound(census)
    cap = roster["capacity"]
    assert cap["fits"] and suffix_226_closed(roster, bound(roster["fleet"], sealed=False))
    assert not roster["admission_issued"]
    with (ops["CONTROL"] / "cycle.lock").open("rb") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return None
        if current_window(ops) != first:
            return None
        assert 0 <= time.time() - roster["recorded_unix_seconds"] < 90
        assert ref(release_ref["path"]) == release_ref
        owners = {name: props(name, FIELDS) for name in roster["owners"]}
        assert all(row == {key: roster["owners"][name]["systemd"][key] for key in row} for name,row in owners.items())
        guards = {}
        for row in roster["periodic_guards"].values():
            assert props(row["timer"], "ActiveState,InvocationID,Unit") == {
                "ActiveState":"active","InvocationID":row["timer_invocation_id"],"Unit":row["unit"],
            }
            guards[row["unit"]] = props(row["unit"], "AllowedCPUs")
        active = {line.split()[0] for line in run("systemctl", "list-units", "--type=service",
            "--state=running,activating", "--plain", "--no-legend", "--no-pager").splitlines()
            if line.startswith(("epoch","qa-","horizon","foundation","archive-","jetstreamer-",
                                "gent-foundation","checkpoint-foundation"))}
        assert DISPATCH in active
        self_owner = props(DISPATCH, FIELDS)
        assert self_owner["InvocationID"] == os.environ["INVOCATION_ID"] and int(self_owner["MainPID"]) == os.getpid()
        assert self_owner["MemoryMax"] == str(256 << 20) and self_owner["MemorySwapMax"] == "0"
        extras = {}
        for name, relative, schema, core, ram, disk in (
            ("qa-229-hourly-98977566-disk-trace-controller-v1.service",
             "horizon229-98977566-trace-fleet-v1/controller-launch.json",
             "foundation-epoch229-98977566-trace-controller-launch-v1", "9", 2560 << 20, 64 << 20),
            ("epoch266-window-115114663-retained-terminal-v1.service",
             "horizon266-window-115063170-115114663-retained-runtime-v1/terminal-watcher-live.json",
             "foundation-epoch266-115114663-terminal-watcher-v1", "15", 1 << 30, 64 << 20),
        ):
            if name in active - owners.keys() - guards.keys():
                binding = ref(BASE / relative)
                started = bound(binding)
                current = props(name, FIELDS)
                assert started["schema"] == schema and started["publication_authorized"] is False
                assert current == {key: started["owner"][key] for key in current}
                assert (current["ActiveState"], current["AllowedCPUs"], current["MemoryMax"], current["MemorySwapMax"]) == (
                    "active", core, str(ram), "0",
                )
                extras[name] = {"owner": current, "disk_bytes": disk, "receipt": binding}
        supplemental = ops["supplemental"](active - {DISPATCH} - extras.keys(), owners, guards)
        supplemental.update(extras)
        supplemental[DISPATCH] = {"owner":self_owner,"disk_bytes":0}
        actors = (*owners.values(), *guards.values(), *(row["owner"] for row in supplemental.values()))
        if any(not cpus(row["AllowedCPUs"]).isdisjoint(SIBLINGS) for row in actors):
            return None
        for cpu in CPU:
            topology = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
            assert cpus(topology.read_text().strip()) == {cpu,cpu+64}
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                mask = os.sched_getaffinity(int(task.name))
                if len(mask) != os.cpu_count() and not mask.isdisjoint(SIBLINGS) and (task/"cmdline").read_bytes():
                    return None
            except (FileNotFoundError, ProcessLookupError):
                continue
        filesystem = os.statvfs(STATE)
        assert STATE.stat().st_dev == roster["filesystem_device"]
        support_ram = sum(int(row["owner"]["MemoryMax"]) for row in supplemental.values())
        support_home = sum(row["disk_bytes"] for row in supplemental.values())
        home = min(cap["available_disk_bytes"], filesystem.f_bavail * filesystem.f_frsize)
        mem = next(int(line.split()[1]) * 1024 for line in Path("/proc/meminfo").read_text().splitlines()
                   if line.startswith("MemAvailable:"))
        margin = home - cap["required_disk_bytes"] - support_home - HOME
        if (margin < 0 or cap["required_hard_memory_bytes"] + support_ram + RAM > cap["host_total_memory_bytes"]
                or cap["required_remaining_memory_bytes"] + support_ram + RAM > min(cap["available_memory_bytes"],mem)):
            return None
        assert props(VERIFIER,"ActiveState,LoadState,Job") == {"ActiveState":"inactive","LoadState":"not-found","Job":""}
        assert not RUN.exists()
        RUN.mkdir(mode=0o700)
        admission = seal(RUN / "admission.json", {
            "schema":"foundation-epoch227-adjacent-private-verification-admission-v1",
            "fit":census,"terminal":prepared["terminal"],"producer_invocation":INVOCATION,
            "preparation":preparation,"actor":ref(VERIFY),"account_updates":prepared["reader_equivalence"]["branch"],
            "cpus":sorted(CPU),"terminal_watcher_pid1":watcher_exit,"excluded_cores":sorted(SIBLINGS-CPU),
            "ram_bytes":RAM,"disk_bytes":HOME,"disk_margin_bytes":margin,
            "minimum_free_bytes":cap["guard_floor_bytes"],"supplemental":supplemental,
            "roster_release":release_ref,"publication_authorized":False,
        })
        properties = ("AllowedCPUs=46-47","CPUAffinity=46-47","MemoryMax=8G","MemorySwapMax=0",
                      "RuntimeMaxSec=660","PrivateNetwork=yes","NoNewPrivileges=yes","ProtectHome=read-only",
                      "ProtectSystem=strict",f"ReadWritePaths={RUN}","TemporaryFileSystem=/tmp:size=256M,noswap,mode=1777",
                      "UMask=0077")
        run("systemd-run","--quiet","--service-type=exec","--unit="+VERIFIER,
            *("--property="+item for item in properties),"/usr/bin/python3","-IB",str(VERIFY),"--verify")
        owner = props(VERIFIER,FIELDS)
        assert owner["ActiveState"] == "active" and owner["AllowedCPUs"] == "46-47"
        assert owner["MemoryMax"] == str(RAM) and owner["MemorySwapMax"] == "0"
        return seal(launch_path,{"admission":admission,"owner":owner,"publication_authorized":False})


def close(ops, launch):
    ref, bound, props, seal = (ops[k] for k in ("ref","bound","props","seal"))
    started = bound(launch)
    deadline = time.monotonic() + 690
    while time.monotonic() < deadline:
        state = props(VERIFIER,"ActiveState,Result,MainPID,ControlGroup")
        if state == {"ActiveState":"inactive","Result":"success","MainPID":"0","ControlGroup":""}:
            _, cursor = ops["closed"](VERIFIER,started["owner"]["InvocationID"])
            completion = ref(RUN / "completion.json")
            proof = bound(completion)
            assert proof["producer_invocation"] == INVOCATION
            assert proof["verifier_invocation"] == started["owner"]["InvocationID"]
            assert proof["verified"] and proof["full_poh_verified"] and proof["publication_authorized"] is False
            assert (proof["positions"],proof["blocks"]) == (15_869,14_800)
            admission = bound(started["admission"])
            assert proof["terminal"] == admission["terminal"] and proof["preparation"] == admission["preparation"]
            return seal(RUN / "verified-drain.json", {
                "completion":completion,"launch":launch,"pid1_success_cursor":cursor,
                "publication_authorized":False,
            })
        assert state["ActiveState"] == "active",state
        time.sleep(5)
    raise TimeoutError("the exact epoch 227 verifier did not close within its runtime bound")


def main():
    assert __debug__ and os.getuid() == 0 and sys.argv[1:] == ["--await-and-verify"]
    os.umask(0o077)
    ops = runpy.run_path(str(HELPER))
    deadline = time.monotonic() + 5400
    while time.monotonic() < deadline:
        launch = admit(ops)
        if launch is not None:
            print(json.dumps(close(ops,launch)),flush=True)
            return
        time.sleep(20)
    raise TimeoutError("no fit window for the epoch 227 private PoH verification")


if __name__ == "__main__":
    main()
