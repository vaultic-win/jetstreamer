"""Bind epoch 162 interval eleven to its completed predecessor and attested inputs."""

import argparse
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from second_interval import bind, need, reference
from third_inputs import local_bootstrap, validate_previous, validate_source
from third_interval import successor_profile
from eleventh162_source import BOOT, FIRST, INVOCATION as IID, LAST, PACKET, PREVIOUS as PRIOR, RT, bind_tenth, identity, save as save_pair

BASE = RT / "epoch162-eleventh-replay-20261130-v1"
STATE = RT / "epoch162-eleventh-input-20261130-v1"
PRIOR_PACKAGE = PRIOR / "operator-54-v1"
ALIAS = "/run/horizon-162-eleventh-replay-v1"
UNIT = "horizon-qualify-162-eleventh-replay-20261130-v1.service"
INTERFACE = dict(path=str(PRIOR / "INTERFACE_54.json"),
                 sha256="2f60de23d99bfccd302491fe6fdd70612b2ff0139bf5e13a12692cb3dd071b97")
STATIC = BASE / "static-proof-v1/NATIVE_GUARD_VALIDATED.json"
STATE_ROSTER_ADAPTER = RT / "epoch169-from-73293577-20261129-v1/input-operator-v1/stage.py"
KERNEL_SUCCESS = "7ad2d189f7e94e70a38c781354912448"
GENERATIONS = (1634787243872607, 1634787239959337)
SIZES = (1809566259, 1811750519)


def relocate(value):
    return (value.replace(PRIOR.name, BASE.name)
            .replace("horizon-162-tenth-replay-v1", "horizon-162-eleventh-replay-v1")
            .replace("hold-162-tenth", "hold-162-eleventh"))


def input_completion(api, action, source, phase):
    pin = reference(STATE / f"{action.upper()}_READ_COMPLETE.json")
    done = bind(pin)
    event = done["pid1"]
    booking = bind(done["intent"])
    roster = bind(booking["roster"])
    lane = roster["tenth_162_accounting"]
    owner = lane["owner"]
    need(done["source"] == source and done["exit"] == 0 and done["unit"] == booking["unit"]
         and event["MESSAGE_ID"] == KERNEL_SUCCESS
         and event == api["successful"](done["unit"])
         and booking["exclusive_lock_through_exit"] and roster["fits"]
         and min(booking["margins"].values()) >= 0
         and booking.get("borrowed_reserve_used_bytes", booking.get("resource_credit_bytes")) == 0
         and lane["phase"] in phase and lane["writer_enrolled"] and lane["charged"]
         and owner["invocation_id"] == IID, "changed input completion: " + action)
    return pin, done


def qualify_inputs():
    pair_pin = save_pair(PACKET / "CHECKPOINT_PAIR_METADATA.json", bind_tenth())
    pair = bind(pair_pin)
    prior = bind(INTERFACE)
    previous = bind(pair["tenth_closure"])
    prior_scope = bind(prior["scope"])
    held = bind(previous["held"])
    grant = bind(previous["grant"])
    lease = reference(PRIOR / "split-v1/LEASE.json")
    operator = bind(prior["provider"])
    need(pair["epoch"] == 162 and (pair["first"], pair["last"], pair["positions"]) == (FIRST, LAST, 7123)
         and prior["scope"] == pair["prior_scope"] and prior["unit"] == held["producer_unit"]
         and held["producer_invocation_id"] == grant["iid"] == IID
         and previous["held"] == pair["prior_held"] == grant["held"]
         and previous["grant"] == pair["prior_grant"] and bind(lease)["profile"] == grant["profile"]
         and operator["destination"] == str(PRIOR_PACKAGE)
         and prior["reader"] == reference(PRIOR_PACKAGE / "status162.py"),
         "changed tenth interface, owner, or lease")
    api = runpy.run_path(str(STATE_ROSTER_ADAPTER))
    bootstrap = bind(pair["bootstrap_witness"])
    need(prior_scope["terminal"]["terminal_witness"] == pair["bootstrap_witness"], "wrong tenth terminal witness")
    validate_previous(previous, bootstrap, BOOT)
    status = runpy.run_path(prior["reader"]["path"])
    native = status["api"]()
    need(previous["pid1"] == status["native_end"](native, held) and not native.CGROUP.exists(),
         "tenth producer has not drained")
    image = Path(previous["image_path"])
    need(not image.stat().st_mode & 0o222 and stat.S_ISREG(image.stat().st_mode)
         and not subprocess.check_output(["losetup", "-j", str(image)]).strip(),
         "tenth predecessor image is still attached")

    resident = bind(pair["resident"])
    coverage_source = bind(prior_scope["original_slot_coverage"])
    index = Path(pair["source_index"]["path"])
    need(resident["reused_in_place"] and resident["node"] == prior_scope["node"]
         and resident["worker"] == prior_scope["capped_worker"]
         and len(resident["originals"]) == len({row["source"] for row in resident["originals"]}) == 10
         and identity(index) == coverage_source["source_identity"]
         and reference(index) == pair["source_index"], "changed resident references")
    for row in resident["originals"]:
        need(identity(Path(row["source"])) == row["identity"], "changed resident original " + row["source"])

    boot_pin, boot_ok = input_completion(api, "bootstrap", pair["bootstrap"], ("worker", "terminal"))
    terminal_pin, terminal_ok = input_completion(api, "terminal", pair["terminal"], ("worker", "terminal"))
    terminal = bind(terminal_ok["receipt"])
    names = [Path(pair[side]["name"]).name for side in ("bootstrap", "terminal")]
    for args in zip((pair["bootstrap"], pair["terminal"]), (bootstrap, terminal),
                    (BOOT, LAST), GENERATIONS, SIZES, names, strict=True):
        validate_source(*args)
    need(terminal["invocation_id"] == terminal_ok["pid1"]["INVOCATION_ID"]
         and terminal["schema"] == "horizon-162-eleventh-independent-v156-bank-v1"
         and terminal["version"] == "1.2.0" and not terminal["payload_stored"],
         "different eleventh terminal Bank read")
    snapshot, custody = local_bootstrap(pair["bootstrap"], bootstrap, inputs=PACKET, slot=BOOT,
                                       generation=GENERATIONS[0], size=SIZES[0])
    need(custody == boot_ok["receipt"], "different eleventh bootstrap custody")
    return dict(pair=pair, pair_pin=pair_pin, prior=prior_scope, previous=previous, lease=lease,
                coverage_source=coverage_source, names=names, bootstrap=bootstrap, terminal=terminal,
                terminal_witness=terminal_ok["receipt"], snapshot=snapshot, custody=custody,
                inputs=[boot_pin, terminal_pin])


def stage_scope(inputs):
    proof_ref = reference(STATIC)
    proof = bind(proof_ref)
    deployment = bind(proof["seal"])
    need(deployment["destination"] == str(BASE / "static-v1") and not proof["production_started"]
         and [(case["name"], case["exit"]) for case in proof["cases"]] ==
             [("exact", 0), ("foreign-unit", 1), ("previous-unit", 1), ("other-root", 1),
              ("oversize", 1), ("low-floor", 1), ("bad-inventory", 1)]
         and all(proof[name] == reference(BASE / "static-v1" / name) for name in ("hold", "guard")),
         "native gate and guard qualification changed")
    save = runpy.run_path(str(PRIOR_PACKAGE / "layout.py"))["save"]
    checkpoints = BASE / "checkpoints.txt"
    checkpoint_pin = save(checkpoints, ("\n".join(inputs["names"]) + "\n").encode(), 0o444)
    pair = inputs["pair"]
    original = inputs["coverage_source"]
    coverage = save(BASE / "ORIGINAL_SLOT_COVERAGE.json", dict(
        schema="horizon-private162-eleventh-resident-slot-ranges-v1",
        range=[FIRST, LAST], positions=pair["positions"], encoded_positions=pair["encoded_positions"],
        skip_positions=pair["skipped_positions"], first_encoded=FIRST, last_encoded=LAST,
        indexed_bytes=pair["indexed_bytes"], source=pair["source_index"]["path"],
        source_identity=original["source_identity"], manifest=pair["source_index_manifest"],
        independent_raw_sha256=pair["source_index"]["sha256"], interval_raw_sha256=pair["interval_sha256"],
        resident=pair["resident"], pair=inputs["pair_pin"], car_bytes_replayed=False), 0o400)
    prior = inputs["prior"]
    profile = successor_profile(prior, inputs["names"], inputs["snapshot"], proof, (BOOT, LAST),
                                PRIOR, BASE, ALIAS, checkpoints, "hold-162-eleventh", relocate)
    preserve = ("node", "capped_worker", "producer_ram", "guard_ram", "producer_cpu_micros", "guard_cpu_micros",
                "tmpfs_bytes", "control_bytes", "mutable_image_bytes", "unreleased_predecessor",
                "postguard_predecessor", "failed_fifth_terminal", "closed_retry", "kernel_qualification")
    bootstrap, terminal = inputs["bootstrap"], inputs["terminal"]
    return save(BASE / "SCOPE_54.json", dict(
        {key: prior[key] for key in preserve}, schema="horizon-private-162-eleventh-native-contract-v1",
        unit=UNIT, native_source=bind(reference(BASE / "static-v1/SOURCE.json"))["revision"],
        first_slot=FIRST, last_slot=LAST, position_count=pair["positions"], profile=profile,
        previous=pair["tenth_closure"], previous_interface=INTERFACE, previous_held=inputs["previous"]["held"],
        previous_grant=inputs["previous"]["grant"], previous_lease=inputs["lease"],
        checkpoint_names=checkpoint_pin, input_pair=inputs["pair_pin"], original_slot_coverage=coverage,
        original_inodes=pair["resident"], input_verifications=inputs["inputs"], gate_deployment=proof["seal"],
        guard_deployment=proof["seal"], native_guard_validation=proof_ref, first_hourly_gate=proof["hold"],
        first_hourly_guard=proof["guard"],
        bootstrap=dict(verified_local_custody=inputs["custody"], witness=pair["bootstrap_witness"],
                       bank_hash=bootstrap["bank"]["bank_hash"], account_hash=bootstrap["accounts_hash"],
                       archive_sha256=bootstrap["raw_archive_readback"]["sha256"], generation=GENERATIONS[0]),
        terminal=dict(terminal_witness=inputs["terminal_witness"], bank_hash=terminal["bank"]["bank_hash"],
                      accounts_hash=terminal["accounts_hash"], generation=GENERATIONS[1]),
        archive_inventory=bind(proof["cases"][0]["plan"])["archive_inventory"],
        canonical_publication_authorized=False), 0o400)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check-inputs", "stage-scope"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "run the eleventh epoch 162 scope as the operator")
    os.umask(0o077)
    checked = qualify_inputs()
    result = stage_scope(checked) if args.mode == "stage-scope" else dict(
        pair=checked["pair_pin"], inputs=checked["inputs"], positions=checked["pair"]["positions"],
        production_started=False)
    print(json.dumps(result, sort_keys=True))
