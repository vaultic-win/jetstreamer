"""Carry the V80 writer and its private roster into the third 143 interval."""

from pathlib import Path

from evidence import BASE, bound, checked, need
from first_hourly143 import observe
from transition import clock
import ram_retry143
import third_hourly143 as third
import transition_v80 as prior


V80_OWNER = None
V80_PACKAGE = None
V80_READY = None
V80_SHA = V80_OWNER["sha256"]
V80_SEAL = V80_PACKAGE["sha256"]
assembly = prior.assembly


def native_assignments(fleet):
    active, closed = prior.native_assignments(fleet)
    row = fleet.get(third.PROFILE.field)
    if row:
        unit = row["unit"]["Id"]
        actor = checked(row["held_owner"])
        iid = actor["producer_invocation_id"]
        need(unit == third.PROFILE.unit and unit not in active and unit not in closed
             and actor == row["actor"] and actor["contract"] == third.PROFILE.contract,
             "different epoch 143 third-interval assignment")
        if row["phase"] == "terminal":
            need(row["native_terminal"]["invocation_id"] == iid, "different epoch 143 terminal")
            closed[unit] = iid
        else:
            need(row["phase"] in ("held", "bootstrap", "worker") and row["guard"]
                 and row["unit"]["InvocationID"] == iid, "epoch 143 is crossing its guard")
            active[unit] = dict(unit=unit, iid=iid, pid=row["unit"]["MainPID"], intent=row["held_owner"])
    return active, closed


def ready(api, head, seal):
    latest = max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda p: p.stat().st_mtime_ns)
    old = Path(V80_PACKAGE["path"]).parent
    current = api["CURRENT"].parent
    owner = checked(V80_OWNER)
    inherited = checked(owner["ready"])
    need(head == bound(latest) and owner["new"]["program"] == str(old / "status_cycle.py")
         and owner["ready"]["sha256"] == V80_READY and inherited["package"] == V80_PACKAGE
         and inherited["successor169_interface"] and inherited["fourth162_interface"]
         and inherited["next_hourly170_interface"] and inherited["publication168"],
         "different V80 owner, fleet or retained registrations")
    fleet = checked(head)
    contract = checked(third.PROFILE.contract)
    third.predecessor(contract, fleet.get(ram_retry143.PROFILE.field))
    active, closed = native_assignments(fleet)
    profile = third.PROFILE
    need(profile.unit not in active and profile.unit not in closed and not fleet.get(profile.field)
         and not (profile.base / "HELD_OWNER.json").exists(), "epoch 143 third interval is already occupied")
    observed = observe(type("Context", (), {"fleet": fleet})(), profile)
    need(observed is None, "epoch 143 third interval already has a native owner")
    cfg, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample = clock(api, fleet, api["sealed"](cfg), timer, cfg)
    copies = {key: bound(current / Path(ref["path"]).name) for key, ref in inherited.items()
              if key != "package" and isinstance(ref, dict) and "path" in ref and Path(ref["path"]).parent == old}
    return inherited | copies | dict(package=seal, old_owner=V80_OWNER, fleet=head, config=cfg, timer=timer,
        completed_sample=sample, protected_private_assignments=active, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), third_hourly143_contract=profile.contract,
        third_hourly143_prefix=contract["prefix_acceptance"], third_hourly143_reader=bound(current / "third_hourly143.py"))


def validate(api, proposed, seal):
    fresh = ready(api, proposed["fleet"], seal)
    need(fresh == proposed or proposed["completed_sample"] is None and fresh["completed_sample"] is not None
         and dict(fresh, completed_sample=None) == proposed, "observer or roster changed across V81")
