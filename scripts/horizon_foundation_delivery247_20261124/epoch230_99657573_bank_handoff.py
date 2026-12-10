"""Consume the incumbent's successful full-PoH handback once, using the qualified stock Bank probe."""
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon230-99657573-stock-frozen-bank-dec10-v2"
PREP = STATE / "prepare-230.py"
ACTOR = STATE / "probe-230.py"
OBS = Path("/home/ubuntu/.codex/diagnostics")
PRIVATE_VERIFIER = BASE / "horizon230-99649822-stock-private-verification-v1/verified-drain.json"

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def advance():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    kit = json.loads((STATE / "operator-source.json").read_bytes())
    assert sha(PREP) == kit["prepare_sha256"] and sha(ACTOR) == kit["actor_sha256"]
    assert sha(Path(__file__)) == kit["handoff_sha256"]
    helper = runpy.run_path(str(PREP))
    with (STATE / "handoff.lock").open("ab") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if (STATE / "verified-drain.json").exists():
            return "already verified"
        if (STATE / "admission.json").exists() or helper["ROOT"].exists():
            return "an existing Bank admission or attempt needs its own terminal evidence"
        if not PRIVATE_VERIFIER.exists() or not helper["PRIOR"].exists():
            return "waiting for the existing producer's terminal and full-PoH receipts"
        observations=[]
        for path in OBS.glob("horizon-foundation-seven-lane-v*/completion.json"):
            suffix=path.parent.name.rsplit("v",1)[-1]
            if suffix.isdecimal():observations.append((int(suffix),path))
        latest=max(observations)[1]
        scope=helper["make_scope"](helper["STOCK_DRAIN"],helper["ref"](helper["ROSTER"],helper["ROSTER_SHA"]),helper["ref"](latest))
        observed=helper["bound"](helper["bound"](scope["accepted_observation"])["observer"],owner_writable=True)
        at=datetime.datetime.fromisoformat(observed["recorded_at_utc"].replace("Z","+00:00"))
        age=time.time()-at.timestamp()
        if not 0<=age<1800-75-640:
            return "waiting for enough time before the next cadence for the measured 616-second Bank restore"
        ops=runpy.run_path(str(ACTOR))
        native=helper["bound"](scope["native_release"])["roster"]
        assert helper["ref"](native["path"])==native
        roster=BASE/f"horizon262-foundation-roster-230-bank-precheck-{time.time_ns()}"
        census=json.loads(subprocess.check_output([native["path"],str(roster),"--active-census-ready-226"],timeout=120))
        assert census==helper["ref"](roster/"roster.json")
        ops["fit_candidate"](scope,census)
        path=STATE/"scope.json"
        if path.exists() and json.loads(path.read_bytes())!=scope:
            before=sha(path)
            assert not (STATE/"admission.json").exists() and not helper["ROOT"].exists()
            path.rename(STATE/f"unlaunched-scope-{before}.json")
        ref=helper["record"](path,scope,0o440)
        os.chown(path,0,1000)
        ops["run"](str(path),ref["sha256"])
        assert helper["bound"](helper["ref"](STATE/"verified-drain.json"))["producer_drained"]
        return "guarded zero-entry Bank witness verified"

if __name__=="__main__":
    try:
        outcome=advance()
    except Exception as error:
        # Retain the concrete check and location when a native census or receipt changes.
        import traceback
        detail=traceback.format_exc()
        error_path=STATE/f"event-gate-{time.time_ns()}.txt"
        with error_path.open("x") as f:
            os.fchmod(f.fileno(),0o400);f.write(detail);f.flush();os.fsync(f.fileno())
        raise
    print(outcome,flush=True)
