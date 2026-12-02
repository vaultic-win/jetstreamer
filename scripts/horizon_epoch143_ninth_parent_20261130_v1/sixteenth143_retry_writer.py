"""Derive the cadence handoff for the accepted unreleased sixteenth hold."""

import argparse
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch166_bounded_reproduction")]

import capture_enrollment as capture
from sixteenth143_prefix import previous

OBSERVER = "sixteenth143_abort_observer.py"
READER = "sixteenth_hourly143.py"


def transition(version, owner, package, ready):
    return f'''"""Transfer the current writer clock after the sixteenth 143 hold abort."""
from pathlib import Path

from evidence import BASE, bound, checked, need
from sixteenth162_clock import inherit
from transition import clock
import sixteenth143_abort_observer as abort
import sixteenth_hourly143 as route
import transition_v{version} as prior

OWNER, PACKAGE, READY = {owner!r}, {package!r}, {ready!r}
V{version}_SHA, V{version}_SEAL = OWNER["sha256"], PACKAGE["sha256"]
assembly, adopt167_169, publisher172 = prior.assembly, prior.adopt167_169, prior.publisher172


def native_assignments(fleet):
    field = route.PROFILE.field
    row = fleet.get(field)
    if row and row["actor"]["producer_invocation_id"] == abort.ABORT_INVOCATION:
        failed, archived = abort.accepted_abort(route.PROFILE)
        abort.accepted_predecessor(row, failed, archived)
        fleet = dict(fleet, **{{field: dict(row, held_owner=archived)}})
    return prior.native_assignments(fleet)


def ready(api, head, seal):
    owner, inherited, fleet = map(checked, (OWNER, READY, head))
    old, current = Path(PACKAGE["path"]).parent, api["CURRENT"].parent
    newest = max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda p: p.stat().st_mtime_ns)
    need(head == bound(newest) and owner["ready"] == READY and inherited["package"] == PACKAGE
         and owner["new"]["program"] == str(old / "status_cycle.py") and not owner["producer_mutations"]
         and inherited["sixteenth_hourly143_reader"] == bound(old / "{READER}")
         and inherited["sixteenth_hourly143_contract"] == route.PROFILE.contract
         and fleet["all_active_status_reports_authenticated_readback"],
         "different sixteenth 143 handoff or incumbent clock")
    failed, archived = abort.accepted_abort(route.PROFILE)
    abort.accepted_predecessor(fleet[route.PROFILE.field], failed, archived)
    protected, closed = native_assignments(fleet)
    need(closed.get(route.PROFILE.unit) == abort.ABORT_INVOCATION and route.PROFILE.unit not in protected,
         "sixteenth 143 hold no longer matches its accepted terminal")
    config, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample, recovery = inherit(api, head, fleet, config, timer, clock)
    copies = {{key: bound(current / Path(value["path"]).name) for key, value in inherited.items()
              if key != "package" and isinstance(value, dict) and "path" in value
              and Path(value["path"]).parent == old}}
    return inherited | copies | dict(package=seal, old_owner=OWNER, fleet=head, config=config, timer=timer,
        completed_sample=sample, sixteenth162_recovery_clock=recovery,
        sixteenth143_held_abort=abort.ABORT, sixteenth143_abort_observer=bound(current / "{OBSERVER}"),
        protected_private_assignments=protected, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), protected_167_publisher=adopt167_169.current(fleet),
        protected_172_publisher=publisher172())


def validate(api, proposed, seal):
    fresh = ready(api, proposed["fleet"], seal)
    need(fresh == proposed or proposed["completed_sample"] is None and fresh["completed_sample"] is not None
         and dict(fresh, completed_sample=None) == proposed, "sixteenth 143 retry clock or live owner changed")
'''


def derive(owner, revision):
    active = capture.read(owner)
    inherited = capture.read(active["ready"])
    package = inherited["package"]
    root = Path(package["path"]).parent
    version = int(re.fullmatch(r"FAILED166_CADENCE_V([0-9]+)_ACTIVE.json", Path(owner["path"]).name)[1])
    successor = version + 1
    destination = root.with_name(f"tools-cold168-retry5-failed166-v{successor}-entry146")
    source = capture.package(package)
    capture.need(active["new"]["program"] == str(root / "status_cycle.py")
                 and not active["producer_mutations"] and OBSERVER not in source and READER in source,
                 "different or already updated sixteenth 143 writer parent")
    files = {name: value for name, value in source.items() if name not in ("SHA256SUMS", "SOURCE.json")}
    status, mode = source["status_cycle.py"]
    files["status_cycle.py"] = capture.lift(status.decode(), version, successor).encode(), mode
    reader, mode = source[READER]
    text = capture.once(reader.decode(), "import second_hourly143 as second",
                        "import second_hourly143 as second\nfrom sixteenth143_abort_observer import observe_retry, status_actor")
    text = capture.once(text, "    row = observe(context, PROFILE)", "    row = observe_retry(context, PROFILE)")
    text = capture.once(text, "    actor = checked(row[ACTOR_FIELD])",
                        "    actor = status_actor(row[ACTOR_FIELD], PROFILE, row.get(PROGRESS_FIELD))")
    text = capture.once(text, "checked(row['held_owner'])==row['actor']",
                        "status_actor(row['held_owner'], PROFILE, row.get('first_progress'))==row['actor']")
    files[READER] = text.encode(), mode
    files[OBSERVER] = (HERE / OBSERVER).read_bytes(), 0o444
    files[f"transition_v{successor}.py"] = transition(version, owner, package, active["ready"]).encode(), 0o444

    old_cutover, mode = source[f"cutover{version}.py"]
    cutover = re.sub(rf"(cutover|[vV])({version-1}|{version})(?!\d)",
                     lambda match: match[1] + str(int(match[2]) + 1), old_cutover.decode())
    former = capture.read(inherited["old_owner"])
    cutover = capture.once(cutover, capture.read(former["ready"])["package"]["sha256"], package["sha256"])
    cutover = capture.once(cutover, inherited["old_owner"]["sha256"], owner["sha256"])
    files[f"cutover{successor}.py"] = cutover.encode(), mode
    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        body, mode = source[name]
        marker = (repr(root.name) + ")").encode()
        capture.need(marker in body, "different writer allowlist in " + name)
        files[name] = body.replace(marker, f"{root.name!r}, {destination.name!r})".encode()), mode
    ledger = dict(source_commit=revision, preceding_writer=owner, preceding_package=package,
                  sixteenth143_held_abort_observer=OBSERVER)
    files["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    return destination, files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scratch", type=Path)
    args = parser.parse_args()
    capture.need(os.geteuid() == 0 and __debug__, "read access to the sealed writer parents is required")
    previous.published_source(__file__, HERE / OBSERVER)
    revision = previous.shared.git(HERE.parents[1], "rev-parse", "HEAD").decode().strip()
    pair = capture.parents()
    destination, files = derive(pair[1], revision)
    print(json.dumps(capture.stage_files(pair, args.scratch, destination, files), sort_keys=True))


if __name__ == "__main__":
    main()
