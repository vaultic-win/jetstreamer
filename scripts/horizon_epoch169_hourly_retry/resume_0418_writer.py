"""Recover the original accepted observer sample after a scoped writer failure."""
import argparse
import ast
from dataclasses import dataclass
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
from qualify_adjacent_hourly170 import overlay
from resume_0248_writer import ROOT, WRITER, WRITERS, journal
from stage_adjacent_hourly170 import persist_members
from stage_next_hourly170_cadence import lift

STATE = WRITERS / "cadence-recovery-0418-20261201-v1"
OWNER = {"path": str(WRITERS / "FAILED166_CADENCE_V148_ACTIVE.json"),
         "sha256": "37e8230dabb795ba1d2a0619c7b6d1685b578e3baef3326ce52c239257c86164"}
HEAD = {"path": str(ROOT / "root034808-live166167170-20261201-v1/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
        "sha256": "6c0befc394fe3a91989e5a34a236661da33a32568741f6a45696711810cb885b"}
TIME = "2026-12-01T04:18:08Z"


@dataclass(frozen=True)
class Repair:
    version: int
    state: Path
    owner: dict
    error: str
    head: dict = None
    observed_at: str = TIME


PUBLISHERS = Repair(148, STATE, OWNER, "KeyError: 148")
EXPIRY = Repair(149, WRITERS / "cadence-recovery-0418-expiry-20261201-v1",
                {"path": str(WRITERS / "FAILED166_CADENCE_V149_ACTIVE.json"),
                 "sha256": "5dad516792758e3e383cbad4326348ad8c39de7b7bd478287c56f303dcac6026"},
                "ValueError: metered epoch 170 now requires a fresh recovery estimate")
PHASE_162 = Repair(
    156, WRITERS / "cadence-recovery-0948-epoch162-phase-20261201-v1",
    {"path": str(WRITERS / "FAILED166_CADENCE_V156_ACTIVE.json"),
     "sha256": "cc62ac6611439b709e83221c42d892603c66b34903dfb4923760be5672ef80bd"},
    "ValueError: changed 162 identity phase",
    {"path": str(ROOT / "root091808-live166167170-20261201-v1/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
     "sha256": "863a76a86140d043998e889e24702468fd9d2434631d8dedeca77665b7abb1a5"},
    "2026-12-01T09:48:08Z",
)

DRAINED_162 = Repair(
    159, WRITERS / "cadence-recovery-1148-epoch162-drain-20261201-v1",
    {"path": str(WRITERS / "FAILED166_CADENCE_V159_ACTIVE.json"),
     "sha256": "7726dafe3fdae15e1b40302b2e957d241220873f47ccae261a5a4d32e9141ee7"},
    "KeyError: 'mounts'",
    {"path": str(ROOT / "root111808-live166167170-20261201-v1/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
     "sha256": "87bbe431d7cc555f3bc4fe4c66a80658d62edabc8caf23d7672880a0e2105ba9"},
    "2026-12-01T11:48:08Z",
)

TRANSITION = '''"""Keep the original 04:18 observer and enrolled roster across writer recovery."""
from pathlib import Path
from evidence import BASE, bound, checked, need
from transition import clock
import transition_v148 as prior
import checkpoint169_73375639_route as route

V148_OWNER = None
V148_PACKAGE = None
V148_READY = None
RECOVERY = None
V148_SHA = V148_OWNER["sha256"]
V148_SEAL = V148_PACKAGE["sha256"]
assembly, adopt167_169, native_assignments = prior.assembly, prior.adopt167_169, prior.native_assignments


def ready(api, head, seal):
    latest = max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda p: p.stat().st_mtime_ns)
    active, inherited, recovery = map(checked, (V148_OWNER, V148_READY, RECOVERY))
    old, new = Path(V148_PACKAGE["path"]).parent, api["CURRENT"].parent
    need(head == bound(latest) == recovery["fleet"] and recovery["owner"] == V148_OWNER
         and active["ready"] == V148_READY and inherited["package"] == V148_PACKAGE
         and active["new"]["program"] == str(old / "status_cycle.py") and not active["producer_mutations"]
         and all(inherited[k] == pin for k, pin in route.ready_fields(old).items()),
         "different failed writer or checkpoint registration")
    fleet = checked(head)
    protected, closed = native_assignments(fleet)
    config, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample = clock(api, fleet, api["sealed"](config), timer, config)
    need(sample == recovery["sample"], "different original completed observation")
    copies = {key: bound(new / Path(item["path"]).name) for key, item in inherited.items()
              if key != "package" and isinstance(item, dict) and "path" in item
              and Path(item["path"]).parent == old}
    return inherited | copies | dict(package=seal, old_owner=V148_OWNER, fleet=head, config=config, timer=timer,
        completed_sample=sample, protected_private_assignments=protected, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), protected_167_publisher=adopt167_169.current(fleet),
        saved_sample_recovery=RECOVERY)


def validate(api, proposed, seal):
    need(ready(api, proposed["fleet"], seal) == proposed, "changed recovery observer or live roster")
'''


def failure(repair=PUBLISHERS):
    head = repair.head or HEAD
    old = read(repair.owner)["new"]
    fields = ("ActiveState", "MainPID", "ControlPID", "ControlGroup", "Job", "Result")
    state = dict(row.split("=", 1) for row in subprocess.check_output(
        ["/usr/bin/systemctl", "show", WRITER, *(arg for f in fields for arg in ("-p", f))],
        text=True).splitlines())
    need(old["unit"] == WRITER and state == dict(zip(fields, ("failed", "0", "0", "", "", "exit-code"))),
         "the failed writer still owns the service")
    event, = journal("_PID=1", "_UID=0", "UNIT=" + WRITER, "INVOCATION_ID=" + old["invocation_id"],
                     "MESSAGE_ID=98e322203f7a4ed290d09fe03c09fe15")
    error, = journal("_PID=" + str(old["pid"]), "_SYSTEMD_INVOCATION_ID=" + old["invocation_id"],
                     "MESSAGE=" + repair.error)
    fleet = read(head)
    config = read(fleet["sole_next_observer"])
    sample = reference(Path(config["output"]))
    native = read(sample)
    need(head == latest_fleet() and event["EXIT_CODE"] == "exited" and event["EXIT_STATUS"] == "1"
         and error["_BOOT_ID"] == event["_BOOT_ID"]
         and int(error["__REALTIME_TIMESTAMP"]) <= int(event["__REALTIME_TIMESTAMP"])
         and native["recorded_at_utc"] == native["cadence"]["configured_not_before_utc"] == repair.observed_at,
         "different writer failure or original sample")
    return dict(owner=repair.owner, fleet=head, sample=sample, exit=event, exception=error)


def publisher_map(source):
    assignment, = (node for node in ast.parse(source).body if isinstance(node, ast.Assign)
                   and any(isinstance(target, ast.Name) and target.id == "PUBLICATION_INVOCATIONS"
                           for target in node.targets))
    return ast.get_source_segment(source, assignment), ast.literal_eval(assignment.value)


def allow_bootstrap_advance(source):
    return change(source, "        second162_route.recheck(c.fleet, c.split162)",
                  '''        # The sealed reader verifies the release, worker and mounts on every read.
        row = c.split162
        if second162_route.receiver(row) is second162_route.fifth:
            now = second162_route.current(c.fleet)
            need(second162_route.receiver(now) is second162_route.fifth,
                 "162 turnover during cadence")
            phase_order = {"held": 0, "bootstrap": 1, "worker": 2}
            before, after = row["phase"], now["phase"]
            advanced = before in phase_order and after in phase_order and phase_order[before] < phase_order[after]
            for key in ("unit", "held_owner", "producer_invocation_id", "worker", "profile", "mounts", "donor", "terminal"):
                if advanced and key == "worker" and row[key] is None and now[key] is not None:
                    continue
                need(now[key] == row[key], "changed 162 identity " + key)
            need(advanced or before == after, "changed 162 identity phase")
            if advanced:
                need(now["release"] and (before == "held" or now["release"] == row["release"]),
                     "changed 162 release during bootstrap")
        else:
            second162_route.recheck(c.fleet, row)''')


def derive(revision, recovery, repair=PUBLISHERS):
    previous, version = repair.version, repair.version + 1
    active = read(repair.owner)
    old_ready = read(active["ready"])
    old = Path(old_ready["package"]["path"]).parent
    new = old.with_name(f"tools-cold168-retry5-failed166-v{version}-entry146")
    inherited = read_package(old, old_ready["package"]["sha256"])
    files = {name: member for name, member in inherited.items() if name != "SHA256SUMS"}

    def body(name):
        return files[name][0].decode()

    def write(name, data):
        compile(data, name, "exec")
        files[name] = data.encode(), inherited.get(name, (None, 0o444))[1]

    cycle = lift(body("status_cycle.py"), previous, version)
    original, publishers = publisher_map(body("status_cycle.py"))
    need(publisher_map(cycle)[1] == publishers, "a writer version changed the enrolled publishers")
    if repair == PUBLISHERS:
        need(set(publishers) == {145, 146, 147, 148, 199}
             and all(publishers[epoch] == publishers[145] for epoch in (146, 147, 148)),
             "different erroneous publisher entries")
        cycle = change(cycle, original, "PUBLICATION_INVOCATIONS = " +
                       repr({epoch: publishers[epoch] for epoch in (145, 199)}))
    elif repair == EXPIRY:
        need(set(publishers) == {145, 199}, "different repaired publisher map")
        code = body("full170_terminal.py")
        target = ("    need(age >= 0 and remaining > 0 and elapsed >= prior['elapsed_execution_millis'],\n"
                  "         'metered epoch 170 now requires a fresh recovery estimate')")
        code = change(code, target,
                      "    need(age >= 0 and elapsed >= prior['elapsed_execution_millis'],\n"
                      "         'metered epoch 170 timing changed')\n"
                      "    if remaining <= 0:\n        raise RecoveryEstimateElapsed")
        write("full170_terminal.py", change(code, "def forecast(c, prior, old, stop_model):",
                                            "class RecoveryEstimateElapsed(Exception):\n    pass\n\n\n"
                                            "def forecast(c, prior, old, stop_model):"))
        cycle = change(cycle, "            after, extra = full170_terminal.forecast(c, prior, old, stop['model'])",
                       "            try:\n                after, extra = full170_terminal.forecast(c, prior, old, stop['model'])\n"
                       "            except full170_terminal.RecoveryEstimateElapsed:\n                return")
    elif repair == PHASE_162:
        need(set(publishers) == {145, 199}, "different phase recovery writer")
        cycle = allow_bootstrap_advance(cycle)
    else:
        need(repair == DRAINED_162 and set(publishers) == {145, 199}, "different terminal recovery writer")
        cycle = change(cycle, '                need(now[key] == row[key], "changed 162 identity " + key)',
                       '                if key == "mounts" and before == after == "terminal":\n'
                       '                    need(now.get(key) == row.get(key), "changed terminal 162 mount evidence")\n'
                       '                    continue\n'
                       '                need(now[key] == row[key], "changed 162 identity " + key)')
    write("status_cycle.py", cycle)
    transition = TRANSITION.replace("148", str(previous))
    if repair == PHASE_162:
        transition = change(transition, "04:18 observer", "09:48 observer")
        transition = change(transition, "import checkpoint169_73375639_route as route",
                            "import twentyfirst162_route as route")
    elif repair == DRAINED_162:
        transition = change(transition, "04:18 observer", "11:48 observer")
        transition = change(transition, "import checkpoint169_73375639_route as route",
                            "import checkpoint169_73396174_route as route")
    for key, pin in ((f"V{previous}_OWNER", repair.owner), (f"V{previous}_PACKAGE", old_ready["package"]),
                     (f"V{previous}_READY", active["ready"]), ("RECOVERY", recovery)):
        transition = change(transition, key + " = None", key + " = " + repr(pin))
    write(f"transition_v{version}.py", transition)
    cutover = re.sub(rf"(cutover|[vV])({previous-1}|{previous})(?!\d)",
                     lambda m: m[1] + str(int(m[2]) + 1), body(f"cutover{previous}.py"))
    prior = read(read(old_ready["old_owner"])["ready"])["package"]
    cutover = change(cutover, prior["sha256"], old_ready["package"]["sha256"])
    write(f"cutover{version}.py", change(cutover, old_ready["old_owner"]["sha256"], repair.owner["sha256"]))
    for name, count in (("full170_status.py", 1), ("cold170_status.py", 5), ("joint168_status.py", 3)):
        anchor = repr(old.name) + ")"
        write(name, change(body(name), anchor, repr(old.name) + ", " + repr(new.name) + ")", count))
    source = dict(source_commit=revision, previous_writer=repair.owner, previous_package=old_ready["package"], recovery=recovery)
    files["SOURCE.json"] = (json.dumps(source, sort_keys=True) + "\n").encode(), 0o444
    return old, new, files


def stage(old, new, files, scratch, expected, repair):
    scratch.mkdir(mode=0o700, exist_ok=True)
    members = persist_members(scratch / "members", files, old)
    package = seal(new, members, scratch / "PLAN.json")
    need(sealed_values(package) == member_values(files), "different verified recovery package")
    head = expected["fleet"]
    ready = json.loads(subprocess.check_output(
        [sys.executable, "-IB", str(new / "status_cycle.py"), f"--check-v{repair.version+1}-handoff", head["path"], head["sha256"]],
        timeout=90))
    need(ready["package"] == package and ready["old_owner"] == repair.owner and ready["completed_sample"] == expected["sample"],
         "different original observation or startup proposal")
    return ready


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("fixture", "issue"))
    cause = parser.add_mutually_exclusive_group()
    cause.add_argument("--expired-170", action="store_true")
    cause.add_argument("--phase-162", action="store_true")
    cause.add_argument("--drained-162", action="store_true")
    args = parser.parse_args()
    repair = DRAINED_162 if args.drained_162 else PHASE_162 if args.phase_162 else EXPIRY if args.expired_170 else PUBLISHERS
    need(os.geteuid() == 0 and __debug__, "use the native writer controller")
    os.umask(0o077)
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for path in (Path(__file__).resolve(), HERE.parent / "horizon_epoch170_checkpoint_suffix/stage_next_hourly170_cadence.py"):
        need(path.read_bytes() == git(repo, "show", f"{revision}:{path.relative_to(repo)}"), "unpublished writer source")
    with shared.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = repair.state
        state.mkdir(mode=0o700, exist_ok=True)
        observed = failure(repair)
        path = state / "RECOVERY.json"
        recovery = reference(path) if path.exists() else save(path, observed)
        need(read(recovery) == observed, "the exact failure changed")
        old, new, files = derive(revision, recovery, repair)
        expected = sha256(json.dumps(member_values(files), sort_keys=True).encode()).hexdigest()
        if args.mode == "fixture":
            need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "use a private mount namespace")
            subprocess.run(["/usr/bin/mount", "--make-rprivate", "/"], check=True)
            subprocess.run(["/usr/bin/mount", "-t", "tmpfs", "-o", "size=96M,noswap,mode=0700", "tmpfs", "/tmp"], check=True)
            overlay(Path("/tmp"), WRITERS)
            ready = stage(old, new, files, Path("/tmp") / "staging", observed, repair)
            outcome = save(state / "QUALIFICATION.json", dict(source=revision, recovery=recovery, members_sha256=expected,
                           handoff=ready, production_started=False))
        else:
            qualified = read(reference(state / "QUALIFICATION.json"))
            need(qualified["source"] == revision and qualified["recovery"] == recovery
                 and qualified["members_sha256"] == expected and not qualified["production_started"],
                 "the live package differs from qualification")
            ready = stage(old, new, files, state / "staging", observed, repair)
            need(ready == dict(qualified["handoff"], package=ready["package"]), "recovery proposal changed")
            outcome = save(state / "READY.json", ready)
    print(json.dumps(outcome), flush=True)


if __name__ == "__main__":
    main()
