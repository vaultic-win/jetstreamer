"""Inherit the sole writer clock while enrolling the retained epoch 146 publisher."""

from datetime import datetime, timezone
from pathlib import Path

from evidence import BASE, bound, checked, need
import mixed_assembly170_cadence as assembly170
import publication146
from sixteenth162_clock import inherit
from transition import clock
import transition_previous as prior

OWNER = None
PACKAGE = None
READY = None

assembly, adopt167_169, publisher172 = prior.assembly, prior.adopt167_169, prior.publisher172
native_assignments = prior.native_assignments


def publisher146():
    return publication146.sample(datetime.now(timezone.utc))


def ready(api, head, seal):
    latest = max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda path: path.stat().st_mtime_ns)
    owner, inherited, fleet = map(checked, (OWNER, READY, head))
    old, current = Path(PACKAGE["path"]).parent, api["CURRENT"].parent
    need(head == bound(latest) and owner["ready"] == READY and inherited["package"] == PACKAGE
         and owner["new"]["program"] == str(old / "status_cycle.py") and not owner["producer_mutations"]
         and fleet["owner"] == "/root" and publisher146() is None,
         "different incumbent writer, fleet or epoch 146 publication owner")
    epoch, = (entry for entry in fleet["epochs"] if entry["epoch"] == 146)
    need(epoch["inventory_state"] == "missing" and epoch["no_live_producer_claimed"]
         and epoch["current_repair_owner"] == "/root", "epoch 146 local terminal or missing inventory changed")
    active, closed = native_assignments(fleet)
    config, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample, recovery = inherit(api, head, fleet, config, timer, clock)
    copies = {key: bound(current / Path(value["path"]).name) for key, value in inherited.items()
              if key != "package" and isinstance(value, dict) and "path" in value
              and Path(value["path"]).parent == old}
    return inherited | copies | publication146.ready_fields(current) | dict(
        package=seal, old_owner=OWNER, fleet=head, config=config, timer=timer,
        completed_sample=sample, sixteenth162_recovery_clock=recovery,
        protected_private_assignments=active, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), protected_167_publisher=adopt167_169.current(fleet),
        protected_172_publisher=publisher172(), protected_170_assembly=assembly170.identity(assembly170.observe()))


def validate(api, proposed, seal):
    fresh = ready(api, proposed["fleet"], seal)
    need(fresh == proposed or proposed["completed_sample"] is None and fresh["completed_sample"] is not None
         and dict(fresh, completed_sample=None) == proposed, "epoch 146 writer clock or owner changed")
