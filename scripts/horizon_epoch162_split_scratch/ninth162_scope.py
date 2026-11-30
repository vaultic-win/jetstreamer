"""Bind the ninth epoch 162 replay to the exact retained predecessor and input reads."""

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
PRIOR = RUNTIME / "epoch162-eighth-replay-20261129-v1"
BASE = RUNTIME / "epoch162-ninth-replay-20261130-v1"
STATE = RUNTIME / "epoch162-ninth-input-20261130-v1"
INPUT = Path("/home/sol/.jetstreamer-private/epoch162-ninth-input-20261130.CgA6AYLK")
ALIAS = "/run/horizon-162-ninth-replay-v1"
UNIT = "horizon-qualify-162-ninth-replay-20261130-v1.service"
INVOCATION = "26057698abea4e68b32b32ac5e612426"
SLOTS = (70_040_023, 70_046_940)
GENERATIONS = (1634787251009643, 1634787216756132)
SIZES = (1803966445, 1806581309)
SUCCESS = "7ad2d189f7e94e70a38c781354912448"
PAIR = dict(path=str(INPUT / "CHECKPOINT_PAIR_METADATA.json"),
            sha256="3e15e4fb5fa6bd30191ff082d1ef4f375ccf5e031f8cf70eef5abe61b5cebead")
INTERFACE = dict(path=str(PRIOR / "INTERFACE_54.json"),
                 sha256="c26a10db8c91a921c02182bb36ba5b58675d1aad459d21284f82229117fa3897")
RESIDENT = dict(path=str(INPUT / "RESIDENT_ORIGINALS.json"),
                sha256="0490d20fd5e6415a371d68b4ceeef2a60eb125b6dffa5cd907caacd7affe39e0")
COVERAGE = dict(path=str(INPUT / "ORIGINAL_SLOT_COVERAGE.json"),
                 sha256="ab9b1691fa00e25cd6d2c489a0e97a87850d8ce2fc6f35c5fcb52db58051dbbf")
TERMINAL_READ = dict(path=str(STATE/"TERMINAL_READ_COMPLETE.json"),
                     sha256="eece8bc8515b82f8901d9567e07a6c8c132d81f84d7382a13ab6c63aa6e0a31f")


def read_references():
    bootstrap = STATE/"BOOTSTRAP_READ_COMPLETE.json"
    st = bootstrap.lstat()
    need(stat.S_ISREG(st.st_mode) and not st.st_mode & 0o222 and st.st_uid == 0 and st.st_nlink == 1,
         "bootstrap completion is not in controller custody")
    return {"bootstrap": reference(bootstrap), "terminal": TERMINAL_READ}


def relocation(value):
    return (value.replace(PRIOR.name, BASE.name)
            .replace("horizon-162-eighth-replay-v1", "horizon-162-ninth-replay-v1")
            .replace("hold-162-eighth", "hold-162-ninth"))


def checked_inputs():
    pair = bind(PAIR)
    previous_interface = bind(INTERFACE)
    prior_scope = bind(previous_interface["scope"])
    end = bind(pair["eighth_closure"])
    held, grant = bind(end["held"]), bind(end["grant"])
    lease = reference(PRIOR / "split-v1/LEASE.json")
    old_read = bind(pair["bootstrap_read"])
    initial_ref = old_read["receipt"]
    history = bind(initial_ref)
    need(pair["epoch"] == 162
         and (pair["first"], pair["last"], pair["positions"]) == (SLOTS[0] + 1, SLOTS[1], 6917)
         and INVOCATION == held["producer_invocation_id"] == grant["iid"]
         and previous_interface["unit"] == held["producer_unit"]
         and prior_scope["last_slot"] == SLOTS[0]
         and prior_scope["terminal"]["terminal_witness"] == initial_ref
         and old_read["source"] == pair["bootstrap"] and old_read["exit"] == 0
         and end["held"] == grant["held"] and not end["complete_epoch"]
         and not end["canonical_writes"] and end["resource_credit_bytes"] == 0
         and not pair["archive_publication_authorized"]
         and bind(lease)["profile"] == grant["profile"],
         "different eighth replay or checkpoint pair")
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
    need(operator["destination"] == str(PRIOR / "operator-54-v2")
         and reader == reference(Path(operator["destination"]) / "status162.py"),
         "unexpected eighth native observer")
    status = runpy.run_path(reader["path"])
    api = status["api"]()
    need(end["pid1"] == status["native_end"](api, held) and not api.CGROUP.exists(),
         "eighth producer is not drained or PID 1 evidence changed")

    resident, coverage = bind(RESIDENT), bind(COVERAGE)
    need(resident["scope"] == previous_interface["scope"] and resident["reused_in_place"]
         and resident["node"] == prior_scope["node"] and resident["worker"] == prior_scope["capped_worker"]
         and len(resident["originals"]) == len({row["source"] for row in resident["originals"]}) == 10
         and coverage["range"] == [pair["first"], pair["last"]]
         and (coverage["encoded_positions"], coverage["skip_positions"], coverage["indexed_bytes"]) == (6300, 617, 2277806772),
         "different original index evidence")
    for row in resident["originals"]:
        path = Path(row["source"])
        current = path.lstat()
        need(path.resolve(strict=True) == path and stat.S_ISREG(current.st_mode)
             and [current.st_dev, current.st_ino, current.st_size, current.st_ctime_ns, current.st_mtime_ns] == row["identity"],
             "retained original input changed " + str(path))

    refs = read_references()
    reads = {name: bind(pin) for name, pin in refs.items()}
    terminal = bind(reads["terminal"]["receipt"])
    names = [Path(pair[name]["name"]).name for name in refs]
    for name, witness, slot, generation, size, filename in zip(
        refs, (history, terminal), SLOTS, GENERATIONS, SIZES, names, strict=True
    ):
        validate_source(pair[name], witness, slot, generation, size, filename)
        read = reads[name]
        event, booking = read["pid1"], bind(read["intent"])
        current = subprocess.check_output(["journalctl", "-q", "--no-pager", "-o", "json", "--cursor="+event["__CURSOR"],
                                           "-n", "1", "_PID=1", "_UID=0", "UNIT="+read["unit"],
                                           "INVOCATION_ID="+event["INVOCATION_ID"], "MESSAGE_ID="+SUCCESS], timeout=20)
        need(json.loads(current) == event, "different native input completion")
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
             and capacity["eighth_162_accounting"]["owner"]["invocation_id"] == INVOCATION
             and capacity["eighth_162_accounting"]["phase"] == "terminal",
             "different completed input operation " + name)
    need(terminal["invocation_id"] == reads["terminal"]["pid1"]["INVOCATION_ID"]
         and terminal["schema"] == "horizon-162-ninth-independent-v156-bank-v1"
         and terminal["version"] == "1.2.0" and not terminal["payload_stored"],
         "different ninth terminal Bank read")
    snapshot, custody = local_bootstrap(pair["bootstrap"], history, inputs=INPUT, slot=SLOTS[0],
                                       generation=GENERATIONS[0], size=SIZES[0])
    need(custody == reads["bootstrap"]["receipt"], "different ninth bootstrap custody")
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
    layout = runpy.run_path(str(PRIOR / "operator-54-v2/layout.py"))
    save = layout["save"]
    checkpoints = BASE / "checkpoints.txt"
    name_pin = save(checkpoints, ("\n".join(names) + "\n").encode(), 0o444)
    profile = successor_profile(prior, names, snapshot, proof, SLOTS, PRIOR, BASE, ALIAS,
                                checkpoints, "hold-162-ninth", relocation)
    keep = ("node", "capped_worker", "producer_ram", "guard_ram", "producer_cpu_micros", "guard_cpu_micros",
            "tmpfs_bytes", "control_bytes", "mutable_image_bytes", "unreleased_predecessor",
            "postguard_predecessor", "failed_fifth_terminal", "closed_retry", "kernel_qualification")
    scope = dict(
        {key: prior[key] for key in keep}, schema="horizon-private-162-ninth-native-contract-v1",
        unit=UNIT, native_source=bind(reference(BASE / "static-v1/SOURCE.json"))["revision"],
        first_slot=pair["first"], last_slot=pair["last"], position_count=pair["positions"], profile=profile,
        previous=pair["eighth_closure"], previous_interface=INTERFACE, previous_held=previous["held"],
        previous_grant=previous["grant"], previous_lease=lease, checkpoint_names=name_pin, input_pair=PAIR,
        original_slot_coverage=COVERAGE, original_inodes=RESIDENT, input_verifications=list(read_references().values()),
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
        result = dict(pair=PAIR, bootstrap=read_references()["bootstrap"], terminal=TERMINAL_READ,
                      positions=checked[0]["positions"], production_started=False)
    print(json.dumps(result, sort_keys=True))
