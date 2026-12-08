"""Start the epoch 227 strict overlap after the independent PoH verifier drains."""

import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import time

BASE = Path("/var/lib/jetstreamer")
KIT = BASE / "horizon227-98233224-retained-poh-prep-v1"
STATE = BASE / "horizon227-checkpoint-98233224-retained-production-v1"
RUN = STATE / "strict-overlap-run-v1"
COLLECTOR_BUILD = BASE / "horizon266-115114663-linked-controls-v2"
RECOVERY_RELEASE = BASE / "horizon-foundation-v858-native-recovery-v1/acceptance.json"
RECOVERY_PROJECTION_RELEASE = BASE / "horizon-foundation-v858-native-recovery-v2/acceptance.json"
PREVIOUS_RELEASE = BASE / "horizon229-98977566-trace-fleet-v1/acceptance.json"
DISPATCH = "checkpoint-foundation-227-98233224-strict-overlap-v2.service"
UNIT = "qa-foundation-227-98233224-strict-overlap-v1.service"
RAM = 16 << 30
HOME = 128 << 20
FIELDS = "Id,ActiveState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax"


def release_for(command, predecessor, ref, bound):
    control = BASE / "horizon-seven-publication-controller-v222"
    original_entry = control / "foundation_v858_native_recovery.py"
    projection_entry = control / "foundation_v858_native_recovery_v2.py"
    is_projection = str(projection_entry) + " run ;" in command
    if not is_projection and str(original_entry) + " run ;" not in command:
        return predecessor["release_for"](command, ref, bound)
    reference = ref(RECOVERY_RELEASE)
    release = bound(reference)
    assert release["schema"] == "foundation-v858-native-recovery-release-v1"
    assert release["admission_authorized"] is release["publication_authorized"] is False
    assert release["binding"] == release["cadence_entry"] == ref(original_entry)
    assert release["previous_release"] == ref(PREVIOUS_RELEASE)
    previous = bound(release["previous_release"])
    assert release["previous_binding"] == previous["binding"] and release["previous_fleet"] == previous["fleet"]
    assert release["file_cache"] == previous["file_cache"] == ref(release["file_cache"]["path"])
    evidence = bound(release["qualification"])
    assert evidence["schema"] == "foundation-v858-native-recovery-qualification-v1"
    assert evidence["same_cutoff_recovered"] is True
    assert evidence["admission_issued"] is evidence["publication_authorized"] is False
    for key in ("roster", "fleet", "build_drain"):
        assert evidence[key] == release[key] == ref(release[key]["path"])
    fleet = bound(evidence["accepted_fleet"], sealed=False)
    assert (fleet["first_epoch"], fleet["last_epoch"]) == (201, 300)
    assert fleet["observer_sha256"] == evidence["observer"]["sha256"]
    if is_projection:
        projected_ref = ref(RECOVERY_PROJECTION_RELEASE)
        projected = bound(projected_ref)
        assert projected["schema"] == "foundation-v858-native-recovery-v2-release-v1"
        assert projected["admission_authorized"] is projected["publication_authorized"] is False
        assert projected["binding"] == projected["cadence_entry"] == ref(projection_entry)
        assert projected["previous_release"] == reference and projected["previous_binding"] == release["binding"]
        assert projected["previous_fleet"] == release["fleet"]
        for key in ("fleet", "roster", "build_drain", "qualification", "collector", "file_cache"):
            assert projected[key] == release[key], key
        return projected_ref, projected
    return reference, release


def launch(ops, predecessor, inputs):
    ref, bound, props, run, seal, cpus = (ops[name] for name in ("ref","bound","props","run","seal","cpus"))
    window = predecessor["current_window"](ops, 145)
    if window is None:
        return None
    binding, release = release_for(window[0]["ExecStart"], predecessor, ref, bound)
    request = BASE / f"horizon262-foundation-roster-227-98233224-strict-{time.time_ns()}"
    query = subprocess.run([release["roster"]["path"],str(request),"--active-census"],text=True,capture_output=True,timeout=75)
    if query.returncode:
        if any(reason in query.stderr for reason in ("lock is busy","changed across","stale/future evidence")):
            return None
        raise RuntimeError(query.stderr)
    quote = json.loads(query.stdout)
    assert quote == ref(request / "roster.json")
    roster = bound(quote)
    cap = roster["capacity"]
    assert cap["fits"] and not roster["admission_issued"]
    assert predecessor["suffix_226_closed"](roster,bound(roster["fleet"],sealed=False))
    with (ops["CONTROL"] / "cycle.lock").open("rb") as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            return None
        if predecessor["current_window"](ops,145) != window:
            return None
        assert 0 <= time.time() - roster["recorded_unix_seconds"] < 90
        owners = {unit:props(unit,FIELDS) for unit in roster["owners"]}
        assert all(current == {k:roster["owners"][unit]["systemd"][k] for k in current}
                   for unit,current in owners.items())
        guards = {}
        for row in roster["periodic_guards"].values():
            assert props(row["timer"],"ActiveState,InvocationID,Unit") == {
                "ActiveState":"active","InvocationID":row["timer_invocation_id"],"Unit":row["unit"]}
            guards[row["unit"]] = props(row["unit"],"AllowedCPUs")
        live = {line.split()[0] for line in run("systemctl","list-units","--type=service",
            "--state=running,activating","--plain","--no-legend").splitlines() if line.startswith(
                ("epoch","qa-","horizon-","foundation-","archive-","jetstreamer-","gent-foundation","checkpoint-foundation"))}
        support = {}
        known = {
            "qa-229-hourly-98977566-disk-trace-controller-v1.service": (
                BASE/"horizon229-98977566-trace-fleet-v1/controller-launch.json",2560<<20,64<<20),
            "epoch266-window-115114663-retained-terminal-v1.service": (
                BASE/"horizon266-window-115063170-115114663-retained-runtime-v1/terminal-watcher-live.json",1<<30,64<<20),
        }
        for unit in live - owners.keys() - guards.keys() - {DISPATCH}:
            if unit not in known:
                print(f"waiting for strict overlap roster ownership of {unit}", flush=True)
                return None
            receipt, memory, disk = known[unit]
            recorded = ref(receipt)
            proof = bound(recorded)
            current = props(unit,FIELDS)
            assert proof["publication_authorized"] is False
            assert current == {key:proof["owner"][key] for key in current}
            assert current["MemorySwapMax"] == "0" and int(current["MemoryMax"]) == memory
            support[unit] = {"owner":current,"receipt":recorded,"memory_bytes":memory,"home_bytes":disk}
        self_owner = props(DISPATCH,FIELDS)
        assert self_owner["InvocationID"] == os.environ["INVOCATION_ID"] and int(self_owner["MainPID"]) == os.getpid()
        assert self_owner["MemoryMax"] == str(256<<20) and self_owner["MemorySwapMax"] == "0"
        protected = {46,47,110,111}
        if any(not cpus(owner["AllowedCPUs"]).isdisjoint(protected)
               for owner in (*owners.values(),*guards.values(),self_owner,*(row["owner"] for row in support.values()))):
            return None
        for cpu in (46,47):
            assert cpus(Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list").read_text()) == {cpu,cpu+64}
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                mask = os.sched_getaffinity(int(task.name))
                if len(mask) != os.cpu_count() and not mask.isdisjoint(protected) and (task/"cmdline").read_bytes():
                    return None
            except (ProcessLookupError,FileNotFoundError):
                continue
        fs = os.statvfs(STATE)
        assert STATE.stat().st_dev == roster["filesystem_device"]
        live_memory = next(int(line.split()[1])*1024 for line in Path("/proc/meminfo").read_text().splitlines()
                           if line.startswith("MemAvailable:"))
        memory = RAM + (256 << 20) + sum(row["memory_bytes"] for row in support.values())
        disk = HOME + sum(row["home_bytes"] for row in support.values())
        if (min(fs.f_bavail*fs.f_frsize,cap["available_disk_bytes"]) < disk + cap["required_disk_bytes"]
                or min(live_memory,cap["available_memory_bytes"]) < memory + cap["required_remaining_memory_bytes"]
                or cap["host_total_memory_bytes"] < memory + cap["required_hard_memory_bytes"]):
            return None
        for item in inputs.values():
            assert ref(item["path"]) == item
        assert props(UNIT,"LoadState,ActiveState,Job") == {"LoadState":"not-found","ActiveState":"inactive","Job":""}
        RUN.mkdir(mode=0o700)
        admission = seal(RUN/"admission.json",{
            "schema":"foundation-epoch227-98233224-strict-overlap-admission-v1","inputs":inputs,
            "roster":quote,"release":binding,"support":support,"ram_bytes":RAM,"disk_bytes":HOME,
            "publication_authorized":False,
        })
        output = RUN/"result.json"
        flags = ("AllowedCPUs=46-47","CPUAffinity=46-47","MemoryMax=16G","MemorySwapMax=0",
                 "RuntimeMaxSec=900","LimitFSIZE=8M","PrivateNetwork=yes","ProtectHome=read-only",
                 "ProtectSystem=strict","NoNewPrivileges=yes","UMask=0077",f"ReadWritePaths={RUN}",
                 f"StandardOutput=append:{output}","TemporaryFileSystem=/tmp:size=512M,noswap,mode=1777")
        run("systemd-run","--quiet","--service-type=exec","--unit="+UNIT,
            *("--property="+flag for flag in flags),"--setenv=RUST_MIN_STACK=67108864","--",inputs["binary"]["path"],
            "compare-227-98233224-retained-overlap",inputs["terminal"]["sha256"],inputs["poh"]["sha256"])
        owner = props(UNIT,FIELDS)
        assert owner["ActiveState"] == "active" and owner["AllowedCPUs"] == "46-47"
        assert (owner["MemoryMax"],owner["MemorySwapMax"]) == (str(RAM),"0")
        return seal(RUN/"launch.json",{
            "admission":admission,"owner":owner,"publication_authorized":False,
        })


def main():
    assert __debug__ and os.geteuid() == 0
    os.umask(0o077)
    ops = runpy.run_path(str(BASE/"horizon224-231-retained-overlap-actors-v1/overlap-v16.py"))
    ref,bound,props,seal = (ops[name] for name in ("ref","bound","props","seal"))
    prior = bound(ref(KIT/"protected-226-ready-pair-installation.json"))
    assert prior["binding"] == ref(prior["binding"]["path"])
    predecessor = runpy.run_path(prior["binding"]["path"])
    verified = ref(STATE/"verification-run-v1/verified-drain.json")
    proof = bound(verified)
    poh = bound(proof["completion"])
    terminal = ref(STATE/"terminal.json")
    assert poh["terminal"] == terminal and poh["full_poh_verified"] and poh["positions"] == 15_869
    assert proof["publication_authorized"] is poh["publication_authorized"] is False
    build_drain = ref(COLLECTOR_BUILD/"verified-drain.json")
    build = bound(bound(build_drain)["build"])
    binary = build["artifacts"]["horizon266-overlap-compare"]
    assert binary["sha256"] == "d5a2ea9436d002a0c9d27f45d724298f34f4ae4809f9767b5839a03269cb6f97"
    assert build["compiled_sources"]["tools/horizon266-overlap-compare/src/checkpoint227_overlap.rs"] == (
        "c9a7125e5e0ba513da5fd81c4f2adcf169a1fe93a5f010f960f259682b645343")
    inputs = {"terminal":terminal,"poh":proof["completion"],"poh_drain":verified,
              "binary":binary,"build_drain":build_drain}
    deadline = time.monotonic() + 2700
    while time.monotonic() < deadline:
        started = launch(ops,predecessor,inputs)
        if started is not None:
            break
        time.sleep(20)
    else:
        raise TimeoutError("epoch 227 strict overlap admission window did not open")
    invocation = bound(started)["owner"]["InvocationID"]
    while time.monotonic() < deadline + 940:
        current = props(UNIT,"ActiveState,Result")
        if current["ActiveState"] != "active":
            _, cursor = ops["closed"](UNIT,invocation)
            output = RUN/"result.json"
            output.chmod(0o400)
            result = ref(output)
            report = bound(result)
            assert report["strict_overlap_accepted"] is True and report["publication_authorized"] is False
            assert report["successor_verification"] == inputs["poh"] and report["successor_terminal"] == terminal
            assert (report["first_slot"],report["last_slot"],report["positions"]) == (98_217_356,98_225_281,7_926)
            print(json.dumps(seal(RUN/"completion.json",{
                "launch":started,"pid1_success_cursor":cursor,"result":result,
                "compared_positions":7_926,"publication_authorized":False,
            })),flush=True)
            return
        time.sleep(10)
    raise TimeoutError("epoch 227 strict overlap did not drain")


if __name__ == "__main__":
    main()
