"""Preserve the current assignments and sole observer at sixth 143 enrollment."""
from datetime import datetime, timezone
from pathlib import Path

import adopt167_169
import publication167
import sixth_hourly143 as route
import transition_v125 as prior
from evidence import BASE, bound, checked, need
from transition import clock

assembly = prior.assembly
OWNER = None
PACKAGE = None
READY_SHA = None
CONTRACT = None
OPERATOR = None
V125_SHA = OWNER["sha256"]
V125_SEAL = PACKAGE["sha256"]


def publisher172():
    import publication172
    return publication172.sample(datetime.now(timezone.utc))


def native_assignments(fleet):
    protected, closed = prior.native_assignments(route.legacy_fleet(fleet))
    need(closed.get(route.previous.PROFILE.unit) == route.PREVIOUS_IID,
         "missing fifth 143 terminal invocation")
    row = fleet.get(route.PROFILE.field)
    if row:
        route.recheck(row, route.PROFILE)
        unit = route.PROFILE.unit
        iid = row["actor"]["producer_invocation_id"]
        need(unit not in protected and unit not in closed and iid != route.PREVIOUS_IID
             and row["actor"]["contract"] == CONTRACT and checked(row["held_owner"]) == row["actor"],
             "different sixth 143 ownership")
        if row["phase"] == "terminal":
            need(row["native_terminal"]["invocation_id"] == iid, "different sixth terminal")
            closed[unit] = iid
        else:
            need(route.active(row) and row["guard"] and row["unit"]["InvocationID"] == iid,
                 "unprotected sixth 143 owner")
            protected[unit] = dict(unit=unit, iid=iid, pid=row["unit"]["MainPID"], intent=row["held_owner"])
    return protected, closed


def ready(api, head, seal):
    newest = max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda p: p.stat().st_mtime_ns)
    owner = checked(OWNER)
    inherited = checked(owner["ready"])
    old, current = Path(PACKAGE["path"]).parent, api["CURRENT"].parent
    fleet = checked(head)
    contract = checked(CONTRACT)
    prefix = route.predecessor(contract, fleet[route.previous.PROFILE.field])
    need(head == bound(newest) and owner["ready"]["sha256"] == READY_SHA and inherited["package"] == PACKAGE
         and owner["new"]["program"] == str(old / "status_cycle.py")
         and CONTRACT == route.PROFILE.contract and contract["operator"] == OPERATOR
         and prefix["producer_invocation_id"] == contract["predecessor_iid"] == route.PREVIOUS_IID
         and (contract["bootstrap_slot"], contract["start_slot"], contract["last_slot"]) == (61_818_362, 61_818_363, 61_819_933)
         and contract["unit"] == route.PROFILE.unit and not contract["replay_dispatch_authorized"]
         and inherited["fifth_hourly143_contract"] == route.previous.PROFILE.contract
         and all(inherited[name] == pin for name, pin in publication167.ready_fields(old).items()),
         "different sixth interval, predecessor, publisher or writer")
    publishers = dict(protected_167_publisher=adopt167_169.current(fleet))
    if "publication172" in inherited:
        import publication172
        need(all(inherited[name] == pin for name, pin in publication172.ready_fields(old).items()),
             "different registered 172 publisher")
        publishers["protected_172_publisher"] = publisher172()
    protected, closed = native_assignments(fleet)
    need(route.PROFILE.field not in fleet and route.PROFILE.unit not in protected and route.PROFILE.unit not in closed
         and not (route.PROFILE.base / "HELD_OWNER.json").exists()
         and route.observe(type("Context", (), {"fleet": fleet})(), route.PROFILE) is None, "sixth lane already occupied")
    config, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample = clock(api, fleet, api["sealed"](config), timer, config)
    copies = {name: bound(current / Path(ref["path"]).name) for name, ref in inherited.items()
              if name != "package" and isinstance(ref, dict) and "path" in ref and Path(ref["path"]).parent == old}
    return inherited | copies | publishers | dict(
        package=seal, old_owner=OWNER, fleet=head, config=config, timer=timer, completed_sample=sample,
        protected_private_assignments=protected, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), sixth_hourly143_contract=CONTRACT,
        sixth_hourly143_prefix=contract["prefix_acceptance"], sixth_hourly143_operator=OPERATOR,
        sixth_hourly143_reader=bound(current / "sixth_hourly143.py"), sixth_hourly143_guard=bound(current / "sixth143_guard.py"))


def validate(api, proposed, seal):
    current = ready(api, proposed["fleet"], seal)
    need(current == proposed or proposed["completed_sample"] is None and current["completed_sample"] is not None
         and dict(current, completed_sample=None) == proposed, "changed sixth 143 handoff or observer clock")
