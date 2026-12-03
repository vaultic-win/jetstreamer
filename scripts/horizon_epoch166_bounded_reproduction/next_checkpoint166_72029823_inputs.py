"""Bind the signed 72,029,824–72,036,831 interval after independent verification."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from next_checkpoint166_inputs import (
    DECODER, checked_independent_predecessor, exact_file, runtime, save_bound_source, snapshot,
)
from following_prepare import save
from following166_verify import after_verified_prefix
from next166_enrollment import AFTER_VERIFIED, AFTER_72029823
from next166_terminal_event import verified_route

BOOT, END, UNIT = AFTER_72029823.boot, AFTER_72029823.end, AFTER_72029823.unit
STATE = runtime.RUNTIME / "epoch166-next-checkpoint-input-72029823-20261203-v1"
PREVIEW = dict(
    path="/home/sol/.jetstreamer-private/anza-epoch166-72036831-evidence-20261203/FOLLOWING_SIGNED_INPUTS.json",
    sha256="89f9d7705e95aefd5def0469889fa3ab67b88f7d7ad66e2840c3c467105d0aff",
)
GENERATIONS = ("1634787349444870", "1634787354460601")
need = runtime.need


def checked_proposal(pin, boot, end, generations):
    preview = runtime.read(pin)
    expected = (166, boot + 1, end, end - boot)
    need(preview["schema"] == "horizon-166-following-checkpoint-preview-v1"
         and tuple(preview[key] for key in ("epoch", "start", "last", "positions")) == expected
         and all(preview[key] is False for key in
                 ("predecessor_closed_and_verified", "replay_admitted", "publication_authorized"))
         and exact_file(DECODER["path"]) == DECODER,
         "different signed epoch 166 preview or native Vote decoder")
    points = [preview["bootstrap"], preview["terminal"]]
    checked = [snapshot(slot, point["metadata"], point["prefix"], point["vote"])
               for slot, point in zip((boot, end), points, strict=True)]
    objects = [obj for _, obj in checked]
    need([point for point, _ in checked] == points
         and tuple(obj["generation"] for obj in objects) == generations,
         "different signed epoch 166 snapshots")
    catalog = preview["catalog"]
    raw = Path(catalog["path"]).read_bytes()
    need(sha256(raw).hexdigest() == catalog["sha256"] and exact_file(catalog["path"]) == catalog,
         "different pinned epoch 166 catalog")
    listing = raw.decode().splitlines()
    names = [point["object"] for point in points]
    need(all(listing.count(name) == 1 for name in names)
         and listing.index(names[1]) == listing.index(names[0]) + 1,
         "epoch 166 signed snapshots are not adjacent in the pinned catalog")
    return preview, objects


def proposal():
    return checked_proposal(PREVIEW, BOOT, END, GENERATIONS)


def checked_binding(preview, objects, pin, prefix, previous_boot, boot, end):
    bootstrap, terminal = objects
    accepted, _ = runtime.document(prefix.state / "FULL_POH_ACCEPTED.json")
    proof = checked_independent_predecessor(prefix, accepted)
    prior = runtime.read(proof["source_pair"])
    left = preview["bootstrap"]
    previous = prior["checkpoints"][-1]
    runtime.stable(previous["prefix"]["path"], previous["prefix"]["sha256"])
    need(proof["source_pair"] == preview["prior_source"]
         and (prefix.boot, prefix.last) == (previous_boot, boot)
         and prior["terminal_object"] == bootstrap
         and all(left[key] == previous[key] for key in ("object", "bank_hash", "last_blockhash"))
         and left["prefix"]["sha256"] == previous["prefix"]["sha256"]
         and left["last_blockhash"] == proof["endpoint"],
         "the signed epoch 166 bootstrap differs from the exact verified predecessor")
    return dict(schema="anza-166-following-input-bound-v1", epoch=166, first_slot=boot + 1, last_slot=end,
                positions=end - boot, signed_preview=pin, accepted_predecessor=accepted,
                producer_terminal=proof["terminal"], bootstrap_object=bootstrap, terminal_object=terminal,
                checkpoints=[left, preview["terminal"]], predecessor_closed_and_verified=True,
                bootstrap_restored=False, replay_admitted=False, publication_authorized=False)


def binding():
    preview, objects = proposal()
    return checked_binding(preview, objects, PREVIEW, after_verified_prefix(independent=True),
                           AFTER_VERIFIED.boot, BOOT, END)


def checked_source():
    pin, source = runtime.document(STATE / "SIGNED_SOURCE_PAIR.json")
    need(source == binding(), "different bound epoch 166 successor input")
    event = runtime.read(source["producer_terminal"])
    return pin, dict(event, invocation=event["pid1"]["INVOCATION_ID"]), source["bootstrap_object"]


def projection():
    from next166_capacity import price
    from next_checkpoint166_capacity import check_drained_predecessor

    def predecessor(fleet, roster, disk, terminal):
        return check_drained_predecessor(fleet, roster, disk, terminal, scope=verified_route(AFTER_VERIFIED),
                                         field=AFTER_VERIFIED.field, account_name=AFTER_VERIFIED.account)

    return price(*checked_source(), boot=BOOT, end=END, unit=UNIT, check_predecessor=predecessor)


def bind():
    return save_bound_source(STATE, binding)


def admission_inputs(namespace):
    """Bind the namespace probe and the exact post-restore compiler inputs."""
    source, _, _ = checked_source()
    source_doc = runtime.read(source)
    state = AFTER_72029823.state
    root, root_doc = runtime.document(state / "SUCCESSOR_ROOT.json")
    inputs, _ = runtime.document(state / "sealed/deployment-seal-receipt.json")
    guard, guard_doc = runtime.document(runtime.RUNTIME / "epoch166-from-72029823-guard-20261203-v1"
                                       / "GUARD_QUALIFIED.json")
    bootstrap, boot_doc = runtime.document(STATE / "BOOTSTRAP_RESTORED.json")
    log, log_doc = runtime.document(state / "OBSERVER_LOG_PREPARED.json")
    unit = runtime.selected(inputs, UNIT)
    sealed_source = runtime.selected(inputs, "SIGNED_SOURCE_PAIR.json")
    observed = runtime.read(namespace)
    booking = runtime.read(boot_doc["booking"])
    exact = guard_doc["cases"]["exact"]["result"]
    need(Path(namespace["path"]).parent == state
         and root_doc["schema"] == "horizon-166-successor-root-v1"
         and root_doc["input_deployment"] == inputs and root_doc["replay_started"] is False
         and root_doc["predecessor_terminal"] == source_doc["producer_terminal"]
         and sealed_source["sha256"] == source["sha256"]
         and guard_doc["schema"] == "horizon-166-successor-guard-qualification-v1"
         and guard_doc["root"] == root and guard_doc["inputs"] == inputs
         and guard_doc["production_started"] is False and exact["validated"] is True and exact["unit"] == UNIT
         and boot_doc["schema"] == "horizon-166-generation-bootstrap-restored-v1" and boot_doc["slot"] == BOOT
         and boot_doc["replay_admitted"] is False and booking["source"] == source
         and booking["archive"]["generation"] == GENERATIONS[0]
         and log_doc["schema"] == "horizon-166-observer-log-prepared-v1"
         and log_doc["successor_root"] == root and log_doc["guard_qualification"] == guard
         and log_doc["initial_size"] == 0
         and observed["replay_started"] is False and observed["unit"] == unit
         and all(observed[key] == value for key, value in
                 dict(root=root, guard=guard, source=source, bootstrap=bootstrap).items()),
         "the epoch 166 namespace and successor qualification differ")
    return dict(schema="horizon-166-successor-admission-inputs-v1", root=root, inputs=inputs,
                guard=guard, namespace=namespace, bootstrap=bootstrap, append_log=log, unit=unit,
                replay_launch_authorized=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("preview", "check", "bind", "admission-inputs"))
    parser.add_argument("--namespace", nargs=2, metavar=("PATH", "SHA256"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact epoch 166 evidence owner")
    os.umask(0o077)
    need((args.namespace is not None) == (args.action == "admission-inputs"),
         "admission-inputs requires an exact namespace receipt")
    if args.action == "admission-inputs":
        namespace = dict(zip(("path", "sha256"), args.namespace, strict=True))
        result = save(AFTER_72029823.state / "ADMISSION_INPUTS.json", admission_inputs(namespace))
    else:
        result = {"preview": lambda: proposal()[0], "check": binding, "bind": bind}[args.action]()
    print(json.dumps(result, sort_keys=True), flush=True)
