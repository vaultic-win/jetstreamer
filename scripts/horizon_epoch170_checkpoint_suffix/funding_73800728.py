"""Price the adjacent epoch 170 checkpoint using its retained CPU/RAM booking and full sibling growth."""
import os
from pathlib import Path
import runpy
import time

from following_prepare import need, read, reference

G = 1 << 30
M = 1 << 20
OLD = "hourly170_from_73794079_accounting"
CURRENT = "hourly170_from_73800728_accounting"
PHYSICAL_SHA = "418e5e12bb523314ee0e897ea6940215b7d02e63f0d75d86352087a128d04f32"


def physical(whole, provider, *, candidate=8*G):
    helper = provider/"physical169_checkpoint.py"
    pin = whole["package"]
    package = read(pin)
    need(Path(pin["path"]) == provider / "deployment-seal-receipt.json"
         and package["destination"] == str(provider), "different shared provider")
    members = {row["name"]: row["sha256"] for row in package["members"]}
    expected = members[helper.name] if "compiler_funding_146.py" in members else PHYSICAL_SHA
    need(reference(helper)["sha256"] == expected, "different shared physical price")
    shared = runpy.run_path(str(helper))
    common = shared["common"]
    fleet = read(whole["fleet"])
    inventory = common["century_reserve"](fleet)
    actors = whole["base_169"]["native"]["observed_actors"]
    guards = whole["held_guard_floor_comparisons"]["observed"]
    now = time.time()
    sibling_units = {a["unit"] for a in actors if a["epoch"] != 170}
    need(len({a["epoch"] for a in actors}) == len(actors) and sibling_units <= set(guards)
         and set(guards) <= {a["unit"] for a in actors}
         and 0 <= now - whole["recorded_unix_seconds"] <= 90, "incomplete or stale guard census")
    lanes = []
    for a in actors:
        if a["epoch"] == 170:
            continue
        row = shared["sibling_budget"](a, whole, fleet, now, 25*60)
        guard = guards[a["unit"]]
        need(row["unit"] == a["unit"] and row["invocation"] == a["invocation_id"] == guard["invocation"]
             and row["minimum_free"] == guard["installed"] and a["epoch"] == guard["epoch"],
             "sibling guard or actor changed")
        lanes.append(dict(row,overlap_growth=row["remaining_cap"]))
    writes = shared["named_writes"](whole)
    writes.update(background_drawdown=20_011_974_656, audit_and_control=80*M)
    own, live, required = common["physical_floor"](inventory,candidate,writes,lanes)
    fs = os.statvfs("/home/sol")
    available = min(whole["available_home"],fs.f_frsize*fs.f_bavail)
    return dict(inventory=inventory, guard_floor=own, live_floor=live, required=required, available=available,
                margin=available-required, active=lanes, candidate=candidate, auxiliaries=writes,
                maximum_scratch_per_lane=common["SCRATCH_CEILING"])


def evaluate(whole, scope, proof, physical, phase, *, old_key=OLD, current_key=CURRENT,
             previous_iid="6003d71634fd418c9ac2119f13391ec3", previous_intent="retry_intent"):
    old, current = whole[old_key], whole[current_key]
    closure = read(proof["predecessor"])
    done = read(closure["custody"])
    drained = read(closure["drain"])
    actor = old["actor"]
    profile = proof["profile"]
    need(phase in ("start","held") and not whole["resource_credit_bytes"] and not whole["preparation_only"]
         and whole["fits"] == (whole["ram_margin"] >= 0 and whole["home_margin"] >= 0)
         and actor["interface"] == old["scope"] == proof["previous_interface"]
         and actor["phase"] == "terminal" and old["intent"] and old["producer_booking_reused"] and old[previous_intent]
         and read(old[previous_intent])["interface"] == old["scope"]
         and actor["invocation"] == done["bindings"]["invocation"] == previous_iid
         and actor["actor"] == done["bindings"]["actor"] and actor["release"] == done["bindings"]["release"]
         and actor["native_terminal"] == done["native_producer"]["producer"] and actor["guard_plan"] == drained["guard_plan"]
         and drained["custody"] == closure["custody"] and drained["scratch_released"] and drained["guard_drained"]
         and drained["producer_drained"] and not drained["resource_credit_bytes"]
         and proof["retained_comparison"] == closure["closed_comparison"] == done["comparison"]
         and (old["home_growth"],old["producer_memory"],old["guard_memory"]) == (8*G,56*G,G)
         and old["additional_home"] == old["additional_ram"] == old["resident_credit"] == 0
         and (profile["new_home_total_bytes"],profile["producer_memory_bytes"],profile["guard_memory_bytes"]) == (8*G,56*G,G)
         and (profile["producer_cpu_quota_micros"],profile["guard_cpu_quota_micros"],profile["scratch_noswap_tmpfs_bytes"])
             == (6_000_000,1_000_000,40*G)
         and current["scope"] == scope and current["additional_ram"] == current["additional_home"] == current["resident_credit"] == 0,
         "wrong adjacent 170 reservation or terminal custody")
    own = [a for a in whole["base_169"]["native"]["observed_actors"] if a["epoch"] == 170]
    retained = None
    if phase == "start":
        need(not own and current["actor"] is current["intent"] is None and not current["producer_booking_reused"],
             "candidate already has an owner")
    else:
        row = current["actor"]
        need(current["producer_booking_reused"] and current["intent"] and row["phase"] == "held"
             and row["interface"] == scope and row["release"] is None and row["actor"]["path"] == proof["actor_path"]
             and own == [dict(epoch=170,unit=proof["expected_producer_unit"],invocation_id=row["invocation"])],
             "foreign or released 170 booking")
        retained = row["actor"]
    available_ram = next(int(line.split()[1])*1024 for line in Path("/proc/meminfo").read_text().splitlines()
                         if line.startswith("MemAvailable:"))
    margin = min(available_ram,whole["available_ram"])-whole["required_ram"]
    floor = physical["guard_floor"]
    return dict(phase=phase,scope=scope,predecessor=proof["predecessor"],actor=retained,retained170_booking=retained,
                fits=min(margin,physical["margin"])>=0, ram_margin=margin, required_ram=whole["required_ram"],
                guard_cap=8*G-64*M, guard_floor=floor, minimum_guard_floor=floor, selected_guard_floor=floor,
                future_home_existing_booking=8*G,producer_memory_max=56*G,guard_memory_max=G,
                home_margin=physical["margin"],available_home=physical["available"],required_home=physical["required"],
                physical_disk=physical,drawdown_allowance=0,runway=dict(drawdown_allowance=0),
                disk_policy="live-guard-overlap-and-century-reserve-v1",archive_publication_authorized=False,
                provider=whole["package"],writer=whole["writer"],fleet=whole["fleet"],resource_credit_bytes=0)
