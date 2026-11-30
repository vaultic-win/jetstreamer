"""Bind a newly released sixth 143 between accepted samples during 170 writer handoff."""
from types import SimpleNamespace


def reconcile(fleet, head, route, contract, active, closed, checked, need):
    profile = route.PROFILE
    if profile.field in fleet or not (profile.base/"HELD_OWNER.json").exists():
        return
    need(checked(head) == fleet and profile.contract == contract, "different accepted fleet or sixth 143 contract")
    parent = fleet[route.previous.PROFILE.field]
    context = SimpleNamespace(fleet=fleet, fleet_ref=head, sample_ref=parent["observer"])
    row = route.census(context, parent)
    need(row and row["unit"]["Id"] == profile.unit and row["actor"]["contract"] == contract
         and row["actor"] == checked(row["held_owner"]), "foreign inter-tick sixth 143 binding")
    route.recheck(row, profile)
    unit = profile.unit
    iid = row["actor"]["producer_invocation_id"]
    if row["phase"] == "terminal":
        need(unit not in active and closed.get(unit,iid) == iid and row["native_terminal"]["invocation_id"] == iid,
             "different inter-tick sixth 143 terminal")
        closed[unit] = iid
        return
    owner = dict(unit=unit,iid=iid,pid=row["unit"]["MainPID"],intent=row["held_owner"])
    need(row["phase"] in ("held","bootstrap","worker") and row["guard"] and row["unit"]["InvocationID"] == iid
         and unit not in closed and active.get(unit,owner) == owner, "unprotected or duplicate sixth 143 owner")
    active[unit] = owner
