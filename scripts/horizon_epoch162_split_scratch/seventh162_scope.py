"""Bind the seventh epoch 162 replay to the exact retained predecessor and input reads."""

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
PRIOR = RUNTIME / "epoch162-sixth-replay-20261128-v1"
BASE = RUNTIME / "epoch162-seventh-replay-20261129-v1"
STATE = RUNTIME / "epoch162-seventh-input-20261129-v1"
INPUT = Path("/home/sol/.jetstreamer-private/epoch162-seventh-input-20261129.KfbCgcNa")
ALIAS = "/run/horizon-162-seventh-replay-v1"
UNIT = "horizon-qualify-162-seventh-replay-20261129-v1.service"
INVOCATION = "e4d4cd1c8c1e4428b6802f08b63a44a7"
SLOTS = (70_025_974, 70_032_960)
GENERATIONS = (1634787218491363, 1634787244499860)
SIZES = (1797528105, 1801824579)
SUCCESS = "7ad2d189f7e94e70a38c781354912448"
PAIR = dict(path=str(INPUT / "CHECKPOINT_PAIR.json"),
            sha256="2cbffb322af7856dd620d9284d90519ea8d12039d984390fc2c75fcc49b836c4")
INTERFACE = dict(path=str(PRIOR / "INTERFACE_54_v3.json"),
                 sha256="8eec5f3c3dc3efff522187bcccb39685792d01c77bfe92d690af6947594ebb29")
RESIDENT = dict(path=str(INPUT / "RESIDENT_ORIGINALS.json"),
                sha256="7939c9677475f94c6c9654b807605dd3350ac514fad9d719add958c07873f8b9")
COVERAGE = dict(path=str(INPUT / "ORIGINAL_SLOT_COVERAGE.json"),
                 sha256="7d97ca19071bbe9d84a08a9196447df83430b0e9fcbeb89c4338b9aa6c628ff9")
READS = {
    "bootstrap": dict(path=str(STATE / "BOOTSTRAP_READ_COMPLETE.json"),
                      sha256="5b862ec0039a366d458329f99a6b7656fdbd48f856033fe6453669016722c5d2"),
    "terminal": dict(path=str(STATE / "TERMINAL_READ_COMPLETE.json"),
                     sha256="17d6f4cf7bc71695c5e808ab62ec21e60a7a363144497f651a1b7659bde372e5"),
}


def relocation(value):
    return (value.replace(PRIOR.name, BASE.name)
            .replace("horizon-162-sixth-replay-v1", "horizon-162-seventh-replay-v1")
            .replace("hold-162-sixth", "hold-162-seventh"))


def checked_inputs():
    pair = bind(PAIR)
    previous_interface = bind(INTERFACE)
    prior_scope = bind(pair["previous_scope"])
    end = bind(pair["predecessor_custody"])
    lease = reference(PRIOR / "split-v1/LEASE.json")
    held, grant = bind(pair["sixth_held"]), bind(pair["sixth_grant"])
    history = bind(pair["prior_native_bank"])
    need(pair["epoch"] == 162 and (pair["first"], pair["last"], pair["positions"]) == (SLOTS[0] + 1, SLOTS[1], 6986)
         and pair["sixth_iid"] == INVOCATION == held["producer_invocation_id"] == grant["iid"]
         and previous_interface["scope"] == pair["previous_scope"]
         and previous_interface["unit"] == held["producer_unit"]
         and prior_scope["last_slot"] == SLOTS[0]
         and prior_scope["terminal"]["terminal_witness"] == pair["prior_native_bank"]
         and end["held"] == grant["held"] == pair["sixth_held"] and end["grant"] == pair["sixth_grant"]
         and not end["complete_epoch"] and not end["canonical_writes"] and end["resource_credit_bytes"] == 0
         and not pair["publication_authorized"]
         and bind(lease)["profile"] == grant["profile"],
         "different sixth replay or checkpoint pair")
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
    need(operator["destination"] == str(PRIOR / "operator-54-v3")
         and reader == reference(Path(operator["destination"]) / "status162.py"),
         "unexpected sixth native observer")
    status = runpy.run_path(reader["path"])
    api = status["api"]()
    need(end["pid1"] == status["native_end"](api, held) and not api.CGROUP.exists(),
         "sixth producer is not drained or PID 1 evidence changed")

    resident, coverage = bind(RESIDENT), bind(COVERAGE)
    need(resident["scope"] == pair["previous_scope"] and resident["reused_in_place"]
         and resident["node"] == prior_scope["node"] and resident["worker"] == prior_scope["capped_worker"]
         and len(resident["originals"]) == len({row["source"] for row in resident["originals"]}) == 10
         and coverage["range"] == [pair["first"], pair["last"]]
         and (coverage["encoded_positions"], coverage["skip_positions"], coverage["indexed_bytes"]) == (6400, 586, 2188784739),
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
        event, intent = read["pid1"], bind(read["intent"])
        quote = bind(intent["quote"])
        profile = quote["profiles"][name]
        need(read["source"] == pair[name] == intent["source"] and read["exit"] == 0
             and event["_PID"] == "1" and event["_UID"] == "0" and event["MESSAGE_ID"] == SUCCESS
             and read["unit"] == intent["unit"] == event["UNIT"]
             and intent["exclusive_lock_through_exit"] and profile["within_limits"]
             and min(profile["margin"].values()) >= 0 and quote["pair"] == PAIR,
             "different completed input operation " + name)
    need(terminal["invocation_id"] == reads["terminal"]["pid1"]["INVOCATION_ID"]
         and terminal["schema"] == "horizon-162-seventh-independent-v156-bank-v1"
         and terminal["version"] == "1.2.0" and not terminal["payload_stored"],
         "different seventh terminal Bank read")
    snapshot, custody = local_bootstrap(pair["bootstrap"], history, inputs=INPUT, slot=SLOTS[0],
                                       generation=GENERATIONS[0], size=SIZES[0])
    need(custody == reads["bootstrap"]["receipt"], "different seventh bootstrap custody")
    return pair, prior_scope, snapshot, names, custody, history, terminal, reads["terminal"]["receipt"], lease


def sealed_profile(inputs):
    pair, prior, snapshot, names, custody, initial, terminal, terminal_ref, lease = inputs
    guard_validation = reference(BASE / "static-proof-v1/NATIVE_GUARD_VALIDATED.json")
    proof = bind(guard_validation)
    deployment = bind(proof["seal"])
    need(deployment["destination"] == str(BASE / "static-v1")
         and not proof["production_started"]
         and [(case["name"], case["exit"]) for case in proof["cases"]] ==
             [("exact", 0), ("foreign-unit", 1), ("previous-unit", 1), ("other-root", 1), ("oversize", 1), ("low-floor", 1)]
         and all(proof[name] == reference(BASE / "static-v1" / name) for name in ("hold", "guard")),
         "native gate and guard are not qualified")
    layout = runpy.run_path(str(PRIOR / "operator-54-v3/layout.py"))
    save = layout["save"]
    checkpoints = BASE / "checkpoints.txt"
    name_pin = save(checkpoints, ("\n".join(names) + "\n").encode(), 0o444)
    profile = successor_profile(prior, names, snapshot, proof, SLOTS, PRIOR, BASE, ALIAS,
                                checkpoints, "hold-162-seventh", relocation)
    keep = ("node", "capped_worker", "producer_ram", "guard_ram", "producer_cpu_micros", "guard_cpu_micros",
            "tmpfs_bytes", "control_bytes", "mutable_image_bytes", "unreleased_predecessor",
            "postguard_predecessor", "failed_fifth_terminal", "closed_retry", "kernel_qualification")
    scope = dict(
        {key: prior[key] for key in keep}, schema="horizon-private-162-seventh-native-contract-v1",
        unit=UNIT, native_source=bind(reference(BASE / "static-v1/SOURCE.json"))["revision"],
        first_slot=pair["first"], last_slot=pair["last"], position_count=pair["positions"], profile=profile,
        previous=pair["predecessor_custody"], previous_interface=INTERFACE, previous_held=pair["sixth_held"],
        previous_grant=pair["sixth_grant"], previous_lease=lease, checkpoint_names=name_pin, input_pair=PAIR,
        original_slot_coverage=COVERAGE, original_inodes=RESIDENT, input_verifications=list(READS.values()),
        gate_deployment=proof["seal"], guard_deployment=proof["seal"], native_guard_validation=guard_validation,
        first_hourly_gate=proof["hold"], first_hourly_guard=proof["guard"],
        bootstrap=dict(verified_local_custody=custody, witness=pair["prior_native_bank"],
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
