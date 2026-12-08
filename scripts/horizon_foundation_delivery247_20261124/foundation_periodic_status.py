"""Refresh R2 status for qualified Foundation owners after the standing cadence."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import time
from tempfile import TemporaryDirectory

dashboard = runpy.run_path(str(Path(__file__).with_name("gent_dashboard.py")))
CADENCE, DIAGNOSTICS, FIRST, LAST, sample_work = (
    dashboard[key] for key in ("CADENCE", "DIAGNOSTICS", "FIRST", "LAST", "sample_work")
)

BASE = Path("/var/lib/jetstreamer")
SPOOL = BASE / "horizon-foundation-r2-periodic-status-v1"
REPAIRS = SPOOL / "repairs.json"
ASSEMBLY_ROOT = BASE / "horizon296-v4-private-assembly-v2"
VERIFY_ROOT = BASE / "horizon296-v4-private-verification-v1"
ASSEMBLER = "foundation-296-v4-private-assembly-v2.service"
VERIFIER = "foundation-296-v4-private-verification-v1.service"
POH_230 = BASE / "horizon230-99633916-private-verification-v1"
OVERLAP_230 = BASE / "horizon230-99633916-private-overlap-v1"
BUCKET = "solana-archive-with-accounts-data"
AWS = "/home/linuxbrew/.linuxbrew/bin/aws"
CADENCE_SERVICE = "foundation-publication-cadence-v222.service"
OWNER_FIELDS = ("Id", "ActiveState", "SubState", "InvocationID", "MainPID", "NRestarts", "ControlGroup")
STATUS_FIELDS = {"epoch", "phase", "jet_size_bytes", "elapsed_execution_millis",
                 "estimated_remaining_millis", "sampled_at_utc"}
STATUSES_LIMIT = 16 << 10
SAMPLE_MAX_AGE = 600
PROGRESS_MAX_AGE = 300
STAGES = {
    "archive_close_and_manifest": 900,
    "independent_full_poh": 14_400,
    "local_current_plugin": 10_800,
    "local_archive_sha256": 3_600,
    "upload": 12_600,
    "authenticated_readback": 9_900,
    "public_playback": 6_900,
    "sidecar_commit": 300,
}
ASSEMBLY_LOG = re.compile(r"epoch 296 V4 assembly wrote ([0-9]+) bytes")
IID = re.compile(r"[0-9a-f]{32}")
SHA = re.compile(r"[0-9a-f]{64}")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def utc(text):
    stamp = datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
    assert canonical(stamp) == text
    return stamp


def canonical(at):
    return at.strftime("%Y-%m-%dT%H:%M:%SZ")


def provenance(path, immutable=True):
    path = Path(path)
    assert path.is_absolute() and path.resolve() == path
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC), "rb") as stream:
        info = os.fstat(stream.fileno())
        assert stat.S_ISREG(info.st_mode) and info.st_uid == 0 and not info.st_mode & (0o222 if immutable else 0o022), path
        raw = stream.read((16 << 20) + 1)
        stamp = archive_identity(info)
        assert len(raw) <= 16 << 20 and archive_identity(os.fstat(stream.fileno())) == stamp
        assert archive_identity(path.stat()) == stamp, path
    return {"path": str(path), "sha256": sha(raw)}, json.loads(raw)


def bound(reference, immutable=True):
    actual, value = provenance(reference["path"], immutable)
    assert actual == reference, reference["path"]
    return value


def accepted(root=None):
    if root is None:
        candidates = (path for path in DIAGNOSTICS.glob(f"{CADENCE}*/completion.json")
                      if path.parent.name.removeprefix(CADENCE).isdigit())
        root = max(candidates, key=lambda path: int(path.parent.name.removeprefix(CADENCE))).parent
    completion_ref, completion = provenance(root / "completion.json")
    audit_ref, audit = provenance(root / "status-audit.json")
    native_ref, native = provenance(root / "native-status/completion.json")
    fleet = bound(completion["fleet"], immutable=False)
    observer = bound(completion["observer"], immutable=False)
    assert (fleet["first_epoch"], fleet["last_epoch"]) == (FIRST, LAST)
    assert (audit["fleet"], audit["observer"], audit["statuses"]) == (
        completion["fleet"], completion["observer"], completion["statuses"],
    )
    assert native["fleet"] == completion["fleet"] and native["observer"] == completion["observer"]
    assert fleet["observer_receipt"] == completion["observer"]["path"]
    assert fleet["observer_sha256"] == completion["observer"]["sha256"]
    assert observer["schema"] == "jetstreamer-horizon-live-resource-sample-v2"
    assert observer["recorded_at_utc"] == fleet["sampled_at_utc"]
    sample = utc(fleet["sampled_at_utc"])
    assert (audit["inventory"]["first_epoch"], audit["inventory"]["last_epoch"]) == (FIRST, LAST)
    inventory = {item["epoch"]: item for item in audit["inventory"]["entries"]}
    assert len(inventory) == LAST - FIRST + 1 and set(inventory) == set(range(FIRST, LAST + 1))
    evidence = {"completion": completion_ref, "status_audit": audit_ref, "native_status": native_ref,
                "fleet": completion["fleet"], "observer": completion["observer"]}
    statuses = completion["statuses"] | native["publication_status_receipts"]
    return sample, fleet, observer, inventory, statuses, evidence


def fsync_directory(path):
    directory = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def save(path, value):
    raw = value if isinstance(value, bytes) else (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    with path.open("xb") as stream:
        os.fchmod(stream.fileno(), 0o400)
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    fsync_directory(path.parent)
    return {"path": str(path), "sha256": sha(raw)}


def props(unit):
    raw = subprocess.check_output(
        ["/usr/bin/systemctl", "show", unit, "-p", ",".join((*OWNER_FIELDS, "ExecMainStartTimestampMonotonic"))],
        text=True, timeout=8,
    )
    return dict(line.split("=", 1) for line in raw.splitlines())


def live_owner(expected):
    now = props(expected["Id"])
    if ((now["ActiveState"], now["SubState"]) != ("active", "running")
            or not IID.fullmatch(now["InvocationID"]) or int(now["MainPID"]) <= 1
            or any(now[key] != expected[key] for key in OWNER_FIELDS if key in expected)):
        raise OwnerChanged(expected["Id"])
    return now


class OwnerChanged(ValueError):
    pass


def owner_start(owner, at):
    uptime = float(Path("/proc/uptime").read_text().split()[0])
    start = at - timedelta(seconds=max(0, uptime - int(owner["ExecMainStartTimestampMonotonic"]) / 1_000_000))
    return start


def progress_at(owner, sample):
    return {"Id": owner["Id"], "InvocationID": owner["InvocationID"], "MainPID": owner["MainPID"],
            "ActiveState": "active", "SubState": "running", "sampled_at_utc": canonical(sample)}


def wire(epoch, phase, size, started, measured, now, stage_seconds):
    assert type(epoch) is int and FIRST <= epoch <= LAST
    assert phase in ("replay", "verification", "upload", "readback") and type(size) is int and size >= 0
    assert started <= measured <= now
    assert stage_seconds and all(math.isfinite(seconds) and seconds >= 0 for seconds in stage_seconds.values())
    remaining = sum(stage_seconds.values())
    # Forecast stage completion from current evidence and date it from its measurement.
    assert remaining > (now - measured).total_seconds()
    return {"epoch": epoch, "phase": phase, "jet_size_bytes": size,
            "elapsed_execution_millis": int((measured - started).total_seconds() * 1000),
            "estimated_remaining_millis": math.ceil(remaining * 1000),
            "sampled_at_utc": canonical(measured)}


def task(epoch, phase, size, start, at, now, stages, evidence, recheck):
    at = at.replace(microsecond=0)
    return {"wire": wire(epoch, phase, size, start, at, now, stages),
            "evidence": evidence | {"remaining_stage_seconds": stages, "estimate_through_verified_sidecar": True,
                                    "delivery_basis": "Foundation planning allowances for final archive closure, verification and R2 delivery"},
            "recheck": recheck}


def output(owner):
    candidates = {}
    for fd in Path(f"/proc/{owner['MainPID']}/fd").iterdir():
        try:
            path, stamp = fd.readlink(), fd.stat()
            if path.is_absolute() and path.suffix == ".jet" and stat.S_ISREG(stamp.st_mode):
                candidates[(stamp.st_dev, stamp.st_ino)] = {"path": str(path), "device": stamp.st_dev,
                                                            "inode": stamp.st_ino, "bytes": stamp.st_size}
        except FileNotFoundError:
            continue
    assert len(candidates) <= 1, "ambiguous replay archive"
    return next(iter(candidates.values()), None)


def replay_task(claim, observer, sample, now):
    epoch = claim["epoch"]
    assert claim["scope_first_epoch"] == claim["scope_last_epoch"] == epoch
    assert claim["sampled_at_utc"] == canonical(sample)
    owner = live_owner(claim["producer"])
    launch_ref = {"path": claim["launch_receipt"], "sha256": claim["launch_receipt_sha256"]}
    launch = bound(launch_ref)
    assert (launch["unit"], launch["epoch"], launch["invocation_id"], str(launch["main_pid"])) == (
        owner["Id"], epoch, owner["InvocationID"], owner["MainPID"],
    )
    profile = bound(launch["profile"])
    first = profile.get("first_slot", profile.get("first_replay_slot"))
    through = profile.get("last_slot", profile.get("terminal_slot"))
    if profile.get("schema") == "foundation-epoch229-hourly-demotion-profile-v1":
        first, through = profile["range"]
        assert epoch == profile["epoch"] == 229 and profile["unit"] == owner["Id"]
        assert (first, through) == (launch["first_replay_slot"], launch["terminal_slot"])
    assert type(first) is int and type(through) is int, "unbound replay slot range"
    work, delta = sample_work(claim, observer, sample)
    root = (epoch + 1) * 432_000 - 1
    assert 0 <= first <= through <= root and epoch * 432_000 <= through
    slot = work.get("slot", first - 1)
    assert first - 1 <= slot <= through and work.get("terminal_slot", through) == through
    measured = bool(delta and delta > 0)
    # The same admitted invocation can briefly run without advancing, including startup.
    # Keep an estimate using the standing 72-hour, full-epoch planning baseline.
    rate = work["slots_per_second"] if measured else 432_000 / (72 * 3600)
    stages = {"current_interval": (through - slot) / rate,
              "later_intervals": (root - through) / rate,
              "intermediate_checkpoint_and_retry": (root - slot) / rate / 4} | STAGES
    if not measured:
        stages["startup_or_no_advance_allowance"] = 1_800
    archive = output(owner)
    evidence = {"phase": "private replay", "owner": progress_at(owner, sample), "launch": launch_ref,
                "profile": launch["profile"], "progress": work, "positive_slot_delta": delta if measured else None,
                "pace_basis": "accepted positive slot delta" if measured else "72-hour replay planning baseline",
                "slot": slot, "interval_terminal": through, "archive": archive, "epoch_terminal": root,
                "output_observed_after_cutoff": archive is not None}
    return task(epoch, "replay", (archive or {}).get("bytes", 0), owner_start(owner, now), sample, now,
                stages, evidence, lambda: live_owner(owner))


def assembly_task(sample, now):
    ref, launch = provenance(ASSEMBLY_ROOT / "launch.json")
    assert launch["schema"] == "foundation-epoch296-v4-private-assembly-launch-v2"
    assert launch["publication_authorized"] is False and launch["owner"]["Id"] == ASSEMBLER
    owner = live_owner(launch["owner"])
    cutoff = int(sample.timestamp())
    raw = subprocess.check_output([
        "/usr/bin/journalctl", "-b", "--no-pager", "-o", "json", "-n", "32",
        f"--since=@{cutoff - PROGRESS_MAX_AGE}", f"--until=@{cutoff + 1}", f"_SYSTEMD_UNIT={ASSEMBLER}",
        f"_SYSTEMD_INVOCATION_ID={owner['InvocationID']}", f"_PID={owner['MainPID']}",
        "--grep=^epoch 296 V4 assembly wrote [0-9]+ bytes$",
    ], timeout=8, text=True)
    points = []
    for row in map(json.loads, raw.splitlines()):
        assert (row["_SYSTEMD_UNIT"], row["_SYSTEMD_INVOCATION_ID"], row["_PID"]) == (
            ASSEMBLER, owner["InvocationID"], owner["MainPID"],
        )
        at = int(row["__REALTIME_TIMESTAMP"]) / 1_000_000
        if cutoff - PROGRESS_MAX_AGE <= at <= sample.timestamp():
            points.append((at, int(ASSEMBLY_LOG.fullmatch(row["MESSAGE"])[1]), row["__CURSOR"]))
    points.sort()
    assert len(points) > 1 and points[-1][0] > points[0][0] and points[-1][1] > points[0][1], "no positive assembly counter"
    first, last = points[0], points[-1]
    rate = (last[1] - first[1]) / (last[0] - first[0])
    target = max(230_000_000_000, last[1] + round(300 * rate))
    stages = {"private_v4_assembly": (target - last[1]) / rate} | STAGES
    evidence = {"phase": "private V4 assembly", "owner": progress_at(owner, sample), "launch": ref,
                "first": first, "last": last, "observed_bytes_per_second": rate,
                "projected_total_bytes": target}
    return task(296, "verification", last[1], owner_start(owner, now), sample, now, stages, evidence,
                lambda: live_owner(owner))



def checkpoint_counters(owner, launch, binary, phase):
    group = owner["ControlGroup"]
    if group != f"/system.slice/{owner['Id']}":
        raise OwnerChanged(owner["Id"])
    parent = Path("/proc") / owner["MainPID"]
    if proc_ticks(parent)[0] != launch["process_start_ticks"]:
        raise OwnerChanged(owner["Id"])
    members = Path("/sys/fs/cgroup") / group.lstrip("/") / "cgroup.procs"
    executable = Path(binary["path"])

    def snapshot():
        matches = []
        for pid in members.read_text().split():
            process = Path("/proc") / pid
            try:
                if process.joinpath("exe").samefile(executable):
                    born, ticks = proc_ticks(process)
                    matches.append({"pid": int(pid), "start_ticks": born, "cpu_ticks": ticks,
                                    "position": None, "stage": phase, "monotonic": time.monotonic()})
            except FileNotFoundError:
                continue
        return matches[0] if len(matches) == 1 else None

    first = snapshot()
    if first is None:
        return {}
    time.sleep(0.25)
    last = snapshot()
    live_owner(owner)
    if proc_ticks(parent)[0] != launch["process_start_ticks"]:
        raise OwnerChanged(owner["Id"])
    return {"first_counter": first, "last_counter": last}

def checkpoint_212_task():
    state = BASE / "horizon212-91635541-private-overlap-v1"
    unit = "qa-foundation-212-91635541-private-overlap-v1.service"
    try:
        launch_ref, launch = provenance(state / "launch.json")
        assert launch["schema"] == "foundation-epoch212-91635541-private-overlap-launch-v1"
        assert launch["publication_authorized"] is False and launch["owner"]["Id"] == unit
        owner = live_owner(launch["owner"])
    except (FileNotFoundError, OwnerChanged):
        return None
    assert launch["admission"]["path"] == str(state / "admission.json")
    admission = bound(launch["admission"])
    assert admission["schema"] == "foundation-epoch212-91635541-private-overlap-admission-v1"
    assert admission["publication_authorized"] is False and admission["unit"] == unit
    assert admission["scope"]["path"] == str(state / "scope.json")
    scope = bound(admission["scope"])
    assert scope["epoch"] == 212 and scope["successor_drain"] == admission["verification_drain"]
    archive = scope["successor_archive"]
    observed = Path(archive["path"]).stat()
    identity = archive["identity"]
    assert (observed.st_dev, observed.st_ino, observed.st_size, observed.st_mtime_ns, observed.st_ctime_ns) == (
        identity["device"], identity["inode"], identity["bytes"], identity["mtime_ns"], identity["ctime_ns"],
    )
    phase = "strict overlap"
    counters = checkpoint_counters(owner, launch, admission["comparator"], phase)
    at = datetime.now(UTC)
    start = owner_start(owner, at)
    seconds = (at - start).total_seconds()
    stages = {
        "private_checkpoint_verification": max(120, 900 - seconds),
        "guarded_restart": 1800,
        "remaining_epoch_replay": 114_000,
    } | STAGES
    evidence = {"phase": phase, "owner": progress_at(owner, at), "launch": launch_ref,
                "archive": archive, "estimate_basis": "admitted overlap and remaining epoch replay"} | counters
    return task(212, "verification", identity["bytes"], start, at, at, stages,
                evidence, lambda: live_owner(owner))


def checkpoint_230_task(now):
    producer = BASE / "horizon230-99633916-disk-production-v1"
    scopes = (
        (OVERLAP_230, "qa-foundation-230-99633916-private-overlap-v1.service", "strict overlap", 1_250),
        (POH_230, "qa-foundation-230-99633916-private-verification-v1.service", "full PoH", 750),
    )
    for state, unit, phase, allowance in scopes:
        try:
            launch_ref, launch = provenance(state / "launch.json")
            assert launch["publication_authorized"] is False and launch["owner"]["Id"] == unit
            owner = live_owner(launch["owner"])
        except (FileNotFoundError, OwnerChanged):
            continue
        assert launch["admission"]["path"] == str(state / "admission.json")
        admission = bound(launch["admission"])
        assert admission["publication_authorized"] is False
        terminal_ref = admission["terminal"] if state == OVERLAP_230 else admission["closure"]["terminal"]
        original_path = producer / "terminal.json"
        recovered_path = producer / "terminal-manifest-recovery.json"
        assert terminal_ref["path"] in (str(original_path), str(recovered_path))
        terminal = bound(terminal_ref)
        if terminal_ref["path"] == str(recovered_path):
            original_ref, original = provenance(original_path)
            assert terminal["supersedes_terminal"] == original_ref
            assert original["state"] == "failed-needs-repair" and original["publication_authorized"] is False
            assert terminal["invocation_id"] == original["invocation_id"]
            assert terminal["launch"] == original["launch"] and terminal["pid1_exit"] == original["pid1_exit"]
        assert terminal["epoch"] == 230 and terminal["last_slot"] == 99_633_916
        assert terminal["state"] == "checkpoint-verified" and terminal["guard_drained"] is True
        assert terminal["publication_authorized"] is False and terminal["producer_drained"] is True
        if state == OVERLAP_230:
            assert admission["verification"]["path"] == str(POH_230 / "verified-drain.json")
            proof = bound(admission["verification"])
            assert proof["producer_terminal"] == terminal_ref and proof["full_poh_verified"] is True
        archive = terminal["private_output"]["archive"]
        root = 231 * 432_000 - 1
        start = owner_start(owner, now)
        started_seconds = (now - start).total_seconds()
        stages = {
            "private_checkpoint_verification": max(120, allowance - started_seconds),
            "later_intervals": (root - terminal["last_slot"]) / (432_000 / (72 * 3600)),
            "later_checkpoint_and_retry": (root - terminal["last_slot"]) / (432_000 / (72 * 3600)) / 4,
        } | STAGES
        evidence = {"phase": phase, "owner": progress_at(owner, now), "launch": launch_ref,
                    "terminal": terminal_ref, "archive": archive,
                    "estimate_basis": "current admitted verification scope and 72-hour replay planning pace"}
        if state == OVERLAP_230:
            evidence.update(checkpoint_counters(owner, launch, admission["binary"], phase))
        return task(230, "verification", archive["identity"]["bytes"], start, now, now, stages,
                    evidence, lambda: live_owner(owner))
    return None


def checkpoint_266_task(now):
    root = BASE / "horizon266-through-115114663-full-poh-v1"
    scopes = (
        (root / "overlap", "qa-foundation-266-115114663-private-overlap-v1.service", "overlap", 3_600),
        (root, "foundation-266-through-115114663-full-poh-v1.service", "poh", 900),
    )
    for state, unit, phase, allowance in scopes:
        try:
            launch_ref, launch = provenance(state / "launch.json")
            assert launch["publication_authorized"] is False and launch["owner"]["Id"] == unit
            owner = live_owner(launch["owner"])
        except (FileNotFoundError, OwnerChanged):
            continue
        assert launch["admission"]["path"] == str(state / "admission.json")
        admitted = bound(launch["admission"])
        assert admitted["phase"] == phase and admitted["publication_authorized"] is False
        closed = admitted["closure"]
        terminal = bound(closed["terminal"])
        native = bound(closed["native_terminal"])
        assert terminal["epoch"] == native["epoch"] == 266 and native["last_slot"] == 115_114_663
        assert terminal["state"] == "local-segment-committed"
        assert terminal["guard_drained"] is True and terminal["publication_authorized"] is False
        assert terminal["native_terminal"] == closed["native_terminal"]
        assert native["invocation_id"] == terminal["invocation_id"]
        archive = closed["archive"]
        assert archive == native["archive"] and native["native_manifest_complete_verified"] is True
        identity = archive_identity(Path(archive["path"]).lstat())
        identity["bytes"] = identity.pop("length")
        assert identity == archive["identity"]
        if phase == "overlap":
            prior = admitted["prior_poh"]
            assert prior["drain"]["path"] == str(root / "verified-drain.json")
            drain = bound(prior["drain"])
            assert drain["result"] == prior["proof"] and drain["terminal"] == closed["terminal"]
            assert drain["phase"] == "poh" and drain["publication_authorized"] is False
            proof = bound(prior["proof"])
            assert proof["archive"] == archive and proof["positions"] == native["slot_count"]
        started = owner_start(owner, now)
        unchecked = (267 * 432_000 - 1) - native["last_slot"]
        stages = {
            "private_checkpoint_verification": max(120, allowance - (now - started).total_seconds()),
            "later_intervals": unchecked / (432_000 / (72 * 3600)),
            "later_checkpoint_and_retry": unchecked / (432_000 / (72 * 3600)) / 4,
        } | STAGES
        evidence = {"phase": phase, "owner": progress_at(owner, now), "launch": launch_ref,
                    "terminal": closed["terminal"], "archive": archive}
        if phase == "overlap":
            evidence.update(checkpoint_counters(owner, launch, admitted["image"]["image"], phase))
        return task(266, "verification", archive["identity"]["bytes"], started, now, now, stages,
                    evidence, lambda: live_owner(owner))
    return None


def repair_tasks(sample, now, excluded):
    if not REPAIRS.exists():
        return {}
    ref, plan = provenance(REPAIRS)
    assert plan["schema"] == "foundation-live-status-repair-assessments-v1"
    assert plan["publication_authorized"] is False
    tasks = {}
    for row in plan["repairs"]:
        epoch = row["epoch"]
        if not FIRST <= epoch <= LAST or epoch in excluded:
            continue
        at, start, review = map(utc, (row["observed_at_utc"], row["started_at_utc"], row["review_at_utc"]))
        if not start <= at <= now < review <= at + timedelta(minutes=60):
            continue
        assert row["state"] == "repairing" and row["operator_owner"] and row["active_work"]
        progress = row["evidence"]
        current = bound(progress)
        if row.get("owner") is not None:
            try:
                owner = live_owner(row["owner"])
            except OwnerChanged:
                continue
        else:
            owner = None
            changed = datetime.fromtimestamp(Path(progress["path"]).stat().st_mtime, UTC)
            assert start <= changed <= now and at - changed < timedelta(minutes=30)
        assert current.get("publication_authorized") is False
        observed = max(at, sample)
        stages = {key: row["remaining_seconds"][key] for key in ("repair", "guarded_restart", "remaining_epoch_replay")} | STAGES
        def recheck(row=row, owner=owner, review=review):
            if datetime.now(UTC) >= review:
                raise OwnerChanged(f"epoch {row['epoch']} repair review elapsed")
            bound(ref)
            bound(row["evidence"])
            if owner is not None:
                live_owner(owner)

        evidence = {"phase": "actively owned repair", "owner": owner, "assessment": ref,
                    "operator_owner": row["operator_owner"], "active_work": row["active_work"],
                    "repair_progress": progress, "review_at_utc": row["review_at_utc"]}
        assert epoch not in tasks
        tasks[epoch] = task(epoch, "verification", row["jet_size_bytes"], start, observed, now, stages, evidence, recheck)
    return tasks


def archive_identity(stamp):
    return {"device": stamp.st_dev, "inode": stamp.st_ino, "length": stamp.st_size,
            "mtime_ns": stamp.st_mtime_ns, "ctime_ns": stamp.st_ctime_ns}


def assembly_identity_matches(stamp, identity):
    full = archive_identity(stamp) | {"uid": stamp.st_uid, "gid": stamp.st_gid,
                                      "mode": stat.S_IMODE(stamp.st_mode), "links": stamp.st_nlink}
    return stat.S_ISREG(stamp.st_mode) and full == identity


def proc_ticks(process):
    fields = (process / "stat").read_text().rsplit(")", 1)[1].split()
    return int(fields[19]), int(fields[11]) + int(fields[12])


def archive_cursor(process, identity):
    positions = []
    for fd in (process / "fd").iterdir():
        try:
            stamp = fd.stat()
            if assembly_identity_matches(stamp, identity):
                fields = dict(line.split(":", 1) for line in (process / "fdinfo" / fd.name).read_text().splitlines())
                positions.append(int(fields["pos"]))
        except FileNotFoundError:
            continue
    return max(positions, default=None)


def verifier_counter(owner, launch, plan):
    group = Path("/sys/fs/cgroup") / owner["ControlGroup"].lstrip("/")
    if owner["ControlGroup"] != f"/system.slice/{VERIFIER}":
        raise OwnerChanged(VERIFIER)
    matches = []
    for pid in (group / "cgroup.procs").read_text().split():
        process = Path("/proc") / pid
        try:
            command = (process / "cmdline").read_bytes().rstrip(b"\0").split(b"\0")
            for stage, args in (("independent_full_poh", plan["full_argv"]),
                                ("local_current_plugin", plan["plugin_argv"])):
                if command == [os.fsencode(arg) for arg in args] and (process / "exe").samefile(args[0]):
                    matches.append((process, stage))
                    break
            else:
                if pid == owner["MainPID"] and command == [os.fsencode(arg) for arg in launch["argv"]]:
                    if (VERIFY_ROOT / "plugin-report.json").exists():
                        matches.append((process, "local_archive_sha256"))
        except FileNotFoundError:
            continue
    if not matches:
        return None
    # The child is the current reader. The parent can still hold a non-reader descriptor.
    process, stage = next((match for match in matches if match[0].name != owner["MainPID"]), matches[0])
    born, cpu = proc_ticks(process)
    position = archive_cursor(process, plan["archive"]["identity"])
    assert proc_ticks(process)[0] == born
    return {"pid": int(process.name), "stage": stage, "start_ticks": born,
            "cpu_ticks": cpu, "position": position, "monotonic": time.monotonic()}



def verifier_time_allowance(stage, counter, uptime, ticks_per_second):
    nominal = STAGES[stage]
    if counter is None or stage not in ("independent_full_poh", "local_current_plugin"):
        return nominal
    elapsed = max(0, uptime - counter["start_ticks"] / ticks_per_second)
    # If the exact reader outlives the planning allowance, reserve time for
    # buffered verification and finalization until its result is observed.
    return max(nominal / 8, nominal - elapsed)

def verification_task(now):
    ref, launch = provenance(VERIFY_ROOT / "launch.json")
    assert launch["schema"] == "foundation-epoch296-v4-private-verification-launch-v1"
    assert launch["publication_authorized"] is False and launch["owner"]["Id"] == VERIFIER
    owner = live_owner(launch["owner"])
    process = Path("/proc") / owner["MainPID"]
    assert proc_ticks(process)[0] == launch["process_start_ticks"]
    assert (process / "cmdline").read_bytes() == b"\0".join(os.fsencode(arg) for arg in launch["argv"]) + b"\0"
    assert launch["admission"]["path"] == str(VERIFY_ROOT / "admission.json")
    admission = bound(launch["admission"])
    assert admission["unit"] == VERIFIER and admission["verification_admitted"] is True
    assert admission["publication_authorized"] is False and admission["plan"]["path"] == str(VERIFY_ROOT / "plan.json")
    plan = bound(admission["plan"])
    assert plan["schema"] == "foundation-epoch296-v4-private-verification-plan-v1"
    assert plan["epoch"] == 296 and plan["publication_authorized"] is False
    assert plan["assembly"]["path"] == str(ASSEMBLY_ROOT / "completion.json")
    drain = bound(plan["assembly"])
    assert drain["schema"] == "foundation-epoch296-v4-private-assembly-verified-drain-v2"
    assert drain["assembly"]["archive"] == plan["archive"] and drain["publication_authorized"] is False
    archive = plan["archive"]
    assert archive["path"] == str(ASSEMBLY_ROOT / "output/epoch-296.jet")
    assert assembly_identity_matches(Path(archive["path"]).lstat(), archive["identity"])
    assert archive["identity"]["length"] == archive["bytes"] > 0 and SHA.fullmatch(archive["sha256"])
    start = owner_start(owner, now)
    first = verifier_counter(owner, launch, plan)
    time.sleep(0.25)
    latest = verifier_counter(owner, launch, plan)
    facts = {"phase": "private V4 verification", "owner": progress_at(owner, now), "launch": ref,
             "admission": launch["admission"], "plan": admission["plan"], "assembly": plan["assembly"],
             "archive": archive, "first_counter": first, "last_counter": latest}
    stage = (latest or {}).get("stage", "independent_full_poh")
    stages = {name: seconds for name, seconds in STAGES.items()
              if list(STAGES).index(name) >= list(STAGES).index(stage)}
    size = archive["identity"]["length"]
    if latest is not None:
        uptime = float(Path("/proc/uptime").read_text().split()[0])
        stages[stage] = verifier_time_allowance(stage, latest, uptime, os.sysconf("SC_CLK_TCK"))
        facts["current_stage_planning_seconds"] = stages[stage]
    if first and latest and all(first[key] == latest[key] for key in ("pid", "start_ticks", "stage")):
        elapsed = latest["monotonic"] - first["monotonic"]
        before, after = first["position"], latest["position"]
        if before is not None and after is not None and 0 <= before < after <= size and elapsed > 0:
            rate = (after - before) / elapsed
            # Random reads or buffered scans can make short fd cursor samples noisy.
            # Cap optimistic speed at the stage's full-scan planning rate.
            stages[stage] = max(60, (size - after) / min(rate, size / STAGES[stage]))
            facts["verification_counter_basis"] = "Exact reader archive descriptor advanced"
            facts["progress_bytes"] = after
        elif latest["cpu_ticks"] > first["cpu_ticks"]:
            facts["verification_counter_basis"] = "Exact reader CPU advanced; coverage remains a planning estimate"
    facts.setdefault("verification_counter_basis", "Exact verifier is running; no comparable positive reader counters yet")
    measured = datetime.now(UTC)
    return task(296, "verification", size, start, measured, measured, stages, facts,
                lambda: live_owner(owner))


def publication_296_task(claim, sample):
    state = BASE / "horizon296-v4-publication-v1"
    unit = "horizon-upload-296-current-reader-v1.service"
    if claim["phase"] != "upload-readback" or claim.get("unit", {}).get("Id") != unit:
        return None
    launch_ref, launch = provenance(state / "launch.json")
    assert launch["schema"] == "foundation-epoch296-publication-launch-v1"
    assert launch["admission"]["path"] == str(state / "admission.json")
    admission = bound(launch["admission"])
    assert admission["epoch"] == 296 and admission["ordinary_sync_admitted"] is True and admission["unit"] == unit
    owner = live_owner(launch["owner"])
    assert owner["InvocationID"] == claim["unit"]["InvocationID"] and owner["MainPID"] == claim["unit"]["MainPID"]
    proc = Path("/proc") / owner["MainPID"]
    assert proc_ticks(proc)[0] == launch["process_start_ticks"]
    assert (proc / "exe").samefile(admission["artifact"]["path"])
    archive = admission["archive"]
    size = archive["bytes"]
    assert size == Path(archive["path"]).stat().st_size and SHA.fullmatch(archive["sha256"])
    journal = subprocess.check_output([
        "/usr/bin/journalctl", "-b", "-n", "48", "--no-pager", "-o", "json",
        r"--grep=^\{.*r2-(upload-progress|readback-start|readback-progress|readback-verified)",
        f"_SYSTEMD_INVOCATION_ID={owner['InvocationID']}", f"_PID={owner['MainPID']}",
    ], timeout=10, text=True)
    stages = {key: STAGES[key] for key in ("upload", "authenticated_readback", "public_playback", "sidecar_commit")}
    phase, points, playback = "upload", [], None
    for line in reversed(journal.splitlines()):
        row = json.loads(line)
        pulse = json.loads(row["MESSAGE"])
        if pulse.get("key") != "epoch-296.jet" or pulse.get("total_bytes") != size:
            continue
        event = pulse["event"]
        at = datetime.fromtimestamp(int(row["__REALTIME_TIMESTAMP"]) / 1_000_000, UTC)
        if event.startswith("r2-readback-") and phase == "upload":
            phase, points = "readback", []
        if event == "r2-readback-verified" and pulse["whole_file_sha256_verified"] is True:
            assert pulse["hashed_bytes"] == size
            phase, playback = "verification", at
            continue
        if event in ("r2-upload-progress", "r2-readback-progress"):
            field = "acknowledged_bytes" if phase == "upload" else "hashed_bytes"
            done = pulse[field]
            assert type(done) is int and 0 <= done <= size
            points.append((at, pulse["elapsed_millis"], done))
    now = datetime.now(UTC)
    points.sort()
    facts = {"phase": "public playback" if phase == "verification" else f"R2 {phase}",
             "owner": progress_at(owner, now), "launch": launch_ref, "admission": launch["admission"],
             "archive_bytes": size}
    if phase != "upload":
        stages.pop("upload")
    if phase == "verification":
        stages.pop("authenticated_readback")
        stages["public_playback"] = max(120, stages["public_playback"] - (now - playback).total_seconds())
        facts["readback_verified_at_utc"] = playback.isoformat()
    elif len(points) >= 2:
        recent = [point for point in points if sample - timedelta(minutes=5) <= point[0] <= now]
        if len(recent) >= 2:
            first, last = recent[0], recent[-1]
            if last[1] > first[1] and last[2] > first[2]:
                rate = (last[2] - first[2]) * 1000 / (last[1] - first[1])
                stages["upload" if phase == "upload" else "authenticated_readback"] = max(30, (size-last[2])/rate)
                facts.update(completed_bytes=last[2], byte_delta=last[2]-first[2],
                             first_counter_sampled_at_utc=first[0].isoformat(),
                             last_counter_sampled_at_utc=last[0].isoformat(), bytes_per_second=rate)
    return task(296, phase, size, owner_start(owner, now), now, now, stages, facts,
                lambda: live_owner(owner))


def native_task_epochs(fleet):
    # The ordinary/native writer already owns these exact claimed task classes.
    phases = {"replay", "upload-readback", "publication", "verification"}
    return {item["epoch"] for item in fleet["active"]
            if FIRST <= item["epoch"] <= LAST
            and (item.get("ordinary_replay_claim") is True or item["phase"] in phases)}


def native_status_matches(reference, wanted):
    if reference is None:
        return False
    proof = bound(reference, immutable=False)
    if not proof.get("authenticated_exact_byte_readback") or not proof.get("intent") or not proof.get("readback"):
        return False
    result, intent = (bound(proof[name], immutable=False) for name in ("readback", "intent"))
    wire_value, expected = wanted["wire"], wanted["evidence"].get("owner")
    if not expected or result["epoch"] != wire_value["epoch"] or result["phase"] != wire_value["phase"]:
        return False
    if utc(result["sampled_at_utc"]) < utc(wire_value["sampled_at_utc"]):
        return False
    owner = intent.get("owner", {})
    return (owner.get("Id", owner.get("unit")) == expected["Id"]
            and owner.get("InvocationID", owner.get("invocation_id")) == expected["InvocationID"]
            and str(owner.get("MainPID", owner.get("main_pid"))) == expected["MainPID"])


def plan_tasks(fleet, observer, inventory, statuses, sample, now):
    native = native_task_epochs(fleet)
    sidecars = {epoch for epoch, entry in inventory.items() if entry["sidecar_sha256"] is not None}
    excluded, tasks, notes = native | sidecars, {}, {}
    for claim in fleet["active"]:
        epoch = claim["epoch"]
        if not FIRST <= epoch <= LAST or epoch in excluded or claim["phase"] != "diagnostic-qualification":
            continue
        try:
            tasks[epoch] = replay_task(claim, observer, sample, now)
        except (AssertionError, KeyError, OwnerChanged, OSError, subprocess.SubprocessError) as error:
            notes[epoch] = f"private replay scope changed or lacks accepted evidence: {error}"
    if 212 not in excluded and 212 not in tasks:
        try:
            if checkpoint := checkpoint_212_task():
                tasks[212] = checkpoint
                notes.pop(212, None)
        except (AssertionError, KeyError, OwnerChanged, OSError, subprocess.SubprocessError) as error:
            notes[212] = f"private checkpoint verification evidence gate: {error}"
    if 230 not in excluded and 230 not in tasks:
        try:
            if checkpoint := checkpoint_230_task(now):
                tasks[230] = checkpoint
                notes.pop(230, None)
        except (AssertionError, KeyError, OSError, subprocess.SubprocessError) as error:
            notes[230] = f"private checkpoint verification evidence gate: {error}"
    if 266 not in excluded and 266 not in tasks:
        try:
            if checkpoint := checkpoint_266_task(now):
                tasks[266] = checkpoint
        except (AssertionError, KeyError, OSError, subprocess.SubprocessError) as error:
            notes[266] = f"private checkpoint verification evidence gate: {error}"
    if 296 in native and 296 not in sidecars:
        try:
            owner = next((claim for claim in fleet["active"] if claim["epoch"] == 296), None)
            if owner and (publication := publication_296_task(owner, sample)):
                tasks[296] = publication
                native.remove(296)
        except (AssertionError, KeyError, OwnerChanged, OSError, subprocess.SubprocessError) as error:
            notes[296] = f"uploader progress evidence gate: {error}"
    if 296 not in excluded and 296 not in tasks:
        for projector in (lambda: verification_task(now), lambda: assembly_task(sample, now)):
            try:
                tasks[296] = projector()
                break
            except (FileNotFoundError, OwnerChanged):
                continue
            except (AssertionError, KeyError, OSError, subprocess.SubprocessError) as error:
                notes[296] = f"private assembly or verification evidence gate: {error}"
                break
    tasks.update(repair_tasks(sample, now, set(tasks) | excluded))
    for epoch, wanted in list(tasks.items()):
        try:
            current = native_status_matches(statuses.get(str(epoch)), wanted)
        except (AssertionError, KeyError, OSError, ValueError) as error:
            notes[epoch] = f"accepted native status could not be matched to this invocation: {error}"
            current = False
        if current:
            notes[epoch] = "native writer already verified status for this invocation and phase"
            del tasks[epoch]
    for epoch in sidecars:
        if str(epoch) in statuses:
            notes[epoch] = "accepted inventory has a sidecar"
    for epoch in native:
        notes[epoch] = "ordinary or delivery task belongs to the native status writer"
    return tasks, notes


def old_status_incidents(fleet, tasks, notes, now):
    incidents = {}
    for row in fleet["epochs"]:
        epoch, status = row["epoch"], row.get("status")
        if not FIRST <= epoch <= LAST or not status or epoch in tasks:
            continue
        if status.get("current_eta_valid") and (
            utc(status["payload"]["sampled_at_utc"])
            + timedelta(milliseconds=status["payload"]["estimated_remaining_millis"]) > now
        ):
            continue
        if notes.get(epoch, "").startswith(("native writer already", "accepted inventory has")):
            continue
        incidents[epoch] = {"key": status["key"], "etag": status["etag"], "sha256": status["sha256"],
                            "classification": status["classification"], "last_status": status["payload"],
                            "finding": notes.get(epoch, "no current owned task in accepted evidence")}
    return incidents


class R2:
    def __init__(self):
        from urllib.parse import urlsplit

        url = urlsplit(os.environ["HORIZON_S3_ENDPOINT"])
        assert url.scheme == "https" and url.hostname and url.hostname.endswith(".r2.cloudflarestorage.com")
        assert not (url.username or url.password or url.query or url.fragment or url.port)
        assert url.path.rstrip("/") in ("", "/" + BUCKET)
        self.endpoint = f"https://{url.hostname}"
        self.environment = {
            "PATH": "/usr/bin:/bin", "AWS_DEFAULT_REGION": "auto", "AWS_PAGER": "",
            "AWS_EC2_METADATA_DISABLED": "true", "AWS_MAX_ATTEMPTS": "1",
            "AWS_ACCESS_KEY_ID": os.environ["HORIZON_ACCESS_KEY_ID"],
            "AWS_SECRET_ACCESS_KEY": os.environ["HORIZON_SECRET_ACCESS_KEY"],
        }

    def call(self, operation, key, *extra, absent_ok=False):
        result = subprocess.run(
            [AWS, "--endpoint-url", self.endpoint, "--cli-connect-timeout", "5", "--cli-read-timeout", "12",
             "--output", "json", "s3api", operation, "--bucket", BUCKET, "--key", key, *extra],
            env=self.environment, capture_output=True, text=True, timeout=18,
        )
        if result.returncode:
            if absent_ok and any(marker in result.stderr for marker in ("(404)", "(NoSuchKey)", "(NotFound)")):
                return None
            code = re.search(r"An error occurred \(([^)]+)\)", result.stderr)
            # Never retain credential-bearing AWS debug/network output.
            raise RuntimeError(f"{key} {operation} rejected: {code[1] if code else result.returncode}")
        return json.loads(result.stdout)


def checked_etag(value):
    assert re.fullmatch(r'"[0-9a-f]{32}(?:-[0-9]+)?"', value), "unrecognized R2 ETag"
    return value


def checked_status(value, epoch):
    assert value.keys() == STATUS_FIELDS and type(value["epoch"]) is int and value["epoch"] == epoch
    assert value["phase"] in ("replay", "verification", "upload", "readback")
    for key in ("jet_size_bytes", "elapsed_execution_millis", "estimated_remaining_millis"):
        assert type(value[key]) is int and 0 <= value[key] <= 2**64 - 1
    return utc(value["sampled_at_utc"])


def refresh(client, root, wanted, accepted_refs):
    wire_value, evidence, recheck = (wanted[name] for name in ("wire", "evidence", "recheck"))
    epoch = wire_value["epoch"]
    assert type(epoch) is int and FIRST <= epoch <= LAST
    key, sidecar = f"epoch-{epoch}.epoch-status.json", f"epoch-{epoch}.jet.sha256"
    intended_at = checked_status(wire_value, epoch)
    assert wire_value["estimated_remaining_millis"] > 0
    deadline = intended_at + timedelta(milliseconds=wire_value["estimated_remaining_millis"])
    payload = json.dumps(wire_value, sort_keys=True, indent=2).encode() + b"\n"
    folder = root / str(epoch)
    folder.mkdir(mode=0o700)
    fsync_directory(folder.parent)
    if client.call("head-object", sidecar, absent_ok=True) is not None:
        return {"outcome": "sidecar is already present"}

    # Use bounded files even if an unexpected object is larger than a normal status.
    with TemporaryDirectory(dir=folder) as scratch:
        target = Path(scratch) / "before"
        before = client.call("get-object", key, "--range", f"bytes=0-{STATUSES_LIMIT}", str(target), absent_ok=True)
        if before is None:
            old_ref, expected_previous = None, ("--if-none-match", "*")
        else:
            raw = target.read_bytes()
            assert len(raw) <= STATUSES_LIMIT and before["ContentLength"] == len(raw)
            old_range = before.get("ContentRange")
            assert old_range is None or int(old_range.rsplit("/", 1)[1]) == len(raw)
            old_ref = save(folder / "before.json", raw)
            old = json.loads(raw)
            assert type(old["epoch"]) is int and old["epoch"] == epoch
            old_at = utc(old["sampled_at_utc"])
            etag = checked_etag(before["ETag"])
            if old_at >= intended_at:
                outcome = "same observation already current" if old == wire_value else "preserved same or newer remote report"
                return {"outcome": outcome, "previous": old_ref, "etag": etag}
            expected_previous = ("--if-match", etag)
        payload_ref = save(folder / "payload.json", payload)
        intent = save(folder / "intent.json", {
            "key": key, "conditional": list(expected_previous), "previous": old_ref,
            "payload": payload_ref, "owner": evidence.get("owner"), "evidence": evidence,
            "accepted_observation": accepted_refs, "publication_authorized": False,
        })
        recheck()
        assert datetime.now(UTC) < deadline, "landing forecast elapsed before status write"
        if client.call("head-object", sidecar, absent_ok=True) is not None:
            return {"outcome": "sidecar appeared before status PUT", "intent": intent}
        recheck()
        sent = client.call(
            "put-object", key, *expected_previous, "--body", payload_ref["path"],
            "--content-type", "application/json; charset=utf-8", "--cache-control", "no-store",
        )
        received = Path(scratch) / "readback"
        seen = client.call("get-object", key, "--if-match", checked_etag(sent["ETag"]), str(received))
        raw = received.read_bytes()
        assert raw == payload and seen["ETag"] == sent["ETag"] and seen["ContentLength"] == len(payload)
        readback = save(folder / "readback.json", raw)
    concurrent_sidecar = client.call("head-object", sidecar, absent_ok=True) is not None
    completion = save(folder / "completion.json", {
        "key": key, "etag": seen["ETag"], "intent": intent, "readback": readback,
        "authenticated_exact_byte_readback": True, "sidecar_race_detected": concurrent_sidecar,
        "publication_authorized": False,
    })
    return {"outcome": "refreshed", "completion": completion, "sidecar_race_detected": concurrent_sidecar}


def assert_current_cadence(sample, now, evidence):
    assert 0 <= (now - sample).total_seconds() <= SAMPLE_MAX_AGE, "accepted sample is outside its freshness window"
    manager = dict(line.split("=", 1) for line in subprocess.check_output([
        "/usr/bin/systemctl", "show", CADENCE_SERVICE, "-p", "ActiveState,Result,Job,InvocationID",
    ], timeout=8, text=True).splitlines())
    assert (manager["ActiveState"], manager["Result"], manager["Job"]) == ("inactive", "success", "")
    assert IID.fullmatch(manager["InvocationID"])
    event = subprocess.check_output([
        "/usr/bin/journalctl", "-b", "--no-pager", "-n", "1", "-o", "json", "_PID=1", "_UID=0",
        f"UNIT={CADENCE_SERVICE}", f"INVOCATION_ID={manager['InvocationID']}",
        "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
    ], timeout=8, text=True)
    row = json.loads(event)
    assert row["UNIT"] == CADENCE_SERVICE and row["INVOCATION_ID"] == manager["InvocationID"]
    completion_time = Path(evidence["native_status"]["path"]).stat().st_mtime
    exited = int(row["__REALTIME_TIMESTAMP"]) / 1_000_000
    # The standing native-status receipt is produced by this invocation before successful exit.
    assert sample.timestamp() <= completion_time <= exited <= now.timestamp() + 1
    assert exited - completion_time <= 120, "native-status receipt does not match current PID 1 success"
    return {"unit": CADENCE_SERVICE, "invocation_id": manager["InvocationID"], "success_cursor": row["__CURSOR"]}


def describe(tasks, notes, incidents, evidence):
    return {"accepted_observation": evidence,
            "planned": {epoch: {key: value for key, value in work.items() if key != "recheck"}
                        for epoch, work in tasks.items()},
            "skipped": notes, "status_incidents": incidents, "publication_authorized": False}


def cycle(publish=False, root=None):
    sample, fleet, observer, inventory, statuses, evidence = accepted(root)
    now = datetime.now(UTC)
    if publish:
        evidence |= {"cadence_pid1_success": assert_current_cadence(sample, now, evidence)}
    tasks, notes = plan_tasks(fleet, observer, inventory, statuses, sample, now)
    incidents = old_status_incidents(fleet, tasks, notes, now)
    plan = describe(tasks, notes, incidents, evidence)
    if not publish:
        return plan
    client = R2()
    run = SPOOL / f"{canonical(sample).replace(':', '').replace('-', '')}-{evidence['fleet']['sha256'][:12]}"
    run.mkdir(mode=0o700, exist_ok=True)
    fsync_directory(SPOOL)
    if (run / "summary.json").exists():
        return provenance(run / "summary.json")[1]
    # Keep a previous ambiguous attempt and its conditional intent for reconciliation.
    assert not (run / "plan.json").exists(), f"{run} requires reconciliation"
    save(run / "plan.json", plan)
    outcomes = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        pending = {epoch: pool.submit(refresh, client, run, wanted, evidence) for epoch, wanted in tasks.items()}
        for epoch, job in pending.items():
            try:
                outcomes[epoch] = job.result()
            except (AssertionError, OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
                outcomes[epoch] = {"outcome": "incident", "finding": str(error) or type(error).__name__}
    result = {"accepted_observation": evidence, "outcomes": outcomes, "skipped": notes,
              "status_incidents": incidents, "publication_authorized": False}
    save(run / "summary.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--sample-root", type=Path, help="inspect a specific sealed sample without writing")
    args = parser.parse_args()
    assert os.geteuid() == 0 and __debug__
    assert not args.publish or args.sample_root is None, "publisher always uses the newest accepted cadence"
    os.umask(0o077)
    if args.publish:
        with (SPOOL / "publish.lock").open("ab") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = cycle(publish=True)
    else:
        result = cycle(root=args.sample_root)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
