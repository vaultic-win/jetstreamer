"""Carry V101's exact running fleet and original timer into the 167 overlay."""

from pathlib import Path

from evidence import BASE, bound, checked, need
from transition import clock
import transition_v101 as prior

V101_OWNER = None
V101_PACKAGE = None
V101_READY = None
V101_SHA = V101_OWNER["sha256"]
V101_SEAL = V101_PACKAGE["sha256"]
assembly = prior.assembly
native_assignments = prior.native_assignments


def ready(api, head, seal):
    latest = max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda item: item.stat().st_mtime_ns)
    active = checked(V101_OWNER)
    inherited = checked(V101_READY)
    old, current = Path(V101_PACKAGE["path"]).parent, api["CURRENT"].parent
    need(head == bound(latest) and active["ready"] == V101_READY and inherited["package"] == V101_PACKAGE
         and active["new"]["program"] == str(old/"status_cycle.py") and not active["producer_mutations"]
         and all(inherited[k] == v for k, v in prior.route.ready_fields(old).items())
         and all(inherited[k] == v for k, v in prior.prior.route.ready_fields(old).items())
         and inherited["publication168"] == prior.publication168.registration()
         and "publication167" not in inherited, "different installed V101 owner or retained registrations")
    fleet = checked(head)
    protected, closed = native_assignments(fleet)
    config, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample = clock(api, fleet, api["sealed"](config), timer, config)
    copies = {k: bound(current/Path(v["path"]).name) for k, v in inherited.items()
              if k != "package" and isinstance(v, dict) and "path" in v and Path(v["path"]).parent == old}
    return inherited | copies | dict(package=seal, old_owner=V101_OWNER, fleet=head, config=config,
        timer=timer, completed_sample=sample, protected_private_assignments=protected,
        terminal_private_invocations=closed, epoch167_assembly_owner=assembly.owner_binding())


def validate(api, proposed, seal):
    fresh = ready(api, proposed["fleet"], seal)
    need(fresh == proposed or proposed["completed_sample"] is None and fresh["completed_sample"] is not None
         and dict(fresh, completed_sample=None) == proposed, "observer or roster changed across V102")
