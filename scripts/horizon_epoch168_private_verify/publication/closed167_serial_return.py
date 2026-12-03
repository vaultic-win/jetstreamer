"""Return the original epoch 167 serial scanner and publisher RAM after final delivery."""

from hashlib import sha256
import json
import os
from pathlib import Path
from stat import S_ISREG
import subprocess

GIB = 1 << 30
FIELD = "returned_closed167_serial_ram"
RETURN = 10 * GIB
SUCCESS = "7ad2d189f7e94e70a38c781354912448"
RT = Path("/var/lib/jetstreamer/horizon_runtime_data")
DRAIN = {
    "path": str(RT / "epoch167-checkpoint-tail-20261127-v1/NATIVE_TAIL_AND_GUARD_DRAIN.json"),
    "sha256": "84f37a4cb4886968c932b624b47a7863fde5b115eff2bbd11a4255f4c5f4bee9",
}
SCAN = {
    "path": str(RT / "epoch167-exact-private-verification-20261128-v1/ACCEPTED.json"),
    "sha256": "457ed07968fb293171922d1a749f031989b8448ef01e3c22c700b2e31292ecdd",
}
SCAN_UNIT = "horizon-167-private-archive-verify-1795884116084473335.service"
RECEIVER = "horizon-167-private-verification-events-20261128-v1.service"
EPOCHS = (167, 168, 172)
COMPLETED = Path("/home/sol/.jetstreamer-private/horizon-completed-deliveries-20261126-v1")


def need(condition, detail):
    if not condition:
        raise ValueError("closed epoch 167 serial RAM: " + detail)


def native(unit, slice_):
    properties = "Id,ActiveState,SubState,MainPID,ControlPID,ControlGroup,InvocationID,Job"
    result = subprocess.run(
        ["/usr/bin/systemctl", "show", "--all", "-p", properties, unit],
        capture_output=True, text=True, timeout=10,
    )
    need(result.returncode in (0, 4), "cannot inspect " + unit)
    state = dict(line.split("=", 1) for line in result.stdout.splitlines())
    need(state["Id"] == unit and state["ActiveState"] == "inactive" and state["SubState"] == "dead"
         and state["MainPID"] == state["ControlPID"] == "0" and not state["Job"]
         and not state["ControlGroup"] and not Path("/sys/fs/cgroup", slice_, unit).exists(),
         "owner did not drain " + unit)
    return state


def completion_record(epoch, pin):
    path = COMPLETED / str(epoch) / "completion.json"
    need(pin["path"] == str(path) and path.resolve(strict=True) == path,
         f"foreign epoch {epoch} completion path")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as source:
        before = os.fstat(source.fileno())
        need(S_ISREG(before.st_mode) and before.st_uid == before.st_gid == 0
             and before.st_nlink == 1 and before.st_mode & 0o777 == 0o600
             and 0 < before.st_size <= 1 << 20, f"foreign epoch {epoch} completion custody")
        body = source.read(before.st_size + 1)
        after = os.fstat(source.fileno())
        visible = path.lstat()
        identity = lambda row: (row.st_dev, row.st_ino, row.st_mode, row.st_uid, row.st_gid,
                                row.st_nlink, row.st_size, row.st_mtime_ns, row.st_ctime_ns)
        need(identity(before) == identity(after) == identity(visible)
             and len(body) == before.st_size and sha256(body).hexdigest() == pin["sha256"],
             f"changed epoch {epoch} completion")
    return json.loads(body)


def publisher_proof(whole, fleet, inventory, epoch, read, snapshot):
    booking = whole[f"publication{epoch}_allocation"]
    owner = booking["owner"]
    need(booking["epoch"] == epoch and owner["phase"] == "closed" and booking["charged"] is False
         and booking["memory_max"] == 8 * GIB
         and booking["additional_ram"] == booking["additional_cpu"] == booking["additional_home"] == 0,
         f"epoch {epoch} still holds a publisher claim")
    epoch_row, = (r for r in fleet["epochs"] if r["epoch"] == epoch)
    remote, = (r for r in inventory["entries"] if r["epoch"] == epoch)
    completed = fleet["retained_publication_completions"][str(epoch)]
    need(epoch_row["inventory_state"] == remote["state"] == "ready-pair"
         and epoch_row["publication_completion"] == completed
         and epoch_row["no_live_producer_claimed"] and epoch_row.get("status_publication") is None,
         f"epoch {epoch} is missing an accepted ready pair")
    completion = completion_record(epoch, completed)
    closure = read(owner["closure"])
    event = closure["event"]
    receipt = read(closure["native_receipt"])
    actor = read(closure["actor"])
    need(completion["epoch"] == receipt["epoch"] == epoch and completion["inventory_entry"] == remote
         and completion["publisher"] == {
             "unit": booking["unit"], "invocation_id": event["invocation"], "native_closure": owner["closure"],
         }
         and closure["unit"] == actor["unit"] == booking["unit"]
         and closure["verified_native_ready_pair"] and not closure["resource_credit_bytes"]
         and event["id"] == SUCCESS and actor["invocation"] == event["invocation"] and actor["boot"] == event["boot"]
         and receipt["remote_sha256_readback"] and receipt["current_reader_playback"] == closure["remote_playback"]
         and receipt["archive_key"] == f"epoch-{epoch}.jet" and receipt["checksum_key"] == f"epoch-{epoch}.jet.sha256"
         and receipt["archive_length"] == completion["length"] == remote["archive_length"]
         and receipt["archive_etag"] == completion["etag"] == remote["archive_etag"]
         and receipt["archive_sha256"] == closure["archive_sha256"] == completion["archive_sha256"] == remote["sidecar_sha256"]
         and closure["native_receipt"] == completion["archive"],
         f"epoch {epoch} receipt or successful terminal changed")
    return dict(closure=owner["closure"], completion=completed, native=snapshot(booking["unit"], "system.slice"))


def settle(whole, read, snapshot=native):
    need(FIELD not in whole and not whole["preparation_only"] and whole["resource_credit_bytes"] == 0,
         "duplicate return or preparation-only roster")
    share = whole["closed_167_suballocations"]
    previous = whole["post_assembly_167_ram_return"]
    scan = whole["private_verification167"]
    rotation = whole["epoch157_lanej_rotation"]
    need(share["native_drain"] == DRAIN and share["retained_producer_ram"] == 42 * GIB
         and share["ram_return_to_fleet"] == previous["cumulative_return"] == 32 * GIB
         and share["remaining_producer_ram"] == share["unassigned"]["ram_bytes"] == RETURN
         and share["guard_ram_separate"] == previous["retained_guard"] == GIB
         and previous["publisher_slot"] == 8 * GIB and previous["scanner_slot"] == 2 * GIB
         and share["additional_ram"] == 0 and share["private_scan167"] == scan
         and rotation["holder"] is None and rotation["metadata"] is None
         and rotation["sublease"] == dict(ram_bytes=0, cpu_micros_per_second=0, home_bytes=0)
         and not rotation["resource_credit_bytes"],
         "donor changed or a competing sublease is charged")
    donor = read(DRAIN)
    inherited = whole["base_169"]["native"]["raw"]
    original = inherited["joint"]["closed_167_tail"]
    need(donor["resource_credit_bytes"] == original["resource_credit_bytes"] == 0
         and inherited["tail_ram_resident"] == 0 and original["drain"] == DRAIN
         and original["retained_ram"] == 42 * GIB and original["released_ram"] == 0
         and donor["producer_terminal"]["invocation"] == original["invocation"]
         and donor["producer_terminal"]["unit"] == original["unit"]
         and donor["producer_terminal"]["manager_message_id"] == SUCCESS
         and whole["epoch167_private_assembly"]["phase"] == "closed"
         and whole["epoch167_private_assembly"]["additional_compute_ram"] == 0
         and scan["phase"] == "closed" and scan["accepted"] == SCAN and scan["scanner"] is None
         and not scan["for_exact_admitter"]
         and scan["reserved_scan_ram"] == scan["receiver_ram"] == scan["additional_scan_ram"] == 0
         and scan["before_debit"]["ram_bytes"] == scan["unassigned_to_other_owners"]["ram_bytes"] == RETURN,
         "scanner or assembler still has a reservation")
    accepted = read(SCAN)
    verified = read(accepted["acceptance"])
    end = read(verified["native_terminal"])
    need(accepted["epoch"] == verified["epoch"] == 167 and accepted["scan_unit"] == end["unit"] == SCAN_UNIT
         and not accepted["canonical_writes"] and not verified["canonical_writes"] and not verified["fixture"]
         and end["manager_message_id"] == SUCCESS and verified["counters"]["slots"] == 432_000,
         "scanner completion changed")

    fleet = read(whole["fleet"])
    inventory = read(fleet["authenticated_inventory"])
    need(fleet["owner"] == "/root" and fleet["resource_credit_bytes"] == 0
         and not any(row.get("epoch") in EPOCHS for key, rows in fleet.items()
                     if key.startswith("actual_active_") or key == "actual_executing_replays"
                     for row in rows),
         "fleet reports an owner on a settled epoch")
    publishers = {str(epoch): publisher_proof(whole, fleet, inventory, epoch, read, snapshot) for epoch in EPOCHS}
    scanner = snapshot(SCAN_UNIT, "horizonaudit.slice")
    receiver = snapshot(RECEIVER, "system.slice")

    required, available = whole["required_ram"], whole["available_ram"]
    need(required >= RETURN and whole["ram_margin"] == available - required
         and whole["fits"] == (min(whole["home_margin"], whole["ram_margin"]) >= 0),
         "different enclosing fit predicate")
    required_after = required - RETURN
    scanner_after = dict(scan, before_debit=dict(scan["before_debit"], ram_bytes=0),
                         unassigned_to_other_owners=dict(scan["unassigned_to_other_owners"], ram_bytes=0))
    share_after = dict(share, remaining_producer_ram=0, ram_return_to_fleet=42 * GIB,
                       unassigned=dict(share["unassigned"], ram_bytes=0), private_scan167=scanner_after)
    result = dict(whole, required_ram=required_after, ram_margin=available - required_after,
                  fits=whole["home_margin"] >= 0 and available >= required_after,
                  private_verification167=scanner_after, closed_167_suballocations=share_after)
    result[FIELD] = dict(
        authority_fleet=whole["fleet"], donor_drain=DRAIN, scanner_acceptance=SCAN,
        scanner_terminal=verified["native_terminal"], publishers=publishers, scanner=scanner, receiver=receiver,
        returned_ram=RETURN, previous_required_ram=required, required_ram=required_after,
        returned_home=0, returned_cpu=0, physical_credit_bytes=0,
    )
    return result
