"""Bind the verified replacement of the original epoch 166 publication watcher."""

import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix"),
                str(HERE.parent / "horizon_epoch147_bounded_entry")]
import capture_enrollment as capture
from following_prepare import git, need, read, reference, save
from qualify_enrollment import materialize
from registration_provider import once, package, propagate_member_hashes

ROOT = capture.RUNTIME / "epoch162-first-hourly-completion-20261127-v2"
PARENT_DIR = ROOT / "issued-price-v230"
TARGET = ROOT / "issued-price-v231"
PARENT = dict(path=str(PARENT_DIR / "deployment-seal-receipt.json"),
              sha256="dc6709cbb4491c4a55dbd081c31bc6d3595f275ac2f4f16cfb925354b214e442")
DONOR = dict(path=str(ROOT / "SPLIT_AND_166_WATCHERS_1795819276953592886.json"),
             sha256="64aa76de4fb179a650488d3d53c05050aff7b4fa97ef60c61d3726e42545133c")
STATE = capture.RUNTIME / "epoch166-retry10-publication-rearm-20261204-v1"
EVIDENCE = STATE / "REARM.json"
QA = STATE / "QUALIFIED.json"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
PATH_UNIT = "horizon-166-retry10-publication.path"
SERVICE = "horizon-166-retry10-publication.service"
OLD = "608f78811dc84882aaa68dd8bb6a921f"
NEW = "a4d66b51740c4286a4a32ecad4c94642"
RECEIPT = Path("/var/lib/jetstreamer/horizon_runtime_data/epoch166-retry10-terminal-20261121-v1/TERMINAL_SUCCESS.json")
PROPS = "Id,ActiveState,SubState,Job,ControlGroup,MainPID,ControlPID,InvocationID,Paths,Triggers,FragmentPath,DropInPaths"


def status(unit):
    output = subprocess.check_output(["/usr/bin/systemctl", "show", "--all", "-p", PROPS, unit],
                                     text=True, timeout=25)
    return dict(line.split("=", 1) for line in output.splitlines())


def pid1_event(invocation, message_id):
    raw = subprocess.check_output(["/usr/bin/journalctl", "-b", "-q", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
        "UNIT=" + PATH_UNIT, "INVOCATION_ID=" + invocation, "MESSAGE_ID=" + message_id], text=True, timeout=25)
    event, = map(json.loads, raw.splitlines())
    need(event["INVOCATION_ID"] == invocation and event["UNIT"] == PATH_UNIT and event["__CURSOR"],
         "different invocation-bound systemd event")
    return event


def evidence():
    expected = read(DONOR)["native"][PATH_UNIT]
    watcher, service = status(PATH_UNIT), status(SERVICE)
    fragment = Path("/etc/systemd/system") / PATH_UNIT
    need(expected["InvocationID"] == OLD and watcher["Id"] == PATH_UNIT and watcher["InvocationID"] == NEW
         and (watcher["ActiveState"], watcher["SubState"]) == ("active", "waiting")
         and watcher["FragmentPath"] == str(fragment) and not watcher["DropInPaths"] and not watcher["Job"]
         and watcher["Paths"] == expected["Paths"] == f"{RECEIPT} (PathExists)"
         and watcher["Triggers"] == expected["Triggers"] == SERVICE and not RECEIPT.exists()
         and service["Id"] == SERVICE and service["ActiveState"] == "inactive" and not service["ControlGroup"]
         and not service["Job"] and service["MainPID"] == service["ControlPID"] == "0",
         "different dormant publication watch or triggered receiver")
    failure = pid1_event(OLD, "d9b373ed55a64feb8242e02dbe79a49c")
    restart = pid1_event(NEW, "39f53479d3a045ac8e11786248231fbf")
    need("result 'resources'" in failure["MESSAGE"] and restart["JOB_RESULT"] == "done"
         and failure["_BOOT_ID"] == restart["_BOOT_ID"]
         and int(failure["__REALTIME_TIMESTAMP"]) < int(restart["__REALTIME_TIMESTAMP"]),
         "publication watch lacks exact resource failure and successful rearm")
    return dict(original=DONOR, path=watcher, receiver=service, fragment=reference(fragment),
                failure=failure, restart=restart, resource_credit_bytes=0)


def derive(pin, revision):
    files = package(PARENT)
    original = {name: body for name, (body, _) in files.items() if name.endswith(".py")}
    out = {name: (body.replace(os.fsencode(PARENT_DIR), os.fsencode(TARGET)) if name in original else body, mode)
           for name, (body, mode) in files.items() if name != "SHA256SUMS"}
    body, mode = out["capacity.py"]
    anchor = "            expected = old[name]\n"
    checked = f'''            if name == {PATH_UNIT!r}:
                need(expected['InvocationID'] == {OLD!r}, 'different original 166 publication watcher')
                expected = dict(expected, InvocationID={NEW!r})
'''
    out["capacity.py"] = once(body.decode(), anchor, anchor + checked).encode(), mode
    propagate_member_hashes(original, out)
    ledger = json.loads(out["SOURCE.json"][0])
    ledger.update(revision=revision, prior_shared_price=PARENT, publication_watch_rearm=pin)
    out["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name in original:
        compile(out[name][0], str(TARGET / name), "exec")
    return out


def signature(files):
    return {name: sha256(body).hexdigest() for name, (body, _) in sorted(files.items())}


def source_revision():
    revision = git(REPO, "rev-parse", "HEAD").decode().strip()
    git(REPO, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    source = Path(__file__).resolve()
    need(source.read_bytes() == git(REPO, "show", f"{revision}:{source.relative_to(REPO)}"),
         "different published rearm operator")
    return revision


def fixture(stage, pin, revision):
    need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "use a private mount namespace")
    lower, upper, work = (stage / name for name in ("lower", "upper", "work"))
    for path in (lower, upper, work):
        path.mkdir(mode=0o700)
    subprocess.run(["/usr/bin/mount", "--bind", ROOT, lower], check=True, timeout=20)
    subprocess.run(["/usr/bin/mount", "-t", "overlay", "overlay", "-o",
                    f"lowerdir={lower},upperdir={upper},workdir={work}", ROOT], check=True, timeout=20)
    parents = capture.parents()
    need(parents[0] == PARENT and read(pin) == evidence(), "different live custody or pricing parent")
    files = derive(pin, revision)
    proposed = materialize(TARGET, files, stage / "sealed", inherited=PARENT_DIR)
    whole, _ = capture.census((proposed, parents[1]))
    need(whole["package"] == proposed and whole["writer"] == parents[1] and not whole["resource_credit_bytes"],
         "replacement provider did not retain the current writer and custody")
    return dict(parent=PARENT, writer=parents[1], fleet=whole["fleet"], revision=revision,
                rearm=pin, members=signature(files), resource_credit_bytes=0)


def main(action, stage=None):
    revision = source_revision()
    if action == "fixture":
        return fixture(stage, reference(EVIDENCE), revision)
    if action == "qualify":
        STATE.mkdir(mode=0o700)
        save(EVIDENCE, evidence())
        with tempfile.TemporaryDirectory(prefix="private-", dir=STATE) as scratch:
            output = subprocess.check_output(["/usr/bin/unshare", "--mount", "--propagation", "private",
                sys.executable, "-IB", __file__, "fixture", scratch], text=True, timeout=500)
        return save(QA, json.loads(output.splitlines()[-1]))
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        proof = read(reference(QA))
        pin = reference(EVIDENCE)
        need(proof["revision"] == revision and proof["rearm"] == pin and read(pin) == evidence()
             and capture.parents() == (proof["parent"], proof["writer"])
             and capture.latest_fleet() == proof["fleet"] and proof["parent"] == PARENT
             and not proof["resource_credit_bytes"] and not TARGET.exists(),
             "rearm qualification or current owner changed")
        files = derive(pin, revision)
        need(proof["members"] == signature(files), "replacement price members changed")
        return materialize(TARGET, files, STATE / "issued", inherited=PARENT_DIR)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("qualify", "issue", "fixture"))
    cli.add_argument("stage", type=Path, nargs="?")
    args = cli.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the existing fleet operator")
    os.umask(0o077)
    print(json.dumps(main(args.action, args.stage), sort_keys=True), flush=True)
