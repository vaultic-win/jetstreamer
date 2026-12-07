"""Seal advancing epoch 264 progress after the live guard samples it."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time

assert __debug__ and os.geteuid() == 0
versions = {"--recorder-retry": "v2", "--larger-scratch": "v3", "--scratch-384": "v4"}
version = versions.get(sys.argv[1], "v1")
retry = version != "v1"
if version != "v1":
    del sys.argv[1]
scratch_gib = {"v1": 96, "v2": 96, "v3": 256, "v4": 384}[version]
root = Path(f"/var/lib/jetstreamer/horizon264-114058310-split-{version}")
ops = runpy.run_path(str(root.parent / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"))
ref, bound, props, seal, run = (ops[name] for name in ("ref", "bound", "props", "seal", "run"))
registration = ref(root / "cadence-registration.json")
assert len(sys.argv) == 2 and registration["sha256"] == sys.argv[1]
launch = bound(registration)
watcher = ref(root / "terminal-watcher.json")
assert bound(watcher)["registration"] == registration
unit = f"horizon-qualify-264-114058310-split-{version}.service"
guard_unit = f"horizon-264-114058310-split-protective-{version}.service"
invocation = launch["invocation_id"]
assert re.fullmatch(r"[0-9a-f]{32}", invocation)
assert launch["unit"] == unit and not launch["canonical_epoch_publication_authorized"]
fields = "Id,ActiveState,InvocationID,MainPID,ControlGroup"
group = f"/system.slice/{unit}"
expected = {"Id": unit, "ActiveState": "active", "InvocationID": invocation,
            "MainPID": str(launch["main_pid"]), "ControlGroup": group}
plan = launch["guard_plan"]
assert ref(Path(plan["path"])) == plan
assert bound(plan)["epoch227_split_storage"]["maximum_scratch_used_bytes"] == (scratch_gib << 30) - (64 << 20)

def journal_rows(pattern):
    result = subprocess.run(
        ["journalctl", "-b", "--no-pager", "-o", "json", f"_SYSTEMD_UNIT={unit}",
         f"_SYSTEMD_INVOCATION_ID={invocation}", f"_PID={expected['MainPID']}", f"--grep={pattern}"],
        text=True, capture_output=True, timeout=18)
    assert result.returncode in (0, 1) and not result.stderr
    return map(json.loads, result.stdout.splitlines())


def advancing_slots():
    rows = []
    for entry in journal_rows("progress slot [0-9]+/114058310"):
        slot = int(re.search(r"progress slot ([0-9]+)/114058310\b", entry["MESSAGE"])[1])
        if slot < 114_048_000:
            continue
        assert slot <= 114_058_310
        if not rows or slot > rows[-1]["slot"]:
            rows.append({"slot": slot, "cursor": entry["__CURSOR"],
                         "journal_time_usec": int(entry["__REALTIME_TIMESTAMP"])})
        if len(rows) == 2:
            return rows
    return []

def recorded_past_failed_slot():
    for entry in journal_rows("horizon progress: emitted_slot=[0-9]+"):
        match = re.search(r"horizon progress: emitted_slot=(\d+) slots=\d+ blocks=(\d+) .* written=(\d+)", entry["MESSAGE"])
        if match:
            slot, blocks, written = map(int, match.groups())
            if 114_048_002 <= slot <= 114_058_310 and blocks > 0 and written > 0:
                return {"slot": slot, "blocks": blocks, "bytes_written": written,
                        "cursor": entry["__CURSOR"], "journal_time_usec": int(entry["__REALTIME_TIMESTAMP"])}
    return None


def later_guard(when):
    for path in sorted((root / "guard-receipts").glob("sample-*.json"), key=lambda item: item.stat().st_mtime_ns):
        raw = path.read_bytes()
        sample = json.loads(raw)
        if sample.get("producer_invocation_id") != invocation or sample["recorded_unix_seconds"] * 1_000_000 < when:
            continue
        if any(sample.get(key) is not None for key in ("trip_reason", "worker_observation_error", "root_physical_observation_error")):
            continue
        if len(sample["workers"]) != 1:
            continue
        assert sample["producer_stop_enabled"] and sample["plan_sha256"] == plan["sha256"]
        producer = sample["producer"]
        assert producer["invocation_id"] == invocation and str(producer["pid"]) == expected["MainPID"]
        assert producer["active"] == "active" and producer["cgroup"] == group
        pid = sample["workers"][0][0]
        worker = Path(f"/proc/{pid}")
        try:
            assert worker.joinpath("cgroup").read_text().strip() == f"0::{group}"
            with worker.joinpath("exe").open("rb") as f:
                assert hashlib.file_digest(f, "sha256").hexdigest() == launch["worker"]["sha256"]
        except (FileNotFoundError, ProcessLookupError):
            continue
        source = ref(path)
        assert source["sha256"] == hashlib.sha256(raw).hexdigest()
        guard_invocation = sample["guard_invocation_id"]
        result = run("journalctl", "-b", "--no-pager", "-n", "1", "-o", "json",
                     "_PID=1", "_UID=0", f"UNIT={guard_unit}", f"INVOCATION_ID={guard_invocation}",
                     "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448", timeout=15)
        if not result:
            continue
        closure = json.loads(result)
        assert (closure["UNIT"], closure["INVOCATION_ID"]) == (guard_unit, guard_invocation)
        return source, sample, closure["__CURSOR"]
    return None

deadline = time.monotonic() + 22 * 60
while time.monotonic() < deadline:
    assert props(unit, fields) == expected, "The admitted epoch 264 producer closed or changed"
    rows = advancing_slots()
    recorded = recorded_past_failed_slot() if retry and rows else None
    guard = None
    if rows and (not retry or recorded):
        when = rows[-1]["journal_time_usec"]
        if recorded:
            when = max(when, recorded["journal_time_usec"])
        guard = later_guard(when)
    if guard:
        break
    time.sleep(8)
else:
    raise SystemExit("Protected replay progress and recorder output did not qualify before the deadline")
assert props(unit, fields) == expected
source, sample, cursor = guard
retained = seal(root / "first-progress-guard.json", {"source_sample": source, "sample": sample})
proof = seal(root / "first-protected-progress.json", {
    "epoch": 264, "invocation_id": invocation, "registration": registration, "watcher": watcher,
    "progress": rows, "warmup_end_slot": 114_047_999, "first_recorded_slot": 114_048_000,
    "guard": retained, "guard_success_cursor": cursor,
    **({"recorder_past_failed_slot": recorded} if retry else {}),
    "observed_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "publication_authorized": False,
})
print(json.dumps(proof), flush=True)
