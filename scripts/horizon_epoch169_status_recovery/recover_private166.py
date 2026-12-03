"""Recover the saved fleet and adopt the sampled private epoch 166 replay."""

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

STATE = RUNTIME / "epoch166-private-adoption-recovery-20261203-v1"
OWNER = ROOT / "FAILED166_CADENCE_V227_ACTIVE.json"
CORRECTION = dict(path="/home/sol/.jetstreamer-private/r2-status-receipts/"
                       "event-166-protected-resume-20261203T172538Z/RECEIPT.json",
                  sha256="259d50c01a91bf182f7a60ea68a8248d0512e96e49761a7c3b404bf95a520a6d")
VERSION = 228
HELD143 = "e8b70f34de2c2c4c4da513afd0a7cee5fc83a3e363964bfe8ec2c3cd5bc410ea"
SAMPLE = "c245343635f5b1198fbe0fec5aa510630438ec8f001555d71b4798358447edab"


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
                     "MESSAGE=ValueError: new replay owner requires adoption before publication")
    need(event["EXIT_CODE"] == "exited" and event["EXIT_STATUS"] == "1"
         and event["_BOOT_ID"] == error["_BOOT_ID"]
         and int(error["__REALTIME_TIMESTAMP"]) <= int(event["__REALTIME_TIMESTAMP"]),
         "the exact private replay adoption failure is missing")
    fleet = latest_fleet()
    previous = read(fleet)
    config = read(previous["sole_next_observer"])
    sample = reference(Path(config["output"]))
    need(sample["sha256"] == SAMPLE and read(sample)["recorded_at_utc"] == config["not_before_utc"]
         == "2026-12-03T17:48:08Z", "different completed 17:48 observation")
    fixed = read(CORRECTION)
    malformed = read(fixed["previous_receipt"])
    recorded = previous["current_private166_from_72043593"]
    held = reference(RUNTIME / "epoch143-nineteenth-hourly-20261203-v1/HELD_OWNER.json")
    need(held["sha256"] == HELD143 and fixed["epoch"] == malformed["epoch"] == 166
         and fixed["authenticated_readback"] and malformed["authenticated_readback"]
         and fixed["conditional_header"] == "If-Match"
         and fixed["previous_receipt"] == previous["complete_active_status_receipts"]["166"]
         and fixed["before_etag"] == malformed["after_etag"] and fixed["before_status"] == malformed["after_status"]
         and fixed["before_sha256"] == malformed["after_sha256"]
         and fixed["after_status"]["phase"] == "replay"
         and fixed["producer_invocation_id"] == recorded["actor"]["invocation_id"]
         and fixed["current_guarded_admission"] == recorded["grant"],
         "different authenticated epoch 166 replay correction or 143 owner")
    return dict(owner=owner, fleet=fleet, sample=sample, exit=event, exception=error,
                repaired_status=CORRECTION, held143=held)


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

    cycle = lift(files["status_cycle.py"][0].decode(), 227, 228)
    marker = "def publish(c,store,refs,out,epoch,archive=None):"
    cycle = once(cycle, marker, "import private166_status\n\n" + marker)
    marker = "        elif epoch in getattr(c,'new_rows',{}):"
    cycle = once(cycle, marker,
        "        elif epoch == 166 and private166_status.owns(c.after_72043593, old):\n"
        "            after, extra = private166_status.forecast(c, c.after_72043593, prior, old)\n" + marker)
    store("status_cycle.py", cycle)
    store("private166_status.py", (HERE / "private166_status.py").read_text())
    # Reuse the completed-observation recovery path, without its historical manager-read patch.
    template = (HERE.parent / "horizon_epoch162_cadence_timeout/transition.py.in").read_text()
    start, end = template.index("# Scoped manager read retry."), template.index("def ready(")
    transition = (template[:start] + template[end:]).replace("import twelfth162_status\n", "")
    transition = transition.replace("transition_v202", "transition_v227").replace("V202_", "V227_")
    transition = '"""Adopt protected epoch 166 work in the saved 17:48 observation."""\n' + transition.split("\n", 1)[1]
    for name, value in (("OWNER", stopped["owner"]), ("PACKAGE", ready["package"]),
                        ("READY", active["ready"]), ("RECOVERY", binding)):
        transition = once(transition, name + " = None", name + " = " + repr(value))
    transition = once(transition, "native_assignments = prior.native_assignments", """
def native_assignments(fleet):
    from types import SimpleNamespace
    import nineteenth_hourly143 as route
    stopped = checked(RECOVERY)
    if checked(stopped["fleet"]) != fleet:
        return prior.native_assignments(fleet)
    context = SimpleNamespace(fleet=fleet, fleet_ref=stopped["fleet"], sample_ref=stopped["sample"])
    current = route.census(context, fleet[route.previous.PROFILE.field])
    need(route.active(current) and current["held_owner"] == stopped["held143"]
         and current["transaction_replay_claimed"] and current["first_progress"],
         "different protected nineteenth 143 invocation during recovery")
    diagnostics = fleet["actual_active_private_diagnostics"]
    need(not any(row["epoch"] == 143 for row in diagnostics), "duplicate saved 143 assignment")
    return prior.native_assignments(dict(fleet, **{route.PROFILE.field: current,
        "actual_active_private_diagnostics": [*diagnostics, current]}))
""")
    store("transition_v228.py", transition)

    cutover = re.sub(r"(cutover|[vV])(226|227)(?!\d)", lambda m: m[1] + str(int(m[2])+1),
                     files["cutover227.py"][0].decode())
    ancestor = read(read(ready["old_owner"])["ready"])["package"]
    cutover = once(cutover, ancestor["sha256"], ready["package"]["sha256"])
    cutover = once(cutover, ready["old_owner"]["sha256"], stopped["owner"]["sha256"])
    cutover = once(cutover, '    need(still_old, "the recovered writer must be active for checkpoint handoff")',
                   '    need(not still_old, "the failed writer must have drained for recovery")')
    cutover = once(cutover, "deadline = time.monotonic() + 60", "deadline = time.monotonic() + 150")
    store("cutover228.py", cutover)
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
         and proposal["completed_sample"] == stopped["sample"], "recovery lost the saved 17:48 observation")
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
    for path in (Path(__file__), HERE / "recover.py", HERE / "private166_status.py", HERE.parent / "horizon_epoch162_cadence_timeout/transition.py.in"):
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
