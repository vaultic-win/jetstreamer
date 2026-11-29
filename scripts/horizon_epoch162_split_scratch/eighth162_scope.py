"""Bind the eighth epoch 162 replay to the exact retained predecessor and input reads."""

import argparse
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from second_interval import bind, need, reference
from third_inputs import local_bootstrap, validate_previous, validate_source
from third_interval import successor_profile

RUNTIME = Path("/var/lib/jetstreamer/horizon_runtime_data")
PRIOR = RUNTIME / "epoch162-seventh-replay-20261129-v1"
BASE = RUNTIME / "epoch162-eighth-replay-20261129-v1"
STATE = RUNTIME / "epoch162-eighth-input-20261129-v1"
INPUT = Path("/home/sol/.jetstreamer-private/epoch162-eighth-input-20261129.LGHcys7M")
ALIAS = "/run/horizon-162-eighth-replay-v1"
UNIT = "horizon-qualify-162-eighth-replay-20261129-v1.service"
INVOCATION = "9868c7f37e8c44ed89dcacf94b4a81ed"
SLOTS = (70_032_960, 70_040_023)
GENERATIONS = (1634787244499860, 1634787251009643)
SIZES = (1801824579, 1803966445)
SUCCESS = "7ad2d189f7e94e70a38c781354912448"
PAIR = dict(path=str(INPUT / "CHECKPOINT_PAIR_METADATA.json"),
            sha256="935618c1ac00ccd2cd2510b3507307ba4f3cdcf5d3c51696977a68df4298cfcb")
INTERFACE = dict(path=str(PRIOR / "INTERFACE_54.json"),
                 sha256="586977e681d951b899c9ef557dc092848e2a36aa79956cb542cb2b5be6002c20")
RESIDENT = dict(path=str(INPUT / "RESIDENT_ORIGINALS.json"),
                sha256="52efcff56dffaa306e0f690cd14df13807d8338f66841d99de6dd35d87e3134e")
COVERAGE = dict(path=str(INPUT / "ORIGINAL_SLOT_COVERAGE.json"),
                 sha256="d0932a59ace50b2ae6d136724f384145a2e3750399ad830a6409f673b0257045")
READS = {
    "bootstrap": dict(path=str(STATE / "BOOTSTRAP_READ_COMPLETE.json"),
                      sha256="61f734044d5fadc8b7e971d0c36192a0c3661ac8d45632922a1156adeb883cad"),
    "terminal": dict(path=str(STATE / "TERMINAL_READ_COMPLETE.json"),
                     sha256="510a0e86b987ac4d62879708c8dd0bc1a7b88dd3fecd32481cd94927a778c3b9"),
}


def relocation(value):
    return (value.replace(PRIOR.name, BASE.name)
            .replace("horizon-162-seventh-replay-v1", "horizon-162-eighth-replay-v1")
            .replace("hold-162-seventh", "hold-162-eighth"))


def checked_inputs():
    pair = bind(PAIR)
    previous_interface = bind(INTERFACE)
    prior_scope = bind(previous_interface["scope"])
    end = bind(pair["seventh_closure"])
    held, grant = bind(end["held"]), bind(end["grant"])
    lease = reference(PRIOR / "split-v1/LEASE.json")
    old_read = bind(pair["bootstrap_read"])
    initial_ref = old_read["receipt"]
    history = bind(initial_ref)
    need(pair["epoch"] == 162
         and (pair["first"], pair["last"], pair["positions"]) == (SLOTS[0] + 1, SLOTS[1], 7063)
         and INVOCATION == held["producer_invocation_id"] == grant["iid"]
         and previous_interface["unit"] == held["producer_unit"]
         and prior_scope["last_slot"] == SLOTS[0]
         and prior_scope["terminal"]["terminal_witness"] == initial_ref
         and old_read["source"] == pair["bootstrap"] and old_read["exit"] == 0
         and end["held"] == grant["held"] and not end["complete_epoch"]
         and not end["canonical_writes"] and end["resource_credit_bytes"] == 0
         and not pair["publication_authorized"]
         and bind(lease)["profile"] == grant["profile"],
         "different seventh replay or checkpoint pair")
    validate_previous(end, history, SLOTS[0])
    image = Path(end["image_path"])
    image_stat = image.lstat()
    need(image.resolve(strict=True) == image and stat.S_ISREG(image_stat.st_mode)
         and image_stat.st_uid == 0 and image_stat.st_nlink == 1 and not image_stat.st_mode & 0o222
         and [image_stat.st_dev, image_stat.st_ino, image_stat.st_size] == end["image"] == held["mounts"]["image"]
         and not subprocess.check_output(["losetup", "-j", str(image)]).strip(),
         "predecessor archive image is not in closed custody")
    operator = bind(previous_interface["provider"])
    reader = previous_interface["reader"]
    need(operator["destination"] == str(PRIOR / "operator-54-v1")
         and reader == reference(Path(operator["destination"]) / "status162.py"),
         "unexpected seventh native observer")
    status = runpy.run_path(reader["path"])
    api = status["api"]()
    need(end["pid1"] == status["native_end"](api, held) and not api.CGROUP.exists(),
         "seventh producer is not drained or PID 1 evidence changed")

    resident, coverage = bind(RESIDENT), bind(COVERAGE)
    need(resident["scope"] == previous_interface["scope"] and resident["reused_in_place"]
         and resident["node"] == prior_scope["node"] and resident["worker"] == prior_scope["capped_worker"]
         and len(resident["originals"]) == len({row["source"] for row in resident["originals"]}) == 10
         and coverage["range"] == [pair["first"], pair["last"]]
         and (coverage["encoded_positions"], coverage["skip_positions"], coverage["indexed_bytes"]) == (6500, 563, 2288305911),
         "different original index evidence")
    for row in resident["originals"]:
        path = Path(row["source"])
        current = path.lstat()
        need(path.resolve(strict=True) == path and stat.S_ISREG(current.st_mode)
             and [current.st_dev, current.st_ino, current.st_size, current.st_ctime_ns, current.st_mtime_ns] == row["identity"],
             "retained original input changed " + str(path))

    reads = {name: bind(pin) for name, pin in READS.items()}
    terminal = bind(reads["terminal"]["receipt"])
    names = [Path(pair[name]["name"]).name for name in READS]
    for name, witness, slot, generation, size, filename in zip(
        READS, (history, terminal), SLOTS, GENERATIONS, SIZES, names, strict=True
    ):
        validate_source(pair[name], witness, slot, generation, size, filename)
        read = reads[name]
        event, booking = read["pid1"], bind(read["intent"])
        capacity = bind(booking["roster"])
        caps = booking["caps"]
        margin = booking["margins"]
        loan = booking["borrowed_reserve_used_bytes"]
        need(read["source"] == pair[name] and read["exit"] == 0
             and event["_PID"] == "1" and event["_UID"] == "0" and event["MESSAGE_ID"] == SUCCESS
             and read["unit"] == booking["unit"] == event["UNIT"]
             and booking["exclusive_lock_through_exit"] and booking["fits"] and capacity["fits"]
             and margin["home"] >= 0 and margin["cpu"] >= 0 and booking["pair"] == PAIR
             and (loan == 0 and margin["ram"] >= 0 or loan == caps["ram"] and margin["ram"] < 0)
             and capacity["seventh_162_accounting"]["owner"]["invocation_id"] == INVOCATION
             and capacity["seventh_162_accounting"]["phase"] == "terminal",
             "different completed input operation " + name)
    need(terminal["invocation_id"] == reads["terminal"]["pid1"]["INVOCATION_ID"]
         and terminal["schema"] == "horizon-162-eighth-independent-v156-bank-v1"
         and terminal["version"] == "1.2.0" and not terminal["payload_stored"],
         "different eighth terminal Bank read")
    snapshot, custody = local_bootstrap(pair["bootstrap"], history, inputs=INPUT, slot=SLOTS[0],
                                       generation=GENERATIONS[0], size=SIZES[0])
    need(custody == reads["bootstrap"]["receipt"], "different eighth bootstrap custody")
    return pair, prior_scope, snapshot, names, custody, history, terminal, reads["terminal"]["receipt"], lease, end, initial_ref


def sealed_profile(inputs):
    pair, prior, snapshot, names, custody, initial, terminal, terminal_ref, lease, previous, initial_ref = inputs
    guard_validation = reference(BASE / "static-proof-v1/NATIVE_GUARD_VALIDATED.json")
    proof = bind(guard_validation)
    deployment = bind(proof["seal"])
    need(deployment["destination"] == str(BASE / "static-v1")
         and not proof["production_started"]
         and [(case["name"], case["exit"]) for case in proof["cases"]] ==
             [("exact", 0), ("foreign-unit", 1), ("previous-unit", 1), ("other-root", 1), ("oversize", 1), ("low-floor", 1)]
         and all(proof[name] == reference(BASE / "static-v1" / name) for name in ("hold", "guard")),
         "native gate and guard are not qualified")
    layout = runpy.run_path(str(PRIOR / "operator-54-v1/layout.py"))
    save = layout["save"]
    checkpoints = BASE / "checkpoints.txt"
    name_pin = save(checkpoints, ("\n".join(names) + "\n").encode(), 0o444)
    profile = successor_profile(prior, names, snapshot, proof, SLOTS, PRIOR, BASE, ALIAS,
                                checkpoints, "hold-162-eighth", relocation)
    keep = ("node", "capped_worker", "producer_ram", "guard_ram", "producer_cpu_micros", "guard_cpu_micros",
            "tmpfs_bytes", "control_bytes", "mutable_image_bytes", "unreleased_predecessor",
            "postguard_predecessor", "failed_fifth_terminal", "closed_retry", "kernel_qualification")
    scope = dict(
        {key: prior[key] for key in keep}, schema="horizon-private-162-eighth-native-contract-v1",
        unit=UNIT, native_source=bind(reference(BASE / "static-v1/SOURCE.json"))["revision"],
        first_slot=pair["first"], last_slot=pair["last"], position_count=pair["positions"], profile=profile,
        previous=pair["seventh_closure"], previous_interface=INTERFACE, previous_held=previous["held"],
        previous_grant=previous["grant"], previous_lease=lease, checkpoint_names=name_pin, input_pair=PAIR,
        original_slot_coverage=COVERAGE, original_inodes=RESIDENT, input_verifications=list(READS.values()),
        gate_deployment=proof["seal"], guard_deployment=proof["seal"], native_guard_validation=guard_validation,
        first_hourly_gate=proof["hold"], first_hourly_guard=proof["guard"],
        bootstrap=dict(verified_local_custody=custody, witness=initial_ref,
                       bank_hash=initial["bank"]["bank_hash"], account_hash=initial["accounts_hash"],
                       archive_sha256=initial["raw_archive_readback"]["sha256"], generation=GENERATIONS[0]),
        terminal=dict(terminal_witness=terminal_ref, bank_hash=terminal["bank"]["bank_hash"],
                      accounts_hash=terminal["accounts_hash"], generation=GENERATIONS[1]),
        canonical_publication_authorized=False)
    return save(BASE / "SCOPE_54.json", scope, 0o400)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check-inputs", "stage-scope"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "run the epoch 162 input check as the operator")
    os.umask(0o077)
    checked = checked_inputs()
    if args.mode == "stage-scope":
        result = sealed_profile(checked)
    else:
        result = dict(pair=PAIR, bootstrap=READS["bootstrap"], terminal=READS["terminal"],
                      positions=checked[0]["positions"], production_started=False)
    print(json.dumps(result, sort_keys=True))
