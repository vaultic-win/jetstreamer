"""Enroll the exact publisher on the existing writer's clock."""

from datetime import datetime, timezone
from pathlib import Path

from evidence import BASE, bound, checked, need
import publication170
from sixteenth162_clock import inherit
from transition import clock
import transition_previous as prior

OWNER = None
PACKAGE = None
READY = None
assembly, adopt167_169, publisher172 = prior.assembly, prior.adopt167_169, prior.publisher172
native_assignments = prior.native_assignments


def publisher146():
    import publication146
    return publication146.sample(datetime.now(timezone.utc))


def publisher170():
    return publication170.sample(datetime.now(timezone.utc))


def ready(api, head, seal):
    latest = max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda path: path.stat().st_mtime_ns)
    owner, inherited, fleet = map(checked, (OWNER, READY, head))
    old, current = Path(PACKAGE["path"]).parent, api["CURRENT"].parent
    need(head == bound(latest) and owner["ready"] == READY and inherited["package"] == PACKAGE
         and owner["new"]["program"] == str(old / "status_cycle.py") and not owner["producer_mutations"]
         and fleet["owner"] == "/root" and publisher170() is None,
         "different incumbent writer, fleet, or epoch 170 publication owner")
    row, = (item for item in fleet["epochs"] if item["epoch"] == 170)
    need(row["inventory_state"] == "missing" and row["no_live_producer_claimed"]
         and row["current_repair_owner"] == "/root",
         "epoch 170 already has a producer or canonical object")
    active, closed = native_assignments(fleet)
    config, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample, recovery = inherit(api, head, fleet, config, timer, clock)
    copies = {key: bound(current / Path(value["path"]).name) for key, value in inherited.items()
              if key != "package" and isinstance(value, dict) and "path" in value
              and Path(value["path"]).parent == old}
    return inherited | copies | publication170.ready_fields(current) | dict(
        package=seal, old_owner=OWNER, fleet=head, config=config, timer=timer,
        completed_sample=sample, sixteenth162_recovery_clock=recovery,
        protected_private_assignments=active, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), protected_167_publisher=adopt167_169.current(fleet),
        protected_172_publisher=publisher172())


def validate(api, proposed, seal):
    current = ready(api, proposed["fleet"], seal)
    need(current == proposed or proposed["completed_sample"] is None and current["completed_sample"] is not None
         and dict(current, completed_sample=None) == proposed, "epoch 170 writer clock or roster changed")
