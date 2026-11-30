"""Independently verify the completed epoch 230 interval bound by the native roster."""

import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time


BASE = Path("/var/lib/jetstreamer")
UNIT = "foundation-230-through-99532078-full-poh-v1.service"
STATE = BASE / "horizon230-through-99532078-full-poh-v1"
FIRST, LAST = 99_524_337, 99_532_078
COUNT = LAST - FIRST + 1


def identity(info):
    return dict(device=info.st_dev, inode=info.st_ino, bytes=info.st_size,
                mtime_ns=info.st_mtime_ns, ctime_ns=info.st_ctime_ns)


def open_single(path):
    assert path.resolve(strict=True) == path
    stream = os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb")
    info = os.fstat(stream.fileno())
    assert stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and not info.st_mode & 0o022
    return stream


def require_digest(stream, expected):
    stream.seek(0)
    assert hashlib.file_digest(stream, "sha256").hexdigest() == expected
    stream.seek(0)


def write_receipt(name, body):
    final = STATE / name
    staged = final.with_suffix(".pending")
    with staged.open("x") as stream:
        json.dump(body, stream, sort_keys=True, indent=2)
        stream.write("\n")
        os.fchmod(stream.fileno(), 0o400)
        stream.flush()
        os.fsync(stream.fileno())
    os.link(staged, final)
    staged.unlink()
    fd = os.open(STATE, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def current_owner():
    fields = "Id,InvocationID,MainPID,AllowedCPUs,MemoryMax,MemorySwapMax,LimitFSIZE"
    raw = subprocess.check_output(
        ["/usr/bin/systemctl", "show", f"--property={fields}", UNIT], text=True
    )
    row = dict(line.split("=", 1) for line in raw.splitlines() if "=" in line)
    assert row == dict(Id=UNIT, InvocationID=os.environ["INVOCATION_ID"],
                       MainPID=str(os.getpid()), AllowedCPUs="10", MemoryMax=str(2 << 30),
                       MemorySwapMax="0", LimitFSIZE=str(32 << 20))
    return row


def main():
    os.umask(0o077)
    assert __debug__ and os.geteuid() == 0
    assert STATE.resolve() == STATE and STATE.stat().st_uid == 0 and STATE.stat().st_mode & 0o777 == 0o700
    fit_path, fit_sha = Path(sys.argv[1]), sys.argv[2]
    assert len(sys.argv) == 3 and re.fullmatch(r"[a-f0-9]{64}", fit_sha)
    assert fit_path.parent.parent == BASE and fit_path.name == "roster.json"
    with open_single(fit_path) as fit_file:
        info = os.fstat(fit_file.fileno())
        assert info.st_uid == 0 and info.st_size <= 1 << 20
        require_digest(fit_file, fit_sha)
        fit = json.load(fit_file)
    assert fit["schema"] == "foundation-epoch230-through-99532078-poh-roster-v1"
    assert fit["epoch"] == 230 and fit["publication_authorized"] is False
    assert 0 <= time.time() - fit["recorded_unix_seconds"] <= 120
    budget = fit["capacity"]
    assert budget["fits"] is True and budget["cpus"] == "10"
    assert budget["candidate_total_memory_bytes"] == 2 << 30
    assert budget["candidate_disk_bytes"] == 64 << 20
    free = os.statvfs("/home/sol")
    assert free.f_bavail * free.f_frsize >= budget["required_disk_bytes"]
    scope = fit["closed_230_poh_quote"]
    assert scope["unit"] == UNIT and scope["read_only"] is True
    archive_path = Path(scope["archive"]["path"])
    reader_path = Path(scope["verifier"]["path"])
    bootstrap, terminal = scope["bootstrap_checkpoint"], scope["terminal_checkpoint"]
    assert (bootstrap["slot"], terminal["slot"]) == (FIRST - 1, LAST)
    owner = current_owner()
    with open_single(reader_path) as reader:
        require_digest(reader, scope["verifier"]["sha256"])
    log = STATE / "verifier.log"
    with open_single(archive_path) as archive, log.open("xb") as output:
        descriptor = archive.fileno()
        assert identity(os.fstat(descriptor)) == scope["archive"]["identity"]
        require_digest(archive, scope["archive"]["sha256"])
        args = [str(reader_path), f"/proc/self/fd/{descriptor}", "--full",
                "--anchor", str(FIRST - 1), bootstrap["last_blockhash"],
                "--expected-terminal", str(LAST), terminal["last_blockhash"], "--threads", "1"]
        write_receipt("start.json", dict(unit=owner, argv=args,
                      roster=dict(path=str(fit_path), sha256=fit_sha), archive=scope["archive"]))
        subprocess.run(args, pass_fds=(descriptor,), stdout=output, stderr=subprocess.STDOUT, check=True)
        output.flush()
        os.fsync(output.fileno())
        assert identity(os.fstat(descriptor)) == identity(archive_path.lstat()) == scope["archive"]["identity"]
        require_digest(archive, scope["archive"]["sha256"])
    raw = log.read_bytes()
    report = raw.decode()
    recomputed = re.search(r"PoH recompute: ([\d,]+) OK, 0 mismatched", report)
    assert recomputed and int(recomputed[1].replace(",", "")) > 0
    assert f"{COUNT:,} / {COUNT:,} slots" in report
    assert f"CANONICAL TERMINAL OK: expected slot={LAST} blockhash={terminal['last_blockhash']}" in report
    assert "RESULT: OK: every block's PoH recomputes" in report
    write_receipt("receipt.json", dict(
        schema="foundation-epoch230-closed-window-full-poh-v1", epoch=230,
        first_slot=FIRST, last_slot=LAST, slots=COUNT,
        unit=UNIT, invocation_id=owner["InvocationID"], producer_exit_status=0,
        native_terminal=scope["native_terminal"], terminal_blockhash=terminal["last_blockhash"],
        archive_path=str(archive_path), archive_sha256=scope["archive"]["sha256"],
        verifier=scope["verifier"], verifier_log=dict(path=str(log), sha256=hashlib.sha256(raw).hexdigest()),
        full_poh_verified=True, all_positions_read=True, publication_authorized=False,
    ))


if __name__ == "__main__":
    main()
