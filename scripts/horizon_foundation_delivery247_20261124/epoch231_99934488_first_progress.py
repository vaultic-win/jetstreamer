from hashlib import sha256
import json
import os
import stat
import re
import runpy
from pathlib import Path

base = Path("/var/lib/jetstreamer")
state = base / "horizon231-99934488-retained-runtime-v1"
ops = runpy.run_path(str(base / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"))
ref, bound, props, run, seal = (ops[key] for key in ("ref", "bound", "props", "run", "seal"))
result = state / "first-protected-progress.json"
registration = ref(state / "cadence-registration.json")
launch = bound(registration)
assert launch["unit"] == "horizon-qualify-checkpoint-continuation-231-99934488-retained-v1.service"
assert launch["canonical_epoch_publication_authorized"] is False
invocation = launch["invocation_id"]
profile = bound(launch["profile"])
token = bound(launch["launch_token"])
watcher = bound(ref(state / "terminal-watcher.json"))
assert watcher["registration"] == registration and watcher["publication_authorized"] is False
if result.exists():
    saved = ref(result)
    assert bound(saved)["registration"] == registration
    print(json.dumps(saved))
    raise SystemExit(0)

def live():
    return props(launch["unit"], "ActiveState,SubState,InvocationID,MainPID,NRestarts")

owner = live()
assert owner == {"ActiveState": "active", "SubState": "running", "InvocationID": invocation,
                 "MainPID": str(launch["main_pid"]), "NRestarts": "0"}
assert Path("/proc", owner["MainPID"], "exe").samefile(launch["node_path"])
events = run("/usr/bin/journalctl", "-n", "2048", f"_SYSTEMD_UNIT={launch['unit']}", f"_SYSTEMD_INVOCATION_ID={invocation}",
             f"_PID={owner['MainPID']}", f"_EXE={launch['node_path']}", "--no-pager", "-o", "json", timeout=12)
progress = []
for line in events.splitlines():
    row = json.loads(line)
    match = re.search(r"\bprogress slot ([0-9]+)/([0-9]+)\b", row["MESSAGE"])
    if match is None:
        continue
    slot, end = map(int, match.groups())
    assert profile["first_slot"] <= slot <= profile["last_slot"] == end
    if not progress or slot > progress[-1]["slot"]:
        progress.append({"slot": slot, "cursor": row["__CURSOR"],
                         "journal_time_usec": int(row["__REALTIME_TIMESTAMP"])})
    if len(progress) == 2:
        break
if len(progress) != 2:
    print("Waiting for two increasing replay slots.")
    raise SystemExit(3)

def stable(stamp):
    return (stamp.st_dev, stamp.st_ino, stamp.st_mode, stamp.st_uid, stamp.st_gid,
            stamp.st_size, stamp.st_nlink, stamp.st_mtime_ns, stamp.st_ctime_ns)

for path in sorted((state / "guard-receipts").glob("sample-*.json")):
    stamp = path.lstat()
    assert path.resolve() == path and stamp.st_uid == 0 and stamp.st_nlink == 1
    assert stat.S_IMODE(stamp.st_mode) in (0o400, 0o600)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC), "rb") as stream:
        assert stable(os.fstat(stream.fileno())) == stable(stamp)
        data = stream.read(16385)
        assert len(data) <= 16384 and stable(os.fstat(stream.fileno())) == stable(stamp)
    assert stable(path.lstat()) == stable(stamp)
    reference = {"path": str(path), "sha256": sha256(data).hexdigest()}
    sample = json.loads(data)
    if (sample["recorded_unix_seconds"] * 1_000_000 <= progress[1]["journal_time_usec"]
        or sample["producer"]["active"] != "active"):
        continue
    assert sample["producer_invocation_id"] == invocation
    assert sample["producer"]["pid"] == launch["main_pid"]
    assert sample["plan_sha256"] == launch["guard_plan"]["sha256"]
    assert sample["guard_sha256"] == profile["guard"]["sha256"] and sample["producer_stop_enabled"]
    assert sample["trip_reason"] is sample["root_physical_observation_error"] is sample["worker_observation_error"] is None
    events = run("/usr/bin/journalctl", "_PID=1", f"INVOCATION_ID={sample['guard_invocation_id']}",
                 f"UNIT={profile['guard_unit']}", "MESSAGE_ID=39f53479d3a045ac8e11786248231fbf",
                 "JOB_RESULT=done", "--no-pager", "-o", "json", timeout=12)
    guard_event = next((json.loads(line) for line in events.splitlines()), None)
    if guard_event is None or int(guard_event["__REALTIME_TIMESTAMP"]) <= progress[1]["journal_time_usec"]:
        continue
    assert live() == owner
    assert props(profile["guard_unit"].removesuffix(".service") + ".timer", "ActiveState,InvocationID,Unit") == {
        "ActiveState": "active", "InvocationID": token["guard_timer_invocation"], "Unit": profile["guard_unit"]}
    guard_ref = seal(state / "first-progress-guard.json", {"source_sample": reference, "sample": sample})
    print(json.dumps(seal(result, {"epoch": 231, "invocation_id": invocation, "registration": registration,
        "watcher": ref(state / "terminal-watcher.json"), "progress": progress, "guard": guard_ref,
        "guard_success_cursor": guard_event["__CURSOR"], "publication_authorized": False})))
    break
else:
    print("Waiting for a successful guard sample following protected replay progress.")
    raise SystemExit(3)
