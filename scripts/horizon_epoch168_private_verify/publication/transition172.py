"""Preserve the active campaign owners while enrolling the retained epoch 172 publisher."""

from datetime import datetime, timezone
from pathlib import Path

import adopt167_169
import publication167
import publication172
import transition_previous as prior
from evidence import BASE, bound, checked, need
from transition import clock

OWNER = None
PACKAGE = None
READY_SHA = None
assembly = prior.assembly
native_assignments = prior.native_assignments


def publisher172():
    return publication172.sample(datetime.now(timezone.utc))


def ready(api, head, seal):
    newest = max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda p: p.stat().st_mtime_ns)
    owner = checked(OWNER)
    inherited = checked(owner["ready"])
    old, current = Path(PACKAGE["path"]).parent, api["CURRENT"].parent
    need(head == bound(newest) and owner["ready"]["sha256"] == READY_SHA and inherited["package"] == PACKAGE
         and owner["new"]["program"] == str(old / "status_cycle.py")
         and all(inherited[name] == pin for name, pin in publication167.ready_fields(old).items())
         and "publication172" not in inherited and publisher172() is None,
         "different incumbent writer or active epoch 172 publisher")
    fleet = checked(head)
    epoch, = (row for row in fleet["epochs"] if row["epoch"] == 172)
    need(fleet["owner"] == "/root" and epoch["inventory_state"] == "missing",
         "epoch 172 enrollment needs the authenticated missing inventory")
    active, closed = native_assignments(fleet)
    config, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample = clock(api, fleet, api["sealed"](config), timer, config)
    copies = {name: bound(current / Path(ref["path"]).name) for name, ref in inherited.items()
              if name != "package" and isinstance(ref, dict) and "path" in ref and Path(ref["path"]).parent == old}
    return inherited | copies | publication172.ready_fields(current) | dict(
        package=seal, old_owner=OWNER, fleet=head, config=config, timer=timer, completed_sample=sample,
        protected_private_assignments=active, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), protected_167_publisher=adopt167_169.current(fleet),
        protected_172_publisher=None)


def validate(api, proposed, seal):
    fresh = ready(api, proposed["fleet"], seal)
    need(fresh == proposed or proposed["completed_sample"] is None and fresh["completed_sample"] is not None
         and dict(fresh, completed_sample=None) == proposed, "epoch 172 inherited writer, timer or owner changed")
