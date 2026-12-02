"""Recognize and debit the exact epoch 170 private verifier in the native audit slice."""

from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import stat
import time

ROOT = Path("/home/sol/.jetstreamer-private/epoch170-private-current-verification-20261202-v1")
UNIT = "horizon-170-private-current-verification-20261202-v1.service"
SLICE = Path("/sys/fs/cgroup/horizonaudit.slice")
SERIAL = Path("/run/lock/horizon-epoch140-suffix-compiler.lock")
FIELD = "private_verification170"
ADMISSION = "horizon-170-private-current-verification-admission-v2"
PROJECTION = "horizon-170-bounded-physical-verification-fit-v1"
RAM = 2 << 30
CPU = 1_000_000
EVIDENCE = 16 << 20


def need(ok, why):
    if not ok:
        raise ValueError(why)


def reference(path, expected=None, *, document=True):
    with open(path, "rb", opener=lambda p, mode: os.open(p, mode | os.O_NOFOLLOW | os.O_NONBLOCK)) as source:
        info = os.fstat(source.fileno())
        need(path.is_absolute() and path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode)
             and info.st_uid == info.st_gid == 0 and info.st_nlink == 1 and not info.st_mode & 0o222,
             f"different sealed verification input {path}")
        if document:
            need(info.st_size <= 4 << 20, f"oversized sealed verification input {path}")
            raw = source.read((4 << 20) + 1)
            need(len(raw) == info.st_size, f"verification input size changed {path}")
            digest = sha256(raw).hexdigest()
        else:
            digest = file_digest(source, "sha256").hexdigest()
        after = path.lstat()
        need((after.st_dev, after.st_ino, after.st_size, after.st_ctime_ns) ==
             (info.st_dev, info.st_ino, info.st_size, info.st_ctime_ns),
             f"sealed verification input changed {path}")
    pin = dict(path=str(path), sha256=digest)
    need(expected is None or pin == expected, f"wrong verification digest {path}")
    return pin, json.loads(raw) if document else None


def vacant(state):
    return (state["ActiveState"] in ("inactive", "failed")
            and state["MainPID"] == state["ControlPID"] == "0"
            and not state["Job"] and not state["ControlGroup"] and not (SLICE / UNIT).exists())


def booking():
    path = ROOT / "BOOKING.json"
    try:
        _, doc = reference(path)
    except FileNotFoundError:
        return None
    attempt = ROOT / doc["attempt"]
    need(re.fullmatch(r"attempt-[1-9][0-9]*", doc["attempt"]) and attempt.is_dir()
         and attempt.resolve(strict=True) == attempt and doc["unit"] == UNIT
         and doc["schema"] == "horizon-170-private-current-verification-booking-v1"
         and doc["publication_authorized"] is False
         and 0 < doc["valid_until"] - doc["issued_at"] <= 180,
         "different private verification booking")
    for directory in (ROOT, attempt):
        m = directory.lstat()
        need(m.st_uid == m.st_gid == 0 and stat.S_IMODE(m.st_mode) == 0o700,
             "different epoch 170 private directory")
    _, scope = reference(Path(doc["scope"]["path"]), doc["scope"])
    need(scope["schema"] == "horizon-170-private-v5-native-verification-scope-v1"
         and scope["epoch"] == 170 and scope["publication_authorized"] is False,
         "different epoch 170 verification scope")
    return doc, attempt


def reservation(doc, attempt, phase):
    return dict(unit=UNIT, phase=phase, memory_bytes=RAM, cpu_micros=CPU, evidence_bytes=EVIDENCE,
                archive_growth_bytes=0, resource_credit_bytes=0, scope=doc["scope"],
                deployment=doc["deployment"], output=str(attempt))


def observer(core, limits):
    state = core.state(UNIT)
    current = booking()
    if current is None:
        need(vacant(state), "unbooked epoch 170 verifier")
        return None
    doc, attempt = current
    if vacant(state):
        if (attempt / "STARTED.json").is_file() or state["ActiveState"] == "failed":
            return None
        if doc["issued_at"] <= time.time() <= doc["valid_until"]:
            return reservation(doc, attempt, "booked")
        return None

    group = SLICE / UNIT
    if state["ActiveState"] == "activating" and not (attempt / "STARTED.json").exists():
        need(doc["issued_at"] <= time.time() <= doc["valid_until"]
             and state["ControlGroup"] in ("", f"/horizonaudit.slice/{UNIT}"),
             "different or expired epoch 170 startup cgroup")
        return reservation(doc, attempt, "starting")

    limits(core, state, group, 100_000, RAM, 96)
    program = Path(doc["deployment"]["path"])
    reference(program, doc["deployment"], document=False)
    pin, admission = reference(attempt / "ADMISSION.json")
    pid = state["MainPID"]
    proc = Path("/proc") / pid
    argv = [os.fsencode(program), b"run", os.fsencode(pin["path"]), pin["sha256"].encode(), b""]
    need(admission["schema"] == ADMISSION and admission["quote"]["schema"] == PROJECTION
         and admission["quote"]["fits"] is True
         and admission["quote"]["claim"] == reservation(doc, attempt, "booked")
         and admission["unit"] == UNIT and admission["scope"] == doc["scope"]
         and admission["deployment"] == doc["deployment"] and admission["output"] == str(attempt)
         and admission["publication_authorized"] is False and admission["canonical_writes"] is False
         and (proc / "exe").samefile(program) and (proc / "cmdline").read_bytes().split(b"\0") == argv,
         "epoch 170 verifier has a different native command or admission")
    try:
        start, entered = reference(attempt / "STARTED.json")
    except FileNotFoundError:
        need(doc["issued_at"] <= time.time() <= doc["valid_until"] and core.state(UNIT) == state,
             "epoch 170 verifier did not enter its booked scope")
        return reservation(doc, attempt, "starting")
    m = SERIAL.lstat()
    lock_id = f"{os.major(m.st_dev):02x}:{os.minor(m.st_dev):02x}:{m.st_ino}"
    locks = (line.split()[1:8] for line in Path("/proc/locks").read_text().splitlines())
    need(entered["unit"] == UNIT and entered["scope"] == doc["scope"]
         and entered["admission"] == pin and entered["invocation"] == state["InvocationID"]
         and entered["pid"] == int(pid) and entered["exclusive_serial_lock"] is True
         and stat.S_ISREG(m.st_mode) and m.st_uid == m.st_gid == 0 and m.st_nlink == 1
         and stat.S_IMODE(m.st_mode) == 0o600
         and ["FLOCK", "ADVISORY", "WRITE", pid, lock_id, "0", "EOF"] in locks
         and core.state(UNIT) == state,
         "epoch 170 verifier is outside its exact native booking")
    return dict(reservation(doc, attempt, "running"), invocation=entered["invocation"],
                pid=int(pid), admission=pin, started=start)


def account(whole, audits, status):
    need(FIELD not in whole and whole["resource_credit_bytes"] == 0
         and audits[FIELD] == status, "changed or duplicate epoch 170 verification debit")
    if status is None:
        return whole
    need(status["unit"] == UNIT and status["memory_bytes"] == RAM
         and status["cpu_micros"] == CPU and status["evidence_bytes"] == EVIDENCE
         and status["archive_growth_bytes"] == status["resource_credit_bytes"] == 0,
         "different epoch 170 verification price")
    room = whole["home_margin"] - EVIDENCE
    ram = whole["ram_margin"] - RAM
    return dict(whole, home_margin=room, ram_margin=ram, required_home=whole["required_home"] + EVIDENCE,
                required_ram=whole["required_ram"] + RAM, fits=whole["fits"] and min(room, ram) >= 0,
                **{FIELD: status})


def exclusive(audits, status):
    if status is None:
        return
    need(not any(audits[key] for key in ("active", "pending", "scanner", "private167", "reclamation157",
                                       "fifth162_capture")),
         "the audit slice has no independent core for epoch 170")


def integrate(files):
    """Add the epoch 170 owner to a P197-derived native price before sealing it."""
    def once(source, old, new):
        need(source.count(old) == 1, "different epoch 170 pricing integration point")
        return source.replace(old, new)

    name = Path(__file__).name
    need(name not in files, "epoch 170 verifier is already registered")
    audit, mode = files["verification157.py"]
    audit = once(audit, b"    for name in sorted(groups):", b"""    verifier170 = runpy.run_path(str(Path(__file__).with_name("verification170_roster.py")))
    status170 = verifier170["observer"](core, limits)
    for name in sorted(groups):""")
    audit = once(audit, b"        elif SCAN.fullmatch(name):", b"""        elif name == verifier170["UNIT"]:
            core.need(status170 is not None, "unbooked epoch 170 audit owner")
        elif SCAN.fullmatch(name):""")
    audit = once(audit, b"    return dict(fifth162_capture=capture,", b"""    verifier170["exclusive"](dict(active=active, pending=pending, scanner=scan, private167=private167,
                                  reclamation157=reclamation, fifth162_capture=capture), status170)
    return dict(private_verification170=status170, fifth162_capture=capture,""")
    capacity, capacity_mode = files["capacity.py"]
    capacity = once(capacity, b"'assembly_reservation.py', 'mixed_assembly170_cadence.py',",
                    b"'assembly_reservation.py', 'mixed_assembly170_cadence.py', 'verification170_roster.py',")
    marker = b'    whole = runpy.run_path(str(Path(__file__).with_name("mixed_assembly170_cadence.py")))["account"](whole)\n'
    capacity = once(capacity, marker, marker + b'''    verifier170 = runpy.run_path(str(Path(__file__).with_name("verification170_roster.py")))
    verification_audits = base["accounting"]["verification168_listener"]["audits"]
    whole = verifier170["account"](whole, verification_audits, verifier170["observer"](core, runpy.run_path(str(Path(__file__).with_name("verification157.py")))["limits"]))
''')
    compile(audit, "verification157.py", "exec")
    compile(capacity, "capacity.py", "exec")
    files["verification157.py"] = audit, mode
    files["capacity.py"] = capacity, capacity_mode
    files[name] = Path(__file__).read_bytes(), 0o444
