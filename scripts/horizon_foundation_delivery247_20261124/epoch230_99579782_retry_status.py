"""Publish and adopt epoch 230's live retained-retry forecast."""

from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import shlex
import stat
import subprocess
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
STATE = BASE / "horizon230-retained-99579782-retry-runtime-v1"
STATUS = STATE / "active-status-correction-v1"
UNIT = "horizon-qualify-230-retained-99579782-retry-v1.service"
CADENCE = "foundation-publication-cadence-v222.service"
KEY = "epoch-230.epoch-status.json"
WINDOW_START, WINDOW_END, EPOCH_END = 99_556_008, 99_579_782, 99_791_404
TURNOVER_SECONDS = 12 * 3600
DELIVERY_SECONDS = 10 * 3600
FIELDS = ["Id", "ActiveState", "InvocationID", "MainPID", "ExecMainStartTimestamp", "NRestarts", "Job"]
sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
from ordinary249.delivery248 import aws, bound, funds, props, ref
from ordinary249 import native_status


def activation():
    launch = ref(STATE / "cadence-registration.json")
    registration = bound(launch)
    assert registration["unit"] == UNIT and registration["epoch"] == 230 and registration["launched"]
    assert registration["canonical_epoch_publication_authorized"] is False
    owner = props(UNIT, FIELDS)
    assert owner["ActiveState"] == "active" and owner["NRestarts"] == "0" and not owner["Job"]
    assert owner["InvocationID"] == registration["invocation_id"] and int(owner["MainPID"]) == registration["main_pid"]
    first_progress = ref(STATE / "first-guarded-progress.json")
    protected = bound(first_progress)
    assert protected["registration"] == launch and protected["owner"]["InvocationID"] == owner["InvocationID"]
    assert protected["publication_authorized"] is False and len(protected["first"]) == 2
    guard = bound(registration["guard_release_fit"])
    assert guard["invocation_id"] == owner["InvocationID"] and guard["guard_plan"] == registration["guard_plan"]
    assert props("horizon-230-retained-99579782-retry-protective-v1.timer", ["ActiveState", "InvocationID"]) == {
        "ActiveState": "active",
        "InvocationID": protected["timer"]["InvocationID"],
    }
    return owner, registration, launch, first_progress


def forecast(owner, registration, sampled_at):
    end = datetime.fromisoformat(sampled_at)
    assert end.tzinfo is not None
    seconds = end.timestamp()
    rows = subprocess.check_output([
        "journalctl", "--no-pager", "-o", "json", "-n", "128", "--since", f"@{int(seconds) - 180}",
        "--until", f"@{int(seconds)}", f"_SYSTEMD_INVOCATION_ID={owner['InvocationID']}",
        f"_PID={owner['MainPID']}", "--grep=jetstreamer_node_geyser.*block slot",
    ], text=True, timeout=20)
    events = []
    for line in rows.splitlines():
        row = json.loads(line)
        match = re.search(r"jetstreamer_node_geyser\] block slot (\d+)\b", row["MESSAGE"])
        assert match is not None
        slot = int(match[1])
        assert WINDOW_START <= slot <= WINDOW_END
        events.append((slot, int(row["__REALTIME_TIMESTAMP"]), row["__CURSOR"]))
    start = datetime.strptime(owner["ExecMainStartTimestamp"], "%a %Y-%m-%d %H:%M:%S UTC").replace(tzinfo=timezone.utc)
    elapsed = round((end - start).total_seconds() * 1000)
    assert elapsed > 0
    latest = events[0] if events else (WINDOW_START - 1, 0, None)
    earliest = events[-1] if events else latest
    slots = latest[0] - earliest[0]
    span = (latest[1] - earliest[1]) / 1_000_000
    rate = slots / span if slots > 0 and span >= 30 else 1.6
    assert 0 < rate < 50
    future_rate = min(rate, 2.4)
    current_seconds = math.ceil((WINDOW_END - latest[0]) / rate)
    future_seconds = math.ceil((EPOCH_END - WINDOW_END) / future_rate)
    profile = bound(registration["profile"])
    argument, = [arg for arg in profile["argv"] if arg.startswith("--horizon-output=")]
    archive = Path(argument.partition("=")[2])
    assert archive.is_relative_to(Path(registration["run_root"]) / "work/output")
    if archive.exists():
        info = archive.lstat()
        assert archive.resolve() == archive and stat.S_ISREG(info.st_mode)
        size = info.st_size
    else:
        size = 0
    payload = dict(epoch=230, sampled_at_utc=sampled_at, jet_size_bytes=size,
                   elapsed_execution_millis=elapsed, phase="replay",
                   estimated_remaining_millis=(current_seconds + future_seconds + TURNOVER_SECONDS + DELIVERY_SECONDS) * 1000)
    model = dict(first_slot=WINDOW_START, current_slot=latest[0], current_window_end=WINDOW_END,
                 epoch_terminal=EPOCH_END, recent_replay_slots_per_second=rate,
                 future_replay_slots_per_second=future_rate, first_cursor=earliest[2], last_cursor=latest[2],
                 current_window_seconds=current_seconds, future_replay_seconds=future_seconds,
                 turnover_seconds=TURNOVER_SECONDS, delivery_seconds=DELIVERY_SECONDS)
    return payload, model


def publish(previous, sampled_at, observer, directory):
    owner, registration, launch, first_progress = activation()
    old = bound(previous)
    old_values = bound(old["readback"])
    assert old["authenticated_exact_byte_readback"] and old["key"] == KEY
    assert set(old_values) == {"epoch", "phase", "sampled_at_utc", "jet_size_bytes",
                               "elapsed_execution_millis", "estimated_remaining_millis"}
    assert old_values["epoch"] == 230 and datetime.fromisoformat(old_values["sampled_at_utc"]) < datetime.fromisoformat(sampled_at)
    directory.mkdir(mode=0o700, exist_ok=True)
    payload_path = directory / "payload.json"
    intent = directory / "intent.json"
    done = directory / "completion.json"
    if done.is_file():
        completion = bound(ref(done))
        assert completion["authenticated_exact_byte_readback"] and bound(completion["intent"])["previous"] == previous
        return ref(done)
    if not intent.exists():
        payload, model = forecast(owner, registration, sampled_at)
        native_status.payload(payload_path, payload)
        funds.put(intent, dict(previous=previous, key=KEY, owner=owner, payload=payload, forecast=model,
                               evidence=[observer, launch, first_progress],
                               basis="The guarded epoch 230 retry is advancing. This estimate covers its remaining slots, "
                                     "later replay, turnover, verification, and delivery.",
                               publication_authorized=False))
    plan = bound(ref(intent))
    assert plan["previous"] == previous and plan["owner"] == owner and plan["key"] == KEY
    listing = aws("list-objects-v2", "--no-paginate", "--prefix", "epoch-230.")
    assert not listing["IsTruncated"] and len(listing["Contents"]) == 1
    item = listing["Contents"][0]
    assert item["Key"] == KEY
    etag = item["ETag"]
    if etag == old["etag"]:
        before_path = directory / "before.json"
        if not before_path.exists():
            before = aws("get-object", "--key", KEY, "--if-match", etag, str(before_path))
            assert before["ETag"] == etag
        assert ref(before_path)["sha256"] == old["readback"]["sha256"]
        assert props(UNIT, FIELDS) == owner
        etag = aws("put-object", "--key", KEY, "--if-match", etag, "--content-type",
                   "application/json", "--body", str(payload_path))["ETag"]
    readback = directory / "readback.json"
    if not readback.exists():
        after = aws("get-object", "--key", KEY, "--if-match", etag, str(readback))
        assert after["ETag"] == etag
    assert ref(readback)["sha256"] == ref(payload_path)["sha256"]
    with readback.open("rb") as stream:
        os.fsync(stream.fileno())
    assert props(UNIT, FIELDS) == owner
    return funds.put(done, dict(authenticated_exact_byte_readback=True, key=KEY, etag=etag,
                                intent=ref(intent), readback=ref(readback)))


def install(target):
    original_adopt, original_refresh = target.adopt, target.refresh

    def adopt(statuses):
        original_adopt(statuses)
        correction = STATUS / "completion.json"
        if not correction.is_file() or 230 not in statuses:
            return
        current = bound(statuses[230])
        receipt = bound(ref(correction))
        intent = bound(receipt["intent"])
        assert receipt["authenticated_exact_byte_readback"] and receipt["key"] == KEY
        assert bound(receipt["readback"]) == intent["payload"]
        if bound(intent["previous"]) == current:
            statuses[230] = ref(correction)
        else:
            assert datetime.fromisoformat(bound(current["readback"])["sampled_at_utc"]) >= datetime.fromisoformat(
                intent["payload"]["sampled_at_utc"])

    def refresh(epoch, previous, sample, observer, directory):
        if epoch == 230 and any(row["producer_unit"] == UNIT for row in sample["diagnostic_replays"]):
            current = props(UNIT, ["ActiveState"])["ActiveState"]
            if current == "active":
                return publish(previous, sample["recorded_at_utc"], observer, directory)
            return None
        return original_refresh(epoch, previous, sample, observer, directory)

    target.adopt, target.refresh = adopt, refresh


if __name__ == "__main__":
    import fcntl
    assert sys.argv[1:] == ["--publish"] and os.geteuid() == 0 and __debug__
    os.umask(0o077)
    environment = subprocess.check_output(["systemctl", "show", CADENCE, "-p", "Environment", "--value"],
                                          text=True, timeout=12)
    keys = {"HORIZON_S3_ENDPOINT", "HORIZON_ACCESS_KEY_ID", "HORIZON_SECRET_ACCESS_KEY"}
    auth = {part.partition("=")[0]: part.partition("=")[2] for part in shlex.split(environment)
            if part.partition("=")[0] in keys}
    assert auth.keys() == keys and all(auth.values())
    os.environ.update(auth)
    previous = ref(Path("/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v760/230/completion.json"))
    assert previous["sha256"] == "44c137b05ee12ee17f4cb957fc71ef6a9b2a27d59b04f5d79a927551d403a76a"
    with (CONTROL / "cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert props(CADENCE, ["ActiveState", "Job"]) == {"ActiveState": "inactive", "Job": ""}
        instant = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        print(json.dumps(publish(previous, instant, ref(STATE / "first-guarded-progress.json"), STATUS)))
