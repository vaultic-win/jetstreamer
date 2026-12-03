"""Recover the saved Anza observation with the authenticated epoch 169 repair status."""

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
from recover import (LOCK, ROOT, RUNTIME, WRITER, git, journal, latest_fleet, lift, member_values,
                     need, once, overlay, persist_members, read, read_package, reference, save, seal, sealed_values)

STATE = RUNTIME / "epoch169-repair-cadence-recovery-20261203-v1"
OWNER = ROOT / "FAILED166_CADENCE_V214_ACTIVE.json"
CORRECTION = dict(path="/home/sol/.jetstreamer-private/r2-status-receipts/"
                       "event-169-short-repair-clock-20261203T062150Z/RECEIPT.json",
                  sha256="3a1d2a9df87f7cd40402b2f09e3f1235f22b0edd35444df961ade5d7c9686969")
VERSION = 215


def failure():
    owner = reference(OWNER)
    old = read(owner)["new"]
    raw = subprocess.check_output(["/usr/bin/systemctl", "show", WRITER,
        "-pActiveState,MainPID,ControlPID,ControlGroup,Job,Result"], text=True, timeout=20)
    state = dict(line.split("=", 1) for line in raw.splitlines())
    need(old["unit"] == WRITER and state == dict(ActiveState="failed", MainPID="0", ControlPID="0",
         ControlGroup="", Job="", Result="exit-code"), "the exact status writer has not drained")
    event, = journal("_PID=1", "_UID=0", "UNIT=" + WRITER, "INVOCATION_ID=" + old["invocation_id"],
                     "MESSAGE_ID=98e322203f7a4ed290d09fe03c09fe15")
    error, = journal("_PID=" + str(old["pid"]), "_SYSTEMD_INVOCATION_ID=" + old["invocation_id"],
                     "MESSAGE=ValueError: signed tail status has a different predecessor")
    need(event["EXIT_CODE"] == "exited" and event["EXIT_STATUS"] == "1"
         and event["_BOOT_ID"] == error["_BOOT_ID"]
         and int(error["__REALTIME_TIMESTAMP"]) <= int(event["__REALTIME_TIMESTAMP"]),
         "the exact signed-tail status failure is missing")
    fleet = latest_fleet()
    previous = read(fleet)
    config = read(previous["sole_next_observer"])
    sample = reference(Path(config["output"]))
    need(read(sample)["recorded_at_utc"] == config["not_before_utc"] == "2026-12-03T06:48:08Z",
         "different completed 06:48 observation")
    fixed = read(CORRECTION)
    need(previous["complete_active_status_receipts"]["169"] == CORRECTION
         and fixed["owner_evidence"]["current_phase"] == "repair"
         and fixed["after_status"]["phase"] == "verification"
         and fixed["authenticated_readback"], "different authenticated epoch 169 repair receipt")
    return dict(owner=owner, fleet=fleet, sample=sample, exit=event, exception=error, repaired_status=CORRECTION)


def derive(revision, stopped, binding):
    active = read(stopped["owner"])
    ready = read(active["ready"])
    old = Path(ready["package"]["path"]).parent
    new = old.with_name(f"tools-cold168-retry5-failed166-v{VERSION}-entry146")
    inherited = read_package(old, ready["package"]["sha256"])
    files = {name: item for name, item in inherited.items() if name != "SHA256SUMS"}

    def store(name, content):
        compile(content, name, "exec")
        files[name] = content.encode(), inherited.get(name, (None, 0o444))[1]

    cycle = lift(files["status_cycle.py"][0].decode(), 214, 215)
    marker = "def publish(c,store,refs,out,epoch,archive=None):"
    cycle = once(cycle, marker, "import repair_status_carry\n\n" + marker)
    marker = '        elif epoch == 168:\n            after,extra=publication168.forecast(c,old)'
    cycle = once(cycle, marker,
                 '        elif epoch == 169 and repair_status_carry.matches(original, old, c.sampled_bridge169):\n'
                 '            return\n' + marker)
    store("status_cycle.py", cycle)
    repair = (HERE / "repair_status_carry.py").read_text()
    store("repair_status_carry.py", once(repair, "RECEIPT = None", "RECEIPT = " + repr(CORRECTION)))
    # Reuse the completed-observation recovery path, without its historical manager-read patch.
    template = (HERE.parent / "horizon_epoch162_cadence_timeout/transition.py.in").read_text()
    start, end = template.index("# Scoped manager read retry."), template.index("def ready(")
    transition = (template[:start] + template[end:]).replace("import twelfth162_status\n", "")
    transition = transition.replace("transition_v202", "transition_v214").replace("V202_", "V214_")
    transition = '"""Resume the saved 06:48 observation with the authenticated epoch 169 repair status."""\n' + transition.split("\n", 1)[1]
    for name, value in (("OWNER", stopped["owner"]), ("PACKAGE", ready["package"]),
                        ("READY", active["ready"]), ("RECOVERY", binding)):
        transition = once(transition, name + " = None", name + " = " + repr(value))
    store("transition_v215.py", transition)

    cutover = re.sub(r"(cutover|[vV])(213|214)(?!\d)", lambda m: m[1] + str(int(m[2])+1),
                     files["cutover214.py"][0].decode())
    ancestor = read(read(ready["old_owner"])["ready"])["package"]
    cutover = once(cutover, ancestor["sha256"], ready["package"]["sha256"])
    cutover = once(cutover, ready["old_owner"]["sha256"], stopped["owner"]["sha256"])
    store("cutover215.py", cutover)
    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        content = files[name][0].decode()
        marker = repr(old.name) + ")"
        need(marker in content, "missing incumbent writer allowlist for " + name)
        store(name, content.replace(marker, repr(old.name) + ", " + repr(new.name) + ")"))
    ledger = json.loads(files["SOURCE.json"][0])
    ledger.update(source_commit=revision, preceding_writer=stopped["owner"], preceding_package=ready["package"],
                  manager_timeout_recovery=binding)
    files["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    return old, new, files


def stage(old, new, files, stopped, scratch):
    scratch.mkdir(mode=0o700)
    members = persist_members(scratch / "members", files, old)
    pin = seal(new, members, scratch / "PLAN.json")
    need(sealed_values(pin) == member_values(files), "different sealed recovery package")
    head = stopped["fleet"]
    proposal = json.loads(subprocess.check_output([sys.executable, "-IB", str(new / "status_cycle.py"),
        f"--check-v{VERSION}-handoff", head["path"], head["sha256"]], timeout=210))
    need(proposal["package"] == pin and proposal["old_owner"] == stopped["owner"]
         and proposal["completed_sample"] == stopped["sample"], "recovery lost the saved 06:48 observation")
    return pin, proposal


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("fixture", "issue"))
    mode = cli.parse_args().mode
    need(os.geteuid() == 0 and __debug__, "use the exact cadence recovery owner")
    os.umask(0o077)
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for path in (Path(__file__), HERE / "recover.py", HERE / "repair_status_carry.py",
                 HERE.parent / "horizon_epoch162_cadence_timeout/transition.py.in"):
        need(git(repo, "show", f"{revision}:{path.relative_to(repo)}") == path.read_bytes(), "unpublished recovery input")
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        STATE.mkdir(exist_ok=True, mode=0o700)
        stopped = failure()
        recovery = STATE / "RECOVERY.json"
        binding = reference(recovery) if recovery.exists() else save(recovery, stopped)
        need(read(binding) == stopped, "the failed writer evidence changed")
        old, new, files = derive(revision, stopped, binding)
        members = sha256(json.dumps(member_values(files), sort_keys=True).encode()).hexdigest()
        qualification = STATE / f"QUALIFICATION_{revision}.json"
        if mode == "fixture":
            need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "use private mounts for qualification")
            subprocess.run(["/usr/bin/mount", "--make-rprivate", "/"], check=True)
            subprocess.run(["/usr/bin/mount", "-t", "tmpfs", "-o", "size=96M,noswap,mode=0700", "tmpfs", "/tmp"], check=True)
            overlay(Path("/tmp"), ROOT)
            _, proposal = stage(old, new, files, stopped, Path("/tmp/staging"))
            result = save(qualification, dict(source=revision, recovery=binding, members_sha256=members,
                          proposal=proposal, production_started=False))
        else:
            proof = read(reference(qualification))
            need(proof["source"] == revision and proof["recovery"] == binding
                 and proof["members_sha256"] == members, "different writer qualification")
            pin, proposal = stage(old, new, files, stopped, STATE / "staging")
            need(proposal == dict(proof["proposal"], package=pin), "live handoff differs from the recovery fixture")
            result = save(STATE / "READY.json", proposal)
        print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
