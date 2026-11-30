"""Freeze the drained epoch 271 replay outputs in place for private extraction."""

import fcntl
import hashlib
import json
import os
import stat
import subprocess
import sys
import tempfile
from contextlib import ExitStack
from pathlib import Path


V = Path("/var/lib/jetstreamer")
STATE = V / "horizon271-v1814-tail-runtime-v2"
LOCK = V / "horizon-seven-publication-controller-v222/cycle.lock"
OUTPUT = Path("/home/ubuntu/.jetstreamer-private/qualification-271-v1814-tail-v2/output")
UNIT = "horizon-perf-epoch271-v1814@tail-v2.service"
GUARD = "horizon-271-v1814-tail-protective-v2"
ARCHIVE = "epoch-271-with-verification-tail.jet"
CHECKPOINT = "7tSMYJiQq4tsgVWiSL8UmCjCfXJ2uuwoBwdHQfm3qGCb"


def reference(path, raw):
    return {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest()}


def read_sealed(path):
    info = path.lstat()
    assert path.resolve() == path and stat.S_ISREG(info.st_mode)
    assert info.st_uid == 0 and info.st_nlink == 1 and not info.st_mode & 0o222
    raw = path.read_bytes()
    assert path.lstat().st_ctime_ns == info.st_ctime_ns
    return reference(path, raw), json.loads(raw)


def seal(path, value):
    assert not path.exists()
    raw = (json.dumps(value, indent=2) + "\n").encode()
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as staged:
        temporary = Path(staged.name)
        try:
            staged.write(raw)
            staged.flush()
            os.fchmod(staged.fileno(), 0o400)
            os.fsync(staged.fileno())
            # The cadence lock serializes writers to this root-owned directory.
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    return reference(path, raw)


def properties(unit, fields):
    output = subprocess.check_output(
        ["systemctl", "show", unit, "--property=" + ",".join(fields)],
        text=True,
        timeout=10,
    )
    return dict(line.split("=", 1) for line in output.splitlines())


def confirm_drained(invocation):
    fields = ("ActiveState", "MainPID", "ControlPID", "ControlGroup", "Job")
    producer = properties(UNIT, (*fields, "InvocationID", "Result", "ExecMainStatus"))
    assert producer["ActiveState"] == "inactive"
    assert producer["InvocationID"] in ("", invocation)
    assert producer["Result"] in ("", "success") and producer["ExecMainStatus"] in ("", "0")
    guard = properties(GUARD + ".service", fields)
    assert guard["ActiveState"] in ("inactive", "failed")
    for state in (producer, guard):
        assert state["MainPID"] in ("", "0") and state["ControlPID"] in ("", "0")
        assert not state["ControlGroup"] and not state["Job"]
    for unit in (UNIT, GUARD + ".service"):
        assert not Path("/sys/fs/cgroup/system.slice", unit).exists()
    assert properties(GUARD + ".timer", ("ActiveState", "Job")) == {
        "ActiveState": "inactive", "Job": "",
    }


def identity(info):
    return dict(device=info.st_dev, inode=info.st_ino, bytes=info.st_size,
                mtime_ns=info.st_mtime_ns, ctime_ns=info.st_ctime_ns)


def observed(file, path, uid):
    info = os.fstat(file.fileno())
    assert path.resolve() == path and stat.S_ISREG(info.st_mode)
    assert info.st_uid == uid and info.st_nlink == 1 and info.st_size > 0
    current = identity(info)
    assert identity(path.lstat()) == current
    return current, stat.S_IMODE(info.st_mode)


def same_inode_and_contents(before, after):
    return all(before[field] == after[field] for field in ("device", "inode", "bytes", "mtime_ns"))


def freeze_sources(terminal_ref, sources, state, recheck, uid=1000):
    intent = state / "extraction-source-freeze-intent.json"
    done = state / "extraction-source-frozen.json"
    wanted = {
        "schema": "foundation-epoch271-extraction-source-freeze-intent-v1",
        "terminal": terminal_ref, "sources": sources,
    }
    prior = read_sealed(done) if done.exists() else None
    resuming = intent.exists()
    if resuming:
        assert read_sealed(intent)[1] == wanted
    assert prior is None or resuming
    final = []
    with ExitStack() as stack:
        opened = []
        for source in sources:
            path = Path(source["path"])
            file = stack.enter_context(os.fdopen(os.open(
                path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb"))
            current, mode = observed(file, path, uid)
            sealed = source["identity"]
            assert current["device"] == state.stat().st_dev and mode in (0o400, 0o600)
            if current != sealed:
                assert resuming and mode == 0o400 and same_inode_and_contents(sealed, current)
                if prior is None:
                    # A prior run may have been interrupted after fchmod.
                    assert hashlib.file_digest(file, "sha256").hexdigest() == source["sha256"]
                    assert observed(file, path, uid) == (current, mode)
            opened.append((source, file, path, current, mode))
        recheck()
        if prior is None and not resuming:
            seal(intent, wanted)
        for source, file, path, current, mode in opened:
            assert observed(file, path, uid) == (current, mode)
            if prior is None and mode == 0o600:
                os.fchmod(file.fileno(), 0o400)
                os.fsync(file.fileno())
            frozen, mode = observed(file, path, uid)
            assert mode == 0o400 and same_inode_and_contents(current, frozen)
            final.append({**source, "identity": frozen})
        recheck()
        for frozen, (_, file, path, _, _) in zip(final, opened, strict=True):
            assert observed(file, path, uid) == (frozen["identity"], 0o400)
        result = {
            "schema": "foundation-epoch271-extraction-source-frozen-v1",
            "epoch": 271, "terminal": terminal_ref, "intent": read_sealed(intent)[0],
            "sources": final, "copy_bytes": 0, "extraction_admitted": False,
            "publication_authorized": False,
        }
        if prior is not None:
            assert prior[1] == result
            return prior[0]
        return seal(done, result)


def run(expected_sha):
    terminal_ref, terminal = read_sealed(STATE / "terminal.json")
    assert terminal_ref["sha256"] == expected_sha
    registration, launch = read_sealed(STATE / "cadence-registration-v2.json")
    invocation = launch["invocation_id"]
    assert launch["epoch"] == 271 and launch["unit"] == UNIT and launch["launched"]
    assert launch["kind"] == "epoch271-private-verification-tail"
    assert launch["run_root"] == str(OUTPUT.parent) and launch["terminal_slot"] == 117515824
    assert terminal["registration"] == registration
    assert terminal["schema"] == "foundation-epoch271-v1814-tail-terminal-v1"
    assert terminal["epoch"] == 271 and terminal["verification_tail_checkpoint_verified"] is True
    assert terminal["last_epoch_slot"] == 117503999
    assert terminal["canonical_epoch_publication_authorized"] is False
    producer = terminal["producer"]
    assert producer["Id"] == UNIT and producer["InvocationID"] == invocation
    assert producer["Result"] == "success" and producer["ExecMainStatus"] == "0"
    assert terminal["timer_drained"] == {"ActiveState": "inactive", "Job": ""}
    evidence = terminal["evidence"]
    assert evidence["registration"] == registration and evidence["pid1_exit"] == terminal["pid1_exit"]
    checkpoint = evidence["terminal_checkpoint"]
    assert checkpoint["slot"] == 117515824 and checkpoint["accounts_hash"] == CHECKPOINT
    assert checkpoint["slot_complete"] is True
    sources = [evidence["archive"], evidence["segment_manifest"]]
    assert [item["path"] for item in sources] == [
        str(OUTPUT / ARCHIVE), str(OUTPUT / (ARCHIVE + ".segment.json")),
    ]
    assert OUTPUT.stat().st_dev == Path("/home/sol").stat().st_dev

    def recheck():
        assert read_sealed(STATE / "terminal.json")[0] == terminal_ref
        assert read_sealed(STATE / "cadence-registration-v2.json")[0] == registration
        confirm_drained(invocation)

    return freeze_sources(terminal_ref, sources, STATE, recheck)


if __name__ == "__main__":
    assert __debug__ and os.geteuid() == 0
    _, terminal_sha256 = sys.argv
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        print(json.dumps(run(terminal_sha256)))
