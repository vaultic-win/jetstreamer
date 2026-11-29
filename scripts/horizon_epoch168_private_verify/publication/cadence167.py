"""Wire the sealed 167 native actor into the existing publication cadence."""

from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess

from evidence import BASE, bound, checked, need, utc
import publication168
import ready_delivery
from publication167_bindings import BINARY_SHA, OPERATOR, REGISTRATION

ROOT = BASE / "epoch167-exact-publication-v1"
UNIT = "horizon-retained-publish-167-20261129-v1.service"
LENGTH = 118_648_483_090
ARCHIVE_SHA = "36794abc2e5d96ea751fee8fc0272ac2facddd0d93b8468bd0ea34c4f8c55460"
RECEIPTS = (ROOT / "publication-receipts", LENGTH, ARCHIVE_SHA)
CLOSURE = ROOT / "admission/CLOSED.json"


def status_tool():
    # A separately built tool owns only exact ready-status removal.
    seal = checked(REGISTRATION["status_tool"])
    exe = Path(REGISTRATION["status_tool"]["path"]).with_name("jetstreamer-r2")
    digest = ready_delivery.selected_tool(seal, exe)
    qualification = checked(REGISTRATION["status_qualification"])
    need(seal["destination"] == str(exe.parent) and qualification["epoch"] == 167
         and qualification["native_binary"]["sha256"] == digest
         and not qualification["status_mutations"] and not qualification["archive_mutations"]
         and not qualification["publication_authorized"], "unqualified epoch 167 ready-status tool")
    return exe, digest


def binary():
    seal = checked(REGISTRATION["operator"])
    member, = (row for row in seal["members"] if row["name"] == OPERATOR.name)
    need(seal["destination"] == str(OPERATOR.parent) and member["mode"] == "0555"
         and bound(OPERATOR)["sha256"] == member["sha256"] == BINARY_SHA,
         "different epoch 167 publication controller")
    return str(OPERATOR)


def ready_fields(directory):
    binary()
    static = checked(REGISTRATION["verified_inputs"])
    acceptance = checked(REGISTRATION["verified_scan"])
    need(static["verified_scan"] == REGISTRATION["verified_scan"] and static["epoch"] == acceptance["epoch"] == 167
         and static["archive_sha256"] == acceptance["archive_sha256"] == ARCHIVE_SHA
         and static["archived_object_bytes"] == acceptance["archive_bytes"] == LENGTH,
         "different epoch 167 verification enrollment")
    status_tool()
    return dict(publication167=REGISTRATION,
                publication167_reader=bound(directory / "publication167.py"),
                publication167_bindings=bound(directory / "publication167_bindings.py"))


def actor_ref(value):
    if value["phase"] == "closed":
        closure = checked(value["closure"])
        need(value["closure"]["path"] == str(CLOSURE)
             and closure["verified_native_ready_pair"] and closure["unit"] == UNIT
             and closure["archive_sha256"] == ARCHIVE_SHA, "different epoch 167 closure")
        return closure["actor"], closure["event"]
    return value.get("actor"), value.get("event")


def startup_time(binding):
    path = Path(binding["path"])
    timestamp = path.name.removeprefix("ACTOR-").removesuffix(".json")
    need(path.parent == ROOT / "admission" and path.name == f"ACTOR-{timestamp}.json"
         and len(timestamp) == 19 and timestamp.isascii() and timestamp.isdecimal(),
         "foreign epoch 167 actor receipt path")
    return int(timestamp)


def sample(now):
    raw = subprocess.check_output([binary(), "inspect-owner"], text=True, timeout=30)
    result = json.loads(raw)
    need(result["operator"] == REGISTRATION["operator"] and result["epoch"] == 167 and result["unit"] == UNIT,
         "foreign epoch 167 publication census")
    owner = result["owner"]
    ref, terminal = actor_ref(owner)
    if ref is None or startup_time(ref) > round(now.timestamp() * 1e9):
        return None
    actor = checked(ref)
    attempt = checked(actor["attempt"])
    need(actor["unit"] == attempt["unit"] == UNIT and attempt["operator"] == REGISTRATION["operator"]
         and actor["attempt"] == owner.get("attempt", actor["attempt"])
         and attempt["workspace_sha256"] == REGISTRATION["verified_inputs"]["sha256"]
         and attempt["private_reconciliation_sha256"] == REGISTRATION["verified_scan"]["sha256"]
         and actor["boot"] == attempt["boot"] and type(actor["pid"]) is int and actor["pid"] > 1
         and actor["native"]["InvocationID"] == actor["invocation"]
         and actor["native"]["MainPID"] == str(actor["pid"]),
         "different epoch 167 native actor")
    if terminal:
        need(terminal["invocation"] == actor["invocation"] and terminal["boot"] == actor["boot"],
             "different epoch 167 PID 1 terminal")
    return dict(actor=ref, invocation=actor["invocation"], phase=owner["phase"], terminal=terminal)


def publishers(sample, inherited):
    need(167 not in inherited, "overlapping epoch 167 publication enrollment")
    return inherited | {167: (UNIT, sample["invocation"])} if sample else inherited


def matching_actor(actor, started, row):
    return (row.get("_SYSTEMD_UNIT") == UNIT and row.get("_SYSTEMD_INVOCATION_ID") == actor["invocation"]
            and row.get("_BOOT_ID") == actor["boot"] and row.get("_PID") == str(actor["pid"])
            and row.get("_UID") == "0" and int(row["__REALTIME_TIMESTAMP"]) >= started // 1000)


def journal(actor, expression, until=None):
    command = ["/usr/bin/journalctl", "-q", "--no-pager", "-o", "json", f"--grep={expression}",
               f"_SYSTEMD_UNIT={UNIT}", f'_SYSTEMD_INVOCATION_ID={actor["invocation"]}',
               f'_BOOT_ID={actor["boot"]}', "_UID=0", f'_PID={actor["pid"]}']
    if until is not None:
        command.append(f"--until=@{until.timestamp():.6f}")
    out = subprocess.run(command, capture_output=True, text=True, timeout=15)
    need(out.returncode == 0 or out.returncode == 1 and not out.stdout and not out.stderr,
         "cannot read the epoch 167 native transfer journal")
    return [json.loads(line) for line in out.stdout.splitlines()]


def staged(c, identity):
    publisher = c.publication167
    etag, length = identity
    entry, = (row for row in c.fleet["epochs"] if row["epoch"] == 167)
    need(publisher and length == LENGTH and entry["current_status"]["jet_size_bytes"] == length,
         "epoch 167 staged object lacks its declared publisher")
    known = c.staged_deliveries.get(167)
    if known:
        need((known["etag"], known["size_bytes"]) == identity, "epoch 167 staged object identity changed")
        return known
    actor = checked(publisher["actor"])
    start = startup_time(publisher["actor"])
    proof = dict(unit=UNIT, invocation_id=publisher["invocation"], etag=etag, size_bytes=length)
    for row in reversed(journal(actor, "r2-readback-start")):
        event = json.loads(row["MESSAGE"])
        if (matching_actor(actor, start, row) and event["event"] == "r2-readback-start"
                and event["key"] == "epoch-167.jet"
                and event["expected_etag"].strip('"') == etag
                and event["expected_sha256"] == ARCHIVE_SHA and event["total_bytes"] == length):
            return dict(proof, cursor=row["__CURSOR"], journal_realtime=row["__REALTIME_TIMESTAMP"],
                        native_readback=event)
    # A retry may require hours of local verification before readback. Use its
    # exact authenticated staged HEAD during that interval and still require
    # fresh full readback and public playback before ready reconciliation.
    attempt = checked(actor["attempt"])
    witness = checked(attempt["inventory"])
    remote, = witness["entries"]
    need(witness["schema"] == "jetstreamer-horizon-r2-inventory-v1"
         and witness["first_epoch"] == witness["last_epoch"] == remote["epoch"] == 167
         and witness["archive_only"] == 1 and witness["ready_pairs"] == witness["anomalies"] == 0
         and remote["state"] == "archive-only" and remote["archive_length"] == length
         and remote["archive_etag"].strip('"') == etag and remote["sidecar_sha256"] is None
         and remote.get("archive_metadata_sha256") in (None, ARCHIVE_SHA),
         "epoch 167 staged object lacks exact admission or native readback evidence")
    return dict(proof, staged_inventory=attempt["inventory"])


def transfer_events(now, publisher):
    actor = checked(publisher["actor"])
    started = startup_time(publisher["actor"])
    rows = []
    for row in journal(actor, "r2-(upload|readback)-(start|progress|committed|verified)", now):
        event = json.loads(row["MESSAGE"])
        need(matching_actor(actor, started, row) and event["key"] == "epoch-167.jet"
             and event["total_bytes"] == LENGTH, "foreign epoch 167 transfer event")
        rows.append((int(row["__REALTIME_TIMESTAMP"]), row["__CURSOR"], event))
    return rows


def forecast(c, previous, preceding_field):
    publisher = c.publication167
    old = previous["after_status"]
    age = round((c.now - utc(old["sampled_at_utc"])).total_seconds() * 1000)
    need(old["epoch"] == 167 and old["jet_size_bytes"] == LENGTH and age >= 0
         and previous["authenticated_readback"], "different epoch 167 status predecessor")
    origin = startup_time(publisher["actor"])
    born = datetime.fromtimestamp(origin // 1_000_000_000, tz=timezone.utc)
    budgets = checked(publication168.EVENT)["phase_milliseconds"]
    initial = dict(phase_milliseconds=budgets,
                   native_start=dict(actor=publisher["actor"], timestamp_usec=str(origin // 1000)),
                   after_status=dict(sampled_at_utc=born.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                     estimated_remaining_millis=sum(budgets.values())))
    phase, stage, remaining, witness = estimate(
        round(c.now.timestamp() * 1000), transfer_events(c.now, publisher), initial)
    terminal = publisher["terminal"]
    if publisher["phase"] == "failed_drained" and int(terminal["time"]) <= round(c.now.timestamp() * 1e6):
        phase, stage, remaining = "verification", "publisher-failed", 0
        witness = dict(witness, terminal=terminal)
    after = dict(old, sampled_at_utc=c.stamp, phase=phase, estimated_remaining_millis=remaining,
                 elapsed_execution_millis=old["elapsed_execution_millis"] + age)
    extra = dict(publisher_actor=publisher["actor"], publisher_invocation_id=publisher["invocation"],
                 publication_stage=stage, publication_progress=witness, publication_phase=publisher["phase"],
                 measured_forecast=publication168.EVENT, current_repair_owner="/root",
                 producer_invocation_id=None, measured_canonical_progress=False)
    if getattr(c, "failed167", None):
        extra[preceding_field] = c.failed167
    return after, extra


def terminal(c, unit, invocation):
    if unit != UNIT:
        return publication168.terminal(unit, invocation)
    publisher = c.publication167
    need(publisher and invocation == publisher["invocation"], "foreign epoch 167 completion")
    witness = publisher["terminal"]
    if publisher["phase"] not in ("awaiting_verified_receipt", "closed") or (
            witness and int(witness["time"]) > round(c.now.timestamp() * 1e6)):
        return None
    need(witness is not None and witness["id"] == "7ad2d189f7e94e70a38c781354912448",
         "epoch 167 native publisher did not finish cleanly")
    result = json.loads(subprocess.check_output([binary(), "finish"], text=True, timeout=30))
    ref = bound(CLOSURE)
    need(result == ref or result == dict(phase="closed", closure=ref, credit=0),
         "unexpected epoch 167 terminal receipt")
    done = checked(ref)
    need(done["unit"] == UNIT and done["actor"] == publisher["actor"] and done["event"] == witness
         and done["archive_sha256"] == ARCHIVE_SHA and done["verified_native_ready_pair"]
         and done["native_receipt"] == bound(RECEIPTS[0] / "epoch-167.r2.json"),
         "epoch 167 terminal evidence changed")
    return dict(unit=UNIT, invocation_id=invocation, native_closure=ref)


def install(fleet, receipt, publisher):
    entry, = (row for row in fleet["epochs"] if row["epoch"] == 167)
    if entry["inventory_state"] == "ready-pair":
        if "publication_completion" in entry:
            done = checked(entry["publication_completion"])
            entry["epoch167_publication"] = dict(stage="ready", completion=entry["publication_completion"],
                                                 publisher=done["publisher"])
            entry["current_status_scope"] = "Authenticated R2 archive, public playback and readiness sidecar."
        return
    if not publisher or not receipt:
        return
    report = checked(receipt)
    if report.get("publisher_actor") != publisher["actor"]:
        return
    stage = report["publication_stage"]
    entry["epoch167_publication"] = dict(publisher, stage=stage, status=receipt)
    entry.update(current_status_scope="Native archive publication: " + stage + ".",
                 state=report["after_status"]["phase"], current_repair_owner="/root",
                 no_live_producer_claimed=True)
    if stage == "publisher-failed":
        entry.update(state="failed-needs-repair", repair_open=True,
                     next_action="Reconcile the failed publisher invocation and obtain a fresh singleton admission.")
