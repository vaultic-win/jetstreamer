"""Account the fifth private 143 replay against its measured cohort and own guard."""
import os
from pathlib import Path
import runpy
import subprocess
import time

HERE = Path(__file__).resolve().parent
physical = runpy.run_path(str(HERE / "physical169_checkpoint.py"))
shared = physical["common"]
need = physical["need"]
read = physical["read"]
TREE = 60 << 30
CONTROL = 64 << 20


def account(whole, early, later, phase, owner):
    owner["same"](early, later)
    prior = whole["fourth_hourly_143_accounting"]
    owner["select"](prior["owner"], later)
    need(prior["charged"] and prior["phase"] == "drained" and not prior["remaining_runway"]
         and prior["combined_ram"] == 41 << 30 and not prior["additional_cpu"]
         and prior["future_fifth_preparation"] == whole["fifth143_preparation"]["future_home_bytes"]
         and not whole["preparation_only"] and not whole["resource_credit_bytes"],
         "missing closed fourth custody or shared fifth reservation")

    if not phase and (later is None or later["phase"] == "drained"):
        whole["fifth_hourly_143_accounting"] = dict(phase=later["phase"] if later else "prepared",
                                                     owner=later, charged=False)
        return whole
    need((phase != "prestart" or later is None) and (phase != "postguard" or later and later["phase"] == "held"),
         "different fifth 143 admission phase")
    contract = read(owner["CONTRACT"])
    accepted = read(contract["prefix_acceptance_original"])
    fourth = prior["owner"]
    need(contract["guarded_HOME_bytes"] == TREE and contract["separate_evidence_HOME_bytes"] == CONTROL
         and contract["runtime_max_seconds"] == 28_800 and contract["producer_RAM_bytes"] == 40 << 30
         and contract["guard_RAM_bytes"] == 1 << 30 and contract["producer_cpu_quota_micros"] == 2_000_000
         and contract["guard_cpu_quota_micros"] == 1_000_000 and contract["unit"] == owner["UNIT"]
         and accepted["producer_invocation_id"] == contract["predecessor_iid"] == fourth["iid"]
         and accepted["reader_drained"] and accepted["terminal_slot"] == contract["start_slot"] - 1 == 61_808_486
         and accepted["archive"] == prior["custody"] == contract["earlier_archive"]
         and accepted["terminal"] == contract["predecessor_terminal"], "different booked fifth 143 scope")

    occupied = (later["physical"] if later else int(subprocess.check_output(
        ["/usr/bin/du", "-sx", "-B1", str(owner["RUN"])], text=True,timeout=20).split()[0]))
    need(0 < occupied < TREE, "unmeasured or over-budget fifth workspace")
    remaining = TREE - occupied
    row = dict(charged=True, phase=later["phase"] if later else "prospective", owner=later,
               contract=owner["CONTRACT"], preceding=fourth, current_tree=occupied, remaining_runway=remaining,
               combined_ram=41 << 30, additional_cpu=0, additional_ram=0, resource_credit_bytes=0)
    whole["fifth_hourly_143_accounting"] = row

    if not phase:
        # Ordinary shared readers keep all earlier constraints and count the live workspace.
        joint = whole["fifth162_simultaneous_runways"]
        need(joint["epoch143"] == prior["future_fifth_preparation"]
             and joint["total"] == sum(joint["epoch"+str(e)] for e in (143,162,169,170)),
             "fifth runway already booked or competing")
        charge = remaining + CONTROL
        whole["fifth162_simultaneous_runways"] = dict(joint, epoch143=joint["epoch143"] + charge,
                                                       total=joint["total"] + charge)
        required = max(whole["required_home"], whole["available_home"] - whole["home_margin"]) + charge
        required = max(required, later["floor"] + joint["total"] + charge)
        whole["required_home"] = required
        whole["home_margin"] = whole["available_home"] - required
        whole["fits"] = whole["fits"] and whole["home_margin"] >= 0
        return whole

    budget,priced = physical_admission(whole,phase,later,remaining,contract["runtime_max_seconds"])
    whole.update({k:v for k,v in priced.items() if k != "physical_disk"})
    whole["fifth143_physical"] = budget
    return whole


def physical_admission(whole,phase,later,remaining,seconds):
    need(phase in ("prestart","postguard") and 0 <= remaining <= TREE and seconds == 28_800,
         "unqualified prospective interval, guard phase or duration")
    now = time.time()
    actors = whole["base_169"]["native"]["observed_actors"]
    ours = [actor for actor in actors if actor["epoch"] == 143]
    need(len({r["epoch"] for r in actors}) == len(actors)
         and (not ours if not later else len(ours) == 1 and ours[0]["unit"] == later["unit"]
              and ours[0]["invocation_id"] == later["iid"])
         and 0 <= now - whole["recorded_unix_seconds"] <= 90 and
         whole["available_ram"] - whole["required_ram"] == whole["ram_margin"], "incomplete live census")
    need(whole["fits"] == (whole["home_margin"] >= 0 and whole["ram_margin"] >= 0),
         "complete roster has an additional admission constraint")
    fleet = read(whole["fleet"])
    inventory = shared["century_reserve"](fleet)
    lanes = [physical["sibling_budget"](a,whole,fleet,now,seconds) for a in actors if a["epoch"] != 143]
    auxiliary = physical["named_writes"](whole)
    candidate = remaining + CONTROL
    floor, current_floor, required = shared["physical_floor"](inventory,candidate,auxiliary,lanes)
    budget = dict(guard_floor=floor,live_floor=current_floor,required=required,inventory=inventory,
                  candidate=candidate,active=lanes,auxiliaries=auxiliary,overlap_seconds=seconds)
    fs = os.statvfs("/home/sol")
    available = fs.f_bavail * fs.f_frsize
    ram_kib, = (int(line.split()[1]) for line in Path("/proc/meminfo").read_text().splitlines()
                if line.startswith("MemAvailable:"))
    available_ram = min(ram_kib * 1024, whole["available_ram"])
    priced = physical["evaluate"](budget, whole, available, available_ram, later["floor"] if later else None, phase)
    priced["available_ram"] = available_ram
    return budget, priced
