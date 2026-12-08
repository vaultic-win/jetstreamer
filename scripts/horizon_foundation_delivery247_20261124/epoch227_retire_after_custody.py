"""Advance the authenticated custody receipt through native check and retirement."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

def run_with_cadence_retry(command, *, timeout, phase_directory=None):
    """Retry only a native census failure before an operation could have launched."""
    deadline = time.monotonic() + 300
    while True:
        result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
        if result.returncode == 0:
            return result.stdout
        census_busy = "Foundation cadence lock is busy" in result.stderr.splitlines()
        unpublished = phase_directory is None or not phase_directory.exists()
        if not census_busy or not unpublished or time.monotonic() >= deadline:
            print(result.stderr, file=sys.stderr, end="")
            result.check_returncode()
        print("Native roster lock is busy. Retrying from the sealed receipt.", flush=True)
        time.sleep(10)


base=Path("/var/lib/jetstreamer")
kit=Path(__file__).resolve().parent
state=base/"horizon227-98178132-retirement-v7"
park=base/"horizon227-98178132-archive-custody-v1"
ops=runpy.run_path(str(base/"horizon224-231-retained-overlap-actors-v1/overlap-v16.py"))
ref,bound,run,props,seal=(ops[k] for k in ("ref","bound","run","props","seal"))
assert os.geteuid()==0 and __debug__
os.umask(0o077)
assert ref(kit/"retire-actor-v7.py")["sha256"]=='c5fee8c8c166b0a097970b406a182e4b5cf56b31dc09752c680a8d36a60cbf9c'
receipt=bound(ref(park/"verified-custody-drain.json"))
assert receipt["pid1_success_cursor"] and not receipt["retirement_authorized"] and not receipt["publication_authorized"]
custody=bound(receipt["custody"])
assert custody["remote_authenticated_decryption_verified"] and custody["restored_plaintext_reread_verified"]
assert custody["local_source_revalidated"] and not custody["publication_authorized"]
for phase, runtime in (("check",180),("apply",360)):
    result_path=state/phase/"launch.json"
    if not result_path.is_file():
        deadline=time.monotonic()+3600
        while time.monotonic()<deadline:
            state_now=props(ops["CADENCE"],"ActiveState,Job,Result")
            if state_now=={"ActiveState":"inactive","Job":"","Result":"success"}:
                tick=run("busctl","get-property","org.freedesktop.systemd1",
                    "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
                    "org.freedesktop.systemd1.Timer","NextElapseUSecMonotonic")
                if int(tick.split()[1])/1e6-time.monotonic()>runtime+80:
                    break
            time.sleep(15)
        else:
            raise TimeoutError(f"No protected {phase} window for the epoch 227 retirement")
        result = json.loads(run_with_cadence_retry(
            ["/usr/bin/python3", "-IB", str(kit/"retire-actor-v7.py"), phase],
            timeout=110, phase_directory=result_path.parent,
        ))
        assert result==ref(result_path)
    else:
        result=ref(result_path)
    record=bound(result)
    deadline=time.monotonic()+runtime+20
    while props(record["unit"],"ActiveState")["ActiveState"] in ("active","activating","deactivating"):
        assert time.monotonic()<deadline
        time.sleep(10)
    _,cursor=ops["closed"](record["unit"],record["invocation_id"])
    print(json.dumps({"phase":phase,"launch":result,"pid1_success_cursor":cursor}),flush=True)

complete=ref(base/"horizon-foundation-closed-private-holding-v1/receipts/archive227-98178132-retire-completion.json")
operation=bound(complete)
assert operation["operation"]["custody"]==receipt["custody"]
assert operation["source_and_quarantine_absent"] and operation["requires_fresh_capacity_observation"]
assert not Path(operation["operation"]["source"]).exists() and not Path(operation["operation"]["quarantine"]).exists()
release=bound(ref(base/"horizon230-99625903-retained-fleet-v1/acceptance.json"))
target=base/f"horizon262-foundation-roster-227-after-verified-retirement-{time.time_ns()}"
roster = json.loads(run_with_cadence_retry(
    [release["roster"]["path"], str(target), "--active-census"], timeout=75,
))
assert roster==ref(target/"roster.json")
cap=bound(roster)["capacity"]
print(json.dumps(seal(state/"measured-retirement.json",{"completion":complete,"custody":receipt["custody"],
    "fresh_roster":roster,"allocated_bytes_released":operation["operation"]["source_allocated_bytes"],
    "home_margin_bytes":cap["available_disk_bytes"]-cap["required_disk_bytes"],"publication_authorized":False})),flush=True)
