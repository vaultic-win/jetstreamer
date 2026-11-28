"""Price one transferred 170 booking against every current producer and installed guard."""
from next_hourly170_price import CONTROL, GIB, HOME, RAM, need


def price(whole, decrease):
    joint = whole["fifth162_simultaneous_runways"]
    keys = ("epoch143", "epoch162", "epoch169", "epoch170")
    need(joint["total"] == sum(joint[k] for k in keys) and joint["epoch170"] == HOME
         and min(joint[k] for k in keys) >= 0 and not whole["resource_credit_bytes"]
         and whole["available_ram"] - whole["required_ram"] == whole["ram_margin"],
         "different transferred 170 booking or inconsistent full-fleet budget")
    third = whole["third_hourly_143_accounting"]
    if third["charged"]:
        need(third["remaining_runway"] == joint["epoch143"] and not third["resource_credit_bytes"],
             "third 143 runway omitted or charged twice")
    peer_output = {}
    floors = list(whole["observed_sibling_guard_floors"])
    retry162 = whole["fifth_162_retry_accounting"]
    if retry162["charged"]:
        need(whole["fifth_162_accounting"] == retry162 and whole["closed_fifth_162_accounting"]["phase"] == "terminal",
             "changed retry 162 alias or predecessor custody")
    for epoch, maximum in ((162, 3 * GIB), (169, 4 * GIB)):
        holders = []
        for key, row in whole.items():
            if key == "fifth_162_accounting" and retry162["charged"]:
                continue
            if not (key.endswith("_accounting") and str(epoch) in key.split("_")
                    and isinstance(row, dict) and row.get("charged") and row.get("phase") != "terminal"):
                continue
            if "remaining_output" in row:
                need(0 <= row["remaining_output"] <= row["maximum_output"] <= maximum, "unknown output runway " + key)
                holders.append((key, row))
        need(len(holders) <= 1, f"overlapping epoch {epoch} producer bookings")
        booked = joint[f"epoch{epoch}"]
        if holders:
            key, row = holders[0]
            # Older complete rosters expose a retry's outstanding bytes separately.
            peer_output[key] = max(booked, row["remaining_output"])
            floors.append(row.get("observed_floor") or 0)
        else:
            need(booked == 0, f"unidentified epoch {epoch} runway")
    growth = HOME + joint["epoch143"] + sum(peer_output.values())
    floor = max(joint["minimum_floor"], whole.get("epoch143_installed_guard_floor") or 0, *floors)
    required = max(whole["required_home"], whole["epoch143_protected_runway_required_home"],
                   floor + growth, *(v for k, v in whole.items() if k.endswith("_joint_guard_requirement")))
    margin = min(whole["home_margin"], whole["available_home"] - required) - decrease
    return dict(home_margin=margin, ram_margin=whole["ram_margin"], required_home=required,
                required_ram=whole["required_ram"], available_home=whole["available_home"],
                guard_floor=floor, guard_cap=HOME - CONTROL, producer_memory_max=RAM, guard_memory_max=GIB,
                guard_cpu_quota_micros=1_000_000, producer_cpu_quota_micros=6_000_000,
                future_home_existing_booking=HOME, future_control_home=CONTROL,
                protected_143_remaining=joint["epoch143"], protected_peer_output=peer_output,
                remaining_old_run_growth=0, drawdown_allowance=decrease,
                archive_publication_authorized=False, resource_credit_bytes=0,
                fits=whole["fits"] and min(margin, whole["ram_margin"]) >= 0)
