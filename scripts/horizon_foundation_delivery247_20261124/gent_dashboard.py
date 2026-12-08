"""Project the accepted Foundation cadence into the shared Gent HTML template."""

import argparse
from datetime import UTC, datetime, timedelta
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

DIAGNOSTICS = Path("/home/ubuntu/.codex/diagnostics")
WORKSPACE = Path("/home/ubuntu/.jetstreamer-private")
CADENCE = "horizon-foundation-seven-lane-v"
FIRST, LAST = 201, 300
BUCKET = "solana-archive-with-accounts-data"
TITLE = "Foundation · Epochs 201–300"
AWS = "/home/linuxbrew/.linuxbrew/bin/aws"
GENT = "/home/ubuntu/.cargo/bin/gent"
PUBLISHER_STATE = Path("/var/lib/jetstreamer/horizon-foundation-gent-dashboard-v1")
PUBLISHER_RUNTIME = Path("/run/gent-foundation-dashboard")
GRANT = WORKSPACE / "foundation-gent-dashboard/grant.json"
BOARD = "d8fe5c0e-93d6-8cca-8f97-0804a224ca5c"
RENDERER = Path(__file__).resolve().parents[2] / ".codex/skills/horizon-r2/scripts/render_dashboard.py"
SPLIT_227_UNIT = "horizon-qualify-227-v1625-bounded-resource-split-v1.service"
SPLIT_227_SCOPE = Path("/var/lib/jetstreamer/horizon227-split-production-v1/append-log-scope.json")
VERIFY_227_STATE = Path("/var/lib/jetstreamer/horizon227-checkpoint-98103492-repair-private-verification-v1")
VERIFY_227_UNIT = "foundation-227-repair-checkpoint-verification-v1.service"
VERIFY_227_NEXT_STATE = Path("/var/lib/jetstreamer/horizon227-checkpoint-98111185-private-verification-v1")
VERIFY_227_RETRY_STATE = Path("/var/lib/jetstreamer/horizon227-checkpoint-98111185-private-verification-v2")
VERIFY_227_NEXT_UNIT = "foundation-227-98111185-checkpoint-verification-v1.service"
VERIFY_227_FOLLOWING_STATE = Path("/var/lib/jetstreamer/horizon227-checkpoint-98118328-private-verification-v1")
VERIFY_227_FOLLOWING_UNIT = "foundation-227-98118328-checkpoint-verification-v1.service"
VERIFY_227_EXTENSION_STATE = Path("/var/lib/jetstreamer/horizon227-checkpoint-98125998-private-verification-v1")
VERIFY_227_EXTENSION_UNIT = "foundation-227-98125998-checkpoint-verification-v1.service"
VERIFY_227_98133478_STATE = Path("/var/lib/jetstreamer/horizon227-checkpoint-98133478-private-verification-v1")
VERIFY_227_98133478_UNIT = "foundation-227-98133478-checkpoint-verification-v1.service"
VERIFY_229_STATE = Path("/var/lib/jetstreamer/horizon229-98970796-fourth-repair-private-verification-v1")
VERIFY_229_UNIT = "epoch229-98970796-fourth-repair-overlap-v1.service"
VERIFY_229_PRIOR = {
    "path": "/var/lib/jetstreamer/horizon229-98962939-second-repair-private-verification-v1/verification.json",
    "sha256": "592690ffb8f8f7bd010339b3455da3958c48fc8cad2f0417ff573eeaf0a05d86",
}
VERIFY_229_RETAINED_ROOT = Path("/var/lib/jetstreamer")
VERIFY_229_RETAINED_TERMINAL = VERIFY_229_RETAINED_ROOT / "horizon229-98971814-repair-production-v1/terminal.json"
VERIFY_229_RETAINED_STATE = VERIFY_229_RETAINED_ROOT / "horizon229-98971814-repair-private-verification-v1"
VERIFY_229_RETAINED_OVERLAP = VERIFY_229_RETAINED_ROOT / "horizon229-98971814-repair-overlap-production-v1"
VERIFY_229_RETAINED_PRIOR = {
    "path": str(VERIFY_229_STATE / "verification.json"),
    "sha256": "f3d4af84faa200b03f90e52c46f3eb5157e038dcc6ad9d9768b088889d037adf",
}
VERIFY_229_RETAINED_INVOCATION = "5bcf46e87f4846109ac447c0014d9208"
VERIFY_229_RETAINED_BOUNDS = (98_939_267, 98_978_468)
VERIFY_229_RETAINED_FULL_UNIT = "epoch229-98971814-repair-full-poh-v1.service"
VERIFY_229_RETAINED_OVERLAP_UNIT = "foundation-229-98971814-repair-private-overlap-v1.service"
VERIFY_231_STATE = Path("/var/lib/jetstreamer/horizon231-hourly-99819190-overlap-production-v1")
VERIFY_231_TERMINAL = Path("/var/lib/jetstreamer/horizon231-hourly-99819190-runtime-v1/terminal.json")
VERIFY_231_RETRY_TERMINAL = Path("/var/lib/jetstreamer/horizon231-hourly-99819190-runtime-v2/terminal.json")
VERIFY_231_UNIT = "foundation-231-99819190-private-overlap-v1.service"
VERIFY_231_FOLLOWING_TERMINAL = Path("/var/lib/jetstreamer/horizon231-hourly-99826585-runtime-v1/terminal.json")
VERIFY_231_FOLLOWING_STATE = Path("/var/lib/jetstreamer/horizon231-hourly-99826585-overlap-production-v1")
VERIFY_231_THROUGH_TERMINAL = Path("/var/lib/jetstreamer/horizon231-hourly-99834333-runtime-v1/terminal.json")
VERIFY_231_THROUGH_STATE = Path("/var/lib/jetstreamer/horizon231-hourly-99834333-overlap-production-v1")
RETAINED_263_STATE = Path("/var/lib/jetstreamer/horizon263-retained-reader-recovery-v3")
RETAINED_263_UNIT = "horizon-upload-263-retained-reader-v3.service"
RETAINED_271_LAUNCH = Path("/run/horizon-foundation-271-266-recovery-build-v2/publication-launch.json")
RETAINED_271_ADMISSION = Path("/var/lib/jetstreamer/horizon271-retained-public-playback-preparation-v1/publication-admission.json")
RETAINED_271_UNIT = "qa-foundation-271-retained-sidecar-v1.service"
RETAINED_271_READY = RETAINED_271_ADMISSION.parent / "publication/ready-pair.json"
DELIVERY_271_STATE = Path("/var/lib/jetstreamer/horizon271-current-reader-delivery-v1")
DELIVERY_271_UNIT = "horizon-upload-271-current-reader-v1.service"
EXTRACTION_271_STATE = Path("/var/lib/jetstreamer/horizon271-extraction-production-v1")
EXTRACTION_271_UNIT = "foundation-271-private-prefix-extraction-v1.service"
# The eight-thread epoch 258 playback, plus final publication allowance.
PUBLIC_PLAYBACK_AND_PUBLICATION_SECONDS = 6_311 + 600
# Planning allowance for the playback, upload and readback stages after local PoH.
LOCAL_DELIVERY_AFTER_POH_SECONDS = 8 * 3600
VERIFY_227_PRIOR = {
    "path": "/var/lib/jetstreamer/horizon227-checkpoint-98095759-private-verification-v1/verification.json",
    "sha256": "735776c546139c0d0dbd068cb89a11a0f1a232a27d5836e82fce7262564bd566",
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def write_atomic(path, raw):
    with NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
        temporary.write(raw)
        temporary.flush()
        os.fsync(temporary.fileno())
    os.replace(temporary.name, path)
    directory = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def bound_bytes(ref):
    raw = Path(ref["path"]).read_bytes()
    if sha(raw) != ref["sha256"]:
        raise ValueError(f"Cadence evidence changed at {ref['path']}")
    return raw


def bound(ref):
    return json.loads(bound_bytes(ref))


def accepted_sample():
    completions = (
        path for path in DIAGNOSTICS.glob(f"{CADENCE}*/completion.json")
        if path.parent.name.removeprefix(CADENCE).isdigit()
    )
    latest = max(completions, key=lambda path: int(path.parent.name.removeprefix(CADENCE)))
    completion = read(latest)
    fleet, observer = bound(completion["fleet"]), bound(completion["observer"])
    audit_path = latest.parent / "status-audit.json"
    with audit_path.open("rb") as stream:
        audit = json.load(stream)
        audit_info = os.fstat(stream.fileno())
    if (fleet["first_epoch"], fleet["last_epoch"]) != (FIRST, LAST):
        raise ValueError("Fleet assignment differs from Foundation")
    if (audit["fleet"] != completion["fleet"] or audit["observer"] != completion["observer"]
            or audit["statuses"] != completion["statuses"]
            or fleet["observer_sha256"] != completion["observer"]["sha256"]
            or observer["recorded_at_utc"] != fleet["sampled_at_utc"]):
        raise ValueError("The fleet, inventory and observer are from different cadences")
    if audit_info.st_uid != 0 or audit_info.st_mode & 0o222:
        raise ValueError("The accepted inventory must be root-sealed")
    inventory_at = datetime.fromtimestamp(audit_info.st_mtime, UTC)
    inventory, inventory_at = recovered_271_inventory(audit["inventory"], inventory_at)
    return completion, fleet, observer, inventory, inventory_at


def recovered_271_inventory(inventory, inventory_at):
    try:
        with RETAINED_271_READY.open("rb") as stream:
            proof = json.load(stream)
            info = os.fstat(stream.fileno())
    except FileNotFoundError:
        return inventory, inventory_at
    if info.st_uid != 0 or info.st_mode & 0o222 or RETAINED_271_READY.resolve() != RETAINED_271_READY:
        raise ValueError("The recovered inventory must be root-sealed")
    cutoff = datetime.fromtimestamp(info.st_mtime, UTC)
    if cutoff <= inventory_at:
        return inventory, inventory_at
    current, = (row for row in inventory["entries"] if row["epoch"] == 271)
    if current["state"] == "ready-pair":
        return inventory, inventory_at
    if proof["schema"] != "foundation-epoch271-recovered-ready-pair-v1" or proof["inventory"]["anomalies"]:
        raise ValueError("Invalid recovered epoch 271 inventory")
    recovered, = proof["inventory"]["entries"]
    receipt = bound(proof["receipt"])
    if (current["state"] != "archive-only" or recovered != current | {
            "state": "ready-pair", "sidecar_sha256": current["archive_metadata_sha256"]}
            or receipt["epoch"] != 271 or receipt["remote_sha256_readback"] is not True
            or receipt["archive_sha256"] != recovered["sidecar_sha256"]
            or receipt["archive_etag"] != recovered["archive_etag"]
            or receipt["archive_length"] != recovered["archive_length"]):
        raise ValueError("The recovered epoch 271 receipt differs from the accepted archive")
    return inventory | {
        "entries": [recovered if row["epoch"] == 271 else row for row in inventory["entries"]],
        "ready_pairs": inventory["ready_pairs"] + 1,
        "archive_only": inventory["archive_only"] - 1,
    }, cutoff


def list_objects():
    endpoint = urlsplit(os.environ["HORIZON_S3_ENDPOINT"])
    if endpoint.scheme != "https" or not endpoint.hostname.endswith(".r2.cloudflarestorage.com"):
        raise ValueError("Expected the configured authenticated R2 endpoint")
    if endpoint.path.strip("/") not in ("", BUCKET):
        raise ValueError("Configured R2 endpoint identifies a different bucket")
    env = dict(os.environ, AWS_ACCESS_KEY_ID=os.environ["HORIZON_ACCESS_KEY_ID"],
               AWS_SECRET_ACCESS_KEY=os.environ["HORIZON_SECRET_ACCESS_KEY"],
               AWS_DEFAULT_REGION="auto", AWS_EC2_METADATA_DISABLED="true")
    env.pop("AWS_SESSION_TOKEN", None)
    return json.loads(subprocess.check_output([
        AWS, "s3api", "list-objects-v2", "--prefix", "epoch-", "--bucket", BUCKET,
        "--endpoint-url", f"https://{endpoint.netloc}", "--output", "json", "--no-cli-pager",
    ], env=env, timeout=30))


def landing_rows(inventory, listing, inventory_at):
    if inventory["anomalies"] or [entry["epoch"] for entry in inventory["entries"]] != list(range(FIRST, LAST + 1)):
        raise ValueError("Expected an anomaly-free authenticated range inventory")
    objects = {item["Key"]: item for item in listing["Contents"]}
    rows = []
    for item in inventory["entries"]:
        if item["state"] != "ready-pair":
            continue
        epoch = item["epoch"]
        archive = objects[f"epoch-{epoch}.jet"]
        marker = objects[f"epoch-{epoch}.jet.sha256"]
        if archive["ETag"].strip('"') != item["archive_etag"].strip('"') or archive["Size"] != item["archive_length"]:
            raise ValueError(f"Epoch {epoch} archive changed after the accepted sample")
        landed = max(datetime.fromisoformat(obj["LastModified"]) for obj in (archive, marker))
        if landed > inventory_at:
            raise ValueError(f"Epoch {epoch} listing is newer than the accepted inventory")
        rows.append({"epoch": epoch, "landed_at": landed.isoformat()})
    if len(rows) != inventory["ready_pairs"]:
        raise ValueError("Ready-pair census does not match the authenticated inventory")
    return rows


def diagnostic_replay_eta_valid(status, receipt, producer):
    if (receipt is None or producer is None or status["payload"]["phase"] != "replay"
            or not status["sample_matches_observer"] or not producer["InvocationID"]
            or producer["ActiveState"] != "active" or producer["SubState"] != "running"
            or int(producer["MainPID"]) <= 0):
        return False
    proof = bound(receipt)
    if (proof["authenticated_exact_byte_readback"] is not True or proof["key"] != status["key"]
            or proof["etag"].strip('"') != status["etag"].strip('"')
            or proof["readback"]["sha256"] != status["sha256"]):
        return False
    intent = bound(proof["intent"])
    payload = bound(proof["readback"])
    proposed = intent.get("payload")
    owner = intent.get("owner")
    if not isinstance(proposed, dict) or not isinstance(owner, dict):
        return False
    if proposed == payload:
        # A cadence reconciliation can record the exact payload inline and
        # bind its running owner by PID and invocation without repeating Id.
        unit_matches = owner.get("Id", producer["Id"]) == producer["Id"]
    else:
        if proposed.get("sha256") != status["sha256"]:
            return False
        unit_matches = owner.get("Id") == producer["Id"]
    return (intent["key"] == status["key"] and payload == status["payload"] and unit_matches
            and all(owner.get(field) == producer[field]
                    for field in ("InvocationID", "MainPID", "ActiveState", "SubState")))


def delivery_eta_valid(status, receipt, delivery):
    if (receipt is None or delivery is None or delivery.get("live") is not True
            or not status["sample_matches_observer"]
            or status["payload"]["phase"] not in ("readback", "verification")):
        return False
    unit = delivery["unit"]
    if ((unit["ActiveState"], unit["SubState"]) != ("active", "running")
            or int(unit["MainPID"]) <= 0 or unit["InvocationID"] != delivery["expected_invocation_id"]):
        return False
    proof = bound(receipt)
    if (proof["authenticated_exact_byte_readback"] is not True or proof["key"] != status["key"]
            or proof["etag"].strip('"') != status["etag"].strip('"')
            or proof["readback"]["sha256"] != status["sha256"]):
        return False
    intent = bound(proof["intent"])
    owner = intent.get("owner") or {}
    return (intent["key"] == status["key"] and intent.get("payload") == bound(proof["readback"]) == status["payload"]
            and owner.get("unit") == unit["Id"] and owner.get("invocation_id") == unit["InvocationID"])


def eta_rows(fleet, sample, receipts):
    rows = []
    diagnostics = {item["epoch"]: item.get("producer") for item in fleet["active"]
                   if item["phase"] == "diagnostic-qualification"}
    deliveries = {item["epoch"]: item for item in fleet["active"] if item["phase"] == "upload-readback"}
    for item in fleet["epochs"]:
        status = item["status"]
        epoch = item["epoch"]
        if status is None:
            continue
        payload = status["payload"]
        receipt = receipts.get(str(epoch))
        if not status["current_eta_valid"] and not (
                payload["sampled_at_utc"] == fleet["sampled_at_utc"] and payload["epoch"] == epoch
                and (diagnostic_replay_eta_valid(status, receipt, diagnostics.get(epoch))
                     or delivery_eta_valid(status, receipt, deliveries.get(epoch)))):
            continue
        stamp = datetime.fromisoformat(payload["sampled_at_utc"])
        remaining = payload["estimated_remaining_millis"]
        if stamp <= sample and type(remaining) is int and remaining >= 0:
            eta = stamp + timedelta(milliseconds=remaining)
            rows.append({"epoch": epoch, "eta": eta.isoformat()})
    return rows


def run_start(producer):
    stamp = re.search(r"start_time=\[[A-Za-z]{3} (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) UTC\]", producer.get("ExecStart", ""))
    if stamp:
        return datetime.fromisoformat(stamp[1]).replace(tzinfo=UTC)
    # A daemon reload can clear ExecStart's execution history while the invocation
    # stays live. The manager's start event still binds its original clock.
    unit = producer["Id"]
    invocation = producer["InvocationID"]
    if not re.fullmatch(r"[0-9a-f]{32}", invocation):
        return None
    try:
        raw = subprocess.check_output([
            "/usr/bin/journalctl", "-b", "--no-pager", "-o", "json",
            "_PID=1", "_UID=0", f"UNIT={unit}", f"INVOCATION_ID={invocation}",
            "MESSAGE_ID=39f53479d3a045ac8e11786248231fbf",
        ], timeout=5)
        event = json.loads(raw)
        if event["UNIT"] == unit and event["INVOCATION_ID"] == invocation:
            seconds, micros = divmod(int(event["__REALTIME_TIMESTAMP"]), 1_000_000)
            return datetime.fromtimestamp(seconds, UTC).replace(microsecond=micros)
    except (subprocess.SubprocessError, ValueError, KeyError, OverflowError, OSError):
        return None
    return None


def sample_work(active, observer, sample):
    producer = active["producer"]
    invocation = producer["InvocationID"]
    work = active.get("useful_work")
    if work is None:
        for diagnostic in observer["diagnostic_replays"]:
            measured = diagnostic.get("observation") or {}
            if (diagnostic["producer_unit"] == producer["Id"] and
                    diagnostic["expected_producer_invocation_id"] == invocation and
                    measured.get("invocation_binding_stable")):
                work = measured.get("useful_work")
                break
    if not work or work.get("journal_invocation_id") != invocation:
        return {}, None
    first, last = work.get("first") or {}, work.get("last") or {}
    start_slot, slot = first.get("slot"), last.get("slot")
    first_mark, last_mark = first.get("realtime_microseconds"), last.get("realtime_microseconds")
    since, until = work.get("since_unix_seconds"), work.get("until_unix_seconds")
    cutoff = int(sample.timestamp())
    # The observer sums increments and adds the current value after a reset.
    # A slot reset therefore makes the sum exceed the endpoint difference.
    # Transaction and account counters can reset while slots keep advancing.
    if (all(type(value) is int for value in (start_slot, slot, first_mark, last_mark, since, until))
            and since * 1_000_000 <= first_mark < last_mark < (until + 1) * 1_000_000
            and 0 <= cutoff - until <= 1 and 0 <= start_slot <= slot
            and last_mark >= (cutoff - 5 * 60) * 1_000_000
            and work.get("slot_delta") == slot - start_slot):
        return last | {"slots_per_second": (slot - start_slot) * 1_000_000 / (last_mark - first_mark)}, slot - start_slot
    return last, None


def split_227_active(fleet, observer):
    producer = fleet.get("unit_census", {}).get(SPLIT_227_UNIT)
    if not producer or (producer["ActiveState"], producer["SubState"]) != ("active", "running"):
        return None
    epoch = next((row for row in fleet["epochs"] if row["epoch"] == 227), {})
    scope = next((ref for ref in epoch.get("gate_evidence", []) if ref["path"] == str(SPLIT_227_SCOPE)), None)
    if scope is None:
        return None
    scope = bound(scope)
    if (scope["schema"] != "foundation-epoch227-append-log-scope-v1"
            or (scope["unit"], scope["invocation_id"], str(scope["main_pid"]), scope["scope"])
            != (producer["Id"], producer["InvocationID"], producer["MainPID"], [98_064_000, 98_091_122])):
        return None
    work = {}
    for diagnostic in observer["diagnostic_replays"]:
        if (diagnostic["producer_unit"] != SPLIT_227_UNIT or diagnostic["status"] != "observed"
                or diagnostic["expected_producer_invocation_id"] != producer["InvocationID"]):
            continue
        observation = diagnostic["observation"]
        candidate = observation["useful_work"]
        source = candidate.get("append_log_evidence")
        if (observation["invocation_binding_stable"] and source and source["stdout_append_binding_verified"]
                and str(source["producer_main_pid"]) == producer["MainPID"]
                and all(source[key] == scope["append_log"][key] for key in ("path", "device", "inode"))):
            first = (candidate.get("first") or {}).get("slot")
            last = (candidate.get("last") or {}).get("slot")
            if type(first) is int and type(last) is int and scope["scope"][0] <= first <= last <= scope["scope"][1]:
                work = candidate
        break
    return {"epoch": 227, "producer": producer, "phase": "bounded-replay", "useful_work": work,
            "bounds": scope["scope"]}


def replay_bounds(active, producer, terminal):
    if active.get("bounds"):
        return active["bounds"]
    if active.get("launch_receipt_sha256") and active.get("launch_receipt"):
        launch = bound({"path": active["launch_receipt"], "sha256": active["launch_receipt_sha256"]})
        if (launch.get("epoch"), launch.get("unit"), launch.get("invocation_id"), str(launch.get("main_pid"))) == (
                active["epoch"], producer["Id"], producer["InvocationID"], producer["MainPID"]):
            first, last = launch.get("first_replay_slot"), launch.get("terminal_slot")
            profile_schemas = {
                "epoch231-private-hourly-checkpoint": (
                    "foundation-epoch231-hourly-runtime-profile-v1",
                    "foundation-epoch231-adjacent-runtime-profile-v1",
                ),
                "epoch264-private-114079612-split-window": (
                    "foundation-epoch264-114079612-retained-split-profile-v1",
                ),
                "epoch266-private-hourly-window": ("foundation-epoch266-private-window-runtime-profile-v1",),
            }.get(launch.get("kind"))
            if profile_schemas:
                profile = bound(launch["profile"])
                if (profile.get("schema") in profile_schemas and profile.get("epoch") == active["epoch"]
                        and profile.get("unit") == producer["Id"]):
                    first, last = profile.get("first_slot"), profile.get("last_slot")
            if (type(first) is int and type(last) is int and first <= last
                    and (terminal is None or terminal == last)):
                return [first, last]
    return None


def live_owner(launch):
    owner = launch["owner"]
    keys = ("Id", "InvocationID", "MainPID", "ActiveState", "SubState")
    exact = {key: owner.get(key, "running") if key == "SubState" else owner[key] for key in keys}
    raw = subprocess.check_output(["/usr/bin/systemctl", "show", owner["Id"], "-p", ",".join(keys)],
                                  text=True, timeout=5)
    if (dict(line.split("=", 1) for line in raw.splitlines()) != exact
            or exact["ActiveState"] != "active" or exact["SubState"] != "running"):
        return None
    process = Path("/proc") / owner["MainPID"]
    ticks = int((process / "stat").read_text().rsplit(")", 1)[1].split()[19])
    return process if ticks == launch["process_start_ticks"] else None


def process_cpu_ticks(process):
    fields = (process / "stat").read_text().rsplit(")", 1)[1].split()
    return int(fields[11]) + int(fields[12])


def verification_lane(epoch, label, replay_slot, done, total, delta, launch, observed, eta):
    row = {"epoch": epoch, "work": label, "state": "Progressing" if delta > 0 else "Stalled",
           "slot": replay_slot, "executing_replay": False, "verification_delta": delta,
           "completed_bytes": done, "total_bytes": total, "phase_observed_at": observed.isoformat(),
           "eta": eta}
    if started := run_start(launch["owner"]):
        row["started_at"] = started.isoformat()
        row["phase_age_seconds"] = max(0, int((observed - started).total_seconds()))
    if delta <= 0:
        row["attention"] = "Awaiting a fresh verification counter"
    return row


def local_archive_progress(launch, process):
    if not launch.get("booking"):
        return None
    booking = bound(launch["booking"])
    if booking.get("unit") == DELIVERY_271_UNIT:
        candidate = bound(booking["handoff"])["candidate"]
        archive = process / "root" / DELIVERY_271_STATE.relative_to("/") / "view/epoch-271.jet"
        info = archive.lstat()
        if (info.st_dev, info.st_ino, info.st_size, info.st_ctime_ns) != tuple(
                candidate[key] for key in ("device", "inode", "bytes", "ctime_ns")):
            return None
        return archive_cursor_progress(process, candidate | {"mtime_ns": info.st_mtime_ns})
    closed = booking.get("closed_producer")
    archive = bound(closed).get("archive") if closed else None
    if not archive or not archive.get("identity"):
        return None
    identity = archive["identity"]
    fields = ("device", "inode", "length", "modified_seconds", "modified_nanoseconds",
              "changed_seconds", "changed_nanoseconds")
    if any(type(identity.get(key)) is not int for key in fields):
        return None
    unit = 1_000_000_000
    exact = {
        "device": identity["device"], "inode": identity["inode"], "bytes": identity["length"],
        "mtime_ns": identity["modified_seconds"] * unit + identity["modified_nanoseconds"],
        "ctime_ns": identity["changed_seconds"] * unit + identity["changed_nanoseconds"],
    }
    return archive_cursor_progress(process, exact)


def archive_cursor_progress(process, identity):
    archives = [{"identity": identity}]
    first = overlap_cursor(process, archives)
    if first is None:
        return None
    time.sleep(1)
    current = overlap_cursor(process, archives)
    if current is None or current < first:
        return None
    return current, identity["bytes"], current - first


def live_retained_263():
    started_path = RETAINED_263_STATE / "started.json"
    if not started_path.is_file() or (RETAINED_263_STATE / "completion.json").exists():
        return None
    started = read(started_path)
    admission = read(RETAINED_263_STATE / "admission.json")
    argv = started["argv"]
    retained = bound(admission["retained"])
    if (started["retained"] != admission["retained"] or started["plan"] != admission["plan"]
            or admission["phase"] != "retained-publication" or retained["epoch"] != 263
            or "--recover-staged-263" not in argv):
        return None
    fields = "Id,InvocationID,MainPID,ActiveState,SubState,ControlGroup"
    raw = subprocess.check_output(["/usr/bin/systemctl", "show", RETAINED_263_UNIT, "-p", fields],
                                  text=True, timeout=5)
    owner = dict(line.split("=", 1) for line in raw.splitlines())
    group = f"/system.slice/{RETAINED_263_UNIT}"
    if (owner["Id"], owner["InvocationID"], owner["ActiveState"], owner["SubState"], owner["ControlGroup"]) != (
            RETAINED_263_UNIT, started["invocation"], "active", "running", group):
        return None
    process = Path("/proc") / owner["MainPID"]
    launch = {"owner": owner, "booking": retained["booking"],
              "process_start_ticks": int((process / "stat").read_text().rsplit(")", 1)[1].split()[19])}
    command = b"\0".join(map(os.fsencode, argv)) + b"\0"
    pids = (Path("/sys/fs/cgroup") / group.lstrip("/") / "cgroup.procs")
    uploader = None
    for pid in pids.read_text().splitlines():
        child = Path("/proc") / pid
        try:
            if (child / "cmdline").read_bytes() == command and (child / "exe").readlink() == Path(argv[0]):
                uploader = child
                break
        except FileNotFoundError:
            continue
    progress = local_archive_progress(launch, uploader) if uploader else None
    if live_owner(launch) != process:
        return None
    if uploader and (
        uploader.name not in pids.read_text().splitlines() or (uploader / "cmdline").read_bytes() != command
    ):
        progress = None
    return retained_verification_lane(263, launch, progress)


def retained_verification_lane(epoch, launch, progress):
    observed = datetime.now(UTC)
    row = verification_lane(epoch, "Retained archive revalidation", (epoch + 1) * 432_000 - 1,
                            *(progress or (None, None, 0)), launch, observed, None)
    row["epoch_progress"] = {"replay": {"completed": 1, "total": 1}}
    age = row.get("phase_age_seconds", 0)
    if progress and age > 0 and progress[0] > 0:
        done, total, _ = progress
        seconds = age * (total - done) // done + 120
        basis = "Estimated from the retained archive rehash cursor, plus two minutes for readiness"
    else:
        seconds = max(120, 1500 - age)
        basis = "Planning estimate for local revalidation and readiness after retained playback"
    if "started_at" in row:
        row.update(phase_started_at=row["started_at"], phase_expected_seconds=age + seconds)
    row.update(eta=(observed + timedelta(seconds=seconds)).isoformat(), eta_basis=basis)
    return row


def live_retained_271():
    for path in (RETAINED_271_LAUNCH, RETAINED_271_ADMISSION):
        info = path.lstat()
        if info.st_uid != 0 or info.st_mode & 0o222 or path.resolve() != path:
            return None
    admission, started = read(RETAINED_271_ADMISSION), read(RETAINED_271_LAUNCH)
    if (started != admission | {"state": started["state"]} or admission["phase"] != "publish"
            or not admission["publication_authorized"] or admission["archive_overwrite_authorized"]
            or not admission["zero_archive_copy"] or "--recover-staged-271" not in started["argv"]):
        return None
    retained = bound(started["retained"])
    if retained["epoch"] != 271 or retained["replacement_plan"] != started["plan"]:
        return None
    owner = {"Id": RETAINED_271_UNIT, "SubState": "running", **started["state"]}
    process = Path("/proc") / owner["MainPID"]
    launch = {"owner": owner, "booking": retained["booking"],
              "process_start_ticks": int((process / "stat").read_text().rsplit(")", 1)[1].split()[19])}
    argv = started["argv"]
    command = b"\0".join(map(os.fsencode, argv)) + b"\0"
    if (live_owner(launch) != process or (process / "exe").readlink() != Path(argv[0])
            or (process / "cmdline").read_bytes() != command):
        return None
    progress = local_archive_progress(launch, process)
    if live_owner(launch) != process or (process / "cmdline").read_bytes() != command:
        return None
    return retained_verification_lane(271, launch, progress)


def local_poh_progress(epoch, header, lines, bounds=None):
    first, last = bounds or (epoch * 432_000, (epoch + 1) * 432_000 - 1)
    total = last - first + 1
    opening = f"full PoH verify: epoch={epoch} slot_start={first} slot_count={total} ".encode()
    if not any(line.startswith(opening) for line in header.splitlines()):
        return None
    counters = []
    for line in lines[-12:]:
        match = re.fullmatch(rb"\[verify\] [0-9.]+% \| ([0-9,]+) / ([0-9,]+) slots \| .+", line)
        if match is None:
            counters.clear()
            continue
        done, count = (int(field.replace(b",", b"")) for field in match.groups())
        if count != total or not 0 <= done <= count:
            return None
        counters.append(done)
    if not counters:
        return None
    return counters[-1], total, max(0, counters[-1] - counters[0])


def live_checkpoint_227_verification(eta):
    routes = (
        (VERIFY_227_RETRY_STATE, VERIFY_227_NEXT_UNIT, "foundation-epoch227-98111185-private-verifier-launch-v1",
         98_111_185),
        (VERIFY_227_NEXT_STATE, VERIFY_227_NEXT_UNIT, "foundation-epoch227-98111185-private-verifier-launch-v1",
         98_111_185),
        (VERIFY_227_STATE, VERIFY_227_UNIT, "foundation-epoch227-repair-verification-launch-v1", 98_103_492),
        (VERIFY_227_FOLLOWING_STATE, VERIFY_227_FOLLOWING_UNIT,
         "foundation-epoch227-98118328-private-verifier-launch-v1", 98_118_328),
        (VERIFY_227_EXTENSION_STATE, VERIFY_227_EXTENSION_UNIT,
         "foundation-epoch227-98125998-private-verifier-launch-v1", 98_125_998),
        (VERIFY_227_98133478_STATE, VERIFY_227_98133478_UNIT,
         "foundation-epoch227-98133478-private-verifier-launch-v1", 98_133_478),
    )
    for state, unit, schema, last in routes:
        lane = checkpoint_227_verification(state, unit, schema, last, eta)
        if lane is not None:
            return lane
    return None


def pending_checkpoint_227_handoff(fleet, eta):
    gate = next((row for row in fleet.get("epochs", []) if row["epoch"] == 227), None)
    if gate is None or gate.get("state") == "remote-ready":
        return None
    latest = PUBLISHER_STATE.parent / (
        "horizon227-checkpoint-98163407-production-v1/verification-run-v1/completion.json"
    )
    if latest.is_file() and fleet.get("sampled_at_utc"):
        proof = read(latest)
        if (proof.get("schema") == "foundation-epoch227-adjacent-private-verification-completion-v1"
                and proof.get("epoch") == 227 and proof.get("full_poh_verified") is True
                and proof.get("verified") is True and proof.get("publication_authorized") is False
                and proof.get("terminal") in gate.get("gate_evidence", [])
                and (proof.get("positions"), proof.get("blocks")) == (7_504, 6_900)
                and datetime.fromisoformat(proof["completed_at"]) <= datetime.fromisoformat(fleet["sampled_at_utc"])):
            terminal = bound(proof["terminal"])
            archive = proof["archive"]
            if (terminal.get("schema") == "foundation-epoch227-checkpoint-98163407-terminal-v1"
                    and terminal.get("invocation_id") == proof["producer_invocation"]
                    and terminal.get("exit_status") == 0 and terminal.get("publication_authorized") is False
                    and all(terminal.get(key) is True for key in
                            ("terminal_checkpoint_verified", "producer_drained", "guard_drained"))
                    and terminal.get("terminal_blockhash") == proof["terminal_blockhash"]
                    and terminal.get("private_output") == {key: archive[key] for key in ("path", "sha256")}):
                return {
                    "epoch": 227, "work": "Checkpoint handoff", "state": "Stalled", "executing_replay": False,
                    "eta": eta, "retained_replay_slot": 98_163_407,
                    "attention": "Verified through slot 98,163,407. The next replay needs verified bootstrap custody.",
                }
    verification = VERIFY_227_98133478_STATE / "verification.json"
    profile = PUBLISHER_STATE.parent / "horizon227-checkpoint-98140845-production-v1/profile.json"
    if not verification.is_file() or not profile.is_file():
        return None
    proof = read(verification)
    successor = read(profile)
    if (proof.get("schema") != "foundation-epoch227-98133478-private-full-and-overlap-v1"
            or proof.get("publication_authorized") is not False
            or proof.get("slots") != [98_064_000, 98_133_478]
            or (proof.get("positions"), proof.get("overlap_positions")) != (69_479, 61_999)
            or proof.get("terminal") not in gate.get("gate_evidence", [])
            or successor.get("schema") != "foundation-epoch227-checkpoint-98140845-prepared-profile-v1"
            or successor.get("terminal_slot") != 98_140_845
            or successor.get("publication_authorized") is not False):
        return None
    terminal = bound(proof["terminal"])
    if (terminal.get("launch") != successor.get("predecessor_launch")
            or terminal.get("invocation_id") != proof.get("replay_invocation")
            or not all(terminal.get(key) is True for key in
                       ("terminal_checkpoint_verified", "producer_drained", "guard_drained"))):
        return None
    coverage = {"completed": proof["positions"], "total": 432_000}
    return {
        "epoch": 227, "work": "Checkpoint handoff", "state": "Stalled", "executing_replay": False,
        "eta": eta, "retained_replay_slot": proof["slots"][1],
        "epoch_progress": {"replay": coverage, "verification": coverage},
        "attention": "Verified through slot 98,133,478. Awaiting guarded replay progress through 98,140,845.",
    }


def checkpoint_227_verification(state, unit, schema, last, eta):
    path = state / "launch.json"
    if not path.is_file():
        return None
    info = path.lstat()
    if info.st_uid != 0 or info.st_mode & 0o222 or path.resolve() != path:
        return None
    launch = read(path)
    if (launch.get("schema") != schema
            or launch.get("publication_authorized") is not False
            or launch["owner"]["Id"] != unit or not (process := live_owner(launch))):
        return None
    first = 98_064_000
    if (state / "overlap.json").is_file():
        return live_checkpoint_227_overlap(launch, process, first, last, eta)
    invocation = launch["owner"]["InvocationID"]
    journal = subprocess.run(
        ["/usr/bin/journalctl", "--boot", "--no-pager", "--output=json", "--lines=12",
         "--grep=^\\[verify\\]", f"_SYSTEMD_UNIT={unit}", f"_SYSTEMD_INVOCATION_ID={invocation}"],
        capture_output=True, timeout=5,
    )
    now = datetime.now(UTC)
    records = [json.loads(line) for line in journal.stdout.splitlines()] if journal.returncode == 0 else []
    lines = [row["MESSAGE"].encode() for row in sorted(records, key=lambda row: int(row["__REALTIME_TIMESTAMP"]))
             if row.get("_SYSTEMD_INVOCATION_ID") == invocation
             and 0 <= now.timestamp() - int(row["__REALTIME_TIMESTAMP"]) / 1_000_000 <= 300]
    header = b""
    if lines:
        with (state / "full-poh.log").open("rb") as stream:
            header = stream.read(8192)
    progress = local_poh_progress(227, header, lines, (first, last))
    if live_owner(launch) is None:
        return None
    row = verification_lane(227, "Checkpoint PoH verification", last, None, None,
                            progress[2] if progress else 0, launch, now, eta)
    row.update(total_slots=last - first + 1, phase_started_at=row.get("started_at"))
    if progress:
        row["completed_slots"] = progress[0]
    return row


def live_checkpoint_227_overlap(launch, process, first, last, eta):
    admission = bound(launch["admission"])
    roster = bound(admission["roster"])
    unit = launch["owner"]["Id"]
    if unit in (VERIFY_227_NEXT_UNIT, VERIFY_227_FOLLOWING_UNIT,
                VERIFY_227_EXTENSION_UNIT, VERIFY_227_98133478_UNIT):
        scope = roster[f"epoch227_{last}_verification_quote"]
        prepared = bound(scope["preparation"])
        if (scope["unit"], scope["positions"], scope["shared_positions"]) != (
                unit, last - first + 1, prepared["overlap_positions"]):
            return None
        predecessor = prepared["predecessor"]
        args = [scope["comparator"]["path"], f"compare-227-{last}-retained-overlap",
                scope["terminal"]["sha256"]]
    else:
        scope = roster["epoch227_repair_verification_quote"]
        operation = ("compare-227-repair-boundary-overlap" if scope.get("retained_full_poh")
                     else "compare-227-repair-retained-overlap")
        predecessor = VERIFY_227_PRIOR
        args = [scope["comparator"]["path"], operation, predecessor["sha256"], scope["terminal"]["sha256"]]
    command = b"\0".join(os.fsencode(arg) for arg in args) + b"\0"
    prior = bound(predecessor)["archive"]
    archives = []
    for reference in (prior, scope["archive"]):
        path = Path(reference["path"])
        info = path.lstat()
        if path.resolve() != path or not path.is_file() or info.st_uid != 0 or info.st_mode & 0o222:
            return None
        archives.append({"identity": {"device": info.st_dev, "inode": info.st_ino, "bytes": info.st_size,
                                      "mtime_ns": info.st_mtime_ns, "ctime_ns": info.st_ctime_ns}})
    done = None
    delta = 0
    for pid in (process / "task" / process.name / "children").read_text().split():
        child = process.parent / pid
        try:
            if (child / "cmdline").read_bytes() != command or not (child / "exe").samefile(args[0]):
                continue
            previous = overlap_cursor(child, archives)
            if previous is None:
                continue
            for _ in range(3):
                time.sleep(4)
                done = overlap_cursor(child, archives)
                if done != previous:
                    break
            if done is not None and (child / "cmdline").read_bytes() == command:
                delta = max(0, done - previous)
                break
        except FileNotFoundError:
            continue
    if live_owner(launch) is None:
        return None
    row = verification_lane(227, "Checkpoint overlap verification", last, done,
                            sum(item["identity"]["bytes"] for item in archives),
                            delta, launch, datetime.now(UTC), eta)
    row["checkpoint_poh_slots"] = last - first + 1
    return row


def playback_started(epoch, lines, *, after_local_poh=False):
    start, end = epoch * 432_000, (epoch + 1) * 432_000 - 1
    terminal = f"CANONICAL TERMINAL OK: expected slot={end} blockhash=".encode()
    pipeline = f" horizon pipeline: epoch {epoch} (slots {start}..={end}) with ".encode()
    if after_local_poh:
        index = next((index for index, line in enumerate(lines) if line.startswith(terminal)), None)
        if index is None:
            return None
        lines = lines[index + 1:]
    for line in lines:
        if pipeline in line:
            match = re.match(rb"^\[([0-9T:.\-]+Z) INFO +horizon_pipeline\]", line)
            if match:
                return datetime.fromisoformat(match[1].decode())
    return None


def playback_activity(launch, process, epoch):
    # Compare work by the exact playback child. Read bytes and CPU ticks
    # establish activity between coverage reports.
    argv = launch.get("argv", [])
    if "--current-reader-plan" not in argv or "--current-reader-plan-sha256" not in argv:
        return 0, 0
    plan = bound({
        "path": argv[argv.index("--current-reader-plan") + 1],
        "sha256": argv[argv.index("--current-reader-plan-sha256") + 1],
    })
    executable = Path(plan["pipeline"]["path"])

    def counters():
        readings = {}
        children = set()
        for thread in (process / "task").iterdir():
            try:
                children.update((thread / "children").read_text().split())
            except (FileNotFoundError, ProcessLookupError):
                continue
        for pid in children:
            child = process.parent / pid
            try:
                stat = (child / "stat").read_text().rsplit(")", 1)[1].split()
                args = (child / "cmdline").read_bytes().split(b"\0")
                if (stat[1] != process.name or args[1:2] != [str(epoch).encode()]
                        or b"--verify-only" not in args or not executable.samefile(child / "exe")):
                    continue
                read_bytes = int((child / "io").read_text().splitlines()[0].removeprefix("rchar: "))
                readings[pid, stat[19]] = read_bytes, int(stat[11]) + int(stat[12])
            except (FileNotFoundError, ProcessLookupError):
                continue
        return readings

    first = counters()
    if not first:
        return 0, 0
    time.sleep(3)
    last = counters()
    delta_bytes = delta_ticks = 0
    for child in first.keys() & last.keys():
        delta_bytes += max(0, last[child][0] - first[child][0])
        delta_ticks += max(0, last[child][1] - first[child][1])
    return delta_bytes, delta_ticks


def playback_lane(epoch, label, replay_end, done, total, launch, process, start, eta):
    now = datetime.now(UTC)
    started = start is not None and start <= now
    read_bytes, cpu_ticks = playback_activity(launch, process, epoch) if started else (0, 0)
    now = datetime.now(UTC)
    row = verification_lane(epoch, label, replay_end, done, total,
                            read_bytes or cpu_ticks, launch, now, eta)
    if started:
        row.update(phase_started_at=start.isoformat(),
                   phase_expected_seconds=(7200 if label == "Local archive playback"
                                           else PUBLIC_PLAYBACK_AND_PUBLICATION_SECONDS))
        if read_bytes > 0:
            row["verification_delta_unit"] = "read_bytes"
            row["attention"] = f"Playback read {read_bytes:,} bytes between checks. Decoded coverage is estimated."
        elif cpu_ticks > 0:
            row["verification_delta_unit"] = "cpu_ticks"
            cpu_seconds = cpu_ticks / os.sysconf("SC_CLK_TCK")
            row["attention"] = f"Playback used {cpu_seconds:.2f} CPU seconds between checks. Decoded coverage is estimated."
        else:
            row["attention"] = "Playback started. No fresh activity in this check. Decoded coverage is estimated."
    else:
        row["attention"] = "Awaiting playback start."
    return row


def live_readback(active, eta):
    if active["phase"] != "upload-readback" or active.get("live") is not True:
        return None
    epoch = active["epoch"]
    ref = next((ref for ref in active["evidence"] if Path(ref["path"]).name == "launch.json"), None)
    if ref is None:
        return None
    launch = bound(ref)
    if launch["owner"]["InvocationID"] != active["expected_invocation_id"] or not (process := live_owner(launch)):
        return None
    log = Path(ref["path"]).with_name("operation.log")
    header = b""
    lines = []
    if log.is_file() and (process / "fd/2").exists() and log.samefile(process / "fd/2"):
        with log.open("rb") as handle:
            stamp = os.fstat(handle.fileno())
            header = handle.read(min(stamp.st_size, 8192))
            offset = max(0, stamp.st_size - 256 * 1024)
            handle.seek(offset)
            lines = handle.read(stamp.st_size - offset).splitlines()[bool(offset):]
    key = f"epoch-{epoch}.jet"
    retained_recovery = epoch == 258 and "--recover-staged-258" in launch.get("argv", [])
    marks = []
    uploads = []
    for index, line in enumerate(lines):
        if not line.startswith(b"{"):
            continue
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if item.get("key") != key:
            continue
        if item.get("event", "").startswith("r2-readback-"):
            if item["event"] == "r2-readback-start":
                marks.clear()
            marks.append((index, item))
        if epoch in (263, 271) and item.get("event") == "r2-upload-progress" and item.get("epoch") == epoch:
            uploads.append(item)
    replay_end = (epoch + 1) * 432_000 - 1
    if not marks:
        now = datetime.now(UTC)
        upload = upload_progress(uploads, now, stamp.st_mtime) if uploads else None
        poh = None if upload else local_poh_progress(epoch, header, lines)
        playback = not (upload or poh) and playback_started(epoch, lines, after_local_poh=True)
        progress = None if upload or poh or playback else local_archive_progress(launch, process)
        if upload:
            row = verification_lane(epoch, "R2 upload", replay_end, *upload, launch, now, eta)
            done, total, delta = upload
            if delta > 0:
                start_ms = uploads[-2].get("elapsed_millis")
                end_ms = uploads[-1].get("elapsed_millis")
                if type(start_ms) is int and type(end_ms) is int and 0 <= start_ms < end_ms:
                    # Use the measured eight-thread epoch 258 readback and playback as a baseline.
                    after_upload = total * 15_027 // 190_188_440_881 + PUBLIC_PLAYBACK_AND_PUBLICATION_SECONDS
                    remaining = (total - done) * (end_ms - start_ms) // (1000 * delta)
                    row.update(eta=None, estimated_remaining_seconds=remaining + after_upload)
        elif poh:
            done, total, delta = poh
            fresh = 0 <= now.timestamp() - stamp.st_mtime <= 300
            row = verification_lane(epoch, "Local PoH verification", replay_end,
                                    None, None, delta if fresh else 0, launch, now, eta)
            row.update(completed_slots=done, total_slots=total)
            remaining = re.search(rb" \| eta (\d+):([0-5]\d):([0-5]\d)$", lines[-1])
            if fresh and delta > 0 and remaining:
                hours, minutes, seconds = map(int, remaining.groups())
                landing = datetime.fromtimestamp(stamp.st_mtime, UTC) + timedelta(
                    hours=hours, minutes=minutes, seconds=seconds + LOCAL_DELIVERY_AFTER_POH_SECONDS)
                row.update(eta=landing.isoformat(),
                           eta_basis="Estimated from current PoH timing, plus eight hours for playback, upload, readback and publication")
        elif playback:
            row = playback_lane(epoch, "Local archive playback", replay_end,
                                None, None, launch, process, playback, eta)
            if epoch in (263, 271) and row.get("phase_started_at"):
                observed = datetime.fromisoformat(row["phase_observed_at"])
                local_finish = playback + timedelta(seconds=row["phase_expected_seconds"])
                if local_finish <= observed:
                    local_finish = observed + timedelta(minutes=30)
                # Use the eight-thread readback and public playback timings,
                # with an hour of provisional upload time for the ordinary route.
                remaining_delivery = 3600 + 15_027 + PUBLIC_PLAYBACK_AND_PUBLICATION_SECONDS
                landing = local_finish + timedelta(seconds=remaining_delivery)
                row.update(eta=landing.isoformat(),
                           eta_basis="Estimated from the local playback start and comparable delivery timings")
        else:
            label = "Local archive verification" if progress else "Archive delivery"
            if retained_recovery:
                label = "Retained archive revalidation"
            row = verification_lane(epoch, label, replay_end, *(progress or (None, None, 0)),
                                    launch, datetime.now(UTC), eta)
            if retained_recovery:
                observed = datetime.fromisoformat(row["phase_observed_at"])
                age = row.get("phase_age_seconds", 0)
                if progress and age > 0 and progress[0] > 0 and progress[2] > 0:
                    done, total, _ = progress
                    remaining = age * (total - done) // done + 120
                    basis = "Estimated from the local revalidation cursor, plus two minutes for readiness"
                else:
                    remaining = max(120, 1500 - age)
                    basis = "Planning estimate for local revalidation and readiness after retained playback"
                row.update(eta=(observed + timedelta(seconds=remaining)).isoformat(), eta_basis=basis)
            elif progress and (age := row.get("phase_age_seconds", 0)) > 0:
                done, total, delta = progress
                if done > 0 and delta > 0:
                    remaining = age * (total - done) // done + 8 * 3600
                    observed = datetime.fromisoformat(row["phase_observed_at"])
                    row.update(eta=(observed + timedelta(seconds=remaining)).isoformat(),
                               eta_basis="Estimated from the local archive cursor and elapsed run time, plus eight hours for remaining verification and delivery")
        row["epoch_progress"] = {"replay": {"completed": 1, "total": 1}}
        return row if live_owner(launch) is not None else None
    current_at, current = marks[-1]
    done, total = current["hashed_bytes"], current["total_bytes"]
    if not 0 <= done <= total or total <= 0:
        return None
    now = datetime.now(UTC)
    fresh = 0 <= now.timestamp() - stamp.st_mtime <= 300
    previous = marks[-2][1] if len(marks) >= 2 else current
    delta = done - previous["hashed_bytes"] if fresh and previous["total_bytes"] == total else 0
    if current["event"] == "r2-readback-verified" and current.get("whole_file_sha256_verified") is True and done == total:
        # The same invocation also ran local playback before readback.
        start = playback_started(epoch, lines[current_at + 1:])
        row = playback_lane(epoch, "Public playback", replay_end, done, total,
                            launch, process, start, None if start and start <= now else eta)
    else:
        row = verification_lane(epoch, "R2 readback", replay_end, done, total, delta, launch, now, eta)
    row["epoch_progress"] = {"replay": {"completed": 1, "total": 1}}
    if delta > 0 and eta is None and row["work"] == "R2 readback":
        elapsed = current["elapsed_millis"] - previous["elapsed_millis"]
        if elapsed > 0:
            row["estimated_remaining_seconds"] = max(3600, (total - done) * elapsed // (1000 * delta) + 3600)
    return row if live_owner(launch) is not None else None


def upload_progress(marks, sample, modified_at):
    current = marks[-1]
    done, total = current.get("acknowledged_bytes"), current.get("total_bytes")
    if type(done) is not int or type(total) is not int or not 0 <= done <= total or total <= 0:
        return None
    previous = marks[-2] if len(marks) >= 2 else current
    delta = 0
    if (previous.get("total_bytes") == total and 0 <= sample.timestamp() - modified_at <= 300
            and type(previous.get("acknowledged_bytes")) is int
            and 0 <= previous["acknowledged_bytes"] <= done):
        delta = done - previous["acknowledged_bytes"]
    return done, total, delta


def live_271_delivery(eta):
    path = DELIVERY_271_STATE / "pipeline-claim.json"
    if not path.is_file():
        return None
    facts = path.lstat()
    if facts.st_uid != 0 or facts.st_mode & 0o222 or path.resolve() != path:
        return None
    claim = read(path)
    if (claim["epoch"], claim["unit"], claim["phase"]) != (271, DELIVERY_271_UNIT, "upload-readback"):
        return None
    booking_ref, launch_ref = claim["evidence"]
    if (Path(booking_ref["path"]) != path.with_name("booking.json")
            or Path(launch_ref["path"]) != path.with_name("launch.json")):
        return None
    launch = bound(launch_ref)
    if (launch["schema"] != "foundation-epoch271-current-reader-delivery-launch-v1"
            or launch["booking"] != booking_ref or launch["owner"]["Id"] != DELIVERY_271_UNIT):
        return None
    return live_readback(claim | {"expected_invocation_id": claim["invocation_id"], "live": True}, eta)


def projected_271_extraction_landing(process, scope, observed, done, total):
    if type(done) is not int or type(total) is not int or not 0 < done <= total or done * 100 < total:
        return None
    directory = Path(scope["output_path"]).parent
    for descriptor in (process / "fd").iterdir():
        try:
            target = descriptor.readlink()
        except FileNotFoundError:
            continue
        if target.parent == directory and target.name.startswith(".tmp"):
            break
    else:
        return None
    with (EXTRACTION_271_STATE / "result.json").open("rb") as stream:
        matches = re.findall(
            rb"^operation=segment_source_validation epoch=271 phase=source_validation_completed timestamp_unix_millis=(\d+) ",
            stream.read(16 << 10), re.MULTILINE,
        )
    if len(matches) != 1:
        return None
    validated = datetime.fromtimestamp(int(matches[0]) / 1000, UTC)
    elapsed = (observed - validated).total_seconds()
    if elapsed <= 0:
        return None
    remaining = round(elapsed * (total - done) / done) + 8 * 3600
    return observed + timedelta(seconds=remaining)


def extraction_candidate_cursor(process, output_path):
    directory = Path(output_path).parent
    candidates = []
    for descriptor in (process / "fd").iterdir():
        try:
            target = descriptor.readlink()
            if target.parent != directory or not target.name.startswith(".tmp"):
                continue
            opened = descriptor.stat()
            info = (process / "fdinfo" / descriptor.name).read_text()
            position = int(re.search(r"^pos:\s*(\d+)", info, re.MULTILINE)[1])
            identity = (target, opened.st_dev, opened.st_ino, opened.st_size,
                        opened.st_mtime_ns, opened.st_ctime_ns)
            if 0 <= position <= opened.st_size and descriptor.stat() == opened:
                candidates.append((identity, position))
        except FileNotFoundError:
            continue
    if len(candidates) >= 2 and len({identity for identity, _ in candidates}) == 1:
        return candidates[0][0], max(position for _, position in candidates)
    return None


def extraction_candidate_progress(process, output_path):
    first = extraction_candidate_cursor(process, output_path)
    if first is None or first[0][3] <= 0:
        return None
    current = first
    for _ in range(4):
        time.sleep(1)
        current = extraction_candidate_cursor(process, output_path)
        if current is None or current[0] != first[0]:
            return None
        if current[1] != first[1]:
            break
    done = current[1]
    _, _, _, total, modified_ns, _ = current[0]
    return done, total, max(0, done - first[1]), modified_ns


def projected_candidate_reread_landing(observed, done, total, modified_ns):
    since_write = observed.timestamp() - modified_ns / 1_000_000_000
    if since_write > 0 and done > 0 and done * 100 >= total:
        remaining = round(since_write * (total - done) / done)
        basis = "Estimated from the candidate read cursor and time since its last write"
    else:
        remaining = 3 * 3600
        basis = "Planning estimate for candidate verification"
    return observed + timedelta(seconds=remaining, hours=8), basis + ", plus eight hours for remaining checks and delivery"


def live_271_extraction():
    path = EXTRACTION_271_STATE / "launch.json"
    if not path.is_file():
        return None
    info = path.lstat()
    if info.st_uid != 0 or info.st_mode & 0o222 or path.resolve() != path:
        return None
    launch = read(path)
    if (launch.get("schema") != "foundation-epoch271-extraction-launch-v1"
            or launch.get("publication_authorized") is not False
            or launch["owner"]["Id"] != EXTRACTION_271_UNIT
            or not (process := live_owner(launch))):
        return None
    roster = bound(launch["roster"])
    scope = roster["epoch271_extraction_quote"]
    if (scope["unit"] != EXTRACTION_271_UNIT or not roster["capacity"]["fits"]
            or scope["publication_authorized"] is not False
            or not Path(scope["extractor"]["path"]).samefile(process / "exe")):
        return None
    command = b"\0".join(os.fsencode(arg) for arg in scope["argv"]) + b"\0"
    if (process / "cmdline").read_bytes() != command:
        return None

    start_ticks = process_cpu_ticks(process)
    cursor = archive_cursor_progress(process, scope["archive"]["identity"])
    if cursor is None:
        time.sleep(1)
    done, total, advance = cursor or (None, None, 0)
    candidate = extraction_candidate_progress(process, scope["output_path"]) if not advance else None
    cpu_delta = max(0, process_cpu_ticks(process) - start_ticks)
    observed = datetime.now(UTC)
    if live_owner(launch) != process or (process / "cmdline").read_bytes() != command:
        return None
    if candidate:
        done, total, advance, modified_ns = candidate
        landing, basis = projected_candidate_reread_landing(observed, done, total, modified_ns)
        row = verification_lane(271, "Local archive verification", scope["last_slot"],
                                done, total, advance or cpu_delta, launch, observed, landing.isoformat())
        row.update(epoch_progress={"replay": {"completed": 1, "total": 1}}, eta_basis=basis)
        if advance:
            row["attention"] = f"Candidate reread advanced {advance:,} bytes."
        elif cpu_delta:
            seconds = cpu_delta / os.sysconf("SC_CLK_TCK")
            row["attention"] = f"Candidate verifier used {seconds:.2f} CPU seconds between checks."
        return row
    landing = projected_271_extraction_landing(process, scope, observed, done, total)
    row = verification_lane(271, "Archive extraction", scope["last_slot"], done, total,
                            advance or cpu_delta, launch, observed, None)
    row["epoch_progress"] = {"replay": {"completed": 1, "total": 1}}
    if landing:
        row.update(eta=landing.isoformat(), eta_basis="Extrapolated from the current prefix pass, plus eight hours for verification and delivery")
    if advance:
        row["attention"] = f"Sealed input read cursor advanced {advance:,} bytes."
    elif cpu_delta:
        seconds = cpu_delta / os.sysconf("SC_CLK_TCK")
        row["attention"] = f"The extractor used {seconds:.2f} CPU seconds between checks."
    return row


def overlap_cursor(process, archives):
    for entry in (process / "fd").iterdir():
        try:
            opened = entry.stat()
            preceding = 0
            for archive in archives:
                ident = archive["identity"]
                if (opened.st_dev, opened.st_ino, opened.st_size, opened.st_mtime_ns, opened.st_ctime_ns) == (
                        ident["device"], ident["inode"], ident["bytes"], ident["mtime_ns"], ident["ctime_ns"]):
                    info = (process / "fdinfo" / entry.name).read_text()
                    position = int(re.search(r"^pos:\s*(\d+)", info, re.MULTILINE)[1])
                    if 0 <= position <= opened.st_size and entry.stat() == opened:
                        return preceding + position
                preceding += ident["bytes"]
        except FileNotFoundError:
            continue
    return None


def live_overlap(eta, replay_owner=None):
    for path in sorted(PUBLISHER_STATE.parent.glob("horizon266-window-*-overlap-production-v1/launch.json"), reverse=True):
        launch = read(path)
        if launch.get("schema") != "foundation-epoch266-extension-overlap-launch-v1" or not (process := live_owner(launch)):
            continue
        quote = bound(launch["roster"])["epoch266_extension_overlap_quote"]
        if quote["unit"] != launch["owner"]["Id"]:
            continue
        drain = bound(quote["current_drain"])
        if (drain["state"] != "local-segment-committed" or drain["guard_drained"] is not True
                or (replay_owner is not None and (drain["unit"], drain["invocation_id"]) !=
                    (replay_owner["Id"], replay_owner["InvocationID"]))):
            continue
        archives = (quote["current_archive"], quote["previous_archive"])
        try:
            progress = direct_overlap_progress(launch, process, quote["argv"], archives, sequential=True)
        except FileNotFoundError:
            progress = None
        if progress is None:
            continue
        done, total, advance, cpu_delta = progress
        slot = bound(drain["native_terminal"])["last_slot"]
        row = verification_lane(266, "Archive overlap verification", slot, done, total,
                                advance or cpu_delta, launch, datetime.now(UTC), eta)
        row.update(overlap_positions=quote["slot_count"], phase_started_at=row.get("started_at"))
        if advance:
            row.update(verification_delta_unit="read_bytes", attention=f"Archive read cursors advanced {advance:,} bytes.")
        elif cpu_delta:
            seconds = cpu_delta / os.sysconf("SC_CLK_TCK")
            row.update(verification_delta_unit="cpu_ticks",
                       attention=f"The overlap verifier used {seconds:.2f} CPU seconds. Decoded coverage is estimated.")
        return row
    return None


def pending_overlap_handoff(fleet):
    gate = next((row for row in fleet.get("epochs", []) if row["epoch"] == 266), None)
    if gate is None or gate.get("state") != "blocked-qualification":
        return None
    terminals = [ref for ref in gate.get("gate_evidence", [])
                 if Path(ref["path"]).name == "terminal.json"]
    for path in sorted(PUBLISHER_STATE.parent.glob("horizon266-window-*-overlap-production-v1/completion.json"),
                       reverse=True):
        try:
            completion = read(path)
            launch = bound(completion["launch"])
            result = bound(completion["result"])
            drain_ref = result["current_drain"]
            if (launch["schema"] != "foundation-epoch266-extension-overlap-launch-v1"
                    or completion["invocation_id"] != launch["owner"]["InvocationID"]
                    or result["epoch"] != 266 or drain_ref not in terminals
                    or result["original_epoch_root_still_required"] is not True
                    or result["slot_count"] != completion["compared_slots"]
                    or result["normalized_sha256"] != completion["normalized_sha256"]):
                continue
            drain = bound(drain_ref)
            if drain["state"] != "local-segment-committed" or drain["guard_drained"] is not True:
                continue
            terminal = bound(drain["native_terminal"])["last_slot"]
        except (OSError, ValueError, KeyError):
            continue
        return {"epoch": 266, "state": "Stalled", "work": "Checkpoint handoff", "executing_replay": False, "slot": None,
                "retained_replay_slot": terminal,
                "attention": "Overlap verified. Awaiting workspace and fresh replay admission."}
    return None


def checkpoint_229_verification(eta):
    full_path = VERIFY_229_STATE / "full-poh.json"
    if not full_path.is_file():
        return None
    full_raw = full_path.read_bytes()
    full = json.loads(full_raw)
    first, last = 98_939_267, 98_970_796
    if (full.get("schema"), full.get("epoch"), full.get("positions"), full.get("publication_authorized")) != (
            "foundation-epoch229-fourth-repair-private-full-poh-v1", 229, last - first + 1, False):
        return None
    pending = {"epoch": 229, "work": "Checkpoint overlap verification", "state": "Stalled",
               "slot": last, "executing_replay": False, "eta": eta, "checkpoint_poh_slots": full["positions"],
               "overlap_positions": 23_673, "attention": "Awaiting a live retained-overlap counter",
               "epoch_progress": {"checkpoint_based": True}}
    completion_path = VERIFY_229_STATE / "verification.json"
    if completion_path.is_file():
        completion = read(completion_path)
        if (completion.get("full_poh") == {"path": str(full_path), "sha256": sha(full_raw)}
                and completion.get("overlap_positions") == pending["overlap_positions"]
                and completion.get("publication_authorized") is False):
            pending.update(work="Checkpoint handoff",
                           attention="All 23,673 overlap positions verified. Awaiting the next guarded replay.")
            pending["epoch_progress"]["verification"] = {"completed": full["positions"], "total": 432_000}
            return pending

    def current_owner():
        keys = "Id,InvocationID,MainPID,ActiveState,SubState,ExecStart"
        raw = subprocess.check_output(["/usr/bin/systemctl", "show", VERIFY_229_UNIT, "-p", keys],
                                      text=True, timeout=5)
        return dict(line.split("=", 1) for line in raw.splitlines())

    owner = current_owner()
    invocation = owner["InvocationID"]
    if ((owner["Id"], owner["ActiveState"], owner["SubState"]) != (VERIFY_229_UNIT, "activating", "start")
            or not re.fullmatch(r"[0-9a-f]{32}", invocation) or int(owner["MainPID"]) <= 0):
        return pending
    admission_path = VERIFY_229_STATE / invocation / "admission.json"
    if not admission_path.is_file():
        return pending
    admission = read(admission_path)
    ready = full["ready"]
    if (admission.get("schema") != "foundation-epoch229-fourth-repair-verification-admission-v1"
            or admission.get("invocation_id") != invocation or admission.get("stage") != "overlap"
            or admission.get("ready") != ready or admission.get("publication_authorized") is not False):
        return pending
    argv = [admission["reader"]["path"], "compare-229-98970796-fourth-repair-overlap",
            ready["terminal"]["sha256"], ready["boundary"]["sha256"]]
    command = b"\0".join(map(os.fsencode, argv)) + b"\0"
    prior = bound(VERIFY_229_PRIOR)
    archives = []
    for archive in (ready["archive"], prior["archive"]):
        path = Path(archive["path"])
        info = path.lstat()
        if path.resolve() != path or not path.is_file() or info.st_uid != 0 or info.st_mode & 0o222:
            return pending
        archives.append({"identity": {"device": info.st_dev, "inode": info.st_ino, "bytes": info.st_size,
                                      "mtime_ns": info.st_mtime_ns, "ctime_ns": info.st_ctime_ns}})
    if tuple(archives[0]["identity"][key] for key in ("device", "inode", "bytes", "ctime_ns")) != tuple(
            ready[key] for key in ("archive_device", "archive_inode", "archive_bytes", "archive_ctime_ns")):
        return pending
    process = Path("/proc") / owner["MainPID"]

    def child_sample():
        sample = {}
        for pid in (process / "task" / process.name / "children").read_text().split():
            child = process.parent / pid
            try:
                fields = (child / "stat").read_text().rsplit(")", 1)[1].split()
                if (fields[1] == process.name and (child / "cmdline").read_bytes() == command
                        and Path(argv[0]).samefile(child / "exe")):
                    cursors = tuple(overlap_cursor(child, (archive,)) for archive in archives)
                    sample[(pid, fields[19])] = cursors, int(fields[11]) + int(fields[12])
            except FileNotFoundError:
                continue
        return sample

    started = run_start(owner)
    total = sum(archive["identity"]["bytes"] for archive in archives)
    if started is not None:
        pending.update(started_at=started.isoformat(), phase_started_at=started.isoformat(),
                       phase_expected_seconds=1440, total_bytes=total)
    before = child_sample()
    if not before:
        return pending
    time.sleep(2)
    after = child_sample()
    common = before.keys() & after.keys()
    if len(common) != 1 or current_owner() != owner:
        return pending
    key, = common
    old_cursors, old_cpu = before[key]
    cursors, cpu = after[key]
    done = sum(cursors) if None not in cursors else None
    advanced = sum(max(0, now - old) for old, now in zip(old_cursors, cursors)
                   if old is not None and now is not None)
    cpu_delta = max(0, cpu - old_cpu)
    row = verification_lane(229, pending["work"], last, done, total, advanced or cpu_delta,
                            {"owner": owner}, datetime.now(UTC), eta)
    for name in ("phase_started_at", "phase_expected_seconds", "checkpoint_poh_slots", "overlap_positions", "epoch_progress"):
        if name in pending:
            row[name] = pending[name]
    if advanced:
        row.update(verification_delta_unit="read_bytes", attention=f"Archive read cursors advanced {advanced:,} bytes.")
    elif cpu_delta:
        seconds = cpu_delta / os.sysconf("SC_CLK_TCK")
        row.update(verification_delta_unit="cpu_ticks",
                   attention=f"The overlap verifier used {seconds:.2f} CPU seconds. Coverage is estimated.")
    return row


def retained_229_full_poh(pending, terminal, archive):
    started_path = VERIFY_229_RETAINED_STATE / "full-poh-started.json"
    if not started_path.is_file():
        return pending
    started = read(started_path)
    invocation = started["invocation_id"]
    if not re.fullmatch(r"[0-9a-f]{32}", invocation):
        return pending
    attempt = VERIFY_229_RETAINED_STATE / invocation
    if started["admission"]["path"] != str(attempt / "admission.json"):
        return pending
    admission = bound(started["admission"])
    if (admission.get("schema") != "foundation-epoch229-98971814-repair-private-full-poh-admission-v1"
            or admission.get("stage") != "full-poh" or admission.get("invocation_id") != invocation
            or admission.get("publication_authorized") is not False
            or admission["ready"]["terminal"] != terminal
            or admission["ready"]["archive"] != archive or started["archive"] != archive):
        return pending

    def current_owner():
        keys = "Id,InvocationID,MainPID,ActiveState,SubState,ExecStart"
        raw = subprocess.check_output(["/usr/bin/systemctl", "show", VERIFY_229_RETAINED_FULL_UNIT, "-p", keys],
                                      text=True, timeout=5)
        return dict(line.split("=", 1) for line in raw.splitlines())

    owner = current_owner()
    if (owner["Id"], owner["InvocationID"], owner["ActiveState"], owner["SubState"]) != (
            VERIFY_229_RETAINED_FULL_UNIT, invocation, "activating", "start") or int(owner["MainPID"]) <= 0:
        return pending | {"attention": "Full PoH invocation exited without a completion receipt. Check the private log."}
    pending = pending | {"attention": "Awaiting two fresh full PoH slot counters"}
    if observed_start := run_start(owner):
        pending.update(phase_started_at=observed_start.isoformat(), phase_expected_seconds=900)
    log = attempt / "full-poh.log"
    try:
        with log.open("rb") as stream:
            header = stream.read(4096)

            def counter():
                stream.seek(max(0, os.fstat(stream.fileno()).st_size - 8192))
                lines = stream.read().splitlines()
                return local_poh_progress(229, header, lines, VERIFY_229_RETAINED_BOUNDS)

            before = counter()
            if before is None:
                return pending
            time.sleep(2)
            after = counter()
            if after is None or not os.path.samestat(os.fstat(stream.fileno()), log.stat()):
                return pending
    except FileNotFoundError:
        return pending
    if current_owner() != owner:
        return pending
    done, total, _ = after
    delta = max(0, done - before[0])
    row = verification_lane(229, pending["work"], pending["slot"], None, None, delta,
                            {"owner": owner}, datetime.now(UTC), pending["eta"])
    row.pop("completed_bytes")
    row.pop("total_bytes")
    row.update(completed_slots=done, total_slots=total, verification_delta_unit="slots")
    return pending | row | {"attention": f"Full PoH advanced {delta:,} slots." if delta else pending["attention"]}


def retained_229_overlap(pending, terminal, full_ref, full):
    state = VERIFY_229_RETAINED_OVERLAP
    launch_path = state / "launch.json"
    if not launch_path.is_file():
        return pending
    raw = launch_path.read_bytes()
    launch = json.loads(raw)
    if (launch.get("schema") != "foundation-epoch229-98971814-repair-overlap-launch-v1"
            or launch.get("publication_authorized") is not False
            or launch["owner"]["Id"] != VERIFY_229_RETAINED_OVERLAP_UNIT):
        return pending
    admission = bound(launch["admission"])
    if (admission.get("schema") != "foundation-epoch229-98971814-repair-overlap-admission-v1"
            or admission.get("publication_authorized") is not False
            or admission.get("unit") != VERIFY_229_RETAINED_OVERLAP_UNIT
            or admission.get("terminal") != terminal or admission.get("full_poh") != full_ref):
        return pending
    completed = state / "completion.json"
    if completed.is_file():
        receipt = read(completed)
        if (receipt.get("schema") == "foundation-epoch229-98971814-repair-private-full-and-overlap-v1"
                and receipt.get("launch") == {"path": str(launch_path), "sha256": sha(raw)}
                and receipt.get("verifier_invocation") == launch["owner"]["InvocationID"]
                and receipt.get("positions") == full["positions"]
                and receipt.get("overlap_positions") == pending["overlap_positions"]
                and receipt.get("full_poh") == full_ref and receipt.get("terminal") == terminal
                and receipt.get("publication_authorized") is False and receipt.get("pid1_success_cursor")):
            return pending | {"work": "Checkpoint handoff",
                              "attention": "Verified 31,530 overlap positions. Awaiting the next guarded replay."}
        return pending
    process = live_owner(launch)
    if not process:
        return pending | {"attention": "Awaiting the overlap verifier exit and completion receipt"}
    pending = pending | {"attention": "Awaiting a fresh overlap verifier counter"}
    if started := run_start(launch["owner"]):
        pending.update(phase_started_at=started.isoformat(), phase_expected_seconds=1800)
    archives = []
    for ready in (full["ready"], bound(VERIFY_229_RETAINED_PRIOR)["ready"]):
        archive = Path(ready["archive"]["path"])
        info = archive.lstat()
        if (archive.resolve() != archive or not archive.is_file() or info.st_uid != 0 or info.st_mode & 0o222
                or (info.st_dev, info.st_ino, info.st_size, info.st_ctime_ns) != (
                    ready["archive_device"], ready["archive_inode"], ready["archive_bytes"], ready["archive_ctime_ns"])):
            return pending
        archives.append({"identity": {"device": info.st_dev, "inode": info.st_ino, "bytes": info.st_size,
                                      "mtime_ns": info.st_mtime_ns, "ctime_ns": info.st_ctime_ns}})
    argv = [admission["binary"]["path"], "compare-229-98971814-retained-overlap", terminal["sha256"]]
    if (progress := direct_overlap_progress(launch, process, argv, archives)) is None:
        return pending
    done, total, advance, cpu_delta = progress
    row = verification_lane(229, pending["work"], pending["slot"], done, total, advance or cpu_delta,
                            launch, datetime.now(UTC), pending["eta"])
    if advance:
        row.update(verification_delta_unit="read_bytes", attention=f"Archive read cursors advanced {advance:,} bytes.")
    elif cpu_delta:
        seconds = cpu_delta / os.sysconf("SC_CLK_TCK")
        row.update(verification_delta_unit="cpu_ticks",
                   attention=f"The overlap verifier used {seconds:.2f} CPU seconds. Coverage is estimated.")
    return pending | row


def checkpoint_229_retained_verification(eta, replay_owner=None):
    path = VERIFY_229_RETAINED_TERMINAL
    if not path.is_file():
        return None
    raw = path.read_bytes()
    closed = json.loads(raw)
    if (closed.get("schema") != "foundation-epoch229-hourly-demotion-terminal-v1"
            or closed.get("epoch") != 229 or closed.get("publication_authorized") is not False
            or closed.get("invocation_id") != VERIFY_229_RETAINED_INVOCATION
            or replay_owner is not None and replay_owner["InvocationID"] != closed["invocation_id"]):
        return None
    if (closed.get("exit_status") != 0 or closed.get("guard_drained") is not True
            or closed.get("terminal_checkpoint_verified") is not True or closed.get("protective_stop") is not None):
        repair_path = PUBLISHER_STATE / "repair-estimates.json"
        repair = read(repair_path).get("229") if repair_path.is_file() else None
        if repair and repair["terminal"] == {"path": str(path), "sha256": sha(raw)}:
            return estimated_repair_lane(229, datetime.now(UTC), repair)
        return {"epoch": 229, "work": "Replay repair", "state": "Stalled", "executing_replay": False,
                "attention": "The retained replay has no clean, guarded checkpoint. Check its terminal receipt."}

    first, last = VERIFY_229_RETAINED_BOUNDS
    terminal = {"path": str(path), "sha256": sha(raw)}
    pending = {"epoch": 229, "work": "Checkpoint PoH verification", "state": "Stalled", "eta": eta,
               "slot": last, "total_slots": last - first + 1, "executing_replay": False,
               "attention": "Awaiting full PoH verification admission",
               "epoch_progress": {"checkpoint_based": True}}
    full_path = VERIFY_229_RETAINED_STATE / "full-poh.json"
    try:
        if not full_path.is_file():
            return retained_229_full_poh(pending, terminal, closed["private_output"])
        full_raw = full_path.read_bytes()
        full = json.loads(full_raw)
        if (full.get("schema") != "foundation-epoch229-98971814-repair-private-full-poh-v1"
                or full.get("epoch") != 229 or full.get("positions") != pending["total_slots"]
                or full.get("publication_authorized") is not False
                or full["ready"]["terminal"] != terminal or full["ready"]["archive"] != closed["private_output"]
                or full["ready"]["replay_invocation"] != closed["invocation_id"]):
            return pending | {"attention": "The full PoH receipt does not bind the retained replay."}
        full_ref = {"path": str(full_path), "sha256": sha(full_raw)}
        pending.update(work="Archive overlap verification", overlap_positions=31_530,
                       checkpoint_poh_slots=full["positions"], attention="Awaiting the guarded overlap admission")
        pending["epoch_progress"]["verification"] = {"completed": full["positions"], "total": 432_000}
        return retained_229_overlap(pending, terminal, full_ref, full)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError):
        return pending | {"attention": "The current verification binding could not be read. Check the phase receipts."}


def direct_overlap_progress(launch, process, argv, archives, *, sequential=False):
    command = b"\0".join(map(os.fsencode, argv)) + b"\0"
    if (process / "cmdline").read_bytes() != command or not Path(argv[0]).samefile(process / "exe"):
        return None
    positions = tuple(overlap_cursor(process, (archive,)) for archive in archives)
    cpu_start = process_cpu_ticks(process)
    time.sleep(2)
    current = tuple(overlap_cursor(process, (archive,)) for archive in archives)
    cpu_delta = max(0, process_cpu_ticks(process) - cpu_start)
    if live_owner(launch) != process or (process / "cmdline").read_bytes() != command:
        return None
    total = sum(archive["identity"]["bytes"] for archive in archives)
    if sequential:
        # The comparator closes each archive before opening the next. Only
        # comparable cursor readings below contribute to measured activity.
        done = overlap_pass_position(archives, current)
    else:
        done = sum(current) if all(value is not None for value in current) else None
    advance = sum(max(0, end - start) for start, end in zip(positions, current)
                  if start is not None and end is not None)
    return done, total, advance, cpu_delta


def overlap_pass_position(archives, positions):
    offset = 0
    done = None
    for archive, position in zip(archives, positions):
        if position is not None:
            done = offset + position
        offset += archive["identity"]["bytes"]
    return done


def checkpoint_231_verification(eta, replay_owner=None):
    retained = True
    if VERIFY_231_THROUGH_TERMINAL.is_file():
        terminal_path, state = VERIFY_231_THROUGH_TERMINAL, VERIFY_231_THROUGH_STATE
        replay_slot, positions, expected_seconds = 99_834_333, 23_496, 1350
        unit = "foundation-231-99834333-private-overlap-v1.service"
    elif VERIFY_231_FOLLOWING_TERMINAL.is_file():
        terminal_path = VERIFY_231_FOLLOWING_TERMINAL
        state = VERIFY_231_FOLLOWING_STATE
        replay_slot, positions, expected_seconds = 99_826_585, 16_101, 1800
        unit = "foundation-231-99826585-private-overlap-v1.service"
    else:
        terminal_path = VERIFY_231_RETRY_TERMINAL if VERIFY_231_RETRY_TERMINAL.is_file() else VERIFY_231_TERMINAL
        state = VERIFY_231_STATE
        replay_slot, positions, expected_seconds = 99_819_190, 8_079, 900
        retained = False
        unit = VERIFY_231_UNIT
    if not terminal_path.is_file():
        return None
    raw = terminal_path.read_bytes()
    terminal = json.loads(raw)
    if (terminal.get("schema") != "foundation-epoch231-hourly-terminal-v1"
            or terminal.get("epoch") != 231 or terminal.get("guard_drained") is not True
            or terminal.get("publication_authorized") is not False):
        return None
    if replay_owner is not None:
        producer = terminal["producer"]
        if (terminal["unit"], terminal["invocation_id"], producer["ExecMainPID"]) != (
                replay_owner["Id"], replay_owner["InvocationID"], replay_owner["MainPID"]):
            return None
    if terminal.get("failure") is not None:
        try:
            repair = read(PUBLISHER_STATE / "repair-estimates.json").get("231")
        except FileNotFoundError:
            repair = None
        if repair and repair["terminal"] == {"path": str(terminal_path), "sha256": sha(raw)}:
            return estimated_repair_lane(231, datetime.now(UTC), repair)
        return {"epoch": 231, "work": "Replay repair", "state": "Stalled", "executing_replay": False,
                "attention": "The guarded replay stopped. Awaiting a qualified recovery plan."}
    if terminal["private_output"]["terminal_checkpoint"]["slot"] != replay_slot:
        return None
    work = "Archive overlap verification"
    pending = {"epoch": 231, "state": "Stalled", "work": work, "executing_replay": False, "slot": replay_slot,
               "attention": "Awaiting the guarded overlap admission", "eta": eta, "overlap_positions": positions}
    schema = f"foundation-epoch231-{replay_slot}-overlap"
    launch_path = state / "launch.json"
    if not launch_path.is_file():
        return pending
    launch = read(launch_path)
    if (launch.get("schema") != f"{schema}-launch-v1"
            or launch.get("publication_authorized") is not False or launch["owner"]["Id"] != unit):
        return pending
    try:
        process = live_owner(launch)
    except FileNotFoundError:
        process = None
    if not process:
        completion_path = state / "completion.json"
        completion = read(completion_path) if completion_path.is_file() else {}
        if (completion.get("schema") == f"{schema}-completion-v1"
                and completion.get("compared_slots") == positions
                and completion.get("invocation_id") == launch["owner"]["InvocationID"]
                and completion.get("launch") == {"path": str(launch_path), "sha256": sha(launch_path.read_bytes())}):
            pending.update(work="Checkpoint handoff", attention="Awaiting the next bootstrap and replay admission")
        else:
            pending["attention"] = "Awaiting the overlap exit and completion receipt"
        return pending
    admission = bound(launch["admission"])
    quote = bound(admission["roster"])
    scope = quote["epoch231_overlap_quote"]
    if (quote["schema"] != f"{schema}-roster-v1"
            or quote["capacity"]["fits"] is not True or scope["unit"] != unit
            or scope["terminal"] != {"path": str(terminal_path), "sha256": sha(raw)}
            or scope["positions"] != positions or scope["publication_authorized"] is not False):
        return pending
    source = bound(scope["source_qualification"])["result"]
    previous_archive = bound(source)["successor_archive"] if retained else source["archive"]
    archives = (previous_archive, terminal["private_output"]["archive"])
    started = run_start(launch["owner"])
    if started is not None:
        pending.update(phase_started_at=started.isoformat(),
                       phase_expected_seconds=expected_seconds)
    try:
        progress = direct_overlap_progress(launch, process, scope["argv"], archives)
    except FileNotFoundError:
        progress = None
    if progress is None:
        return pending
    done, total, advance, cpu_delta = progress
    row = verification_lane(231, work, replay_slot, done, total, advance or cpu_delta,
                            launch, datetime.now(UTC), eta)
    row.update(overlap_positions=scope["positions"], phase_started_at=row.get("started_at"),
               phase_expected_seconds=expected_seconds)
    if advance:
        row.update(verification_delta_unit="read_bytes", attention=f"Archive read cursors advanced {advance:,} bytes.")
    elif cpu_delta:
        seconds = cpu_delta / os.sysconf("SC_CLK_TCK")
        row.update(verification_delta_unit="cpu_ticks",
                   attention=f"The overlap verifier used {seconds:.2f} CPU seconds. Coverage is estimated.")
    return row


def latest_replay_terminal(gate):
    # The cadence can reappend an older terminal during reconciliation.
    references = {(item["path"], item["sha256"]) for item in gate.get("gate_evidence", [])
                  if Path(item["path"]).name == "terminal.json"}
    latest = None
    for path, digest in references:
        reference = {"path": path, "sha256": digest}
        try:
            terminal = bound(reference)
            if terminal.get("epoch") != gate["epoch"] or not terminal.get("pid1"):
                continue
            events = bound_bytes(terminal["pid1"]).splitlines()
        except FileNotFoundError:
            continue
        exit_status = terminal.get("exit_status")
        if type(exit_status) is not int:
            continue
        message_id = ("7ad2d189f7e94e70a38c781354912448" if exit_status == 0
                      else "98e322203f7a4ed290d09fe03c09fe15")
        for event in map(json.loads, events):
            if (event.get("_PID") == "1" and event.get("_UID") == "0"
                    and event.get("INVOCATION_ID") == terminal.get("invocation_id")
                    and event.get("MESSAGE_ID") == message_id):
                timestamp = int(event["__REALTIME_TIMESTAMP"])
                if latest is None or timestamp > latest[0]:
                    latest = timestamp, reference, terminal
    return latest


def estimated_repair_lane(epoch, sample, repair):
    observed = datetime.fromisoformat(repair["observed_at"])
    stalled = repair.get("state") == "Stalled"
    if observed > sample:
        if not stalled or observed > datetime.now(UTC) or "assessment" not in repair:
            return None
        bound(repair["assessment"])
    estimate = repair["estimated_wait_seconds"]
    slot = repair["verified_replay_slot"]
    review = datetime.fromisoformat(repair["review_at"])
    if (type(estimate) is not int or estimate <= 0 or review <= observed
            or type(slot) is not int or not epoch * 432_000 - 1 <= slot < (epoch + 1) * 432_000):
        raise ValueError(f"Invalid repair estimate for epoch {epoch}")
    cutoff = max(sample, observed)
    fresh = cutoff < review
    waiting = stalled or not fresh
    return {"epoch": epoch, "state": "Stalled" if waiting else "Repairing",
            "work": "Replay repair", "executing_replay": False, "slot": None,
            "retained_replay_slot": slot, "phase_observed_at": observed.isoformat(),
            "estimated_wait_seconds": max(0, estimate - int((cutoff - observed).total_seconds())) if fresh else None,
            "attention": repair["blocker"] if waiting else repair["attention"]}


def repair_rows(fleet, sample, active_epochs):
    """Project operator-owned repair work tied to the accepted failed invocation."""
    try:
        records = read(PUBLISHER_STATE / "repair-estimates.json")
    except FileNotFoundError:
        return []
    repairs = []
    for gate in fleet["epochs"]:
        epoch = gate["epoch"]
        if epoch in active_epochs or gate["state"] != "failed-needs-repair":
            continue
        repair = records.get(str(epoch))
        if repair is None:
            continue
        latest = latest_replay_terminal(gate)
        if latest is None or repair["terminal"] != latest[1] or latest[2]["exit_status"] == 0:
            continue
        if lane := estimated_repair_lane(epoch, sample, repair):
            repairs.append(lane)
    return repairs


def checkpoint_296_handoff(sample, eta, state_root=Path("/var/lib/jetstreamer")):
    candidates = []
    for state in state_root.glob("horizon296-codec-window-*-v1"):
        match = re.fullmatch(r"horizon296-codec-window-(\d+)-v1", state.name)
        if match:
            candidates.append((int(match[1]), state))
    for slot, state in sorted(candidates, reverse=True):
        try:
            receipt = state / "verification-run-v1/completion.json"
            finished = read(receipt)
            if (finished["schema"] != "foundation-epoch296-adjacent-private-verification-completion-v1"
                    or finished["verified"] is not True or finished["publication_authorized"] is not False
                    or datetime.fromisoformat(finished["completed_at"]) > sample
                    or finished["terminal"]["path"] != str(state / "terminal.json")):
                continue
            closed = bound(finished["terminal"])
            if (closed["state"] != "checkpoint-verified" or closed["guard_drained"] is not True
                    or closed["epoch"] != 296 or closed["checkpoint"]["slot"] != slot
                    or closed["invocation_id"] != finished["producer_invocation"]):
                continue
            attention = "Checkpoint verified. The next interval needs a qualified bootstrap and guarded admission."
            for next_slot, successor in sorted(candidates):
                update = successor / "preflight.json"
                if next_slot <= slot or not update.is_file() or update.stat().st_mtime > sample.timestamp():
                    continue
                try:
                    preflight = read(update)
                    if (preflight["epoch"] != 296 or preflight["first_slot"] != slot + 1
                            or preflight["last_slot"] != next_slot or preflight["replay_launched"] is not False
                            or preflight["publication_authorized"] is not False
                            or preflight["private_namespace_validated"] is not True
                            or preflight["snapshot_sha256_rechecked"] is not True):
                        continue
                    profile = bound(preflight["profile"])
                except (OSError, KeyError, TypeError, ValueError):
                    continue
                if profile["predecessor_verification"] == {"path": str(receipt), "sha256": sha(receipt.read_bytes())}:
                    attention = f"Bootstrap and preflight verified through slot {next_slot:,}. Guarded admission is pending."
                    break
            return {"epoch": 296, "state": "Stalled", "work": "Checkpoint handoff",
                    "executing_replay": False, "slot": slot, "eta": eta, "attention": attention}
        except (OSError, KeyError, TypeError, ValueError):
            continue
    return None


def lane_rows(fleet, observer, sample, forecasts):
    rows = []
    etas = {row["epoch"]: row["eta"] for row in forecasts
            if row.get("eta") and datetime.fromisoformat(row["eta"]) > sample}
    active_rows = list(fleet["active"])
    try:
        retained_263 = live_retained_263()
    except (OSError, subprocess.SubprocessError, ValueError, KeyError):
        retained_263 = None
    if retained_263 is not None:
        rows.append(retained_263)
    try:
        retained_271 = live_retained_271()
    except (OSError, subprocess.SubprocessError, ValueError, KeyError):
        retained_271 = None
    if retained_271 is not None:
        rows.append(retained_271)
    replay_266 = next((row.get("producer") for row in active_rows if row["epoch"] == 266), None)
    try:
        overlap_266 = live_overlap(etas.get(266), replay_266)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError):
        overlap_266 = None
    if overlap_266 is not None:
        rows.append(overlap_266)
    replay_231 = next((row.get("producer") for row in active_rows if row["epoch"] == 231), None)
    try:
        overlap_231 = checkpoint_231_verification(etas.get(231), replay_231)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError):
        overlap_231 = None
    if overlap_231 is not None:
        rows.append(overlap_231)
    if not any(row["epoch"] == 296 for row in active_rows):
        if handoff := checkpoint_296_handoff(sample, etas.get(296)):
            rows.append(handoff)
    replay_229 = next((row["producer"] for row in active_rows if row["epoch"] == 229 and row.get("producer")), None)
    try:
        retained_229 = checkpoint_229_retained_verification(etas.get(229), replay_229)
    except (OSError, ValueError, KeyError):
        retained_229 = None
    if retained_229 is not None:
        rows.append(retained_229)
    if not any(row["epoch"] == 227 for row in active_rows) and (split := split_227_active(fleet, observer)):
        active_rows.append(split)
    for active in active_rows:
        epoch = active["epoch"]
        if epoch == 263 and retained_263 is not None:
            continue
        if epoch == 271 and retained_271 is not None:
            continue
        if epoch == 266 and overlap_266 is not None:
            continue
        if epoch == 231 and overlap_231 is not None:
            continue
        if epoch == 229 and retained_229 is not None:
            continue
        producer = active.get("producer")
        if producer is None:
            try:
                lane = live_readback(active, etas.get(epoch))
            except (OSError, subprocess.SubprocessError, ValueError):
                lane = None
            if lane is not None:
                rows.append(lane)
            continue
        if not FIRST <= epoch <= LAST or producer["ActiveState"] != "active" or producer["SubState"] != "running":
            continue
        measured, advance = sample_work(active, observer, sample)
        started = run_start(producer)
        slot, through = measured.get("slot"), measured.get("terminal_slot")
        bounded = replay_bounds(active, producer, through)
        if bounded:
            through = bounded[1]
        at_endpoint = type(slot) is int and slot == through
        progressing = not at_endpoint and advance is not None and advance > 0
        lane = {"epoch": epoch, "state": "Progressing" if progressing else "Stalled",
                "executing_replay": progressing, "eta": etas.get(epoch),
                "slot_delta": None if at_endpoint else advance, "slot": slot, "through": through}
        if not progressing:
            lane["attention"] = "Awaiting slot evidence" if advance is None else "No slot advance"
        if started and started <= sample:
            elapsed = int((sample - started).total_seconds())
            lane.update(started_at=started.isoformat(),
                        epoch_age_seconds=elapsed, lane_occupied_seconds=elapsed,
                        lane_occupied_partial=True)
        first, last = epoch * 432_000, (epoch + 1) * 432_000 - 1
        argv = producer["ExecStart"]
        if bounded:
            lane.update(work="Interval replay",
                        progress_first=bounded[0], progress_last=through)
        elif (active["phase"] == "replay" and "--root-checkpoint-cohort" in argv.split()
              and (through == last or (through is None
                   and re.search(rf"argv\[\]=\S+ {epoch} \S+", argv)))):
            # The accepted singleton command gives us planning bounds even
            # when the current invocation has not emitted its first slot.
            lane.update(work="Full epoch replay", through=last, progress_first=first, progress_last=last)
            if type(slot) is int and first - 1 <= slot <= last:
                lane["epoch_progress"] = {
                    "replay": {"completed": slot - first + 1, "total": last - first + 1},
                    "verification": {"completed": 0, "total": 1},
                }
        elif scope := re.search(r"--qualification-end-slot=(\d+)\b", argv):
            lane["work"] = "Interval replay"
            bootstrap = re.search(r"--snapshot-archive=\S*/snapshot-(\d+)-", argv)
            if bootstrap and lane["through"] == int(scope[1]):
                lane.update(progress_first=int(bootstrap[1]) + 1, progress_last=int(scope[1]))
            if epoch == 271 and progressing:
                lane["attention"] = "Priority replay through the verification tail"
        else:
            lane["work"] = "Replay"
        if lane["eta"] is None and progressing and (rate := measured.get("slots_per_second")):
            end = max(last, through) if type(through) is int else last
            # At the sampled rate, reserve another ninth of the replay time for verification.
            lane["estimated_remaining_seconds"] = round((max(0, end - slot) + 48_000) / rate)
        if at_endpoint:
            lane.update(work="Replay finalization", attention="Replay endpoint reached. Awaiting verification evidence.")
        rows.append(lane)
    if not any(lane["epoch"] == 227 for lane in rows):
        try:
            eta = etas.get(227)
            lane = live_checkpoint_227_verification(eta) or pending_checkpoint_227_handoff(fleet, eta)
        except (OSError, subprocess.SubprocessError, ValueError):
            lane = None
        if lane is not None:
            rows.append(lane)
    if not any(lane["epoch"] == 229 for lane in rows):
        try:
            lane = checkpoint_229_verification(etas.get(229))
        except (OSError, subprocess.SubprocessError, ValueError, KeyError):
            lane = None
        if lane is not None:
            rows.append(lane)
    if not any(lane["epoch"] == 271 for lane in rows):
        try:
            lane = live_271_delivery(etas.get(271)) or live_271_extraction()
        except (OSError, subprocess.SubprocessError, ValueError, KeyError):
            lane = None
        if lane is not None:
            rows.append(lane)
    tracked = {row["epoch"] for row in rows + active_rows}
    if 266 not in tracked and (handoff := pending_overlap_handoff(fleet)):
        rows.append(handoff)
    rows.extend(repair_rows(fleet, sample, tracked))
    return rows


def lane_target(fleet):
    current = fleet
    seen = set()
    while current["memory_target"]["valid"] is False:
        reference = current["previous_fleet"]
        if reference["sha256"] in seen:
            raise ValueError("Cycle in accepted fleet history")
        seen.add(reference["sha256"])
        previous = bound(reference)
        if ((previous["first_epoch"], previous["last_epoch"]) != (FIRST, LAST)
                or datetime.fromisoformat(previous["sampled_at_utc"])
                >= datetime.fromisoformat(current["sampled_at_utc"])):
            raise ValueError("Previous fleet is outside the accepted Foundation history")
        current = previous
    projection = {"expected_lanes": current["memory_target"]["desired_production_lanes"]}
    if current is not fleet:
        projection.update(
            lane_target_sampled_at=current["sampled_at_utc"],
            lane_target_gate=fleet["memory_target"]["limiting_gate"],
        )
    return projection


def project(fleet, observer, inventory, listing, receipts, inventory_at):
    sample = datetime.fromisoformat(fleet["sampled_at_utc"])
    pairs = landing_rows(inventory, listing, inventory_at)
    forecasts = eta_rows(fleet, sample, receipts)
    lanes = lane_rows(fleet, observer, sample, forecasts)
    fs = Path(observer["filesystem"]["path"])
    if fs.stat().st_dev != WORKSPACE.stat().st_dev:
        raise ValueError("The cadence filesystem differs from Foundation replay storage")
    stats = os.statvfs(fs)
    projection = {
        "host": "Foundation", "first_epoch": FIRST, "last_epoch": LAST, "sampled_at": sample.isoformat(),
        **lane_target(fleet),
        "epochs_per_day": sum(datetime.fromisoformat(row["landed_at"]) > sample - timedelta(days=30)
                              for row in pairs) / 30,
        "r2_pairs": pairs, "forecast_epochs": forecasts, "lanes": lanes,
        "disk": {"used": (stats.f_blocks - stats.f_bfree) * stats.f_frsize,
                 "available": stats.f_bavail * stats.f_frsize,
                 "reserved": (stats.f_bfree - stats.f_bavail) * stats.f_frsize},
    }
    if any(datetime.fromisoformat(row["landed_at"]) > sample for row in pairs):
        projection["inventory_accepted_at"] = inventory_at.isoformat()
    return projection


def gent(action, extra=()):
    command = ["/usr/sbin/runuser", "-u", "ubuntu", "--", GENT, "--json",
               "dashboard", action, BOARD, "--grant", str(GRANT), *extra]
    env = {key: value for key, value in os.environ.items() if not key.startswith(("HORIZON_", "AWS_"))}
    return json.loads(subprocess.check_output(command, env=env, timeout=30))


def update(document, revision):
    owner = GRANT.stat()
    with NamedTemporaryFile(dir=PUBLISHER_RUNTIME, suffix=".html") as temporary:
        temporary.write(document)
        temporary.flush()
        os.fchmod(temporary.fileno(), 0o400)
        os.fchown(temporary.fileno(), owner.st_uid, owner.st_gid)
        return gent("update", ("--expected-revision", str(revision),
                               "--html-file", temporary.name))


def validate_board(result):
    if (result["agent"] != BOARD or result["title"] != TITLE or
            sha(result["html"].encode("utf-8")) != result["sha256"]):
        raise ValueError("Gent returned a different board or inconsistent HTML digest")
    return result


def publish(document, fleet_sha):
    current = validate_board(gent("get"))
    for _ in range(2):
        if current["html"].encode("utf-8") == document:
            return current
        if accepted_sample()[0]["fleet"]["sha256"] != fleet_sha:
            raise ValueError("A newer accepted sample superseded this dashboard render")
        revision = current["revision"]
        try:
            changed = update(document, revision)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            changed = None
        current = validate_board(gent("get"))
        if changed and current["revision"] == changed["revision"]:
            if changed["revision"] <= revision or changed["sha256"] != sha(document):
                raise ValueError("The Gent update receipt has an unexpected revision or digest")
    if current["html"].encode("utf-8") != document:
        raise ValueError("The scoped Gent readback does not match this sample")
    return current


def retain_replay_estimates(data, previous):
    """Keep the last recorded slot available to estimates across a worker handoff."""
    first, last = data["first_epoch"], data["last_epoch"]
    if (previous["first_epoch"], previous["last_epoch"]) != (first, last):
        return
    slots = {}
    for row in [*previous["forecast_epochs"], *previous["lanes"]]:
        epoch = row["epoch"]
        slot = row.get("slot")
        if first <= epoch <= last and type(slot) is int and epoch * 432_000 - 1 <= slot < (epoch + 1) * 432_000:
            slots[epoch] = max(slot, slots.get(epoch, slot))
    forecasts = {row["epoch"]: row for row in data["forecast_epochs"]}
    for row in data["lanes"]:
        if type(row.get("retained_replay_slot")) is int:
            slots[row["epoch"]] = row["retained_replay_slot"]
    for epoch in forecasts.keys() | {row["epoch"] for row in data["lanes"]}:
        if epoch in slots:
            forecasts.setdefault(epoch, {"epoch": epoch, "eta": None})["slot"] = slots[epoch]
    data["forecast_epochs"] = sorted(forecasts.values(), key=lambda row: row["epoch"])


def publish_latest(*, refresh_render=False):
    with (PUBLISHER_STATE / "publish.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        completion, fleet, observer, inventory, inventory_at = accepted_sample()
        sample = datetime.fromisoformat(fleet["sampled_at_utc"])
        destination = PUBLISHER_STATE / sample.strftime("%Y%m%dT%H%M%SZ")
        destination.mkdir(exist_ok=True)
        fleet_sha = completion["fleet"]["sha256"]
        saved = destination / "render.json"
        cached = saved.exists()
        inventory_updated = False
        if cached:
            render = read(saved)
            document = (destination / "dashboard.html").read_bytes()
            if render["fleet_sha256"] != fleet_sha or render["html_sha256"] != sha(document):
                raise ValueError("Previously rendered sample no longer matches the accepted fleet")
            data = read(destination / "accepted-dashboard.json")
            inventory_updated = len(data["r2_pairs"]) != inventory["ready_pairs"]
        if not cached or refresh_render or inventory_updated:
            if cached and not inventory_updated:
                if datetime.fromisoformat(data["sampled_at"]) != sample:
                    raise ValueError("Cached projection observation differs from the accepted fleet")
                data["forecast_epochs"] = eta_rows(fleet, sample, completion["statuses"])
                data["lanes"] = lane_rows(fleet, observer, sample, data["forecast_epochs"])
                data.update(lane_target(fleet))
            else:
                data = project(fleet, observer, inventory, list_objects(), completion["statuses"], inventory_at)
            previous = max((path for path in PUBLISHER_STATE.glob("20??????T??????Z")
                            if path.name < destination.name and (path / "receipt.json").is_file()),
                           default=None)
            if previous is not None:
                retain_replay_estimates(data, read(previous / "accepted-dashboard.json"))
            raw = json.dumps(data, indent=2).encode("utf-8")
            document = subprocess.check_output([sys.executable, "-B", str(RENDERER)], input=raw, timeout=15)
            write_atomic(destination / "accepted-dashboard.json", raw)
            write_atomic(destination / "dashboard.html", document)
            render = {"fleet_sha256": fleet_sha, "html_sha256": sha(document)}
            write_atomic(saved, json.dumps(render).encode("utf-8"))
        readback = publish(document, fleet_sha)
        receipt = {"board_id": BOARD, "revision": readback["revision"], "sampled_at": sample.isoformat(),
                   "sha256": readback["sha256"], "byte_length": len(document),
                   "fleet": completion["fleet"], "exact_html_readback": True}
        write_atomic(destination / "receipt.json", json.dumps(receipt, indent=2).encode("utf-8"))
        print(json.dumps(receipt))


def main():
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--listing", type=Path)
    source.add_argument("--publish", action="store_true")
    parser.add_argument("--refresh-render", action="store_true")
    args = parser.parse_args()
    if args.refresh_render and not args.publish:
        parser.error("--refresh-render requires --publish")
    if args.publish:
        publish_latest(refresh_render=args.refresh_render)
        return
    completion, fleet, observer, inventory, inventory_at = accepted_sample()
    listing = read(args.listing) if args.listing else list_objects()
    json.dump(project(fleet, observer, inventory, listing, completion["statuses"], inventory_at), sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
