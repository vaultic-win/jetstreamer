"""Charge the sixth epoch 143 worker against its predecessor's measured compute and its own disk cap."""
from pathlib import Path
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
physical = runpy.run_path(str(HERE / "fifth143_runway.py"))
TREE, CONTROL = physical["TREE"], physical["CONTROL"]
need, read = physical["need"], physical["read"]
PREVIOUS = "f88b3f1e2b1c48aeb4bc9e290f3fec60"
ACCEPTED = "34d142edd84b6710787bcc4ea14b98f553acc0269dd66c25ded108f974ef1e92"


def account(whole, early, current, phase, native):
    native["same"](early, current)
    fifth = whole["fifth_hourly_143_accounting"]
    previous = fifth["owner"]
    native["select"](previous, current)
    need(fifth["phase"] == "drained" and not fifth["charged"] and previous["iid"] == PREVIOUS
         and whole["fourth_hourly_143_accounting"]["combined_ram"] == 41 << 30
         and whole["third_hourly_143_accounting"]["additional_ram"] == 36 << 30
         and whole["closed143_compute_return"]["retained_ram"] == 5 << 30
         and whole["closed_143"]["cpu_quota_micros"] == 3_000_000
         and not whole["resource_credit_bytes"] and not whole["preparation_only"],
         "different retained 143 compute or predecessor")
    field = "sixth_hourly_143_accounting"
    if phase is None and (current is None or current["phase"] == "drained"):
        whole[field] = dict(phase=current["phase"] if current else "prepared", owner=current, charged=False)
        return whole

    need(phase in (None, "prestart", "postguard")
         and (phase != "prestart" or current is None)
         and (phase != "postguard" or current and current["phase"] == "held")
         and not whole["sixth143_compiler_accounting"]["active"]
         and not whole["fifth143_compiler_accounting"]["active"], "143 compute in use")
    contract = read(native["CONTRACT"])
    prefix = read(contract["prefix_acceptance_original"])
    need(contract["prefix_acceptance_original"]["sha256"] == ACCEPTED and prefix["reader_drained"]
         and (contract["start_slot"], contract["last_slot"]) == (61_818_363, 61_819_933)
         and prefix["terminal_slot"] == contract["start_slot"] - 1
         and prefix["producer_invocation_id"] == contract["predecessor_iid"] == PREVIOUS
         and prefix["terminal"] == contract["predecessor_terminal"] and prefix["archive"] == contract["earlier_archive"]
         and contract["guarded_HOME_bytes"] == TREE and contract["separate_evidence_HOME_bytes"] == CONTROL
         and (contract["producer_RAM_bytes"], contract["guard_RAM_bytes"]) == (40 << 30, 1 << 30)
         and (contract["producer_cpu_quota_micros"], contract["guard_cpu_quota_micros"]) == (2_000_000, 1_000_000)
         and contract["unit"] == native["UNIT"] and contract["runtime_max_seconds"] == 28_800,
         "different 143 package or compute booking")
    occupied = current["physical"] if current else int(subprocess.check_output(
        ["/usr/bin/du", "-sx", "-B1", str(native["RUN"])], text=True, timeout=20).split()[0])
    need(0 < occupied < TREE, "sixth 143 workspace exceeds its cap")
    remaining = TREE - occupied
    whole[field] = dict(charged=True, phase=current["phase"] if current else "prospective", owner=current,
                        contract=native["CONTRACT"], preceding=previous, current_tree=occupied,
                        remaining_runway=remaining, combined_ram=41 << 30, additional_cpu=0, additional_ram=0,
                        resource_credit_bytes=0)
    if phase:
        budget, priced = physical["physical_admission"](whole, phase, current, remaining, contract["runtime_max_seconds"])
        whole.update({key:value for key,value in priced.items() if key != "physical_disk"})
        whole["sixth143_physical"] = budget
    else:
        joint = whole["fifth162_simultaneous_runways"]
        need(joint["epoch143"] == whole["fifth143_preparation"]["future_home_bytes"]
             and joint["total"] == sum(joint["epoch" + str(e)] for e in (143, 162, 169, 170)),
             "competing 143 disk charge")
        charge = remaining + CONTROL
        whole["fifth162_simultaneous_runways"] = dict(joint, epoch143=joint["epoch143"] + charge,
                                                       total=joint["total"] + charge)
        required = max(whole["required_home"], whole["available_home"] - whole["home_margin"],
                       current["floor"] + joint["total"]) + charge
        whole.update(required_home=required, home_margin=whole["available_home"] - required)
        whole["fits"] = whole["fits"] and whole["home_margin"] >= 0
    return whole
