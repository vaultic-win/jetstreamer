"""Rejoin the Anza writer after its V185 restart failed, keeping the armed timer."""

import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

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

STATE = WRITERS / "cadence-armed-v185-restart-20261202-v1"
OWNER = dict(path=str(WRITERS / "FAILED166_CADENCE_V185_ACTIVE.json"),
             sha256="241eec83c8a8b0b4de2356c7ba4bec9f4b4d5e51a5fe3263b4d453dfee2dd1d1")
HEAD = dict(path=str(ROOT / "root061808-live166167170-20261202-v1/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
            sha256="97c5bec62eca5a191a3c9f02860953734539953771d2bdfed8c1296d3e3c7198")
FAILED = "d555662fcf584e759b5cc96c6bfc68b7"
SUCCESS = "7ad2d189f7e94e70a38c781354912448"
FAILURE = "98e322203f7a4ed290d09fe03c09fe15"
TIMER = "horizon-observer-root064808-live166167170-20261202-v1.timer"
DUE = 1796194088
RECOVERY_ERROR = "ValueError: epoch 166 cadence rejoin lost its latest fleet or observer clock"

TRANSITION = '''"""Keep the latest accepted fleet and its already armed timer."""
from pathlib import Path

from evidence import bound, checked, need
from sixteenth162_recovery_clock import inherit
from transition import clock
import transition_v185 as prior

OLD_OWNER = None
OLD_READY = None
OLD_PACKAGE = None
RECOVERY = None
V185_SHA = OLD_OWNER["sha256"]
V185_SEAL = OLD_PACKAGE["sha256"]
assembly, adopt167_169, publisher172 = prior.assembly, prior.adopt167_169, prior.publisher172
native_assignments = prior.native_assignments


def ready(api, head, seal):
    recovery = checked(RECOVERY)
    owner, inherited, fleet = map(checked, (OLD_OWNER, OLD_READY, head))
    old = Path(OLD_PACKAGE["path"]).parent
    new = api["CURRENT"].parent
    need(head == recovery["fleet"] and owner["ready"] == OLD_READY
         and inherited["package"] == OLD_PACKAGE and recovery["owner"] == OLD_OWNER
         and owner["new"]["program"] == str(old / "status_cycle.py") and not owner["producer_mutations"],
         "different stopped writer or accepted fleet")
    config, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample, clock_recovery = inherit(api, head, fleet, config, timer, clock)
    need(sample is None and clock_recovery is None and config == recovery["config"]
         and timer == recovery["timer"], "armed observer changed before recovery")
    active, closed = native_assignments(fleet)
    copies = {key: bound(new / Path(item["path"]).name) for key, item in inherited.items()
              if key != "package" and isinstance(item, dict) and "path" in item
              and Path(item["path"]).parent == old}
    return inherited | copies | dict(package=seal, old_owner=OLD_OWNER, fleet=head,
        config=config, timer=timer, completed_sample=None, sixteenth162_recovery_clock=None,
        protected_private_assignments=active, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), protected_167_publisher=adopt167_169.current(fleet),
        protected_172_publisher=publisher172(), armed_restart_recovery=RECOVERY)


def validate(api, proposed, seal):
    need(ready(api, proposed["fleet"], seal) == proposed, "armed observer or roster changed on recovery")
'''

STOPPED_RECOVERY = '''def recover_stopped(proposed, old, dropin, replacement):
    proof = doc(Path(proposed["armed_restart_recovery"]["path"]),
                proposed["armed_restart_recovery"]["sha256"])
    timer = proof["timer"]
    observed = clock(timer)
    need(proof["owner"] == ref(OLD_ACTIVE) and proof["fleet"] == proposed["fleet"]
         and proof["config"] == proposed["config"] and timer == proposed["timer"]
         and proposed["completed_sample"] is None
         and listed("timer", "active", "horizon-observer-root*") == [timer],
         "the original armed observer changed")
    s = state(WRITER, *ACTOR_PROPS, "ExecStart", "ControlGroup")
    need(s["InvocationID"] == proof["failed"]["INVOCATION_ID"]
         and s["ActiveState"] == "failed" and s["MainPID"] == s["ControlPID"] == "0"
         and not s["Job"] and not s["ControlGroup"] and not old_process(old),
         "the failed writer changed")
    need(s["InvocationID"] != old["invocation_id"], "the prior writer still owns cadence")
    due = int(command("/usr/bin/date", "-u", "-d", observed["NextElapseUSecRealtime"], "+%s"))
    need(due == proof["due"] and due - time.time() > 120, "insufficient armed observer window")
    with Path(old["lock"]["path"]).open("rb") as consumer:
        lock = os.fstat(consumer.fileno())
        need((lock.st_dev, lock.st_ino) == (old["lock"]["device"], old["lock"]["inode"]),
             "the original writer lock changed")
        fcntl.flock(consumer, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if READY.exists():
            need(doc(READY) == proposed, "different staged recovery")
        else:
            private_write(READY, raw_recovery_ready(proposed), 0o400)
        if dropin.exists():
            need(dropin.read_bytes() == replacement, "different staged definition")
        else:
            private_write(dropin, replacement, 0o644)
        systemctl("daemon-reload")
        need(str(NEW / "status_cycle.py") in state(WRITER, "ExecStart")["ExecStart"]
             and clock(timer) == observed, "the recovered definition changed the armed timer")
    systemctl("start", WRITER)


'''


def command(*args):
    return subprocess.check_output(args, text=True, timeout=15).strip()


def evidence():
    old = read(OWNER)["new"]
    fields = ("ActiveState", "InvocationID", "MainPID", "ControlPID", "ControlGroup", "Job", "Result")
    state = dict(row.split("=", 1) for row in command(
        "systemctl", "show", WRITER, *(arg for field in fields for arg in ("-p", field))).splitlines())
    need(state == dict(zip(fields, ("failed", FAILED, "0", "0", "", "", "exit-code")))
         and not Path(f"/proc/{old['pid']}").exists(), "the stopped writer changed")
    filters = ("_PID=1", "_UID=0", "UNIT=" + WRITER)
    stopped, = journal(*filters, "INVOCATION_ID=" + old["invocation_id"], "MESSAGE_ID=" + SUCCESS)
    failed, = journal(*filters, "INVOCATION_ID=" + FAILED, "MESSAGE_ID=" + FAILURE)
    error, = journal("_SYSTEMD_INVOCATION_ID=" + FAILED, "MESSAGE=" + RECOVERY_ERROR)
    need(failed["EXIT_CODE"] == "exited" and failed["EXIT_STATUS"] == "1"
         and stopped["_BOOT_ID"] == failed["_BOOT_ID"] == error["_BOOT_ID"]
         and int(stopped["__REALTIME_TIMESTAMP"]) < int(error["__REALTIME_TIMESTAMP"]) <= int(failed["__REALTIME_TIMESTAMP"]),
         "different V185 stop or rejoin failure")
    fleet = read(HEAD)
    config = fleet["sole_next_observer"]
    timer_rows = command("systemctl", "list-units", "--type=timer", "--state=active",
                         "--no-legend", "--plain", "horizon-observer-root*").splitlines()
    need(HEAD == latest_fleet() and fleet["sole_next_timer"] == TIMER
         and [row.split()[0] for row in timer_rows] == [TIMER]
         and int(command("date", "-u", "-d", command("systemctl", "show", TIMER,
                     "-p", "NextElapseUSecRealtime", "--value"), "+%s")) == DUE
         and DUE - time.time() > 120 and not Path(read(config)["output"]).exists(),
         "different accepted fleet or armed observer")
    return dict(owner=OWNER, fleet=HEAD, timer=TIMER, due=DUE, config=config, stopped=stopped,
                failed=failed, error=error)


def derive(revision, proof):
    active = read(OWNER)
    parent = read(active["ready"])
    old = Path(parent["package"]["path"]).parent
    new = old.with_name("tools-cold168-retry5-failed166-v186-entry146")
    inherited = read_package(old, parent["package"]["sha256"])
    files = {name: member for name, member in inherited.items() if name != "SHA256SUMS"}

    def body(name):
        return files[name][0].decode()

    def put(name, content):
        compile(content, name, "exec")
        files[name] = content.encode(), inherited.get(name, (None, 0o444))[1]

    put("status_cycle.py", lift(body("status_cycle.py"), 185, 186))
    transition = TRANSITION
    for key, pin in (("OLD_OWNER", OWNER), ("OLD_READY", active["ready"]),
                     ("OLD_PACKAGE", parent["package"]), ("RECOVERY", proof)):
        transition = change(transition, key + " = None", key + " = " + repr(pin))
    put("transition_v186.py", transition)
    cutover = re.sub(r"(cutover|[vV])(184|185)(?!\d)",
                     lambda m: m[1] + str(int(m[2]) + 1), body("cutover185.py"))
    previous = read(read(parent["old_owner"])["ready"])["package"]
    cutover = change(cutover, previous["sha256"], parent["package"]["sha256"])
    cutover = change(cutover, parent["old_owner"]["sha256"], OWNER["sha256"])
    start = cutover.index("def recover_stopped(")
    end = cutover.index("def raw_recovery_ready(", start)
    put("cutover186.py", cutover[:start] + STOPPED_RECOVERY + cutover[end:])
    for name, count in (("full170_status.py", 1), ("cold170_status.py", 5), ("joint168_status.py", 3)):
        anchor = repr(old.name) + ")"
        put(name, change(body(name), anchor, repr(old.name) + ", " + repr(new.name) + ")", count))
    ledger = dict(revision=revision, prior_writer=OWNER, prior_package=parent["package"], recovery=proof)
    files["SOURCE.json"] = (json.dumps(ledger, sort_keys=True) + "\n").encode(), 0o444
    return old, new, files


def stage(old, new, files, scratch):
    scratch.mkdir(mode=0o700, exist_ok=True)
    package = seal(new, persist_members(scratch / "members", files, old), scratch / "PLAN.json")
    need(sealed_values(package) == member_values(files), "different sealed recovery members")
    ready = json.loads(subprocess.check_output(
        [sys.executable, "-IB", str(new / "status_cycle.py"), "--check-v186-handoff",
         HEAD["path"], HEAD["sha256"]], timeout=150))
    need(ready["package"] == package and ready["old_owner"] == OWNER
         and ready["completed_sample"] is None and ready["timer"] == TIMER, "different armed handoff")
    return ready


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("fixture", "issue"))
    options = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the writer controller")
    os.umask(0o077)
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    source = Path(__file__).resolve()
    need(source.read_bytes() == git(repo, "show", f"{revision}:{source.relative_to(repo)}"),
         "unpublished writer recovery")
    with shared.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        observed = evidence()
        STATE.mkdir(mode=0o700, exist_ok=True)
        path = STATE / "RECOVERY.json"
        proof = reference(path) if path.exists() else save(path, observed)
        need(read(proof) == observed, "the stopped writer evidence changed")
        old, new, files = derive(revision, proof)
        signature = sha256(json.dumps(member_values(files), sort_keys=True).encode()).hexdigest()
        if options.mode == "fixture":
            need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "use a private mount namespace")
            subprocess.run(["mount", "--make-rprivate", "/"], check=True)
            subprocess.run(["mount", "-t", "tmpfs", "-o", "size=128M,noswap,mode=0700", "tmpfs", "/tmp"], check=True)
            scratch = Path("/tmp")
            overlay(scratch, WRITERS)
            ready = stage(old, new, files, scratch / "staging")
            result = save(STATE / "QUALIFICATION.json", dict(revision=revision, proof=proof,
                          signature=signature, ready=ready, production_started=False))
        else:
            qualified = read(reference(STATE / "QUALIFICATION.json"))
            need(qualified["revision"] == revision and qualified["proof"] == proof
                 and qualified["signature"] == signature and not qualified["production_started"],
                 "armed recovery differs from its fixture")
            ready = stage(old, new, files, STATE / "staging")
            need(ready == dict(qualified["ready"], package=ready["package"]), "armed proposal changed")
            result = save(STATE / "READY.json", ready)
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
