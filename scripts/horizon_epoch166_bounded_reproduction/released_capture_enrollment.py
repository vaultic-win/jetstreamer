"""Enroll the retired epoch 166 capture with its corrected native receiver."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import capture_enrollment as capture
import capture_enrollment_runtime as route
from retire_released_capture import RETRY, qualified_generation, released_retry
from private_state_receiver import receiver

ADAPTER = capture.ADAPTER
need = route.need


def accepted_predecessor(row, retry, corrected, original):
    if row["phase"] == "drained":
        return route.identity(row) == route.identity(retry["drained_projection"])
    return (row["phase"] == "vacant" and row["unit"]["Id"] == route.UNIT
            and row["actor"] is None and row["terminal"] is None and row["grant"] is None
            and row["resource_credit_bytes"] == 0 and row["evidence"] in (corrected, original))


def admission_inputs(pair, ready, head, fleet, operator):
    pinned, adapter = qualified_generation()
    corrected = adapter["generation"]()
    pin = route.stable(route.STATE / RETRY)[0]
    retry = released_retry(pin, corrected)
    provider, _ = pair
    writer_member = route.selected(ready["package"], ADAPTER)
    provider_member = route.selected(provider, ADAPTER)
    source = route.read(route.selected(provider, "SOURCE.json"))
    _, body = receiver()
    unit = route.manager(route.UNIT)
    need(pinned == operator and ready["epoch166_capture_released_retry"] == pin
         and source["epoch166_capture_released_retry"] == pin
         and ready["epoch166_capture_observer"] == writer_member
         and writer_member["sha256"] == provider_member["sha256"] == sha256(body).hexdigest()
         and not unit["DropInPaths"]
         and Path(unit["FragmentPath"]).resolve(strict=True) == Path(corrected["unit_file"]["path"])
         and head == route.latest_fleet()
         and accepted_predecessor(fleet[route.FIELD], retry, corrected, route.generation()),
         "the current provider, writer, fleet and installed fragment do not bind the released retry")
    return pin, corrected


def derive_provider(parent, operator, body, pin, revision):
    root = Path(parent["path"]).parent
    version = int(root.name.removeprefix("issued-price-v"))
    target = root.with_name(f"issued-price-v{version + 1}")
    source = capture.package(parent)
    original = {name: raw for name, (raw, _) in source.items() if name.endswith(".py")}
    need(original[ADAPTER] != body, "corrected capture already in the provider")
    out = {name: (raw.replace(bytes(root), bytes(target)) if name.endswith(".py") else raw, mode)
           for name, (raw, mode) in source.items() if name != "SHA256SUMS"}
    out[ADAPTER] = body, source[ADAPTER][1]
    capture.propagate_member_hashes(original, out)
    ledger = json.loads(out["SOURCE.json"][0])
    ledger.update(revision=revision, prior_shared_price=parent, epoch166_capture_operator=operator,
                  epoch166_capture_released_retry=pin)
    out["SOURCE.json"] = json.dumps(ledger, sort_keys=True, indent=2).encode() + b"\n", 0o444
    return target, out


def writer_transition(version, owner, parent, old_ready, pin):
    return f'''"""Transfer the existing writer clock with the corrected epoch 166 observer."""
from pathlib import Path

from evidence import bound, checked, need
from sixteenth162_clock import inherit
from transition import clock
import capture_enrollment_runtime as capture
import transition_v{version} as prior

OWNER, PACKAGE, READY = {owner!r}, {parent!r}, {old_ready!r}
RELEASED_RETRY = {pin!r}
V{version}_SHA, V{version}_SEAL = OWNER["sha256"], PACKAGE["sha256"]
assembly, adopt167_169, publisher172 = prior.assembly, prior.adopt167_169, prior.publisher172
native_assignments = prior.native_assignments


def ready(api, head, seal):
    owner, inherited, fleet = map(checked, (OWNER, READY, head))
    old, current = Path(PACKAGE["path"]).parent, api["CURRENT"].parent
    retry = checked(RELEASED_RETRY)
    vacant = capture.observe(head)
    saved = fleet[capture.FIELD]
    drained = retry["drained_projection"]
    inventory = checked(fleet["authenticated_inventory"])
    epoch, = [row for row in inventory["entries"] if row["epoch"] == 166]
    need(head == capture.latest_fleet() and owner["ready"] == READY and inherited["package"] == PACKAGE
         and owner["new"]["program"] == str(old / "status_cycle.py") and not owner["producer_mutations"]
         and inherited["epoch166_capture_observer"] == bound(old / "{ADAPTER}")
         and inherited["epoch166_capture_observer"]["sha256"] != bound(current / "{ADAPTER}")["sha256"]
         and fleet["all_active_status_reports_authenticated_readback"] and epoch["state"] == "missing"
         and retry["schema"] == "horizon-166-released-startup-retry-v1" and not retry["replay_launch_authorized"]
         and capture.identity(vacant) == capture.identity(retry["vacancy"])
         and not vacant["unit"]["DropInPaths"]
         and str(Path(vacant["unit"]["FragmentPath"]).resolve(strict=True)) == vacant["evidence"]["unit_file"]["path"]
         and (capture.identity(saved) == capture.identity(drained)
              or saved["phase"] == "vacant" and saved["unit"]["Id"] == capture.UNIT
              and saved["actor"] is None and saved["terminal"] is None and saved["grant"] is None
              and not saved["resource_credit_bytes"]
              and saved["evidence"] in (vacant["evidence"], drained["evidence"])),
         "different source, protected vacancy or installed epoch 166 fragment")
    active, closed = native_assignments(fleet)
    need(capture.UNIT not in active and capture.UNIT not in closed, "capture is no longer a native vacancy")
    config, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample, recovery = inherit(api, head, fleet, config, timer, clock)
    copies = {{key: bound(current / Path(value["path"]).name) for key, value in inherited.items()
              if key != "package" and isinstance(value, dict) and "path" in value
              and Path(value["path"]).parent == old}}
    return inherited | copies | dict(package=seal, old_owner=OWNER, fleet=head, config=config, timer=timer,
        completed_sample=sample, sixteenth162_recovery_clock=recovery,
        epoch166_capture_observer=bound(current / "{ADAPTER}"), epoch166_capture_initial_vacancy=vacant,
        epoch166_capture_released_retry=RELEASED_RETRY,
        protected_private_assignments=active, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), protected_167_publisher=adopt167_169.current(fleet),
        protected_172_publisher=publisher172())


def validate(api, proposed, seal):
    fresh = ready(api, proposed["fleet"], seal)
    need(fresh == proposed or proposed["completed_sample"] is None and fresh["completed_sample"] is not None
         and dict(fresh, completed_sample=None) == proposed, "capture writer clock or protected roster changed")
'''


def derive_writer(owner, operator, body, pin, revision):
    active = route.read(owner)
    inherited = route.read(active["ready"])
    parent = inherited["package"]
    root = Path(parent["path"]).parent
    version = int(re.fullmatch(r"FAILED166_CADENCE_V(\d+)_ACTIVE.json", Path(owner["path"]).name)[1])
    successor = version + 1
    target = root.with_name(f"tools-cold168-retry5-failed166-v{successor}-entry146")
    source = capture.package(parent)
    need(active["new"]["program"] == str(root / "status_cycle.py") and not active["producer_mutations"]
         and inherited["epoch166_capture_observer"] == route.selected(parent, ADAPTER)
         and source[ADAPTER][0] != body, "different sealed cadence predecessor")
    out = {name: value for name, value in source.items() if name not in ("SHA256SUMS", "SOURCE.json")}
    status, mode = source["status_cycle.py"]
    out["status_cycle.py"] = capture.lift(status.decode(), version, successor).encode(), mode
    out[ADAPTER] = body, source[ADAPTER][1]
    out[f"transition_v{successor}.py"] = writer_transition(version, owner, parent, active["ready"], pin).encode(), 0o444

    old_cutover, mode = source[f"cutover{version}.py"]
    cutover = re.sub(rf"(cutover|[vV])({version-1}|{version})(?!\d)",
                     lambda match: match[1] + str(int(match[2]) + 1), old_cutover.decode())
    former = route.read(inherited["old_owner"])
    cutover = capture.once(cutover, route.read(former["ready"])["package"]["sha256"], parent["sha256"])
    cutover = capture.once(cutover, inherited["old_owner"]["sha256"], owner["sha256"])
    out[f"cutover{successor}.py"] = cutover.encode(), mode
    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        raw, mode = out[name]
        marker = (repr(root.name) + ")").encode()
        need(marker in raw, "different writer allowlist in " + name)
        out[name] = raw.replace(marker, (repr(root.name) + ", " + repr(target.name) + ")").encode()), mode
    ledger = dict(source_commit=revision, preceding_writer=owner, preceding_package=parent,
                  epoch166_capture_operator=operator, epoch166_capture_released_retry=pin)
    out["SOURCE.json"] = json.dumps(ledger, sort_keys=True, indent=2).encode() + b"\n", 0o444
    return target, out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("provider", "writer"))
    parser.add_argument("scratch", type=Path)
    parser.add_argument("revision")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "read access to the sealed native receipts is required")
    pair = capture.parents()
    operator, adapter = qualified_generation()
    pin = route.stable(route.STATE / RETRY)[0]
    released_retry(pin, adapter["generation"]())
    _, body = receiver()
    predecessor = pair[0] if args.kind == "provider" else pair[1]
    derive = derive_provider if args.kind == "provider" else derive_writer
    target, files = derive(predecessor, operator, body, pin, args.revision)
    print(json.dumps(capture.stage_files(pair, args.scratch, target, files), sort_keys=True))


if __name__ == "__main__":
    main()
