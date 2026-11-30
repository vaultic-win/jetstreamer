"""Resume the 23:18 observation after the original V140 journal fallback failed."""
import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from checkpoint169_registration import need, shared
from checkpoint169_retry_price import change
from checkpoint169_turnover import latest_fleet, member_values, sealed_values
from derive143_bootstrap_retry import read_package
from following_prepare import git, read, reference, save, seal
from prepare_twelfth169_retry import KEY, OLD_ROUTE, Route
from qualify_adjacent_hourly170 import overlay
from stage_adjacent_hourly170 import persist_members
from stage_next_hourly170_cadence import lift

ROOT = Path("/var/lib/jetstreamer/horizon_runtime_data")
WRITERS = ROOT / "survivor172-cadence-20261122-v1"
STATE = Route.base / "cadence-recovery-2318"
WRITER = "horizon-archive-status-cadence-after172-20261120-v1.service"
OWNER = {"path": str(WRITERS / "FAILED166_CADENCE_V140_ACTIVE.json"),
         "sha256": "a0875f9cc1f402475320f104fcad81f6f6f25df44006205be0431e83698f6a70"}
HEAD = {"path": str(ROOT / "root224808-live166167170-20261130-v1/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
        "sha256": "7b53914f88c0191a53822be9a73cff66f82fb7d24da79c9f02656d0d47d539d8"}
SAMPLE_TIME = "2026-11-30T23:18:08Z"
FAILURE = "ValueError: unbound 169 worker"

TRANSITION = '''"""Carry the exact completed 23:18 observation into the repaired writer."""
from pathlib import Path

from evidence import BASE, bound, checked, need
from transition import clock
import transition_v140 as prior

V140_OWNER = None
V140_PACKAGE = None
V140_READY = None
RECOVERY = None
V140_SHA = V140_OWNER["sha256"]
V140_SEAL = V140_PACKAGE["sha256"]
assembly, adopt167_169 = prior.assembly, prior.adopt167_169
native_assignments = prior.native_assignments


def ready(api, head, seal):
    latest = max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
                 key=lambda path: path.stat().st_mtime_ns)
    owner = checked(V140_OWNER)
    inherited = checked(V140_READY)
    recovery = checked(RECOVERY)
    old, new = Path(V140_PACKAGE["path"]).parent, api["CURRENT"].parent
    need(head == bound(latest) == recovery["fleet"] and owner["ready"] == V140_READY
         and inherited["package"] == V140_PACKAGE and not owner["producer_mutations"]
         and owner["new"]["program"] == str(old / "status_cycle.py")
         and all(inherited[key] == value for key, value in prior.route.ready_fields(old).items()),
         "different V140 owner, retained sample or retry registration")
    fleet = checked(head)
    protected, closed = native_assignments(fleet)
    config, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample = clock(api, fleet, api["sealed"](config), timer, config)
    need(sample == recovery["sample"] and recovery["owner"] == V140_OWNER,
         "the interrupted observer no longer matches the V140 failure")
    copies = {key: bound(new / Path(value["path"]).name) for key, value in inherited.items()
              if key != "package" and isinstance(value, dict) and "path" in value
              and Path(value["path"]).parent == old}
    return inherited | copies | dict(
        package=seal, old_owner=V140_OWNER, fleet=head, config=config, timer=timer,
        completed_sample=sample, protected_private_assignments=protected, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), protected_167_publisher=adopt167_169.current(fleet),
        expired167_recovery=RECOVERY)


def validate(api, proposed, seal):
    need(ready(api, proposed["fleet"], seal) == proposed,
         "the interrupted V140 sample or active fleet changed before recovery")
'''


def journal(*matches):
    command = ["/usr/bin/journalctl", "-b", "-q", "--no-pager", "-o", "json", *matches]
    return list(map(json.loads, subprocess.check_output(command, timeout=15).splitlines()))


def failed_owner():
    old = read(OWNER)["new"]
    output = subprocess.check_output(
        ["/usr/bin/systemctl", "show", WRITER, "-p", "ActiveState", "-p", "MainPID",
         "-p", "ControlPID", "-p", "ControlGroup", "-p", "Job", "-p", "Result"], text=True)
    state = dict(row.split("=", 1) for row in output.splitlines())
    need(old["unit"] == WRITER and state == dict(ActiveState="failed", MainPID="0", ControlPID="0",
         ControlGroup="", Job="", Result="exit-code"), "V140 writer still active")
    event, = journal("_PID=1", "_UID=0", "UNIT=" + WRITER, "INVOCATION_ID=" + old["invocation_id"],
                     "MESSAGE_ID=98e322203f7a4ed290d09fe03c09fe15")
    report, = journal("_PID=" + str(old["pid"]), "_SYSTEMD_INVOCATION_ID=" + old["invocation_id"],
                      "MESSAGE=" + FAILURE)
    fleet = read(HEAD)
    config = read(fleet["sole_next_observer"])
    sample = reference(Path(config["output"]))
    native = read(sample)
    need(event["EXIT_CODE"] == "exited" and event["EXIT_STATUS"] == "1" and report["_BOOT_ID"] == event["_BOOT_ID"]
         and int(report["__REALTIME_TIMESTAMP"]) <= int(event["__REALTIME_TIMESTAMP"])
         and HEAD == latest_fleet() and native["recorded_at_utc"] == SAMPLE_TIME
         and native["cadence"]["configured_not_before_utc"] == SAMPLE_TIME,
         "different stopped V140 writer or original completed sample")
    return dict(owner=OWNER, fleet=HEAD, sample=sample, exit=event, exception=report)


def derive(revision, recovery):
    active = read(OWNER)
    ready = read(active["ready"])
    old = Path(ready["package"]["path"]).parent
    new = old.with_name("tools-cold168-retry5-failed166-v141-entry146")
    inherited = read_package(old, ready["package"]["sha256"])
    files = {name: member for name, member in inherited.items() if name != "SHA256SUMS"}

    def body(name):
        return files[name][0].decode()

    def write(name, text):
        compile(text, name, "exec")
        files[name] = text.encode(), inherited.get(name, (None, 0o444))[1]

    progress = KEY + "_progress.py"
    write(progress, change(body(progress), f'UNIT = "{OLD_ROUTE.unit}"', f'UNIT = "{Route.unit}"'))
    write("status_cycle.py", lift(body("status_cycle.py"), 140, 141))
    transition = TRANSITION
    for key, pin in (("V140_OWNER", OWNER), ("V140_PACKAGE", ready["package"]),
                     ("V140_READY", active["ready"]), ("RECOVERY", recovery)):
        transition = change(transition, key + " = None", key + " = " + repr(pin))
    write("transition_v141.py", transition)

    cutover = re.sub(r"(cutover|[vV])(139|140)(?!\d)", lambda match: match[1] + str(int(match[2]) + 1),
                     body("cutover140.py"))
    prior = read(read(ready["old_owner"])["ready"])["package"]
    cutover = change(cutover, prior["sha256"], ready["package"]["sha256"])
    write("cutover141.py", change(cutover, ready["old_owner"]["sha256"], OWNER["sha256"]))
    for name, count in (("full170_status.py", 1), ("cold170_status.py", 5), ("joint168_status.py", 3)):
        anchor = repr(old.name) + ")"
        write(name, change(body(name), anchor, repr(old.name) + ", " + repr(new.name) + ")", count))
    source = dict(source_commit=revision, previous_writer=OWNER, previous_package=ready["package"], recovery=recovery)
    files["SOURCE.json"] = (json.dumps(source, sort_keys=True) + "\n").encode(), 0o444
    return old, new, files


def stage(old, new, files, scratch):
    scratch.mkdir(mode=0o700, exist_ok=True)
    members = persist_members(scratch / "members", files, old)
    package = seal(new, members, scratch / "PLAN.json")
    need(sealed_values(package) == member_values(files), "different sealed writer recovery members")
    command = [sys.executable, "-IB", str(new / "status_cycle.py"),
               "--check-v141-handoff", HEAD["path"], HEAD["sha256"]]
    ready = json.loads(subprocess.check_output(command, timeout=90))
    need(ready["package"] == package and ready["old_owner"] == OWNER, "different startup proposal")
    return ready


def qualify_progress(new, failure):
    code = """
import json, runpy, sys
from pathlib import Path
from hashlib import sha256

def read(file, digest):
    raw = Path(file).read_bytes()
    assert sha256(raw).hexdigest() == digest
    return json.loads(raw)

route = runpy.run_path(sys.argv[1])["retry169_status"]
assert route.progress.UNIT == route.UNIT == sys.argv[6]
fleet, sample = read(*sys.argv[2:4]), read(*sys.argv[4:6])
row = route.live.current(fleet)
assert row["phase"] == "worker" and row["unit"]["InvocationID"] == sys.argv[7]
row["observer"] = dict(path=sys.argv[4], sha256=sys.argv[5])
bound = route.progress.reconcile(row, sample)
assert bound["producer_invocation_id"] == row["producer_invocation_id"]
try:
    route.progress.reconcile(dict(row, unit=dict(row["unit"], Id=sys.argv[8])), sample)
except ValueError as error:
    assert str(error) == "unbound 169 worker"
else:
    raise ValueError("journal fallback accepted the original stopped unit")
"""
    held = read(reference(Route.base / "split-v1/HELD_OWNER.json"))
    subprocess.run([sys.executable, "-IB", "-c", code, str(new / "status_cycle.py"),
                    HEAD["path"], HEAD["sha256"], failure["sample"]["path"], failure["sample"]["sha256"],
                    Route.unit, held["producer_invocation_id"], OLD_ROUTE.unit], timeout=55, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("fixture", "issue"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the writer recovery operator")
    os.umask(0o077)
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for name in (Path(__file__).name, "twelfth169_retry_writer.py"):
        path = HERE / name
        need(path.read_bytes() == git(repo, "show", f"{revision}:{path.relative_to(repo)}"), "unpublished recovery " + name)
    with shared.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        STATE.mkdir(mode=0o700, exist_ok=True)
        failure = failed_owner()
        receipt = STATE / "RECOVERY.json"
        if receipt.exists():
            recovery = reference(receipt)
            need(read(recovery) == failure, "different existing V140 failure receipt")
        else:
            recovery = save(receipt, failure)
        old, new, files = derive(revision, recovery)
        expected = sha256(json.dumps(member_values(files), sort_keys=True).encode()).hexdigest()
        if args.mode == "fixture":
            need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "use a private qualification namespace")
            subprocess.run(["mount", "-t", "tmpfs", "-o", "size=96M,noswap,mode=0700", "tmpfs", "/tmp"], check=True)
            overlay(Path("/tmp"), WRITERS)
            ready = stage(old, new, files, Path("/tmp") / "staging")
            need(ready["completed_sample"] == failure["sample"] and ready["expired167_recovery"] == recovery,
                 "different completed sample in the recovery proposal")
            qualify_progress(new, failure)
            result = save(STATE / "QUALIFICATION.json", dict(source=revision, recovery=recovery,
                          members_sha256=expected, handoff=ready, production_started=False))
        else:
            qualified = read(reference(STATE / "QUALIFICATION.json"))
            need(qualified["source"] == revision and qualified["recovery"] == recovery
                 and qualified["members_sha256"] == expected and not qualified["production_started"],
                 "recovery differs from the qualified writer")
            ready = stage(old, new, files, STATE / "staging")
            need(ready == dict(qualified["handoff"], package=ready["package"]), "recovery proposal changed after qualification")
            result = save(STATE / "READY.json", ready)
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
