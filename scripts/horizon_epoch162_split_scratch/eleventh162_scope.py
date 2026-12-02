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
from eleventh162_source import BOOT, FIRST, INVOCATION as IID, LAST, PACKET, PREVIOUS as PRIOR, RT, ELEVENTH, bind_previous, identity, replay_name, save as save_pair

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


def input_fit(booking, roster):
    if "physical" not in booking:
        return roster["fits"]
    caps = booking["caps"]
    physical = booking["physical"]
    available = booking["available_home"]
    return (booking["fits"] is True and roster["ram_margin"] >= 0
            and roster["fits"] == (roster["ram_margin"] >= 0 and roster["home_margin"] >= 0)
            and 0 < available <= roster["available_home"]
            and booking["floor"] == physical["required"] >= physical["live_floor"]
            and booking["margins"]["home"] == available - physical["required"] - (82 << 20) - caps["home"])


def input_completion(api, action, source, phase, interval=ELEVENTH):
    pin = reference(RT / interval.packet.name / f"{action.upper()}_READ_COMPLETE.json")
    done = bind(pin)
    event = done["pid1"]
    booking = bind(done["intent"])
    roster = bind(booking["roster"])
    lane = roster[f"{interval.previous}_162_accounting"]
    owner = lane["owner"]
    need(done["source"] == source and done["exit"] == 0 and done["unit"] == booking["unit"]
         and event["MESSAGE_ID"] == KERNEL_SUCCESS
         and event == api["successful"](done["unit"])
         and booking["exclusive_lock_through_exit"] and input_fit(booking, roster)
         and min(booking["margins"].values()) >= 0
         and booking.get("borrowed_reserve_used_bytes", booking.get("resource_credit_bytes")) == 0
         and lane["phase"] in phase and lane["writer_enrolled"] and lane["charged"]
         and owner["invocation_id"] == interval.invocation, "changed input completion: " + action)
    return pin, done


def predecessor_package(interval, interface):
    version = 2 if Path(interface["path"]).name == "INTERFACE_54_V2.json" else 1
    return interval.predecessor / f"operator-54-v{version}"


def qualify_inputs(interval=ELEVENTH, interface=INTERFACE, sizes=SIZES):
    prior_package = predecessor_package(interval, interface)
    generations = (int(interval.bootstrap_generation), int(interval.terminal_generation))
    first = interval.boot + 1
    pair_pin = save_pair(interval.packet / "CHECKPOINT_PAIR_METADATA.json", bind_previous(interval))
    pair = bind(pair_pin)
    prior = bind(interface)
    previous = bind(pair[f"{interval.previous}_closure"])
    prior_scope = bind(prior["scope"])
    held = bind(previous["held"])
    grant = bind(previous["grant"])
    lease = reference(interval.predecessor / "split-v1/LEASE.json")
    operator = bind(prior["provider"])
    need(pair["epoch"] == 162 and (pair["first"], pair["last"], pair["positions"]) == (first, interval.last, interval.last-interval.boot)
         and prior["scope"] == pair["prior_scope"] and prior["unit"] == held["producer_unit"]
         and held["producer_invocation_id"] == grant["iid"] == interval.invocation
         and previous["held"] == pair["prior_held"] == grant["held"]
         and previous["grant"] == pair["prior_grant"] and bind(lease)["profile"] == grant["profile"]
         and operator["destination"] == str(prior_package)
         and prior["reader"] == reference(prior_package / "status162.py"),
         "changed preceding interface, owner, or lease")
    api = runpy.run_path(str(STATE_ROSTER_ADAPTER))
    bootstrap = bind(pair["bootstrap_witness"])
    need(prior_scope["terminal"]["terminal_witness"] == pair["bootstrap_witness"], "wrong preceding terminal witness")
    validate_previous(previous, bootstrap, interval.boot)
    status = runpy.run_path(prior["reader"]["path"])
    native = status["api"]()
    need(previous["pid1"] == status["native_end"](native, held) and not native.CGROUP.exists(),
         "preceding producer has not drained")
    image = Path(previous["image_path"])
    need(not image.stat().st_mode & 0o222 and stat.S_ISREG(image.stat().st_mode)
         and not subprocess.check_output(["losetup", "-j", str(image)]).strip(),
         "predecessor image is still attached")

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

    boot_pin, boot_ok = input_completion(api, "bootstrap", pair["bootstrap"], ("worker", "terminal"), interval)
    terminal_pin, terminal_ok = input_completion(api, "terminal", pair["terminal"], ("worker", "terminal"), interval)
    terminal = bind(terminal_ok["receipt"])
    names = [Path(pair[side]["name"]).name for side in ("bootstrap", "terminal")]
    for args in zip((pair["bootstrap"], pair["terminal"]), (bootstrap, terminal),
                    (interval.boot, interval.last), generations, sizes, names, strict=True):
        validate_source(*args)
    need(terminal["invocation_id"] == terminal_ok["pid1"]["INVOCATION_ID"]
         and terminal["schema"] == interval.bank_schema
         and terminal["version"] == "1.2.0" and not terminal["payload_stored"],
         "different checkpoint terminal Bank read")
    snapshot, custody = local_bootstrap(pair["bootstrap"], bootstrap, inputs=interval.packet, slot=interval.boot,
                                       generation=generations[0], size=sizes[0])
    need(custody == boot_ok["receipt"], "different checkpoint bootstrap custody")
    return dict(pair=pair, pair_pin=pair_pin, prior=prior_scope, previous=previous, lease=lease,
                coverage_source=coverage_source, names=names, bootstrap=bootstrap, terminal=terminal,
                terminal_witness=terminal_ok["receipt"], snapshot=snapshot, custody=custody,
                inputs=[boot_pin, terminal_pin])


def stage_scope(inputs, interval=ELEVENTH, interface=INTERFACE):
    base = RT / replay_name(interval.name)
    prior_package = predecessor_package(interval, interface)
    unit = f"horizon-qualify-{base.name.removeprefix('epoch')}.service"
    alias = f"/run/horizon-162-{interval.name}-replay-v1"
    first = interval.boot + 1
    generations = (int(interval.bootstrap_generation), int(interval.terminal_generation))

    def rename_projection(value):
        return (value.replace(interval.predecessor.name, base.name)
                .replace(f"horizon-162-{interval.previous}-replay-v1", f"horizon-162-{interval.name}-replay-v1")
                .replace(f"hold-162-{interval.previous}", f"hold-162-{interval.name}"))
    proof_ref = reference(base / "static-proof-v1/NATIVE_GUARD_VALIDATED.json")
    proof = bind(proof_ref)
    deployment = bind(proof["seal"])
    need(deployment["destination"] == str(base / "static-v1") and not proof["production_started"]
         and [(case["name"], case["exit"]) for case in proof["cases"]] ==
             [("exact", 0), ("foreign-unit", 1), ("previous-unit", 1), ("other-root", 1),
              ("oversize", 1), ("low-floor", 1), ("bad-inventory", 1)]
         and all(proof[name] == reference(base / "static-v1" / name) for name in ("hold", "guard")),
         "native gate and guard qualification changed")
    save = runpy.run_path(str(prior_package / "layout.py"))["save"]
    checkpoints = base / "checkpoints.txt"
    checkpoint_pin = save(checkpoints, ("\n".join(inputs["names"]) + "\n").encode(), 0o444)
    pair = inputs["pair"]
    original = inputs["coverage_source"]
    coverage = save(base / "ORIGINAL_SLOT_COVERAGE.json", dict(
        schema=f"horizon-private162-{interval.name}-resident-slot-ranges-v1",
        range=[first, interval.last], positions=pair["positions"], encoded_positions=pair["encoded_positions"],
        skip_positions=pair["skipped_positions"], first_encoded=first, last_encoded=interval.last,
        indexed_bytes=pair["indexed_bytes"], source=pair["source_index"]["path"],
        source_identity=original["source_identity"], manifest=pair["source_index_manifest"],
        independent_raw_sha256=pair["source_index"]["sha256"], interval_raw_sha256=pair["interval_sha256"],
        resident=pair["resident"], pair=inputs["pair_pin"], car_bytes_replayed=False), 0o400)
    prior = inputs["prior"]
    profile = successor_profile(prior, inputs["names"], inputs["snapshot"], proof, (interval.boot, interval.last),
                                interval.predecessor, base, alias, checkpoints, f"hold-162-{interval.name}", rename_projection)
    preserve = ("node", "capped_worker", "producer_ram", "guard_ram", "producer_cpu_micros", "guard_cpu_micros",
                "tmpfs_bytes", "control_bytes", "mutable_image_bytes", "unreleased_predecessor",
                "postguard_predecessor", "failed_fifth_terminal", "closed_retry", "kernel_qualification")
    bootstrap, terminal = inputs["bootstrap"], inputs["terminal"]
    return save(base / "SCOPE_54.json", dict(
        {key: prior[key] for key in preserve}, schema=f"horizon-private-162-{interval.name}-native-contract-v1",
        unit=unit, native_source=bind(reference(base / "static-v1/SOURCE.json"))["revision"],
        first_slot=first, last_slot=interval.last, position_count=pair["positions"], profile=profile,
        previous=pair[f"{interval.previous}_closure"], previous_interface=interface, previous_held=inputs["previous"]["held"],
        previous_grant=inputs["previous"]["grant"], previous_lease=inputs["lease"],
        checkpoint_names=checkpoint_pin, input_pair=inputs["pair_pin"], original_slot_coverage=coverage,
        original_inodes=pair["resident"], input_verifications=inputs["inputs"], gate_deployment=proof["seal"],
        guard_deployment=proof["seal"], native_guard_validation=proof_ref, first_hourly_gate=proof["hold"],
        first_hourly_guard=proof["guard"],
        bootstrap=dict(verified_local_custody=inputs["custody"], witness=pair["bootstrap_witness"],
                       bank_hash=bootstrap["bank"]["bank_hash"], account_hash=bootstrap["accounts_hash"],
                       archive_sha256=bootstrap["raw_archive_readback"]["sha256"], generation=generations[0]),
        terminal=dict(terminal_witness=inputs["terminal_witness"], bank_hash=terminal["bank"]["bank_hash"],
                      accounts_hash=terminal["accounts_hash"], generation=generations[1]),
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
