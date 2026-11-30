"""Publish native replay status for Foundation's registered singleton lanes."""

import datetime as dt
import fcntl
import json
import math
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, "/var/lib/jetstreamer/horizon249-delivery-v214-tools")
from ordinary249.delivery248 import D, V, aws, bound, funds, props, ref

import replay258
import replay260
import replay262
import replay263


LANES = {258: replay258, 260: replay260, 262: replay262, 263: replay263}
CONTROL = V / "horizon-seven-publication-controller-v222"
STATUS = Path("/home/ubuntu/.jetstreamer-private/r2-status-receipts")
INITIAL = V / "horizon-native260262-status-activation-v1"
DELIVERY262 = V / "horizon262-current-reader-delivery-v1"
TIMEOUT226 = V / "horizon226-reader-timeout-status-v1"
CODEC271 = V / "horizon271-v1814-tail-runtime-v3"
BASELINE = {
    "path": str(V / "horizon252-status-delivery-baseline-v1/timing.json"),
    "sha256": "6d5803578f0863c7fc26d25db06b919a1c0f6889c28cbf7dd7650372dced91cd",
}
FIELDS = ["ActiveState", "SubState", "MainPID", "InvocationID", "NRestarts",
          "ExecMainStartTimestamp", "ControlGroup", "Job"]


def adopt(statuses):
    # An earlier invocation of this adapter may have retained a terminal
    # delivery status. Revalidate its owner before the next adoption.
    LANES.pop(226, None)
    for epoch in LANES:
        path = INITIAL / str(epoch) / "completion.json"
        if epoch not in statuses and path.is_file():
            start = ref(path)
            completed = bound(start)
            intent = bound(completed["intent"])
            assert completed["authenticated_exact_byte_readback"]
            assert completed["key"] == f"epoch-{epoch}.epoch-status.json" and intent["previous"] is None
            native = bound(completed["native"])
            assert native["epoch"] == epoch and native["producer_invocation_id"] == intent["owner"]["InvocationID"]
            statuses[epoch] = start

    adopt_delivery_phase(statuses)
    adopt_delivery_repair(statuses)
    adopt_226_delivery(statuses)
    adopt_226_timeout(statuses)

    adopt_271_failure(statuses)
    adopt_271_codec_replay(statuses)
    adopt_271_accepted_refresh(statuses)


def adopt_271_failure(statuses):
    event = V / "horizon271-v1814-tail-instruction-failure-v1/canonical-status/completion.json"
    if 271 not in statuses or not event.is_file():
        return
    recent = ref(event)
    assert recent["sha256"] == "2c5335b8f17ac12789080af33005d2f081a41bf73327358e85d9c45a438677f1"
    update = bound(recent)
    intent = bound(update["intent"])
    prior = bound(statuses[271])
    if prior != bound(intent["previous"]):
        return
    assert update["authenticated_exact_byte_readback"]
    assert update["key"] == prior["key"] == "epoch-271.epoch-status.json"
    assert intent["owner"]["controller"] == os.environ["CODEX_THREAD_ID"]
    payload = bound(update["readback"])
    assert payload == intent["payload"] and payload["epoch"] == 271 and payload["phase"] == "verification"
    statuses[271] = recent


def adopt_271_codec_replay(statuses):
    path = CODEC271 / "replay-status-v1/completion.json"
    if 271 not in statuses or not path.is_file():
        return
    update = ref(path)
    receipt = bound(update)
    if statuses[271] == update:
        return
    intent = bound(receipt["intent"])
    if bound(statuses[271]) != bound(intent["previous"]):
        return
    launch_ref = ref(CODEC271 / "cadence-registration-v2.json")
    launch = bound(launch_ref)
    progress = bound(intent["first_protected_progress"])
    assert intent["schema"] == "foundation-epoch271-codec-replay-status-v1"
    assert intent["owner"]["controller"] == os.environ["CODEX_THREAD_ID"]
    assert intent["launch"] == progress["registration"] == launch_ref
    assert launch["invocation_id"] == progress["invocation_id"] == intent["owner"]["invocation_id"]
    assert receipt["authenticated_exact_byte_readback"] and not receipt["archive_or_sidecar_mutation"]
    assert receipt["key"] == "epoch-271.epoch-status.json"
    payload = bound(receipt["readback"])
    assert payload == intent["payload"] and payload["epoch"] == 271 and payload["phase"] == "replay"
    statuses[271] = update


def adopt_271_accepted_refresh(statuses):
    path = CODEC271 / "accepted-status-refresh-v1/completion.json"
    if 271 not in statuses or not path.is_file():
        return
    update = ref(path)
    receipt = bound(update)
    intent = bound(receipt["intent"])
    payload = bound(receipt["readback"])
    prior = bound(statuses[271])
    assert receipt["authenticated_exact_byte_readback"]
    assert receipt["key"] == intent["key"] == prior["key"] == "epoch-271.epoch-status.json"
    assert intent["owner"]["Id"] == "horizon-perf-epoch271-v1814@tail-v3.service"
    assert intent["owner"]["InvocationID"] == bound(ref(CODEC271 / "cadence-registration-v2.json"))["invocation_id"]
    assert payload == bound(intent["payload"]) and payload["epoch"] == 271 and payload["phase"] == "replay"
    if prior == bound(intent["previous"]):
        statuses[271] = update
    else:
        assert bound(prior["readback"])["sampled_at_utc"] >= payload["sampled_at_utc"]


def adopt_226_delivery(statuses):
    import focused_foundation_status
    from delivery261 import STATE226, registered

    registration = registered(226)
    if registration is None:
        return
    claim, publisher, _ = registration
    # Once the authenticated publication claim exists, its delivery path
    # owns status refreshes for this epoch.
    focused_foundation_status.REGISTRATIONS.pop(226, None)
    path = STATE226 / "phase-status-v1/226/completion.json"
    if 226 not in statuses or not path.is_file():
        return
    update = ref(path)
    receipt = bound(update)
    intent = bound(receipt["intent"])
    assert receipt["authenticated_exact_byte_readback"] and receipt["key"] == "epoch-226.epoch-status.json"
    assert intent["owner"] == dict(claim=claim, unit=publisher["unit"], invocation_id=publisher["invocation_id"])
    payload = bound(receipt["readback"])
    assert payload == intent["payload"] and payload["epoch"] == 226
    prior = bound(statuses[226])
    if prior == bound(intent["previous"]):
        statuses[226] = update
    else:
        assert prior["key"] == receipt["key"]
        assert bound(prior["readback"])["sampled_at_utc"] >= payload["sampled_at_utc"]


def adopt_226_timeout(statuses):
    path = TIMEOUT226 / "completion.json"
    if 226 not in statuses or not path.is_file():
        return
    from delivery261 import configuration, registered

    registration = registered(226)
    if registration is None or configuration(registration, 226) is not None:
        return
    claim_ref, claim, _ = registration
    update = ref(path)
    receipt = bound(update)
    intent = bound(receipt["intent"])
    previous = bound(statuses[226])
    terminal = intent["terminal_state"]
    assert intent["schema"] == "foundation-epoch226-reader-timeout-status-v1"
    assert intent["terminal_claim"] == claim_ref
    assert terminal["InvocationID"] == claim["invocation_id"]
    assert terminal["ActiveState"] == "failed" and terminal["Result"] == "timeout"
    assert terminal["MainPID"] == terminal["ControlPID"] == "0"
    assert not terminal["Job"] and not terminal["ControlGroup"]
    assert props(claim["unit"], list(terminal)) == terminal
    assert receipt["authenticated_exact_byte_readback"] and not receipt["archive_or_sidecar_mutation"]
    assert receipt["key"] == previous["key"] == "epoch-226.epoch-status.json"
    payload = bound(receipt["readback"])
    assert payload == intent["payload"] and payload["epoch"] == 226 and payload["phase"] == "verification"
    if previous != receipt and previous != bound(intent["previous"]):
        return
    statuses[226] = update
    # The cadence's native status branch carries forward the repair receipt
    # when a scoped epoch has no live replay or delivery.
    LANES[226] = None


def adopt_delivery_phase(statuses):
    event = DELIVERY262 / "phase-status-v1/262/completion.json"
    if 262 not in statuses or not event.is_file():
        return
    current = ref(event)
    completed = bound(current)
    intent = bound(completed["intent"])
    if intent["previous"] != statuses[262]:
        return
    previous = bound(statuses[262])
    old, new = bound(previous["readback"]), bound(completed["readback"])
    claim_ref = ref(DELIVERY262 / "pipeline-claim.json")
    claim = bound(claim_ref)
    assert completed["authenticated_exact_byte_readback"]
    assert completed["key"] == previous["key"] == "epoch-262.epoch-status.json"
    assert old["epoch"] == new["epoch"] == claim["epoch"] == 262
    assert old["phase"] == "replay" and new["phase"] in ("verification", "upload", "readback")
    assert new == intent["payload"] and new["sampled_at_utc"] > old["sampled_at_utc"]
    assert intent["owner"] == {
        "claim": claim_ref, "unit": "horizon-upload-262-current-reader-v1.service",
        "invocation_id": claim["invocation_id"],
    }
    statuses[262] = current


def adopt_delivery_repair(statuses):
    path = DELIVERY262 / "repair-status-v1/completion.json"
    if 262 not in statuses or not path.is_file():
        return
    reference = ref(path)
    completed = bound(reference)
    intent = bound(completed["intent"])
    if intent["previous"] != statuses[262]:
        return
    prior = bound(statuses[262])
    estimate = bound(completed["readback"])
    proof = bound(intent["owner"]["correction"])
    failure = bound(proof["intent"])
    assert completed["authenticated_exact_byte_readback"] is True
    assert completed["key"] == prior["key"] == "epoch-262.epoch-status.json"
    assert proof["schema"] == "foundation-epoch262-reader-evidence-repair-v1"
    assert proof["epoch"] == estimate["epoch"] == 262 and estimate["phase"] == "verification"
    assert failure["failed_claim"] == ref(DELIVERY262 / "pipeline-claim.json")
    assert intent["payload"] == estimate
    assert bound(prior["readback"])["sampled_at_utc"] < estimate["sampled_at_utc"]
    statuses[262] = reference


def refresh(epoch, previous, observer, observer_ref, wd, image):
    lane = LANES[epoch]
    row, = (item for item in observer["replays"] if item["range"] == f"{epoch}-{epoch}")
    launch, _, _, evidence = lane.evidence()
    launch_ref = evidence[0]
    lane.verify_replays([row], [dict(
        range=f"{epoch}-{epoch}", scratch_path=row["scratch_path"],
        expected_controller_invocation_id=launch["invocation_id"],
        expected_producer_invocation_id=launch["invocation_id"],
    )])
    owner = props(lane.UNIT, FIELDS)
    assert (owner["ActiveState"], owner["SubState"], owner["InvocationID"], owner["NRestarts"],
            owner["Job"], int(owner["MainPID"])) == (
        "active", "running", launch["invocation_id"], "0", "", launch["main_pid"])
    assert owner["ControlGroup"] == "/system.slice/" + lane.UNIT
    sample = observer["recorded_at_utc"]
    now = dt.datetime.fromisoformat(sample).timestamp()
    start = dt.datetime.strptime(owner["ExecMainStartTimestamp"], "%a %Y-%m-%d %H:%M:%S UTC")
    elapsed = round((now - start.replace(tzinfo=dt.timezone.utc).timestamp()) * 1000)
    assert elapsed > 0
    work = row["useful_work"]
    assert work["journal_invocation_id"] == launch["invocation_id"]
    end = (epoch + 1) * 432000 - 1
    if work["last"]:
        assert work["last"]["terminal_slot"] == end
        last = work["last"]["slot"]
    else:
        last = epoch * 432000 - 1
    assert epoch * 432000 - 1 <= last <= end
    rate = work["slots_per_second"] if work["sufficient_for_rates"] else None
    if rate is None or rate <= 0:
        rate = 1.0
        basis = "Planning rate of one slot per second until this invocation supplies a measured rate."
    else:
        assert math.isfinite(rate)
        basis = "Same-invocation slot rate to the canonical epoch end."
    delivery = bound(BASELINE)["delivery_allowance_millis"]
    estimate = math.ceil(1000 * (end - last) / rate) + delivery
    directory = Path(row["scratch_path"]).parent / "archives"
    assert directory.is_relative_to(lane.ROOT) and directory.resolve() == directory and directory.is_dir()
    wd.mkdir(mode=0o700, exist_ok=True)
    result = wd / "completion.json"
    key = f"epoch-{epoch}.epoch-status.json"
    if result.is_file():
        done = bound(ref(result))
        assert (done["key"], bound(done["intent"])["previous"]) == (key, previous)
        assert done["authenticated_exact_byte_readback"]
        return ref(result)
    receipt = STATUS / (f"epoch-{epoch}.status-" + "".join(ch for ch in sample if ch.isdigit()) + ".json")
    if not receipt.exists():
        items = aws("list-objects-v2", "--no-paginate", "--prefix", f"epoch-{epoch}.")
        assert not items["IsTruncated"]
        expected = {key: bound(previous)["etag"]} if previous is not None else {}
        assert {item["Key"]: item["ETag"] for item in items.get("Contents", [])} == expected
        assert props(lane.UNIT, FIELDS) == owner
        subprocess.run([
            image, "status-publish", directory, "--epochs", f"{epoch}-{epoch}",
            "--receipt-directory", STATUS, "--observer-receipt", observer_ref["path"],
            "--observer-sha256", observer_ref["sha256"],
            "--expected-controller-invocation-id", launch["invocation_id"],
            "--expected-producer-invocation-id", launch["invocation_id"],
            "--elapsed-execution-millis", str(elapsed),
            "--estimated-remaining-millis", str(estimate), "--phase", "replay",
        ], check=True, stdout=subprocess.DEVNULL, timeout=70)
    native_ref = ref(receipt)
    native = bound(native_ref)
    body = native["status"]
    assert native["authenticated_readback"] and native["observer_receipt_sha256"] == observer_ref["sha256"]
    assert native["controller_invocation_id"] == native["producer_invocation_id"] == launch["invocation_id"]
    assert (native["key"], body["epoch"], body["sampled_at_utc"], body["phase"],
            body["elapsed_execution_millis"], body["estimated_remaining_millis"]) == (
        key, epoch, sample, "replay", elapsed, estimate)
    readback = wd / "readback.json"
    if not readback.exists():
        remote = aws("get-object", "--key", key, "--if-match", native["object_etag"], str(readback))
        assert remote["ETag"].strip('"') == native["object_etag"].strip('"')
    else:
        remote = aws("head-object", "--key", key, "--if-match", native["object_etag"])
    assert bound(ref(readback)) == body
    with readback.open("rb") as stream:
        os.fsync(stream.fileno())
    assert props(lane.UNIT, FIELDS) == owner
    intent_path = wd / "intent.json"
    intent = dict(previous=previous, evidence=[observer_ref, native_ref, launch_ref, BASELINE],
                  owner=owner, key=key, payload=body, basis=basis,
                  forecast=dict(last_slot=last, rate=rate, delivery_allowance_millis=delivery))
    if not intent_path.exists():
        funds.put(intent_path, intent)
    intent_ref = ref(intent_path)
    assert bound(intent_ref) == intent
    return funds.put(result, dict(authenticated_exact_byte_readback=True, key=key, etag=remote["ETag"],
                                 intent=intent_ref, readback=ref(readback), native=native_ref))


if __name__ == "__main__":
    assert __debug__ and os.geteuid() == 0
    os.umask(0o077)
    cycle_dir, image = map(Path, sys.argv[1:])
    assert cycle_dir.parent == D and cycle_dir.name.startswith("horizon-foundation-seven-lane-v")
    assert image == V / "horizon230-hourly-second-fleet-v1/jetstreamer-r2"
    with (CONTROL / "cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        audit = bound(ref(cycle_dir / "status-audit.json"))
        accepted = bound(audit["fleet"])
        observer_ref = audit["observer"]
        observer = bound(observer_ref)
        assert accepted["observer_sha256"] == observer_ref["sha256"]
        assert accepted["sampled_at_utc"] == observer["recorded_at_utc"]
        INITIAL.mkdir(mode=0o700, exist_ok=True)
        # This CLI records the original 260/262 activation from its accepted sample.
        for epoch in (260, 262):
            row, = (entry for entry in accepted["active"] if entry["epoch"] == epoch)
            assert row["phase"] == "replay" and row["producer"]["Id"] == LANES[epoch].UNIT
            assert str(epoch) not in audit["statuses"]
            print(json.dumps(refresh(epoch, None, observer, observer_ref, INITIAL / str(epoch), image)))
