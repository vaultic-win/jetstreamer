"""Account for the enrolled epoch 146 producer after its replay worker exits."""
import os
from pathlib import Path
import re
import stat


UNIT = "horizon-qualify-146-full-local-20261126-v1.service"
GUARD = "horizon-guard-146-full-local-20261126-v1"
INVOCATION = "8335cc04ab4947109edac899552ac2f8"
ENROLLMENT_SHA = "02699547d43c9f06f4544c555078e54e29099d602cd9144b5cbd728e088052be"
WORKER_SHA = "d48600d6a0526eda1b1c33d518d8be8a813d1f53de523d4467e1d1edbdfa5d1c"
RUN = Path("/home/sol/.jetstreamer-private/epoch146-standard-lane-20261122-v1/full-local-v1")
ROOT = Path("/var/lib/jetstreamer/horizon_runtime_data/epoch146-full-local-admission-20261126-v1")


def archive_evidence(core, row):
    need, read = core["need"], core["read"]
    enrollment, ref = read(ROOT / "FULL146_STATUS_ENROLLMENT.json", ENROLLMENT_SHA)
    original, _ = read(ROOT / "FULL146_FIRST_PROTECTED_WORKER.json", WORKER_SHA)
    actor = enrollment["actor"]
    need(row["enrollment"] == ref and row["actor"] == actor and actor["producer_invocation_id"] == INVOCATION
         and actor["producer_unit"] == UNIT and row["epoch"] == 146 and original["enrollment"] == ref,
         "different epoch 146 enrollment or native producer")
    worker = Path(original["worker"]["path"])
    scratch, = (p for p in worker.parents if p.name == "scratch")
    archive = scratch.parent / "archives/epoch-146.jet"
    need(archive.is_relative_to(RUN) and archive.resolve(strict=True) == archive,
         "different epoch 146 archive path")
    log = RUN / "producer.log"
    with os.fdopen(os.open(log, os.O_RDONLY | os.O_NOFOLLOW), "rb") as stream:
        meta = os.fstat(stream.fileno())
        need(log.resolve(strict=True) == log and stat.S_ISREG(meta.st_mode)
             and meta.st_uid == 0 and meta.st_nlink == 1 and not meta.st_mode & 0o022,
             "untrusted epoch 146 append log")
        stream.seek(max(0, meta.st_size - 64 * 1024))
        tail = stream.read(64 * 1024)
    terminal = tail.rfind(b"historical checkpoint slot=63503999 ")
    verified = tail.find(b"snapshot verification complete", terminal)
    completed = re.search(rb"horizon archive complete: slots=432000[^\n]*\bepochs=1\b[^\n]*\bbytes=(\d+) ", tail)
    info = archive.lstat()
    need(terminal >= 0 and verified > terminal and completed and completed.start() > verified
         and int(completed[1]) == info.st_size > 0
         and stat.S_ISREG(info.st_mode) and not info.st_mode & 0o222 and info.st_nlink == 1
         and info.st_uid == 1001 and info.st_dev == meta.st_dev,
         "epoch 146 terminal Bank, snapshot or archive finalization is incomplete")
    return dict(path=str(archive), device=info.st_dev, inode=info.st_ino, bytes=info.st_size,
                mtime_ns=info.st_mtime_ns, ctime_ns=info.st_ctime_ns)


def observe(core, fleet, rosters, anchors):
    need, state, bound = core["need"], core["state"], core["bound"]
    row = fleet["current_full146"]
    procs = rosters[UNIT]
    anchor = anchors[UNIT]
    original = bound(anchor)
    parent = procs[0]
    need(len(procs) == 2 and row["actor"]["producer_pid"] == parent[0]
         and row["actor"]["start_ticks"] == parent[1] and original["producer_invocation_id"] == INVOCATION
         and original["producer"]["pid"] == parent[0]
         and original["producer"]["cgroup"] == "/system.slice/" + UNIT,
         "different epoch 146 parent in inherited allocation")
    archive = archive_evidence(core, row)
    if row["phase"] == "terminal":
        terminal = bound(row["terminal"])
        event = terminal["pid1_terminal_event"]
        need(terminal["enrollment"] == row["enrollment"] and terminal["disposition"] == "local-complete"
             and terminal["resource_credit_bytes"] == 0 and not terminal["archive_publication_authorized"]
             and event["_PID"] == "1" and event["_UID"] == "0" and event["UNIT"] == UNIT
             and event["INVOCATION_ID"] == INVOCATION
             and event["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448", "different epoch 146 terminal")
        for unit in (UNIT, GUARD + ".timer", GUARD + ".service"):
            core["inactive"](unit)
        need(not Path("/sys/fs/cgroup/system.slice", UNIT, "cgroup.procs").exists(),
             "epoch 146 cgroup has yet to drain")
        return dict(phase="terminal", unit=UNIT, invocation=INVOCATION, archive=archive,
                    terminal=row["terminal"], sample=None, physical=0, resident=0)

    def identity(manager):
        return (manager["Id"], manager["InvocationID"], manager["MainPID"], manager["ControlGroup"],
                manager["MemoryMax"], manager["MemorySwapMax"], manager["CPUQuotaPerSecUSec"])

    live = state(UNIT)
    timer = row["guard_timer"]
    need(row["phase"] == "bootstrap" and row["worker"] is None and not row["measured_progress"]
         and identity(live) == identity(row["unit"]) and live["InvocationID"] == INVOCATION
         and timer["Id"] == GUARD + ".timer" and timer["Triggers"] == GUARD + ".service"
         and original["plan_sha256"] == row["guard_protection"]["sha256"],
         "different epoch 146 finalizer or guard plan")
    sample, physical, resident = core["protected"](
        UNIT, procs[:1], timer["InvocationID"], anchor, 68 << 30, "6.250000s", True, finalizing=True,
    )
    return dict(phase="finalizing", unit=UNIT, invocation=INVOCATION, archive=archive,
                sample=sample, physical=physical, resident=resident)
