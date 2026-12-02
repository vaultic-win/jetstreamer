"""Recover the authenticated epoch 169 fleet without replacing either observation."""

import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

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
STATE = RUNTIME / "epoch169-fleet-recovery-20261202-v1"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
WRITER = "horizon-archive-status-cadence-after172-20261120-v1.service"
OWNER = ROOT / "FAILED166_CADENCE_V194_ACTIVE.json"
FAILURE = "169 is already counted"
OUT = RUNTIME / "root131808-live166167170-20261202-v1"
STATUSES = Path("/home/sol/.jetstreamer-private/r2-status-receipts") / (
    "cycle131808-live166167170-19-20261202-v1/COMPLETE_ACTIVE_STATUSES.json")
NEXT_TIMER = "horizon-observer-root134808-live166167170-20261202-v1.timer"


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
         "different epoch 169 fleet projection failure")
    head = latest_fleet()
    document = read(head)
    config = read(document["sole_next_observer"])
    sample = reference(Path(config["output"]))
    need(read(sample)["recorded_at_utc"] == config["not_before_utc"]
         and config["not_before_utc"] == "2026-12-02T13:18:08Z",
         "different completed cadence sample")
    next_due = reference(OUT / "NEXT_DUE.json")
    due = read(next_due)
    successor = reference(OUT / "sealed-next/observer.json")
    cfg = read(successor)
    need(due == dict(due="2026-12-02T13:48:08Z", observer=sample)
         and cfg["previous_sample"] == sample["path"] and cfg["not_before_utc"] == due["due"],
         "different prearmed observer")
    statuses = reference(STATUSES)
    complete = read(statuses)
    need(complete["observer"] == sample and complete["fleet_predecessor"] == head
         and complete["authenticated_readback"] and not complete["archives_or_sidecars_changed"],
         "different committed status wave")
    return dict(owner=owner, fleet=head, sample=sample, exit=event, exception=exception, statuses=statuses,
                successor_config=successor, successor_timer=NEXT_TIMER, next_due=next_due)


def derive(revision, stopped, binding):
    active = read(stopped["owner"])
    ready = read(active["ready"])
    old = Path(ready["package"]["path"]).parent
    new = old.with_name("tools-cold168-retry5-failed166-v195-entry146")
    inherited = read_package(old, ready["package"]["sha256"])
    files = {name: record for name, record in inherited.items() if name != "SHA256SUMS"}

    def add(name, text):
        compile(text, name, "exec")
        files[name] = text.encode(), inherited.get(name, (None, 0o444))[1]

    cycle = lift(files["status_cycle.py"][0].decode(), 194, 195)
    install = "    if FAILED166_VERSION >= 192:\n        bridge169.install(fleet, c.bridge169)\n"
    cycle = once(cycle, install, "")
    marker = "    if FAILED166_VERSION >= 73:\n        assembly_cadence.install(fleet,a['receipts'].get('167'))"
    cycle = once(cycle, marker,
        "    if FAILED166_VERSION >= 192:\n"
        "        bridge169.install(fleet, getattr(c, 'sampled_bridge169', c.bridge169))\n" + marker)
    marker = "    if utc(when['due'])>now():"
    cycle = once(cycle, marker,
        "    if FAILED166_VERSION >= 195 and sample == transition_v195.checked(transition_v195.RECOVERY)['sample']:\n"
        "        timer=transition_v195.recovery_clock(globals(),nextref,sample)\n"
        "    elif utc(when['due'])>now():")
    marker = "    legacy,whole=publish_all(c,bridge,store,observed)"
    cycle = once(cycle, marker,
        "    if FAILED166_VERSION >= 195 and sample == transition_v195.checked(transition_v195.RECOVERY)['sample']:\n"
        "        store.put=transition_v195.refuse_status_write\n" + marker)
    add("status_cycle.py", cycle)

    transition = (HERE / "transition.py.in").read_text()
    for name, value in (("OWNER", stopped["owner"]), ("PACKAGE", ready["package"]),
                        ("READY", active["ready"]), ("RECOVERY", binding)):
        transition = once(transition, name + " = None", name + " = " + repr(value))
    add("transition_v195.py", transition)

    cutover = re.sub(r"(cutover|[vV])(193|194)(?!\d)", lambda match: match[1] + str(int(match[2]) + 1),
                     files["cutover194.py"][0].decode())
    prior = read(read(ready["old_owner"])["ready"])["package"]
    cutover = once(cutover, prior["sha256"], ready["package"]["sha256"])
    cutover = once(cutover, ready["old_owner"]["sha256"], stopped["owner"]["sha256"])
    cutover = once(cutover, 'proposed["bridge169_status_recovery"]', 'proposed["bridge169_fleet_recovery"]')
    add("cutover195.py", cutover)
    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        text = files[name][0].decode()
        end = repr(old.name) + ")"
        need(end in text, "could not extend writer path lineage: " + name)
        add(name, text.replace(end, repr(old.name) + ", " + repr(new.name) + ")"))
    source = json.loads(files["SOURCE.json"][0])
    source.update(source_commit=revision, preceding_writer=stopped["owner"],
                  preceding_package=ready["package"], bridge169_fleet_recovery=binding)
    files["SOURCE.json"] = (json.dumps(source, sort_keys=True, indent=2) + "\n").encode(), 0o444
    return old, new, files


def stage(old, new, files, scratch, stopped):
    scratch.mkdir(mode=0o700)
    members = persist_members(scratch / "members", files, old)
    pin = seal(new, members, scratch / "PLAN.json")
    need(sealed_values(pin) == member_values(files), "different sealed writer files")
    head = stopped["fleet"]
    proposal = json.loads(subprocess.check_output(
        ["/usr/bin/python3", "-IB", str(new / "status_cycle.py"), "--check-v195-handoff",
         head["path"], head["sha256"]], timeout=150))
    need(proposal["package"] == pin and proposal["old_owner"] == stopped["owner"]
         and proposal["completed_sample"] == stopped["sample"], "recovery lost the completed observation")
    # Exercise the same read-only protection checks used before and after the cutover.
    subprocess.run(
        ["/usr/bin/python3", "-IB", "-c",
         "import sys; sys.path.insert(0, sys.argv[1]); from cutover195 import endpoints, doc; "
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
    source = (Path(__file__), HERE / "transition.py.in", HERE / "fixture.py")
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
            # Native receipt paths require the campaign backing device even in a private mount.
            with tempfile.TemporaryDirectory(dir=STATE, prefix="fleet-fixture-") as scratch:
                copy = Path(scratch) / OUT.name
                shutil.copytree(OUT, copy)
                subprocess.run(["mount", "--bind", str(copy), str(OUT)], check=True)
                try:
                    subprocess.run([sys.executable, "-IB", str(HERE / "fixture.py"), str(new), binding["path"],
                                    binding["sha256"]], check=True, timeout=240)
                finally:
                    subprocess.run(["umount", str(OUT)], check=True)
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
