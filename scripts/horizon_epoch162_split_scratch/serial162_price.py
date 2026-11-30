"""Quote the tenth replay with the active peers' runways and an independent 162 guard."""

import subprocess


RANGE_FLOOR = 9_470_567_509_909
EPOCH_170_STANDBY = 8 << 30


def need(condition, message):
    if not condition:
        raise ValueError(message)


def active_170(whole):
    census = whole["base_169"]["native"]["observed_actors"]
    floors = whole["held_guard_floor_comparisons"]["observed"]
    if any(row["epoch"] == 170 for row in [*census, *floors.values()]):
        return True
    units = subprocess.check_output([
        "/usr/bin/systemctl", "list-units", "--all", "--plain", "--no-legend",
        "--type=service", "--state=running,activating,deactivating",
        "horizon-qualify-170-*", "horizon-guard-170-*", "horizon-170-*", "jetstreamer-170-*",
    ], text=True, timeout=15)
    if units.strip():
        return True
    jobs = subprocess.check_output(
        ["/usr/bin/systemctl", "list-jobs", "--plain", "--no-legend"], text=True, timeout=15,
    )
    return any(fields[1].startswith(("horizon-qualify-170-", "horizon-170-", "jetstreamer-170-"))
               and fields[1].endswith(".service")
               for line in jobs.splitlines() if len(fields := line.split()) > 1)


def geometry(whole, legacy, phase, free, drawdown, installed, prestart=None):
    joint = whole["fifth162_simultaneous_runways"]
    trace = whole["held_guard_floor_comparisons"]
    observed = trace["observed"]
    old_growth = joint["total"]
    old_joint = joint["minimum_floor"] + old_growth
    retired = joint["epoch170"]
    need(retired == EPOCH_170_STANDBY and trace["growth"] == old_growth
         and trace["joint_inclusive"] == joint["minimum_floor"]
         and old_growth == sum(joint[f"epoch{epoch}"] for epoch in (143, 162, 169, 170))
         and trace["joint_applies"] and whole["resource_credit_bytes"] == 0,
         "unexpected joint runway or standby geometry")
    need(whole["after_floor170_accounting"]["replacement_selected"]
         and whole["after_floor170_accounting"]["actor"]["phase"] == "terminal"
         and all(lane.get("additional_home", 0) == 0
                 for name, lane in whole.items()
                 if "170" in name and name.endswith("_accounting") and isinstance(lane, dict))
         and all(row["epoch"] != 170 for row in observed.values()),
         "an occupied 170 claim must remain charged")
    need(whole["fourth_hourly_143_accounting"]["phase"] == "drained"
         and old_joint <= whole["required_home"] == whole["epoch143_protected_runway_required_home"]
         and all(requirement <= whole["required_home"]
                 for name, requirement in whole.items() if name.endswith("_joint_guard_requirement")),
         "the preceding joint projection has another required HOME term")
    ordinary = max(RANGE_FLOOR, trace["ordinary_143"], trace["joint_ordinary"],
                   trace.get("ordinary_third", 0))
    maximum_sibling = max([ordinary, *(row["installed"] for row in observed.values()
                                     if row["epoch"] != 162)])
    growth = old_growth - retired
    old_required = max(whole["required_home"], whole["available_home"] - whole["home_margin"])
    extra = max(0, old_required - max(old_joint, trace["previous_required"]))
    required = max(trace["previous_required"], maximum_sibling + growth) + extra
    available = min(free, whole["available_home"])
    if phase == "prestart":
        need(installed == 0 and prestart is None, "different prestart guard")
        draw_left = drawdown
        cushion = min(draw_left, max(0, available - required - draw_left) // 2)
        own_floor = RANGE_FLOOR + cushion
        armed = cushion > 0
    else:
        prior = prestart["serial_162_startup"]
        need(prior["standby_170_bytes"] == retired and prior["drawdown_bytes"] == drawdown
             and installed == prestart["guard_floor"] >= RANGE_FLOOR,
             "different installed guard or initial drawdown")
        draw_left = max(0, drawdown - max(0, prestart["current_free_home"] - free))
        cushion = 0
        own_floor = installed
        armed = True
    required = max(required, own_floor + growth + extra)
    margin = available - required - draw_left
    evidence = dict(standby_170_bytes=retired, previous_required=trace["previous_required"],
                    required_with_standby=old_required, active_sibling_floor=maximum_sibling,
                    remaining_actual_runways=growth, post_joint_additions=extra,
                    drawdown_bytes=drawdown, drawdown_remaining=draw_left, lifetime_floor=own_floor)
    return dict(legacy, guard_floor=own_floor, minimum_fair_floor=RANGE_FLOOR, required_home=required,
                home_margin=margin, inclusive_runway_floor=maximum_sibling, protected_170_runway=0,
                prestart_armed_cushion=cushion, unarmed_home_margin=available - required - draw_left,
                fits=bool(whole["fits"] and armed and min(margin, legacy["ram_margin"]) >= 0),
                serial_162_startup=evidence)
