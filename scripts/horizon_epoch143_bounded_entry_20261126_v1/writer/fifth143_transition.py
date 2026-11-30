"""Carry registered publishers, the observer clock and all active assignments through fifth 143 enrollment."""
from pathlib import Path

from evidence import BASE, bound, checked, need
from transition import clock
import transition_v114 as prior
import fifth_hourly143 as route
import adopt167_169
import publication167

assembly = prior.assembly
V114_OWNER = None
V114_PACKAGE = None
V114_READY = None
V114_SHA = V114_OWNER["sha256"]
V114_SEAL = V114_PACKAGE["sha256"]
CONTRACT = None
OPERATOR = None
CHECKPOINT = "379ae43bb99f4d03bdd925547a831ab5"


def publisher172():
    from datetime import datetime, timezone
    import publication172
    return publication172.sample(datetime.now(timezone.utc))


def native_assignments(fleet):
    protected, closed = prior.native_assignments(route.legacy_fleet(fleet))
    previous = route.previous.profile_for(fleet[route.previous.PROFILE.field])
    need(closed.get(previous.unit) == CHECKPOINT, "unverified fourth 143 terminal")
    row = fleet.get(route.PROFILE.field)
    if row:
        route.recheck(row,route.PROFILE)
        iid = row["actor"]["producer_invocation_id"]
        unit = route.PROFILE.unit
        need(iid != CHECKPOINT and unit not in protected and unit not in closed and
             row["actor"]["contract"] == CONTRACT and checked(row["held_owner"]) == row["actor"],"unbound fifth 143")
        if row["phase"] == "terminal":
            need(row["native_terminal"]["invocation_id"] == iid,"foreign fifth terminal")
            closed[unit] = iid
        else:
            need(row["unit"]["InvocationID"]==iid and row["guard"] and route.active(row),"foreign fifth guard")
            protected[unit]=dict(unit=unit,iid=iid,pid=row["unit"]["MainPID"],intent=row["held_owner"])
    return protected, closed


def ready(api, head, seal):
    owner = checked(V114_OWNER)
    inherited = checked(owner["ready"])
    fleet = checked(head)
    old = Path(V114_PACKAGE["path"]).parent
    current = api["CURRENT"].parent
    contract = checked(CONTRACT)
    previous = route.previous.profile_for(fleet[route.previous.PROFILE.field])
    accepted = route.predecessor(contract,fleet[previous.field])
    need(head==bound(max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),key=lambda p:p.stat().st_mtime_ns))
         and owner["ready"]["sha256"]==V114_READY and inherited["package"]==V114_PACKAGE
         and owner["new"]["program"]==str(old/"status_cycle.py") and contract["operator"]==OPERATOR
         and accepted["producer_invocation_id"]==contract["predecessor_iid"]==CHECKPOINT
         and contract["start_slot"]==61_808_487 and contract["last_slot"]==61_818_362
         and inherited["fourth_hourly143_v4_contract"]==previous.contract
         and inherited["hourly170_from_73794079_interface"] and inherited["checkpoint169_73314141_interface"]
         and inherited["eighth162_interface"] and inherited["publication168"] and not contract["replay_dispatch_authorized"]
         and all(inherited[name]==pin for name,pin in publication167.ready_fields(old).items()),
         "incomplete fifth hourly registration")
    fields = dict(protected_167_publisher=adopt167_169.current(fleet))
    if "publication172" in inherited:
        import publication172
        need(all(inherited[name]==pin for name,pin in publication172.ready_fields(old).items()),
             "changed registered 172 publisher")
        fields["protected_172_publisher"] = publisher172()
    protected,closed = native_assignments(fleet)
    need(route.PROFILE.field not in fleet and route.PROFILE.unit not in protected and route.PROFILE.unit not in closed
         and not (route.PROFILE.base/"HELD_OWNER.json").exists()
         and route.observe(type("Context",(),{"fleet":fleet})(),route.PROFILE) is None,"fifth producer already occupied")
    cfg,timer = fleet["sole_next_observer"],fleet["sole_next_timer"]
    sample = clock(api,fleet,api["sealed"](cfg),timer,cfg)
    copies = {k:bound(current/Path(v["path"]).name) for k,v in inherited.items()
              if k!="package" and isinstance(v,dict) and "path" in v and Path(v["path"]).parent==old}
    return inherited | copies | fields | dict(package=seal,old_owner=V114_OWNER,fleet=head,config=cfg,timer=timer,
        completed_sample=sample,protected_private_assignments=protected,terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(),fifth_hourly143_contract=CONTRACT,
        fifth_hourly143_prefix=contract["prefix_acceptance"],fifth_hourly143_operator=OPERATOR,
        fifth_hourly143_reader=bound(current/"fifth_hourly143.py"),fifth_hourly143_guard=bound(current/"fifth143_guard.py"))


def validate(api, proposed, seal):
    refreshed = ready(api,proposed["fleet"],seal)
    need(refreshed==proposed or proposed["completed_sample"] is None and refreshed["completed_sample"] is not None and
         dict(refreshed,completed_sample=None)==proposed,"changed clock before fifth handoff")
