"""Exercise the sealed quote-only caller and its ordinary peers in a private mount namespace."""
import argparse
import copy
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import derive_v46 as provider
from qualify_v39 import isolate

f = provider.f
scan = provider.scan


def negative_plan(stage, production, case):
    # Only the isolated fixture changes the timestamp source. Every production
    # member remains frozen, and the tested entry still executes its whole census.
    doc = f.read(production)
    member = next(row for row in doc["members"] if row["name"] == "capacity.py")
    original = Path(member["source"])
    f.need(f.reference(original)["sha256"] == member["sha256"], "different production capacity entry")
    anchor = b"recorded_unix_seconds=time.time(), preparation_only=prep143,"
    offset = {"expired": "- 152", "future": "+ 120"}[case]
    body = original.read_bytes()
    f.need(body.count(anchor) == 1, "different original roster timestamp location")
    path = stage / "capacity.py"
    provider.persist(path, body.replace(anchor, anchor.replace(b"time.time()", b"time.time() " + offset.encode())))
    member.update(source=str(path), sha256=f.reference(path)["sha256"])
    return f.save(stage / "NEGATIVE_PLAN.json", doc)


def clock_boundaries(entry, quote):
    outcomes = {}
    for label, own, times, expected, wait in (
        ("same-second", True, [40.8, 41.0], True, 0.2),
        ("caught-up", True, [41.0], True, None),
        ("exact-expiry", True, [190.75], True, None),
        ("expired", True, [190.751], False, None),
        ("future", True, [40.749], False, None),
        ("backwards-during-wait", True, [40.8, 40.7], False, 0.2),
        ("expired-during-wait", True, [40.8, 191.0], False, 0.2),
        ("ordinary-no-clock", False, [], True, None),
    ):
        original = copy.deepcopy(quote)
        original["recorded_unix_seconds"] = 40.75
        original[scan.FIELD]["for_exact_admitter"] = own
        frozen = copy.deepcopy(original)
        clock = Mock()
        clock.time.side_effect = times
        roster = Mock(return_value=original)
        with patch.dict(entry.__globals__, time=clock, complete_roster=roster):
            try:
                value = entry()
            except ValueError as exc:
                f.need("private 167 price timestamp" in str(exc), "unrelated fixture refusal")
                accepted = False
            else:
                f.need(value is original, "provider replaced the full quote")
                accepted = True
        roster.assert_called_once_with(False)
        if wait is None:
            clock.sleep.assert_not_called()
        else:
            f.need(clock.sleep.call_count == 1 and abs(clock.sleep.call_args.args[0] - wait) < 1e-12,
                   "incorrect release delay")
        f.need(original == frozen and accepted == expected and clock.time.call_count == len(times),
               "clock boundary or original portfolio changed")
        outcomes[label] = dict(accepted=accepted, quote_unchanged=True, sleep_seconds=wait)
    return outcomes


def fixture(stage, case):
    revision = provider.published()
    prepared = f.reference(stage / "PLAN.json")
    evidence_dir = Path(tempfile.mkdtemp(dir=stage, prefix=case + "-fixture-"))
    isolate(evidence_dir)
    f.need(provider.latest() == 45 and not provider.NEW.exists(), "different live predecessor")
    plan = prepared if case == "positive" else negative_plan(evidence_dir, prepared, case)
    native = Path(scan.IMAGE["path"])
    f.need(f.reference(native) == scan.IMAGE and f.reference(Path(scan.QUAL["path"])) == scan.QUAL,
           "different sealed native 167 verifier")
    installed = provider.install(plan)
    argv = [str(native), "quote167", installed["path"], installed["sha256"]]
    # quote167 itself takes the real operation and serial locks.
    proc = subprocess.run(argv, text=True, capture_output=True, timeout=240)
    result = dict(case=case, revision=revision, production_plan=prepared, fixture_plan=plan,
                  fixture_seal=installed, qualification=scan.QUAL, examined=scan.IMAGE,
                  argv=argv, returncode=proc.returncode, launched=False)
    if case != "positive":
        f.need(proc.returncode != 0 and "private 167 price timestamp is outside the 150-second window" in proc.stderr,
               "native caller did not refuse the invalid original timestamp: " + proc.stderr)
        result["refusal"] = proc.stderr.strip()
    else:
        f.need(proc.returncode == 0, "native positive quote failed: " + proc.stderr)
        answer = json.loads(proc.stdout)
        own = answer["whole_roster"]
        f.need(answer["fits"] and answer["qualification"] == scan.QUAL and own["package"] == installed
               and own[scan.FIELD]["for_exact_admitter"] is True and own[scan.FIELD]["phase"] == "reserved",
               "sealed native caller did not acquire its exact V45 reservation")
        result["native_quote"] = f.save(evidence_dir / "NATIVE_QUOTE.json", answer)
        entry = runpy.run_path(str(provider.NEW / "capacity.py"))["whole_roster"]
        with provider.LOCK.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            other = entry()
        lease = other[scan.FIELD]
        f.need(own.keys() == other.keys() and other["package"] == installed and not lease["for_exact_admitter"]
               and lease["phase"] == "reserved" and other["closed_167_suballocations"]["unassigned"] ==
               lease["unassigned_to_other_owners"] and lease["reserved_scan_ram"] == scan.SCAN_RAM
               and lease["reserved_scan_cpu_micros"] == scan.SCAN_CPU and other["resource_credit_bytes"] == 0
               and {"third_hourly_143_accounting", "fourth_162_accounting", "successor_169_accounting",
                    "publication168_allocation"} <= other.keys(), "ordinary peer lost portfolio commitments")
        result["ordinary_quote"] = f.save(evidence_dir / "OTHER_CALLER.json", other)
        result["clock_boundaries"] = clock_boundaries(entry, own)
    result["passed"] = True
    ref = f.save(stage / (case + ".json"), result)
    print(json.dumps(dict(case=case, receipt=ref, production_plan=prepared, launched=False)))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", type=Path)
    p.add_argument("case", choices=("positive", "expired", "future"))
    args = p.parse_args()
    os.umask(0o077)
    f.need(os.geteuid() == 0 and __debug__, "use a root private mount namespace")
    fixture(args.stage.resolve(strict=True), args.case)
