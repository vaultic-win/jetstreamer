"""Check or retire the exact epoch 227 archive after protected custody closes."""
import argparse
import fcntl
from hashlib import file_digest
import json
import os
from pathlib import Path
import subprocess
import time

BASE = Path("/var/lib/jetstreamer")
KIT = Path(__file__).resolve().parent
BUILD = Path('/var/lib/jetstreamer/horizon264-114058310-scratch384-controls-build-v1')
CUSTODY = BASE / "horizon227-98178132-archive-custody-v1"
HOLDING = BASE / "horizon-foundation-closed-private-holding-v1"
OUT = BASE / "horizon227-98178132-retirement-v7"
CONTROL = BASE / "horizon-seven-publication-controller-v222"
CADENCE = "foundation-publication-cadence-v222"
PARK = "foundation-227-98178132-archive-custody-v1.service"
ARCHIVE_SHA = "095182cde3e2139798e22a4f06ab99b55126f65fce3d53f3708d30503e18ab1d"
RAM, DISK = 4 << 30, 64 << 20
SIBLINGS = {14, 15, 78, 79}
WATCHERS = {
    "epoch264-114058310-split-terminal-v4.service": ("horizon264-114058310-split-v4", "45"),
    "epoch264-114058310-split-terminal-v3.service": ("horizon264-114058310-split-v3", "45"),
    "epoch296-retained-128258593-split-terminal-v1.service": ("horizon296-128258593-retained-split-v1", "27"),
}



def run(*args, timeout=24):
    return subprocess.check_output(args, text=True, timeout=timeout).strip()


def props(unit, keys):
    return dict(row.split("=", 1) for row in run("systemctl", "show", unit, "-p", keys).splitlines())


def ref(path):
    with path.open("rb") as stream:
        return {"path": str(path), "sha256": file_digest(stream, "sha256").hexdigest()}


def read(path):
    return json.loads(path.read_bytes())


def seal(path, data):
    with path.open("x") as stream:
        json.dump(data, stream, indent=2, sort_keys=True)
        stream.write("\n")
        stream.flush(); os.fchmod(stream.fileno(), 0o400); os.fsync(stream.fileno())
    return ref(path)


def drained(unit, invocation):
    assert props(unit, "ActiveState,MainPID,ControlGroup,Job,Result") == {
        "ActiveState": "inactive", "MainPID": "0", "ControlGroup": "", "Job": "", "Result": "success"}
    assert not (Path("/sys/fs/cgroup/system.slice") / unit).exists()
    event = json.loads(run("journalctl", "-b", "--no-pager", "-n", "1", "-o", "json", "_PID=1", "_UID=0",
                   f"UNIT={unit}", f"INVOCATION_ID={invocation}", "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448"))
    assert (event["UNIT"], event["INVOCATION_ID"]) == (unit, invocation)
    return event["__CURSOR"]


assert os.geteuid() == 0 and __debug__
os.umask(0o077)
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("phase", choices=("check", "apply"))
phase = parser.parse_args().phase
duration = 180 if phase == "check" else 360
building = read(BUILD / "launch.json")["owner"]
build = read(BUILD / "output/build.json")
assert build["invocation_id"] == building["InvocationID"]
build_exit = drained(building["Id"], building["InvocationID"])
actor, roster = BUILD / "output/jetstreamer-r2", BUILD / "output/horizon-native262-foundation-roster"
assert all(ref(path)["sha256"] == build["artifacts"][path.name]["sha256"] for path in (actor, roster))
park_ref, key_ref = ref(CUSTODY / "launch.json"), ref(CUSTODY / "live-key-identity.json")
park = read(Path(park_ref["path"]))
park_admission = read(Path(park["admission"]["path"]))
assert park_admission["schema"] == "foundation-epoch227-retained-archive-custody-admission-v1"
assert ref(Path(park_admission["timeout"]["path"])) == park_admission["timeout"]
verified_drain = read(CUSTODY / "verified-custody-drain.json")
assert verified_drain["launch"] == park_ref and not verified_drain["retirement_authorized"]
assert park_admission["binary"] == ref(actor)
prior_key = read(Path(key_ref["path"]))
assert prior_key["schema"] == "foundation-epoch227-98178132-park-key-identity-v1"
assert prior_key["launch"] == park_ref and prior_key["owner"] == park["actual"]
PARK_IID = park["actual"]["InvocationID"]
assert park["actual"]["Id"] == PARK and PARK_IID != "9a9136d975f743c99e1d2eaee79e88da"
park_exit = drained(PARK, PARK_IID)
custody_path = HOLDING / "receipts" / f"archive227-98178132-custody-{park['plan']['sha256']}.json"
custody = read(custody_path)
assert custody["plan"] == park["plan"] and custody["admission"] == park["admission"]
assert custody["invocation_id"] == PARK_IID and custody["manifest"]["plaintext_sha256"] == ARCHIVE_SHA
assert custody["manifest"]["plaintext_length"] == 7_014_055_775
pinned = park_admission["existing_ciphertext"]
assert custody["manifest"]["object_etag"] == pinned["etag"]
assert custody["manifest"]["ciphertext_length"] == pinned["length"]
assert custody["manifest"]["ciphertext_sha256"] == pinned["sha256"]
assert all(custody[key] is True for key in
           ("remote_authenticated_decryption_verified", "restored_plaintext_reread_verified", "local_source_revalidated"))
custody_ref = ref(custody_path)
if phase == "apply":
    prior = read(OUT / "check/launch.json")
    drained(prior["unit"], prior["invocation_id"])
    prior_result = read(OUT / "check/result.json")
    assert prior_result["status"] == "retirement-check-passed"
    assert prior_result["source_sha256_verified_this_check"] and not prior_result["mutation_performed"]
    assert prior_result["operation"]["custody"] == custody_ref
    assert prior_result["operation"]["source"] == custody["manifest"]["archive"]["path"]
assert verified_drain["custody"] == custody_ref
prior_release_ref = ref(BASE / "horizon230-99625903-retained-fleet-v1/acceptance.json")
assert prior_release_ref == park_admission["release"]
release = read(Path(prior_release_ref["path"]))
qualified = read(Path(release["qualification"]["path"]))
assert qualified["same_cutoff_equivalent"] and not qualified["admission_issued"]
assert qualified["roster"] == release["roster"] == ref(Path(release["roster"]["path"]))
roster = Path(release["roster"]["path"])
entry = Path(release["binding"]["path"])
assert ref(entry) == release["binding"]
active_cycle = props(CADENCE + ".service", "ExecStart")["ExecStart"]
assert str(entry) + " run" in active_cycle
destination = BASE / f"horizon262-foundation-roster-227-98178132-retire-{phase}-{time.time_ns()}"
census_ref = json.loads(run(roster, destination, "--active-census", timeout=70))
assert census_ref == ref(destination / "roster.json")
census = read(destination / "roster.json")
cap = census["capacity"]
unit = f"foundation-227-98178132-retirement-{phase}-v4.service"
out = OUT / phase
with (CONTROL / "cycle.lock").open("rb") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    assert props(CADENCE + ".service", "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}
    assert props(CADENCE + ".timer", "ActiveState,InvocationID") == {
        "ActiveState": "active", "InvocationID": "cc1f707a14444b70a3e0b19c134c044f"}
    deadline = run("busctl", "get-property", "org.freedesktop.systemd1",
                   "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
                   "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic")
    assert int(deadline.split()[1]) / 1_000_000 - time.monotonic() > duration + 60
    assert cap["fits"]
    suffix_state = cap["protected_226_suffix_state"]
    if suffix_state == "outside-quote":
        suffix = ref(BASE / "horizon226-suffix-v1/assembly-source-handoff.json")
        assert suffix["sha256"] == "0a3092438c7c4a521def4ebd8ffef42bf87299b01e587c94a14411a39f422a08"
        suffix_info = read(Path(suffix["path"]))
        assert not census["active_suffix_226_registration"] and not census["active_assembly_226_registration"]
        assert cap["pending_suffix226_disk_bytes"] == cap["pending_suffix226_memory_bytes"] == 0
        assert props(suffix_info["producer_unit"], "ActiveState,Job,MainPID,ControlGroup") == {
            "ActiveState": "inactive", "Job": "", "MainPID": "0", "ControlGroup": ""}
    else:
        assert suffix_state == "verified-closed"
    assert props(CADENCE + ".service", "ExecStart")["ExecStart"] == active_cycle
    assert not census["admission_issued"] and 0 <= time.time() - census["recorded_unix_seconds"] < 90
    for name, row in census["owners"].items():
        fields = "Id,ActiveState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax"
        assert props(name, fields) == {key: row["systemd"][key] for key in fields.split(",")}
    guards = {row["unit"]: row for row in census["periodic_guards"].values()}
    for name, row in guards.items():
        assert props(row["timer"], "ActiveState,InvocationID,Unit") == {
            "ActiveState": "active", "InvocationID": row["timer_invocation_id"], "Unit": name}
    active = {line.split()[0] for line in run("systemctl", "list-units", "--type=service", "--state=running,activating",
        "--plain", "--no-pager", "--no-legend").splitlines() if line.startswith(("epoch", "qa-", "foundation", "horizon"))}
    import runpy
    helper = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
    assert ref(helper)["sha256"] == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
    ops = runpy.run_path(str(helper))
    owners = {name: row["systemd"] for name, row in census["owners"].items()}
    periodic = {name: props(name, "AllowedCPUs") for name in guards}
    selector = "qa-foundation-296-restored-prefix-selection-v2.service"
    support = ops["supplemental"](active-{selector}, owners, periodic)
    if selector in active - owners.keys():
        candidate = BASE / "horizon296-virtual-assembly-inputs-v1/prefix-selection-run-v2/launch.json"
        launch = read(candidate)
        terms = read(Path(launch["admission"]["path"]))
        assert ref(Path(launch["admission"]["path"])) == launch["admission"]
        assert terms["schema"] == "foundation-epoch296-restored-prefix-selection-admission-v1"
        owner = props(selector, ",".join(launch["owner"]))
        assert owner == launch["owner"] and owner["AllowedCPUs"] == "30-31"
        assert owner["MemoryMax"] == str(8<<30) and owner["MemorySwapMax"] == "0"
        assert terms["ram_bytes"] == 8<<30 and terms["disk_bytes"] == 64<<20
        support[selector] = {"owner":owner,"disk_bytes":terms["disk_bytes"],"receipt":ref(candidate)}
    assert all(ops["cpus"](row["AllowedCPUs"]).isdisjoint(SIBLINGS)
               for row in (*owners.values(), *periodic.values(), *(x["owner"] for x in support.values())))
    extra_ram = sum(int(row["owner"]["MemoryMax"]) for row in support.values())
    extra_disk = sum(row["disk_bytes"] for row in support.values())
    for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
        try:
            affinity = os.sched_getaffinity(int(task.name))
            assert len(affinity) == os.cpu_count() or affinity.isdisjoint(SIBLINGS) or not (task / "cmdline").read_bytes(), task
        except (FileNotFoundError, ProcessLookupError):
            continue
    fs = os.statvfs(BASE)
    assert min(cap["available_disk_bytes"], fs.f_bavail * fs.f_frsize) >= cap["required_disk_bytes"] + DISK + extra_disk
    assert cap["host_total_memory_bytes"] >= cap["required_hard_memory_bytes"] + RAM + extra_ram
    assert cap["available_memory_bytes"] >= cap["required_remaining_memory_bytes"] + RAM + extra_ram
    out.mkdir(mode=0o700, parents=True)
    plan = seal(out / "plan.json", {
        "schema": "foundation-epoch227-encrypted-retained-archive-retirement-plan-v1",
        "mapping": ref(BASE / "horizon-r2-holding-foundation-node-01-user-mapping-v1/mapping.json"),
        "custody": custody_ref, "park_launch": park_ref, "park_key": key_ref,
        "local_private_retirement_authorized": phase == "apply",
    })
    admission = seal(out / "admission.json", {
        "phase": phase, "plan": plan, "binary": ref(actor), "owner_census": census_ref,
        "pre_retirement_available_bytes": fs.f_bavail * fs.f_frsize,
        "park_pid1_cursor": park_exit, "build_pid1_cursor": build_exit,
        "ram_bytes": RAM, "evidence_bytes": DISK, "publication_authorized": False,
    })
flags = ["AllowedCPUs=14-15", "MemoryMax=4G", "MemorySwapMax=0", "TasksMax=256", "NoNewPrivileges=yes", "OOMPolicy=kill",
         "LimitCORE=0", "UMask=0077", f"RuntimeMaxSec={duration}",
         "EnvironmentFile=/etc/jetstreamer/horizon-r2-upload.env",
         f"StandardOutput=append:{out}/result.json", "StandardError=journal"]
if phase == "check":
    flags.extend(("ProtectSystem=strict", "ProtectHome=read-only",
                  f"ReadWritePaths={out} {HOLDING / 'transition.lock'}"))
else:
    flags.append("ProtectSystem=full")
action = f"holding-foundation-227-98178132-{'check-retire' if phase == 'check' else 'retire'}"
run("systemd-run", "--quiet", "--service-type=exec", f"--unit={unit}",
    *(f"--property={flag}" for flag in flags), str(actor), action, plan["path"], "--spec-sha256", plan["sha256"],
    "--self-sha256", ref(actor)["sha256"])
owner = props(unit, "InvocationID,ActiveState,MainPID")
assert owner["ActiveState"] == "active" and int(owner["MainPID"]) > 1
print(json.dumps(seal(out / "launch.json", {"unit": unit, "invocation_id": owner["InvocationID"], "admission": admission})))
