"""Qualify and recover the stopped writer with its completed native sample."""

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
sys.path[:0] = [str(HERE), *(str(HERE.parent / name) for name in (
    "horizon_epoch162_split_scratch", "horizon_epoch170_checkpoint_suffix", "horizon_epoch169_hourly_retry",
))]
from checkpoint169_turnover import latest_fleet, member_values, sealed_values
from derive143_bootstrap_retry import read_package
from following_prepare import git, need, reference, read, save, seal
from qualify_adjacent_hourly170 import overlay
from stage_adjacent_hourly170 import persist_members
from stage_next_hourly170_cadence import lift

RUNTIME = Path("/var/lib/jetstreamer/horizon_runtime_data")
ROOT = RUNTIME / "survivor172-cadence-20261122-v1"
STATE = RUNTIME / "epoch169-status-recovery-20261202-v1"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
WRITER = "horizon-archive-status-cadence-after172-20261120-v1.service"
OWNER = ROOT / "FAILED166_CADENCE_V193_ACTIVE.json"
FAILURE = "unresolved or forked external status event for 169"
EVENT = Path("/home/sol/.jetstreamer-private/r2-status-receipts") / (
    "event-169-bridge-replay-bb63ea1b5d9646679d5badc881c080ee/RECEIPT.json")


def once(text, before, after):
    need(text.count(before) == 1, "different writer source at " + before[:65])
    return text.replace(before, after, 1)


def journal(*matches):
    return list(map(json.loads, subprocess.check_output(
        ["/usr/bin/journalctl", "-b", "-q", "--no-pager", "-o", "json", *matches], timeout=15).splitlines()))


def failure():
    owner = reference(OWNER)
    old = read(owner)["new"]
    state = subprocess.check_output(
        ["/usr/bin/systemctl", "show", WRITER,
         "-pActiveState,MainPID,ControlPID,ControlGroup,Job,Result"], text=True, timeout=12)
    props = dict(row.split("=", 1) for row in state.splitlines())
    need(old["unit"] == WRITER and props == dict(
        ActiveState="failed", MainPID="0", ControlPID="0", ControlGroup="", Job="", Result="exit-code"),
        "the original writer has not drained")
    event, = journal("_PID=1", "_UID=0", "UNIT=" + WRITER, "INVOCATION_ID=" + old["invocation_id"],
                     "MESSAGE_ID=98e322203f7a4ed290d09fe03c09fe15")
    exception, = journal("_PID=" + str(old["pid"]), "_SYSTEMD_INVOCATION_ID=" + old["invocation_id"],
                         "MESSAGE=ValueError: " + FAILURE)
    need(event["EXIT_CODE"] == "exited" and event["EXIT_STATUS"] == "1"
         and event["_BOOT_ID"] == exception["_BOOT_ID"]
         and int(exception["__REALTIME_TIMESTAMP"]) <= int(event["__REALTIME_TIMESTAMP"]),
         "different epoch 169 event failure")
    head = latest_fleet()
    document = read(head)
    config = read(document["sole_next_observer"])
    sample = reference(Path(config["output"]))
    need(read(sample)["recorded_at_utc"] == config["not_before_utc"]
         and config["not_before_utc"] == "2026-12-02T13:18:08Z",
         "different completed cadence sample")
    return dict(owner=owner, fleet=head, sample=sample, exit=event, exception=exception,
                bridge_status=reference(EVENT))


def derive(revision, stopped, binding):
    active = read(stopped["owner"])
    ready = read(active["ready"])
    old = Path(ready["package"]["path"]).parent
    new = old.with_name("tools-cold168-retry5-failed166-v194-entry146")
    inherited = read_package(old, ready["package"]["sha256"])
    files = {name: record for name, record in inherited.items() if name != "SHA256SUMS"}

    def add(name, text):
        compile(text, name, "exec")
        files[name] = text.encode(), inherited.get(name, (None, 0o444))[1]

    cycle = lift(files["status_cycle.py"][0].decode(), 193, 194)
    cycle = once(cycle, "    observed=census(c,bridge)\n    store=status.Storage()",
                 "    observed=census(c,bridge)\n"
                 "    if FAILED166_VERSION >= 194:\n"
                 "        c.sampled_bridge169 = observed['capacity'][bridge169.FIELD]\n"
                 "    store=status.Storage()")
    cycle = once(cycle, "        elif epoch == 168:",
                 "        elif epoch == 169 and FAILED166_VERSION >= 194 and bridge169_status.applies(c.sampled_bridge169, old):\n"
                 "            after,extra=bridge169_status.forecast(c,c.bridge169,c.sampled_bridge169,original,old)\n"
                 "        elif epoch == 168:")
    import_line, = (line for line in cycle.splitlines() if line.strip() == "import transition_v194")
    cycle = once(cycle, import_line, import_line + "\n" + import_line.replace("transition_v194", "bridge169_status"))
    mark, = (line for line in cycle.splitlines() if line.strip() == "modules.append(transition_v194)")
    cycle = once(cycle, mark, mark + "\n" + mark.replace("transition_v194", "bridge169_status"))
    add("status_cycle.py", cycle)
    add("bridge169_status.py", (HERE / "bridge169_status.py").read_text())

    transition = (HERE / "transition.py.in").read_text()
    for name, value in (("OWNER", stopped["owner"]), ("PACKAGE", ready["package"]),
                        ("READY", active["ready"]), ("RECOVERY", binding)):
        transition = once(transition, name + " = None", name + " = " + repr(value))
    add("transition_v194.py", transition)

    # Retire the descriptor together with the actor in the legacy view.
    # The signed-tail reader can receive a fleet already filtered by the bridge transition.
    adapter = "bridge169_cadence.py"
    bridge_source = files[adapter][0].decode()
    operator, = (line for line in bridge_source.splitlines() if line.startswith("OPERATOR = "))
    fixed = once((HERE.parent / "horizon_epoch169_bridge_73184041" / adapter).read_text(),
                 "OPERATOR = None", operator)
    need(once(bridge_source,
              "    return dict(fleet, actual_active_private_diagnostics=",
              "    # Remove the bridge descriptor with its actor so older readers can reuse this view.\n"
              "    legacy = {key: value for key, value in fleet.items() if key != FIELD}\n"
              "    return dict(legacy, actual_active_private_diagnostics=") == fixed,
         "unexpected changes to the epoch 169 bridge receiver")
    add(adapter, fixed)
    # The old authenticated assignment comparison must use the same bridge-free view.
    assignment = "fifth162_third_route.py"
    add(assignment, once(files[assignment][0].decode(),
        "    return before_retry(legacy_fleet(earlier_fleet(checked(head))))",
        "    from bridge169_cadence import prior_fleet as before_bridge\n"
        "    return before_retry(legacy_fleet(earlier_fleet(before_bridge(checked(head)))))"))

    cutover = re.sub(r"(cutover|[vV])(192|193)(?!\d)", lambda match: match[1] + str(int(match[2]) + 1),
                     files["cutover193.py"][0].decode())
    prior = read(read(ready["old_owner"])["ready"])["package"]
    cutover = once(cutover, prior["sha256"], ready["package"]["sha256"])
    cutover = once(cutover, ready["old_owner"]["sha256"], stopped["owner"]["sha256"])
    cutover = once(cutover, '    still_old = old_process(old)',
                   '    need(not old_process(old), "recovery requires the original writer to have drained")\n'
                   '    still_old = False')
    cutover = once(cutover,
                   '    proof = doc(Path(proposed["expired146_recovery"]["path"]), proposed["expired146_recovery"]["sha256"])',
                   '    recovery = proposed["bridge169_status_recovery"]\n'
                   '    proof = doc(Path(recovery["path"]), recovery["sha256"])')
    cutover = once(cutover, '    old = doc(OLD_ACTIVE, OLD_OWNER)["new"]',
                   '    member(NEW, "cutover194.py")\n    old = doc(OLD_ACTIVE, OLD_OWNER)["new"]')
    add("cutover194.py", cutover)
    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        text = files[name][0].decode()
        end = repr(old.name) + ")"
        need(end in text, "could not extend writer path lineage: " + name)
        add(name, text.replace(end, repr(old.name) + ", " + repr(new.name) + ")"))
    source = json.loads(files["SOURCE.json"][0])
    source.update(source_commit=revision, preceding_writer=stopped["owner"],
                  preceding_package=ready["package"], bridge169_status_recovery=binding)
    files["SOURCE.json"] = (json.dumps(source, sort_keys=True, indent=2) + "\n").encode(), 0o444
    return old, new, files


def stage(old, new, files, scratch, stopped):
    scratch.mkdir(mode=0o700)
    members = persist_members(scratch / "members", files, old)
    pin = seal(new, members, scratch / "PLAN.json")
    need(sealed_values(pin) == member_values(files), "different sealed writer files")
    head = stopped["fleet"]
    proposal = json.loads(subprocess.check_output(
        ["/usr/bin/python3", "-IB", str(new / "status_cycle.py"), "--check-v194-handoff",
         head["path"], head["sha256"]], timeout=150))
    need(proposal["package"] == pin and proposal["old_owner"] == stopped["owner"]
         and proposal["completed_sample"] == stopped["sample"], "recovery lost the completed observation")
    # Exercise the same read-only protection checks used before and after the cutover.
    subprocess.run(
        ["/usr/bin/python3", "-IB", "-c",
         "import sys; sys.path.insert(0, sys.argv[1]); from cutover194 import endpoints, doc; "
         "from pathlib import Path; endpoints(doc(Path(sys.argv[2]), sys.argv[3]))",
         str(new), head["path"], head["sha256"]], check=True, timeout=150)
    return pin, proposal


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("fixture", "issue"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the failed writer's evidence owner")
    os.umask(0o077)
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    source = (Path(__file__), HERE / "transition.py.in", HERE / "bridge169_status.py",
              HERE.parent / "horizon_epoch169_bridge_73184041/bridge169_cadence.py")
    need(all(git(repo, "show", f"{revision}:{path.relative_to(repo)}") == path.read_bytes() for path in source),
         "different recovery source from account-updates")

    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        STATE.mkdir(exist_ok=True, mode=0o700)
        stopped = failure()
        recovery = STATE / "RECOVERY.json"
        if recovery.exists():
            binding = reference(recovery)
            need(read(binding) == stopped, "the saved writer failure changed")
        else:
            binding = save(recovery, stopped)
        qualification = STATE / f"QUALIFICATION_{revision}.json"
        old, new, files = derive(revision, stopped, binding)
        members_hash = sha256(json.dumps(member_values(files), sort_keys=True).encode()).hexdigest()
        if args.mode == "fixture":
            need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "use private mounts")
            subprocess.run(["mount", "--make-rprivate", "/"], check=True)
            subprocess.run(["mount", "-t", "tmpfs", "-o", "size=96M,noswap,mode=0700", "tmpfs", "/tmp"], check=True)
            overlay(Path("/tmp"), ROOT)
            _, proposal = stage(old, new, files, Path("/tmp") / "staging", stopped)
            result = save(qualification, dict(source=revision, recovery=binding,
                          members_sha256=members_hash, proposal=proposal, production_started=False))
        else:
            qualified = read(reference(qualification))
            need(qualified["source"] == revision and qualified["recovery"] == binding
                 and qualified["members_sha256"] == members_hash, "different isolated writer qualification")
            pin, proposal = stage(old, new, files, STATE / "staging", stopped)
            need(proposal == dict(qualified["proposal"], package=pin), "live handoff differs from the fixture")
            result = save(STATE / "READY.json", proposal)
        print(json.dumps(result), flush=True)
