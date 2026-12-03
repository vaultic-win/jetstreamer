"""Pin the private epoch 173 comparator, held launch, and diagnostic closure."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys
import time


HOME = Path("/home/sol")
RT = Path("/var/lib/jetstreamer/horizon_runtime_data")
STATE = RT / "epoch173-comparator-gate-20261203-v1"
PRIVATE = HOME / ".jetstreamer-private"
RUN = PRIVATE / STATE.name
TOOLS = RT / "epoch173-comparator-runner-20261126-v1"
TOOL = TOOLS / "jetstreamer-epoch173-comparator"
TOOL_SHA = "dd6a85e5b05f01c02b620096b34e861f7517dbcda56e38fd576f4f740fece140"
PACKET = RT / "epoch173-wire-inputs-20261126-v1/COMPARATOR_PACKET.json"
PACKET_SHA = "266bb57977b9601c3e8d22c8a8c937adeafc4fe411a5443f5d49244826546d76"
WIRE = RT / "epoch173-source-wire-20261126-v1/epoch173-source-requests.v5"
WIRE_SHA = "a07398a2c327f40f5350f17e6b56cafd60af78068a9a80b26072229d8c44a112"
BOOT_NAME = "snapshot-74735808-AidamuGgg4SUPR9zna68M1nWTXaP6dBSkgf3WarrL6yc.tar.zst"
BOOT = RT / "epoch173-bootstrap-20261121-v1/inputs" / BOOT_NAME
BOOT_SHA = "c1d22f44b8a50a3057479898c8df8380e5adc063dd97a50e13e6ab910e8697d3"
GENESIS = Path("/usr/local/lib/jetstreamer/horizon-standard-local-input172-20261110-v1/genesis.tar.bz2")
GENESIS_SHA = "133f7eaefcd59466f3b291aadd1b0d3522432072cf5b539445218c6c125ea945"
STOCK = RT / "epoch167-local-index-successor-20261121-v1/deployment/jetstreamer-historical-worker-v1-5-6"
STOCK_SHA = "cf5fa883df75b23de82af52dc0e90c013f8e83397b445027e510a1137decc819"
CANDIDATE = Path("/usr/local/lib/jetstreamer/epoch157-runtime-qualification-20261004-v1/jetstreamer-historical-worker-v1-5-19")
CANDIDATE_SHA = "55b09fd3cc1c67e10adcaf72d9ffa362fa3202156314dd092f6226bdabe31e94"
WORKERS = {
    "stock": (STOCK, STOCK_SHA, "worker-v1.5.6", 9_361_680),
    "comparator": (CANDIDATE, CANDIDATE_SHA, "worker-v1.5.19", 8_732_096),
}
SUCCESS = "7ad2d189f7e94e70a38c781354912448"
CAP = 64 << 30
RAM = 68 << 30
GUARD_RAM = 1 << 30
WORKER_VMAS = 3_500_000
BOUNDARY, END = 74_736_000, 74_736_001
UINT32 = r"[0-9a-f]{32}"
SHA256 = r"[0-9a-f]{64}"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def scope(variant):
    return f"horizon-epoch173-comparator-{variant}.service", RUN / variant, STATE / variant


def permit_base(variant):
    return Path(f"/run/horizon-epoch173-comparator-{variant}")


def pin(path, digest):
    need(isinstance(digest, str) and re.fullmatch(SHA256, digest), "invalid SHA-256")
    return {"path": str(path), "sha256": digest}


def stamp(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def regular(path):
    need(path.is_absolute() and path.resolve(strict=True) == path, f"indirect path {path}")
    info = path.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"foreign file {path}")
    return info


def measure(path, max_bytes, sealed, keep=False):
    path = Path(path)
    before = regular(path)
    need(0 < before.st_size <= max_bytes, f"invalid extent {path}")
    if sealed:
        need(before.st_uid == 0 and not before.st_mode & 0o222, f"unsealed file {path}")
    flags = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW
    if os.geteuid() in (0, before.st_uid):
        flags |= os.O_NOATIME
    with os.fdopen(os.open(path, flags), "rb") as fd:
        need(stamp(os.fstat(fd.fileno())) == stamp(before), f"file changed before open {path}")
        if keep:
            raw = fd.read(max_bytes + 1)
            need(len(raw) == before.st_size, f"different read length {path}")
            digest = sha256(raw).hexdigest()
        else:
            from hashlib import file_digest
            raw, digest = None, file_digest(fd, "sha256").hexdigest()
        need(stamp(os.fstat(fd.fileno())) == stamp(regular(path)) == stamp(before), f"file changed {path}")
    return raw, digest


def bound(reference, *, sealed=True, limit=16 << 20):
    raw, digest = measure(reference["path"], limit, sealed, keep=True)
    need(digest == reference["sha256"], f"wrong receipt digest {reference['path']}")
    return json.loads(raw)


def layout(variant):
    _, home, _ = scope(variant)
    worker, worker_sha, worker_name, worker_bytes = WORKERS[variant]
    return {
        "COMPARATOR_PACKET.json": (PACKET, PACKET_SHA, 86_804),
        "epoch173-source-requests.v5": (WIRE, WIRE_SHA, 45_531_931),
        BOOT_NAME: (BOOT, BOOT_SHA, 2_341_977_058),
        "ledger/genesis.tar.bz2": (GENESIS, GENESIS_SHA, 20_144),
        worker_name: (worker, worker_sha, worker_bytes),
    }, home / "inputs"


def check_source(variant, inventory_pin):
    packet = bound(pin(PACKET, PACKET_SHA))
    inventory = bound(inventory_pin, sealed=False)
    need(inventory["first_epoch"] <= 173 <= inventory["last_epoch"]
         and [row["state"] for row in inventory["entries"] if row["epoch"] == 173] == ["missing"],
         "epoch 173 has different authenticated archive inventory")
    need(packet["schema"] == "horizon-epoch173-bounded-comparator-source-packet-v1"
         and packet["scope"]["first_slot"] == 74_735_809 and packet["scope"]["last_slot"] == END
         and packet["scope"]["recomputed_post_bootstrap_banks"] == 179
         and packet["execution"]["admission_granted"] is False, "foreign native comparator packet")
    for name in ("bank", "matching_tuples", "feature", "boundary_poh", "finalized_vote", "original_failure"):
        bound(packet["reference"][name], sealed=False)
    terminal = bound(packet["reference"]["original_failure"], sealed=False)
    need(terminal["failed_slot"] == END and terminal["failed_entry"] == 209
         and terminal["failed_transaction_ordinal"] == 295 and terminal["guard_drained_after_producer_exit"]
         and terminal["publication_owner"] == "horizon-anza"
         and terminal["semantic_result_observed"] == "InstructionError(0, Custom(2))"
         and terminal["r2_mutations"] is False, "foreign original failed producer")
    source_list, inputs = layout(variant)
    entries = []
    for name, (source, digest, extent) in source_list.items():
        info = regular(source)
        need(info.st_uid == 0 and not info.st_mode & 0o222 and info.st_size == extent,
             f"changed sealed input {source}")
        if source == BOOT:
            boot = packet["bootstrap"]
            need((info.st_dev, info.st_ino) == (boot["device"], boot["inode"])
                 and boot["sha256"] == digest and boot["generation"] == 1634787554356719,
                 "different sealed bootstrap inode")
            receipt_mode = regular(Path(boot["receipt"]["path"]))
            need(receipt_mode.st_uid == 0 and not receipt_mode.st_mode & 0o022,
                 "foreign bootstrap custody receipt")
            bound(boot["receipt"], sealed=False)
        else:
            need(measure(source, extent, True)[1] == digest, f"different sealed bytes {source}")
        entries.append({"source": str(source), "destination": str(inputs / name),
                        "sha256": digest, "bytes": extent, "identity": stamp(info)})
    need(measure(TOOL, 16 << 20, True)[1] == TOOL_SHA, "different sealed comparator executable")
    unit, home, state = scope(variant)
    return {
        "schema": "horizon-epoch173-comparator-static-control-v1", "variant": variant, "unit": unit,
        "sealed_comparator": pin(TOOL, TOOL_SHA), "packet": pin(PACKET, PACKET_SHA),
        "inventory": inventory_pin, "readonly_inputs": entries, "scratch": str(home / "scratch"),
        "permit_base": str(permit_base(variant)),
        "native_executable_bind": {
            "source": str(TOOL), "destination": str(permit_base(variant) / TOOL.name),
        },
        "guard_template": {
            "schema": "jetstreamer-horizon-standalone-guard-plan-v1", "unit": unit, "filesystem": str(HOME),
            "maximum_worker_vmas": WORKER_VMAS, "maximum_root_physical_bytes": CAP,
            "receipt_directory": str(state / "guard-receipts"), "worker_root": str(home / "scratch"),
        },
        "previous_producer_invocation": terminal["invocation_id"], "producer_ram_bytes": RAM,
        "guard_ram_bytes": GUARD_RAM, "production_admitted": False, "publication_authorized": False,
    }


def held(variant, booking_ref):
    booked = bound(booking_ref)
    unit, home, _ = scope(variant)
    current = Path("/proc/self/cgroup").read_text().strip()
    invocation = os.environ.get("INVOCATION_ID", "")
    need(current == f"0::/system.slice/{unit}" and re.fullmatch(UINT32, invocation)
         and invocation != "0" * 32 and os.geteuid() == 1001, "outside the authorized held producer")
    need(booked["schema"] == "horizon-epoch173-comparator-booking-v1" and booked["variant"] == variant
         and booked["unit"] == unit and booked["tool"] == pin(TOOL, TOOL_SHA)
         and booked["fits"] is True and booked["all_existing_commitments_retained"] is True
         and booked["resource_credit_bytes"] == 0 and booked["publication_authorized"] is False
         and booked["producer_ram_bytes"] == RAM and booked["guard_ram_bytes"] == GUARD_RAM
         and booked["maximum_scratch_bytes"] == CAP
         and int(time.time()) <= booked["expires_unix_seconds"] <= int(time.time()) + 900,
         "foreign or expired comparator fit")
    cgroup = Path("/sys/fs/cgroup/system.slice") / unit
    quota, period = map(int, (cgroup / "cpu.max").read_text().split())
    need(int((cgroup / "memory.max").read_text()) == RAM and int((cgroup / "memory.swap.max").read_text()) == 0
         and int((cgroup / "pids.max").read_text()) == booked["tasks_max"]
         and period == 100_000 and quota * 10 == booked["cpu_quota_micros"],
         "native comparator controls differ from the fit")
    scratch = home / "scratch"
    info = scratch.lstat()
    need(scratch.resolve(strict=True) == scratch and info.st_dev == HOME.stat().st_dev
         and info.st_uid == os.geteuid() and stat.S_IMODE(info.st_mode) == 0o700 and stat.S_ISDIR(info.st_mode)
         and not any(scratch.iterdir()), "scratch must be private, fresh, and on HOME")
    expected = (invocation + "\n").encode()
    base = permit_base(variant)
    allow = base / invocation / "allow"
    deadline = time.monotonic() + 300
    while not allow.exists():
        need(time.monotonic() < deadline and time.time() <= booked["expires_unix_seconds"],
             "no invocation-bound protective release")
        time.sleep(0.2)
    raw, _ = measure(allow, len(expected), True, keep=True)
    need(raw == expected and os.statvfs(allow).f_flag & os.ST_RDONLY, "foreign or writable guard release")
    need(time.time() <= booked["expires_unix_seconds"], "the guard release missed the fit window")
    executable = base / TOOL.name
    need(os.statvfs(executable).f_flag & os.ST_RDONLY
         and measure(executable, 16 << 20, True)[1] == TOOL_SHA, "foreign projected comparator")
    os.execv(executable, [str(executable), "replay", variant, str(home / "inputs"), str(scratch)])


def release_readback(variant, request):
    unit, home, state = scope(variant)
    need(request["schema"] == "horizon-epoch173-comparator-release-review-v1"
         and request["variant"] == variant, "foreign comparator release review")
    fit = bound(request["booking"])
    plan = bound(request["guard_plan"])
    sample_info = regular(Path(request["guard_sample"]["path"]))
    need(sample_info.st_uid == 0 and not sample_info.st_mode & 0o077, "foreign guard sample custody")
    sample = bound(request["guard_sample"], sealed=False)
    need(measure(request["guard"]["path"], 16 << 20, True)[1] == request["guard"]["sha256"],
         "changed deployed guard bytes")
    producer = sample["producer"]
    invocation = plan["invocation_id"]
    floor = plan["minimum_free_bytes"]
    age = int(time.time()) - sample["recorded_unix_seconds"]
    need(fit["schema"] == "horizon-epoch173-comparator-booking-v1" and fit["unit"] == unit
         and fit["variant"] == variant and fit["fits"] is True and fit["all_existing_commitments_retained"] is True
         and fit["resource_credit_bytes"] == 0 and time.time() <= fit["expires_unix_seconds"]
         and fit["tool"] == pin(TOOL, TOOL_SHA) and fit["publication_authorized"] is False
         and fit["guard"] == request["guard"] and fit["minimum_free_bytes"] == floor
         and plan["unit"] == unit and plan["filesystem"] == str(HOME) and re.fullmatch(UINT32, invocation)
         and invocation != "0" * 32 and plan["worker_root"] == str(home / "scratch")
         and plan["maximum_root_physical_bytes"] == CAP and plan["maximum_worker_vmas"] == WORKER_VMAS
         and plan["receipt_directory"] == str(state / "guard-receipts")
         and Path(request["guard_sample"]["path"]).parent == state / "guard-receipts",
         "guard plan or fit differs from exact comparator scope")
    physical = sample["root_physical_observation"]
    need(sample["schema"] == "jetstreamer-horizon-standalone-guard-sample-v1"
         and sample["producer_stop_enabled"] is True and 0 <= age <= 45
         and sample["plan"] == request["guard_plan"]["path"]
         and sample["plan_sha256"] == request["guard_plan"]["sha256"]
         and sample["guard_sha256"] == request["guard"]["sha256"]
         and sample["producer_invocation_id"] == producer["invocation_id"] == invocation
         and producer["active"] == "active" and producer["sub"] == "running" and producer["pid"] > 0
         and producer["cgroup"] == f"/system.slice/{unit}" and producer["kill_mode"] == "control-group"
         and producer["restart_policy"] == "no" and producer["delegated"] is False
         and sample["workers"] == [] and sample["trip_reason"] is None
         and sample["worker_observation_error"] is None and sample["root_physical_observation_error"] is None
         and sample["maximum_root_physical_bytes"] == CAP and sample["minimum_free_bytes"] == floor
         and sample["available_bytes"] >= floor + CAP
         and physical["maximum_physical_bytes"] == CAP and physical["exceeds_budget"] is False
         and sample["r2_mutations"] is False and sample["remote_mutations"] is False,
         "missing exact fresh workerless protective guard sample")
    return {
        "schema": "horizon-epoch173-comparator-release-readback-v1", "variant": variant, "unit": unit,
        "invocation": invocation, "main_pid": producer["pid"], "guard_sample": request["guard_sample"],
        "permit": {"path": str(permit_base(variant) / invocation / "allow"),
                   "literal_utf8": invocation + "\n", "mode": "0444"},
        "permit_written": False, "publication_authorized": False,
    }


def diagnose(rows, packet, finalized, variant, invocation):
    unit, _, _ = scope(variant)
    need(rows[0] == {
        "type": "start", "variant": variant, "unit": unit, "invocation_id": invocation,
        "wire_sha256": WIRE_SHA, "worker_sha256": WORKERS[variant][1], "snapshot_sha256": BOOT_SHA,
    }, "foreign comparator invocation")
    need(rows[-1]["type"] == "complete" and rows[-1]["publication_authorized"] is False
         and rows[-1]["shutdown"]["state"] == "reaped" and rows[-1]["shutdown"]["forced"] is False,
         "incomplete or forced worker exit")
    need(sum(row["type"] == "start" for row in rows) == sum(row["type"] == "complete" for row in rows) == 1,
         "duplicated comparator lifecycle")
    observed = [row for row in rows if row["type"] == "bank"]
    expected = [packet["bootstrap"]["original_bank"], *packet["expected_post_bootstrap_banks"]]
    need(len(observed) == len(expected) == 180, "wrong Bank census")
    mismatch = []
    for actual, reference in zip(observed, expected, strict=True):
        cap = int(reference.get("capitalization", reference.get("capitalization_lamports")))
        need(actual["slot"] == reference["slot"] and actual["expected_bank_hash"] == reference["bank_hash"]
             and actual["expected_last_blockhash"] == reference["last_blockhash"]
             and actual["expected_capitalization"] == cap, "foreign original Bank reference")
        agrees = (actual["bank_hash"], actual["last_blockhash"], actual["capitalization"]) == (
            reference["bank_hash"], reference["last_blockhash"], cap)
        need(actual["matches_original"] is agrees, "inconsistent Bank comparison")
        if not agrees:
            mismatch.append(actual["slot"])
    vote, = (row for row in rows if row["type"] == "vote")
    ref = packet["expected_vote"]
    need(vote["slot"] == END and vote["signature"] == ref["signature"]
         and vote["entry_index"] == ref["entry_index_from_terminal_receipt"]
         and vote["ordinal"] == ref["transaction_ordinal"], "wrong exact signed vote result")
    need(finalized["slot"] == END and finalized["transaction"]["signatures"][0] == vote["signature"]
         and finalized["meta"]["status"] == {"Ok": None}, "foreign independently finalized vote")
    slot_history = [row for row in rows if row["type"] == "slot_hashes_write" and row["slot"] == END]
    signed = ref["signed_bank_hash"]
    target_hashes = [entry[1] for row in slot_history for entry in row["entries"] if entry[0] == BOUNDARY]
    feature_writes = [row for row in rows if row["type"] == "feature_write" and row["slot"] == BOUNDARY]
    return {
        "schema": "horizon-epoch173-bounded-comparator-diagnosis-v1", "variant": variant,
        "invocation": invocation, "matched_bank_count": 180 - len(mismatch),
        "mismatched_slots": mismatch, "first_mismatched_slot": mismatch[0] if mismatch else None,
        "exact_signed_vote_error": vote["error"], "exact_signed_vote_fee": vote["fee"],
        "expected_signed_vote_fee": finalized["meta"]["fee"],
        "expected_vote_target_hash": signed, "observed_vote_target_hashes": target_hashes,
        "feature_writes": feature_writes,
        "all_original_banks_and_vote_match": not mismatch and vote["error"] is None
        and vote["fee"] == finalized["meta"]["fee"] and bool(target_hashes)
        and all(recorded == signed for recorded in target_hashes),
        "full_replay_authorized": False, "publication_authorized": False,
    }


def review(variant, close):
    terminal = close["pid1"]
    invocation = close["invocation"]
    unit, home, _ = scope(variant)
    need(close["schema"] == "horizon-epoch173-comparator-closed-v1" and close["unit"] == unit
         and close["variant"] == variant and close["guard_drained"] is True and close["producer_drained"] is True
         and close["publication_authorized"] is False and re.fullmatch(UINT32, invocation)
         and terminal["_PID"] == "1" and terminal["UNIT"] == unit and terminal["INVOCATION_ID"] == invocation
         and terminal["MESSAGE_ID"] == SUCCESS and terminal["__CURSOR"], "missing native success and drain")
    trace = close["trace"]
    need(trace["path"] == str(home / "scratch/epoch173-comparator.jsonl"), "foreign trace path")
    raw, digest = measure(trace["path"], 64 << 20, False, keep=True)
    need(digest == trace["sha256"], "native trace differs from closed evidence")
    packet = bound(pin(PACKET, PACKET_SHA))
    finalized = bound(packet["reference"]["finalized_vote"], sealed=False)["result"]
    return diagnose([json.loads(line) for line in raw.splitlines()], packet, finalized, variant, invocation)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("check", "hold", "release-readback", "review"))
    parser.add_argument("variant", choices=WORKERS)
    parser.add_argument("evidence")
    parser.add_argument("sha256")
    args = parser.parse_args()
    ref = pin(args.evidence, args.sha256)
    if args.operation == "hold":
        held(args.variant, ref)
    elif args.operation == "check":
        print(json.dumps(check_source(args.variant, ref), sort_keys=True))
    elif args.operation == "release-readback":
        print(json.dumps(release_readback(args.variant, bound(ref)), sort_keys=True))
    else:
        print(json.dumps(review(args.variant, bound(ref)), sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        sys.exit(f"epoch 173 comparator gate refused: {error}")
