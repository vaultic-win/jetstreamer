"""Finalize prospective input JSON only from the real successor Bank drain.

Prints a candidate for the qualified deployment sealer. Does not launch services,
run a census, copy held inputs, or publish runtime files.
"""
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys

BASE = Path("/var/lib/jetstreamer")
BANK = BASE / "horizon264-114128536-frozen-bank-dec10-v1"
PREP = BASE / "horizon264-114128536-replay-preparation-dec10-v1"
PLANNING_SHA = "2d5f0db2b312890260935dea555ae028033334a92df2b720e64b4405426e4b4c"


def load(path, expected):
    p = Path(path)
    st = p.lstat()
    assert p.resolve() == p and p.is_file() and st.st_uid == 0 and not st.st_mode & 0o022
    data = p.read_bytes()
    assert hashlib.sha256(data).hexdigest() == expected
    return json.loads(data)


def finalize(planning_path, bank_sha, preparer_sha, slot_ranges_candidate):
    plan = load(planning_path, PLANNING_SHA)
    preparer = BANK / "prepare_scope.py"
    assert hashlib.sha256(preparer.read_bytes()).hexdigest() == preparer_sha
    st = preparer.lstat()
    assert preparer.resolve() == preparer and st.st_uid == 0 and not st.st_mode & 0o022
    helper = runpy.run_path(str(preparer))
    expected = helper["scope"]()
    bank_ref = {"path": str(BANK / "verified-drain.json"), "sha256": bank_sha}
    bank = load(bank_ref["path"], bank_sha)
    assert bank["producer_drained"] and bank["guard_drained"] and bank["publication_authorized"] is False
    assert bank["scope"]["path"] == str(BANK / "scope.json")
    scope = load(bank["scope"]["path"], bank["scope"]["sha256"])
    for key in ("root", "unit", "reference", "bindings", "worker_source", "worker_sha256", "protected_inputs"):
        assert scope[key] == expected[key], key
    assert bank["launch"]["path"] == str(BANK / "launch.json")
    launch = load(bank["launch"]["path"], bank["launch"]["sha256"])
    owner = launch["owner"]
    assert owner["Id"] == expected["unit"] and re.fullmatch("[0-9a-f]{32}", owner["InvocationID"])
    previous = expected["protected_inputs"]["prior_bank"]
    prior = load(previous["path"], previous["sha256"])
    helper["compare"](bank["result"], scope, prior["result"], owner["InvocationID"])
    event = json.loads(subprocess.check_output(["journalctl", "-b", "--cursor", bank["pid1_success_cursor"], "-n", "1", "-o", "json", "--no-pager"], text=True))
    assert event["_PID"] == "1" and event["INVOCATION_ID"] == owner["InvocationID"] and event["UNIT"] == owner["Id"]
    assert event["__CURSOR"] == bank["pid1_success_cursor"] and event["MESSAGE"].endswith("Deactivated successfully.")
    props = subprocess.check_output(["systemctl", "show", owner["Id"], "--property=ActiveState,MainPID,Job,ControlGroup"], text=True)
    assert dict(line.split("=", 1) for line in props.splitlines()) == {"ActiveState":"inactive", "MainPID":"0", "Job":"", "ControlGroup":""}
    protected = expected["protected_inputs"]
    for key, binding in (("source", "source"), ("bootstrap_custody", "intake"), ("predecessor_terminal", "terminal"), ("predecessor_full_poh_drain", "drain")):
        assert plan[key] == protected[binding]
    for row in plan["read_only_source_bindings"]:
        assert helper["identity"](row["path"]) == {key:row[key] for key in helper["FIELDS"]}
    assert plan["slot_ranges"]["path"] == str(PREP / "slot-ranges-override.json")
    # Verify the immutable candidate before the sealer creates the final directory.
    load(slot_ranges_candidate, plan["slot_ranges"]["sha256"])
    plan.update(schema="foundation-264-114128536-prospective-inputs-v1", bootstrap_bank_witness=bank_ref,
                guarded_probe_launch=bank["launch"], previous_profile=protected["producer_profile"],
                predecessor_full_poh_completion=protected["completion"], publication_authorized=False)
    plan["pending"] = plan["pending"][2:]
    assert not plan["production_admitted"]
    return plan


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 5
    print(json.dumps(finalize(*sys.argv[1:]), sort_keys=True, indent=2))
