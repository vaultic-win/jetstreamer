"""Reconcile a witnessed predecessor exit between regular observations."""
from pathlib import Path
import runpy


def predecessor_fleet(fleet, interface, closure, layout):
    prior = layout.bound(interface)
    field = prior["field"]
    recorded = fleet.get(field)
    if not recorded or recorded["phase"] == "terminal":
        return fleet
    old = layout.bound(closure)
    held = layout.bound(old["held"])
    grant = layout.bound(old["grant"])
    unit = held["producer_unit"]
    iid = held["producer_invocation_id"]
    assignments = fleet["actual_active_private_diagnostics"]
    layout.need(recorded["phase"] in ("bootstrap", "worker")
                and recorded["unit"]["Id"] == unit == prior["unit"]
                and recorded["unit"]["InvocationID"] == recorded["producer_invocation_id"] == grant["iid"] == iid
                and recorded["actor"] == held and recorded["held_owner"] == grant["held"] == old["held"]
                and recorded["release"] == old["grant"] and recorded["guard_plan"] == held["guard_plan"]
                and [row for row in assignments if row["epoch"] == 162] == [recorded]
                and old["private_checkpoint_matched"] and not old["canonical_writes"] and not old["complete_epoch"]
                and not old["resource_credit_bytes"] and old["archive"]["typed_manifest"]["terminal"]["slot"] == prior["last_slot"],
                "unrecognized 162 predecessor in the accepted fleet")
    reader = Path(prior["reader"]["path"])
    layout.need(reader.resolve(strict=True) == reader and layout.digest(reader) == prior["reader"]["sha256"],
                "changed predecessor observer")
    observer = runpy.run_path(str(reader))
    previous_layout = observer["api"]()
    layout.need(observer["FIELD"] == field and observer["PKG"] == Path(prior["provider"]["path"]).parent
                and previous_layout.UNIT == unit, "changed predecessor operator")
    terminal = observer["current"](fleet)
    layout.need(terminal["phase"] == "terminal" and terminal["terminal"] == old["pid1"]
                and terminal["held_owner"] == old["held"] and terminal["actor"] == held
                and terminal["producer_invocation_id"] == iid and not previous_layout.CGROUP.exists(),
                "preceding 162 producer has no verified terminal")
    for name in (previous_layout.TIMER, previous_layout.TIMER.replace(".timer", ".service")):
        props = previous_layout.manager(name)
        layout.need(props["ActiveState"] == "inactive" and not props["Job"] and not props.get("ControlGroup"),
                    "preceding 162 guard has not drained")
    # Keep the signed fleet, its wire receipt, and all other assignments intact.
    return dict(fleet, **{field: terminal}, actual_active_private_diagnostics=[r for r in assignments if r != recorded])
