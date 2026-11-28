"""Keep the installed guard comparison separate from the full HOME reservation.

The roster computes its ordinary, inclusive budget as before. In parallel it records
which floor each held producer must meet when only its own already-installed guard
is left out of the comparison. Independent bookings and other guards remain in it.
"""
import re

BASIS = "held_guard_floor_comparisons"
MINIMUM = 9_470_567_509_909


def need(ok, message):
    if not ok:
        raise ValueError(message)


def start(whole, guards, ordinary):
    need(BASIS not in whole and ordinary >= MINIMUM, "invalid initial guard floor")
    tagged = {}
    for epoch, unit, iid, floor in guards:
        need(unit not in tagged and re.fullmatch("[0-9a-f]{32}", iid) and iid != "0"*32
             and type(floor) is int and floor > 0, "invalid observed guard identity")
        tagged[unit] = dict(epoch=epoch, invocation=iid, installed=floor)
    need([v["installed"] for v in tagged.values()] == whole["observed_sibling_guard_floors"],
         "unattributed observed guard floor")
    whole[BASIS] = dict(ordinary_143=ordinary, observed=tagged, comparisons={})


def joint(whole, *, ordinary, previous_required, has_joint_requirement, growth, inclusive):
    trace = whole[BASIS]
    guards = trace["observed"]
    def minimum(except_unit):
        other = [v["installed"] for u,v in guards.items() if u != except_unit]
        third = max(trace["ordinary_143"], trace["ordinary_third"]) if "ordinary_third" in trace else 0
        return max([ordinary, third, *other])

    need(minimum(None) == inclusive, "unidentified term in combined runway floor")
    trace.update(joint_ordinary=ordinary, previous_required=previous_required,
                 joint_applies=bool(has_joint_requirement), growth=growth, joint_inclusive=inclusive)
    for unit, guard in guards.items():
        if guard["epoch"] not in (169,170):
            continue
        base = minimum(unit)
        trace["comparisons"][unit] = dict(guard, independent=base, joint_independent=base,
                                          inclusive=inclusive)


def fourth(whole, inputs, geometry, older_170_floor, current_170):
    trace = whole[BASIS]
    guards = trace["observed"]
    current_floor = 0
    if current_170 and current_170["phase"] != "terminal" and current_170["guard_plan"]:
        unit = current_170["unit"]
        need(unit in guards and guards[unit]["epoch"] == 170 and guards[unit]["invocation"] == current_170["invocation"]
             and guards[unit]["installed"] == current_170["floor"], "unattributed latest 170 guard")
        current_floor = guards[unit]["installed"]
    def calculate(except_unit, joint_floor):
        peer_170 = 0 if current_floor and current_170["unit"] == except_unit else current_floor
        floor = max([joint_floor, older_170_floor, peer_170,
                     *(r["installed"] for u,r in guards.items() if u != except_unit)])
        protected = max(trace["previous_required"], floor)
        if trace["joint_applies"]:
            protected = max(protected, joint_floor + trace["growth"])
        peer = sum(inputs["sibling_runways"])
        sibling = max(floor, protected - inputs["prior_runway"] - peer) + geometry["evidence"]
        result = max(joint_floor, sibling, inputs["installed_fourth_floor"] or 0)
        return floor, protected, sibling, result

    need(trace["growth"] == inputs["prior_runway"]+sum(inputs["sibling_runways"]),
         "fourth 143 changed the predecessor runway basis")
    floor, protected, sibling, result = calculate(None, trace["joint_inclusive"])
    need((floor,protected,sibling) == (inputs["incumbent_floor"],inputs["protected"],geometry["sibling_floor"])
         and result == max(trace["joint_inclusive"],geometry["sibling_floor"],geometry["minimum_free"]),
         "unidentified fourth 143 requirement")
    for unit, comp in trace["comparisons"].items():
        partial = calculate(unit, comp["joint_independent"])
        need(partial[3] <= result, "external guard increased after removing one term")
        comp.update(independent=partial[3], inclusive=result, outside_fourth_floor=partial[0],
                    outside_fourth_protected=partial[1])
    trace["fourth_inclusive"] = result


def compare(whole, unit, invocation, installed, *, extra=0):
    """Return the minimum this exact installed guard must meet, preserving every other one."""
    row = whole[BASIS]["comparisons"][unit]
    need(invocation == row["invocation"] and type(installed) is int and installed == row["installed"]
         and installed > 0 and type(extra) is int and extra >= 0
         and row["inclusive"] == whole["fifth162_simultaneous_runways"]["minimum_floor"]
         and not whole["resource_credit_bytes"], "guard comparison names another owner or budget")
    return max(installed, row["independent"]+extra)
