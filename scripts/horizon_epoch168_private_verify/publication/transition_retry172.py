"""Replace only epoch 172's drained publisher on the surviving cadence."""

from datetime import datetime, timezone
from pathlib import Path

import publication167
import publication172
from publication172_bindings import ORIGINAL, REGISTRATION
from evidence import BASE, bound, checked, need
from sixteenth162_clock import inherit
from transition import clock
import transition_previous as prior

OWNER = None
PACKAGE = None
READY_SHA = None
assembly, adopt167_169 = prior.assembly, prior.adopt167_169
native_assignments = prior.native_assignments


def publisher172():
    return publication172.sample(datetime.now(timezone.utc))


def ready(api, head, seal):
    latest = max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda p: p.stat().st_mtime_ns)
    owner = checked(OWNER)
    inherited = checked(owner["ready"])
    old, current = Path(PACKAGE["path"]).parent, api["CURRENT"].parent
    need(head == bound(latest) and owner["ready"]["sha256"] == READY_SHA and inherited["package"] == PACKAGE
         and owner["new"]["program"] == str(old / "status_cycle.py")
         and all(inherited[name] == pin for name, pin in publication167.ready_fields(old).items())
         and inherited["publication172"] == ORIGINAL
         and inherited["publication172_reader"] == bound(old / "publication172.py")
         and inherited["publication172_bindings"] == bound(old / "publication172_bindings.py"),
         "different original epoch 172 writer")
    fleet = checked(head)
    epoch, = (row for row in fleet["epochs"] if row["epoch"] == 172)
    historical = REGISTRATION["historical_owner"]
    sample = publisher172()
    staged = REGISTRATION.get("retained_staged")
    if staged:
        object_readback = epoch["staged_delivery_readback"]
        need(epoch["inventory_state"] == "archive-only" and object_readback["etag"] == staged["etag"]
             and object_readback["size_bytes"] == staged["bytes"]
             and object_readback["invocation_id"] == historical["event"]["invocation"],
             "different epoch 172 staged archive or original readback invocation")
    else:
        need(epoch["inventory_state"] == "missing", "different epoch 172 inventory state")
    need(fleet["owner"] == "/root" and sample
         and sample["actor"] == historical["actor"] and sample["phase"] == "failed_drained"
         and sample["terminal"] == historical["event"]
         and all(epoch["epoch172_publication"].get(key) == value for key, value in sample.items()),
         "await the exact drained epoch 172 owner and authenticated inventory")
    active, closed = native_assignments(fleet)
    config, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    settled, recovery = inherit(api, head, fleet, config, timer, clock)
    copies = {name: bound(current / Path(ref["path"]).name) for name, ref in inherited.items()
              if name != "package" and isinstance(ref, dict) and "path" in ref and Path(ref["path"]).parent == old}
    return inherited | copies | publication172.ready_fields(current) | dict(
        package=seal, old_owner=OWNER, fleet=head, config=config, timer=timer,
        completed_sample=settled, sixteenth162_recovery_clock=recovery, publication172_original=ORIGINAL,
        protected_private_assignments=active, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), protected_167_publisher=adopt167_169.current(fleet),
        protected_172_publisher=sample)


def validate(api, proposed, seal):
    fresh = ready(api, proposed["fleet"], seal)
    need(fresh == proposed or proposed["completed_sample"] is None and fresh["completed_sample"] is not None
         and dict(fresh, completed_sample=None) == proposed, "epoch 172 retry changed the protected roster or clock")
