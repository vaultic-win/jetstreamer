"""Recover the 02:48 Anza sample after the ninth epoch 143 worker drained during reconciliation."""
import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from checkpoint169_registration import need, shared
from checkpoint169_retry_price import change
from checkpoint169_turnover import latest_fleet, member_values, sealed_values
from derive143_bootstrap_retry import read_package
from following_prepare import git, read, reference, save, seal
from qualify_adjacent_hourly170 import overlay
from stage_adjacent_hourly170 import persist_members
from stage_next_hourly170_cadence import lift

ROOT = Path("/var/lib/jetstreamer/horizon_runtime_data")
WRITERS = ROOT / "survivor172-cadence-20261122-v1"
STATE = WRITERS / "cadence-recovery-0248-20261201-v1"
WRITER = "horizon-archive-status-cadence-after172-20261120-v1.service"
OWNER = {"path": str(WRITERS / "FAILED166_CADENCE_V145_ACTIVE.json"),
         "sha256": "3206f2309081dcdbc9faa1b3fc87456ba2fe4e31f92d6706f1f4939c682bdbf6"}
HEAD = {"path": str(ROOT / "root021808-live166167170-20261201-v1/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
        "sha256": "daa7ee7c104e4be36bfd6f2f13881937b512741e3d0cd1b5dcc99448fbb1243d"}
SAMPLE_TIME = "2026-12-01T02:48:08Z"
FAILURE = "ValueError: producer identity changed; reconcile guarded terminal/admission before consuming cadence"

TRANSITION = '''"""Carry the exact completed 02:48 observation into the repaired writer."""
from pathlib import Path

from types import SimpleNamespace

from evidence import BASE, bound, checked, need
from transition import clock
import transition_v145 as prior
import ninth_hourly143 as ninth
from first_hourly143 import PROCESS_SUCCESS

V145_OWNER = None
V145_PACKAGE = None
V145_READY = None
RECOVERY = None
V145_SHA = V145_OWNER["sha256"]
V145_SEAL = V145_PACKAGE["sha256"]
assembly, adopt167_169 = prior.assembly, prior.adopt167_169
def native_assignments(fleet):
    recovery = checked(RECOVERY)
    head, sample = recovery["fleet"], recovery["sample"]
    need(checked(head) == fleet, "different predecessor fleet for terminal recovery")
    profile = ninth.PROFILE
    previous = fleet[profile.field]
    context = SimpleNamespace(fleet=fleet, fleet_ref=head, sample_ref=sample)
    terminal = ninth.census(context, fleet[ninth.previous.PROFILE.field])
    outcome = terminal["native_terminal"]
    need(terminal["phase"] == "terminal"
         and terminal["held_owner"] == previous["held_owner"]
         and terminal["actor"] == previous["actor"]
         and outcome["invocation_id"] == "c3663fa6fd874553b298cdf18aca87b8"
         and outcome["message_id"] == PROCESS_SUCCESS
         and outcome == recovery["closed143"],
         "different epoch 143 terminal during observation")
    replacement = prior.route.live.current(fleet)
    need(prior.route.ours(replacement) and replacement["phase"] == "worker"
         and replacement["producer_invocation_id"] == "0aa2dfd481d2442b926a27c3b5d37d8f"
         and replacement["release"] and replacement["guard"],
         "different protected epoch 169 replacement")
    active = [row for row in fleet["actual_active_private_diagnostics"] if row != previous]
    view = dict(fleet, **{profile.field: terminal, prior.route.FIELD: replacement},
                actual_active_private_diagnostics=[*active, replacement])
    return prior.native_assignments(view)


def ready(api, head, seal):
    latest = max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
                 key=lambda path: path.stat().st_mtime_ns)
    owner = checked(V145_OWNER)
    inherited = checked(V145_READY)
    recovery = checked(RECOVERY)
    old, new = Path(V145_PACKAGE["path"]).parent, api["CURRENT"].parent
    need(head == bound(latest) == recovery["fleet"] and owner["ready"] == V145_READY
         and inherited["package"] == V145_PACKAGE and not owner["producer_mutations"]
         and owner["new"]["program"] == str(old / "status_cycle.py")
         and all(inherited[key] == value for key, value in prior.route.ready_fields(old).items()),
         "different V145 owner, retained sample or replay registration")
    fleet = checked(head)
    protected, closed = native_assignments(fleet)
    config, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample = clock(api, fleet, api["sealed"](config), timer, config)
    need(sample == recovery["sample"] and recovery["owner"] == V145_OWNER,
         "the interrupted observer no longer matches the V145 failure")
    copies = {key: bound(new / Path(value["path"]).name) for key, value in inherited.items()
              if key != "package" and isinstance(value, dict) and "path" in value
              and Path(value["path"]).parent == old}
    return inherited | copies | dict(
        package=seal, old_owner=V145_OWNER, fleet=head, config=config, timer=timer,
        completed_sample=sample, protected_private_assignments=protected, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), protected_167_publisher=adopt167_169.current(fleet),
        saved_sample_recovery=RECOVERY)


def validate(api, proposed, seal):
    need(ready(api, proposed["fleet"], seal) == proposed,
         "the interrupted V145 sample or active fleet changed before recovery")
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
         ControlGroup="", Job="", Result="exit-code"), "V145 writer still active")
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
         "different stopped V145 writer or original completed sample")
    old_program = Path(old["program"])
    sys.path.insert(0, str(old_program.parent))
    api = runpy.run_path(str(old_program))
    profile = api["ninth_hourly143"].PROFILE
    observer_row, = (row for row in native["diagnostic_replays"] if row["producer_unit"] == profile.unit)
    actor = fleet[profile.field]["actor"]
    closed = api["first_hourly143"].terminal(actor, profile)
    need(observer_row["expected_producer_invocation_id"] == closed["invocation_id"]
         == actor["producer_invocation_id"] == "c3663fa6fd874553b298cdf18aca87b8"
         and closed["message_id"] == api["first_hourly143"].PROCESS_SUCCESS
         and closed["realtime_usec"] <= int(report["__REALTIME_TIMESTAMP"]),
         "epoch 143 did not drain during the interrupted sample")
    return dict(owner=OWNER, fleet=HEAD, sample=sample, exit=event, exception=report, closed143=closed)


def derive(revision, recovery):
    active = read(OWNER)
    ready = read(active["ready"])
    old = Path(ready["package"]["path"]).parent
    new = old.with_name("tools-cold168-retry5-failed166-v146-entry146")
    inherited = read_package(old, ready["package"]["sha256"])
    files = {name: member for name, member in inherited.items() if name != "SHA256SUMS"}

    def body(name):
        return files[name][0].decode()

    def write(name, text):
        compile(text, name, "exec")
        files[name] = text.encode(), inherited.get(name, (None, 0o444))[1]

    write("status_cycle.py", lift(body("status_cycle.py"), 145, 146))
    transition = TRANSITION
    for key, pin in (("V145_OWNER", OWNER), ("V145_PACKAGE", ready["package"]),
                     ("V145_READY", active["ready"]), ("RECOVERY", recovery)):
        transition = change(transition, key + " = None", key + " = " + repr(pin))
    write("transition_v146.py", transition)

    cutover = re.sub(r"(cutover|[vV])(144|145)(?!\d)", lambda match: match[1] + str(int(match[2]) + 1),
                     body("cutover145.py"))
    prior = read(read(ready["old_owner"])["ready"])["package"]
    cutover = change(cutover, prior["sha256"], ready["package"]["sha256"])
    cutover = change(cutover, "expired167_recovery", "saved_sample_recovery", 2)
    write("cutover146.py", change(cutover, ready["old_owner"]["sha256"], OWNER["sha256"]))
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
               "--check-v146-handoff", HEAD["path"], HEAD["sha256"]]
    ready = json.loads(subprocess.check_output(command, timeout=90))
    need(ready["package"] == package and ready["old_owner"] == OWNER, "different startup proposal")
    return ready


def qualify_census(new, failure, out):
    code = """
import runpy
import sys
from pathlib import Path

program = Path(sys.argv[1])
sys.path.insert(0, str(program.parent))
api = runpy.run_path(str(program))
head = api["bound"](Path(sys.argv[2]))
fleet = api["checked"](head)
config = api["sealed"](fleet["sole_next_observer"])
sample = api["bound"](Path(config["output"]))
assert sample["sha256"] == sys.argv[3]
context = api["make_context"](head, fleet, sample, config, Path(sys.argv[4]))
profile = api["ninth_hourly143"].PROFILE
closed, = (row for item, row in context.first_hourly if item is profile)
assert closed["phase"] == "terminal"
assert closed["native_terminal"]["invocation_id"] == "c3663fa6fd874553b298cdf18aca87b8"
assert context.retry169["phase"] == "worker"
assert context.retry169["producer_invocation_id"] == "0aa2dfd481d2442b926a27c3b5d37d8f"
assert context.full146["phase"] == context.hourly170_from_73834369["phase"] == "worker"
"""
    subprocess.run([sys.executable, "-IB", "-c", code, str(new / "status_cycle.py"),
                    HEAD["path"], failure["sample"]["sha256"], str(out)], timeout=90, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("fixture", "issue"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the writer recovery operator")
    os.umask(0o077)
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    path = Path(__file__).resolve()
    need(path.read_bytes() == git(repo, "show", f"{revision}:{path.relative_to(repo)}"),
         "unpublished writer recovery")
    with shared.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        STATE.mkdir(mode=0o700, exist_ok=True)
        failure = failed_owner()
        receipt = STATE / "RECOVERY.json"
        if receipt.exists():
            recovery = reference(receipt)
            need(read(recovery) == failure, "different existing V145 failure receipt")
        else:
            recovery = save(receipt, failure)
        old, new, files = derive(revision, recovery)
        expected = sha256(json.dumps(member_values(files), sort_keys=True).encode()).hexdigest()
        if args.mode == "fixture":
            need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "use a private qualification namespace")
            subprocess.run(["mount", "-t", "tmpfs", "-o", "size=96M,noswap,mode=0700", "tmpfs", "/tmp"], check=True)
            overlay(Path("/tmp"), WRITERS)
            ready = stage(old, new, files, Path("/tmp") / "staging")
            need(ready["completed_sample"] == failure["sample"] and ready["saved_sample_recovery"] == recovery,
                 "different completed sample in the recovery proposal")
            check = STATE / "census-fixture"
            check.mkdir(mode=0o700, exist_ok=True)
            qualify_census(new, failure, check)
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
