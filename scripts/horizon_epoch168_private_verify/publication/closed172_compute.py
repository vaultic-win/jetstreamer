"""Settle the original epoch 172 producer inside the existing continuation price."""
import os
from pathlib import Path
import runpy

G = 1 << 30
M = 1 << 20
R = Path("/var/lib/jetstreamer/horizon_runtime_data")
D = R / "epoch172-current-delivery-20261121-v1"
P = R / "epoch172-exact-publication-v1"
ORIGINAL = Path("/home/sol/.jetstreamer-private/epoch172-independent-singleton-20261110-v1")
PREFIX = "horizon-qualify-172-full-half-core-20261120-v1"
PRODUCER = PREFIX + ".service"
GUARD = "horizon-guard-172-full-half-core-20261120-v1"
IID = "0e17b745938546608b0bdc52815151d0"
OLD_PUBLISHER = "horizon-publish-172-full-committed.service"
EVENT = "horizon-current-publication@172.service"
RECORDER = "horizon-172-full-committed.service"
TRANSFER = R / "epoch199-delivery-recovery-20261121-v1/phase-handoffs/172.json"
FIELD = "closed172_compute_return"
# The older 172 delivery controller and both installed event handlers keep their
# native envelopes. The 1 GiB guard and both CPU shares are separately retained.
RESIDUAL = {OLD_PUBLISHER: 2*G, EVENT: 256*M, RECORDER: 128*M}
RETURN = 68*G - sum(RESIDUAL.values())
ACCEPT = "62dd69fdc8547f41db1c8568945bb3fb54128440d5eaead74c580825f06e040e"
ADMISSION = "c1dc591288eca1a2f6e2ab37888c57f108d2d25e6639d292d612def83ff2f2df"
TERMINAL = "0bca5a556a2a6e4f0673bc889c3d0bdf89f8d3bde8871ed851facc947021d085"
DRAIN = "e409149b5cf883ad612ff5d9a156c299c0a98dc9334ad36c7b56a82ecad40816"
POST = "e94d1b2cb8eed6c1df6ffa4e5958a24e660ef25fbd7e9a80e99a1cf914afc9eb"
INTENT167 = "976b1beb6c24ecb2aa0eb50ffc4fd451f971c94c6698e54fbee6005a2c8ba560"
POST167 = "3a834858ca1b1fb7a485fc7fcf6cfe9d01dad9dd980137699b5454d4a26fbdbe"
SOURCE_PUBLISHER = "c68840b4ee986aa70cc6d56998a282f26a87a52ba0d4a3a2484162ff8403fa76"
GOOD = "7ad2d189f7e94e70a38c781354912448"


def need(ok, message):
    if not ok:
        raise ValueError("closed original 172: " + message)


def pin(path, sha):
    return {"path": str(path), "sha256": sha}


def evidence():
    # Reuse the publication preparer's bounded native receipts and inode stamp.
    # The 114 GB archive body is never read by this pricing operation.
    p = runpy.run_path(str(Path(__file__).with_name("prepare172.py")))
    approved = pin(P/"ROOT_PLUGIN_AND_TERMINAL_ACCEPTED.json", ACCEPT)
    record = p["document"](approved)
    static, started, full = p["static_inputs"]()
    local = p["document"](record["local_verified"])
    report = p["document"](record["plugin"])
    p["validate_playback"](local, report, static, started, full)
    reader, _, _ = p["reader_check"](static, full)
    plan = started["plan"]
    native_exit = p["scan_terminal"](Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", ""))
    need(record["epoch"] == 172 and record["positions"] == 432000 and record["blocks"] == 384493
         and record["transactions"] == 220241274 and record["sha256"] == static["archive"]["sha256"]
         and record["stream_digest"] == bytes(report["report"]["stream_digest"]).hex()
         and record["local_verified"]["path"] == static["expected_local_completion"]
         and record["full"] == local["full"] == full and record["plugin"] == local["plugin"]
         and record["exit"] == native_exit and record["reader"] == reader
         and plan["terminal"] == pin(D/"TERMINAL_SUCCESS.json", TERMINAL)
         and record["predecessor_publisher_invocation"] == "d1dde540c741446098f917d284a6c0a6",
         "different verified archive, reader, stream or PID1 evidence")
    verification = p["document"](pin(D/"committed-verifier-v1/FINAL_NATIVE_QUOTE.json",
                                   "2d901fa27874fa1dccfb807c59f5da4204437397d0ef869d5c1314a43e751f5e"))
    live, reserved = verification["whole_roster"], verification["prospective"]
    need(live["ram_margin"]-reserved["remaining_ram_bytes"] == reserved["registered_172_charge"]["ram_bytes"] == 2*G
         and live["home_margin"]-reserved["remaining_home_bytes"] == 16*M
         and reserved["cpu_placement"]["original_producer"] == IID
         and reserved["cpu_placement"]["retained_original_producer_quota_micros"] == 500000,
         "the separate completed verifier was not charged above the original roster")
    return approved


def donor_lineage(core, joint, fleet):
    orig = joint["original_172_accounting"]
    committed = orig["committed"]
    slots = fleet["current_full172_finalization"]
    need(orig["phase"] == slots["phase"] == "committed" and slots["identity"] is None
         and committed["terminal"] == slots["terminal"] == fleet["full172_local_commit"] == pin(D/"TERMINAL_SUCCESS.json", TERMINAL)
         and committed["guard_retirement"] == slots["guard_retirement"] == fleet["full172_guard_retirement"]
         == pin(D/"TERMINAL_GUARD_DRAINED.json", DRAIN) and committed["producer_invocation_id"] == orig["invocation_id"] == IID
         and orig["producer_unit"] == PRODUCER and committed["timer_unit"] == GUARD+".timer"
         and committed["guard_unit"] == GUARD+".service" and committed["timer_invocation_id"] == "6259c4f5ba654513a1903fc693e4f6a9"
         and (orig["producer_ram"], orig["guard_ram"], orig["producer_quota_micros"], orig["guard_quota_micros"],
              orig["retained_home_cap"]) == (68*G, G, 500000, 250000, 288*G)
         and orig["resource_credit_bytes"] == orig["reservation_ending_bytes"] == orig["resident_lower_bytes"] == 0
         and orig["guard_sample"] is None and fleet["owner"] == "/root" and not fleet["resource_credit_bytes"]
         and not any(row["epoch"] == 172 for group in ("actual_executing_replays", "actual_active_private_diagnostics",
                     "actual_active_bootstraps") for row in fleet[group])
         and "172" not in fleet.get("epoch199200_exclusive_phase_transfers", {}) and not os.path.lexists(TRANSFER),
         "different original booking, duplicate owner or exclusive phase transfer")
    p = runpy.run_path(str(Path(__file__).with_name("prepare172.py")))
    point_ref = pin(ORIGINAL/"ACTUAL172_FULFILLED_ANON_ADMISSION_POINT.json",
                    "957e07f688bb95af3ecfec4e7d6117dd9183523f46f5250efa5a58d527f7df56")
    point = p["document"](point_ref, writable=True)
    base = p["document"](pin(ORIGINAL/"ROOT_FRESH_STANDARD172_MANUAL_ADMISSION_AND_RESOURCE_BOOKING.json",
                              "d0fa07c259fdb5dadc4ce564d3afc562b32180354db16788ba083fb670e96027"), writable=True)
    ad, ad_ref = core.read(R/"epoch172-full-half-core-20261120-v1/ACTUAL_ADMISSION_AND_PROTECTION.json", ADMISSION)
    six, six_ref = core.read(R/"epoch172-full-half-core-20261120-v1/POST_GUARD_CAPACITY.json", POST)
    before = core.bound(six["fleet"])
    corrected = p["document"](pin(ORIGINAL.parent/"epoch173-independent-singleton-20261110-v1/ROOT_CONSERVATIVE_DUPLICATE722_ADD_BACK_CURRENT_AUTHORITY.json",
                         "ee31a884f0cbbb0f58f045eaaf9d9dd823fe8ec8852f560d0f5c21f79aa004d8"), writable=True)
    prior, lineage = core.read(R/"epoch167-checkpoint-tail-20261127-v1/START_INTENT.json", INTENT167)
    post, post_ref = core.read(R/"epoch167-checkpoint-tail-20261127-v1/POST_GUARD_CAPACITY.json", POST167)
    fixed = prior["quote"]["exact_native_fit"]
    build = core.bound(joint["extra"]["141_build"])
    siblings = 3*G + 32*M + build["candidate_ram_bytes"] + joint["charged140_ram"]
    if joint["phase"] in ("start","held"):
        next141 = core.bound(joint["extra"]["reserved_141"])
        siblings += next141["producer_RAM_bytes"] + next141["guard_RAM_bytes"]
    progress = core.bound(joint["charged_167"])
    release = core.bound(progress["release"])
    need(release["post_guard_capacity"] == post_ref and release["intent"] == lineage
         and corrected["previous_complete_projected_memory_bytes"] == base["complete_projected_memory_bytes"]
         and corrected["restored_conservative_actor48_bytes"] == 48*G
         and before["complete_projected_memory_bytes"] == corrected["complete_projected_memory_bytes"] + 1280*M
         and base["qualified_remaining_growth_memory_point"] == point_ref and base["all_existing_hard_memory_promises_retained"]
         and base["complete_projected_memory_bytes"] == point["complete_hard_memory_promises_preserved_bytes"]
         + point["candidate_additive_hard_memory_bytes"] == 708249923584
         and point["candidate_additive_hard_memory_bytes"] == orig["producer_ram"] + orig["guard_ram"]
         and ad_ref == committed["admission"] == orig["admission"] and ad["post_guard_capacity"] == six_ref
         and before["all_existing_memory_DATA_OS_native_transport_promises_retained"]
         and before["complete_projected_memory_bytes"] == 761131708416
         and six["complete_memory_plus_reserve_bytes"] == before["complete_projected_memory_bytes"] + 16*G
         + six["native_inputs"]["auxiliary"]["memory_bytes"] + before["continuing_audit_obligation"]["additional_memory_bytes"]
         == 810658050048 and post["intent"] == lineage and post["required_ram_bytes"] == fixed["required_available_memory_bytes"]
         and fixed["required_available_memory_bytes"] + fixed["resident_lower_bound_bytes"]
         == six["complete_memory_plus_reserve_bytes"] - 26*G + 10*G + 200*M == 793687896064
         and joint["required_ram"] + joint["resident_lower_bytes"] == 793687896064 + siblings
         and joint["ram_margin"] == joint["available_ram"] - joint["required_ram"] and joint["resource_credit_bytes"] == 0,
         "original 68+1 GiB missing from inherited six-owner equation")
    return six_ref, post_ref


def native(core):
    fields = "Id,ActiveState,SubState,Job,InvocationID,MainPID,ControlPID,ControlGroup,Triggers,MemoryMax,MemorySwapMax,CPUQuotaPerSecUSec,RemainAfterExit,Result,ExecMainStatus"
    names = (PRODUCER, GUARD+".timer", GUARD+".service", "horizon-172-original-private-verification-20261128-v1.service",
             OLD_PUBLISHER, "horizon-199200-phase-allocation-172.service", EVENT, RECORDER)
    result = {}
    for name in names:
        row = core.state(name, "Id,ActiveState,SubState,Job,InvocationID,Triggers" if name.endswith(".timer") else fields)
        need(row["Id"] == name and not row["Job"] and not row.get("ControlGroup")
             and row.get("MainPID", "0") == row.get("ControlPID", "0") == "0"
             and not (Path("/sys/fs/cgroup/system.slice")/name).exists(), "live or undrained " + name)
        if name in (EVENT, RECORDER):
            iid = "bade926085c04042a4ef171217e00365" if name == EVENT else "0d417b7a524b4b85ae9a3b5d57070d88"
            need(row["ActiveState"] == "active" and row["SubState"] == "exited" and row["InvocationID"] == iid
                 and row["RemainAfterExit"] == "yes" and row["Result"] == "success" and row["ExecMainStatus"] == "0"
                 and row["MemoryMax"] == str(RESIDUAL[name]) and row["MemorySwapMax"] == "0"
                 and row["CPUQuotaPerSecUSec"] == ("500ms" if name == EVENT else "250ms"), "different handler " + name)
        else:
            need(row["ActiveState"] == "inactive" and row["SubState"] == "dead" and not row.get("Triggers"),
                 "old service or timer can still run " + name)
        result[name] = [row["ActiveState"], row["SubState"], row.get("InvocationID","")]
    need(not os.path.lexists(TRANSFER), "199/200 now owns this original slot")
    return result


def settle(core, quote):
    joint = quote["joint"]
    required = quote["required_ram"]
    available = quote["available_ram"]
    growth = quote["required_home"] - quote["guard_floor"]
    disk_ok = quote["home_margin"] >= 0
    tree_ok = quote["phase"] == "read" or quote["terminal_tree_bounds"][1] + growth <= 384*G
    need(FIELD not in quote and FIELD not in joint and type(required) is int and required >= 68*G
         and quote["ram_margin"] == available-required and quote["resource_credit_bytes"] == 0
         and quote["fits"] == (disk_ok and tree_ok and available >= required), "duplicate return or changed continuation gate")
    fleet = core.bound(joint["fleet"])
    original, inherited = donor_lineage(core, joint, fleet)
    record = dict(returned_ram=RETURN, previous_required_ram=required, required_ram=required-RETURN,
                original_producer_ram=68*G, residual_producer_ram=sum(RESIDUAL.values()), residual_services=RESIDUAL.copy(),
                retained_guard_ram=G, retained_home_cap=288*G, retained_cpu_micros=[500000,250000],
                returned_home=0, returned_cpu=0, physical_credit_bytes=0, independently_priced_verifier_ram=2*G,
                serial_publisher_ram_from_167=8*G, serial_publisher_cpu_from_167=2000000,
                approved=evidence(), original_fit=original, inherited_fit=inherited, native=native(core))
    quote[FIELD] = record
    quote["required_ram"] = required-RETURN
    quote["ram_margin"] = available-quote["required_ram"]
    quote["fits"] = disk_ok and tree_ok and quote["ram_margin"] >= 0


def expose(whole):
    need(FIELD not in whole, "duplicate whole-roster settlement")
    whole[FIELD] = whole["base_169"]["native"]["raw"][FIELD]


def confirm(whole, core):
    base = whole["base_169"]
    n = base["native"]
    row = n["raw"][FIELD]
    tail = whole["closed_167_suballocations"]
    slot = whole["post_assembly_167_ram_return"]
    pub = whole["publication167_allocation"]
    owner = pub["owner"]["phase"]
    need(whole[FIELD] == row and row["returned_ram"] == RETURN and row["required_ram"] + RETURN == row["previous_required_ram"]
         and row["original_producer_ram"] == RETURN + sum(RESIDUAL.values()) and row["approved"] == pin(P/"ROOT_PLUGIN_AND_TERMINAL_ACCEPTED.json", ACCEPT)
         and n["raw"]["required_ram"] == row["required_ram"] + n["raw"]["assembly168"]["incremental_ram"]
         and n["original172_parent_residency"]["realized_bytes"] == 0 and n["original172_parent_residency"]["nonresident_commitment"] == 68*G
         and whole["original_172_accounting"] == n["raw"]["joint"]["original_172_accounting"]
         and whole["original_172_accounting"]["retained_home_cap"] == 288*G and not whole["resource_credit_bytes"]
         and whole["available_ram"] - whole["required_ram"] == whole["ram_margin"]
         and whole["private_verification167"]["phase"] == "closed" and slot["publisher_slot"] == pub["memory_max"] == 8*G
         and slot["scanner_slot"] == 2*G and slot["retained_guard"] == tail["guard_ram_separate"] == G
         and tail["remaining_producer_ram"] == 10*G and tail["retained_cpu_micros_per_second"] == 3000000
         and pub["unit"] == "horizon-retained-publish-167-20261129-v1.service" and pub["operator"]["sha256"] == SOURCE_PUBLISHER
         and pub["cpu_micros_per_second"] == 2000000 and pub["additional_ram"] == pub["resource_credit_bytes"] == 0
         and owner in ("reserved","starting","transition","running","awaiting_verified_receipt","failed_drained","closed") and pub["charged"] == (owner != "closed")
         and pub["additional_home"] == (16*M if pub["charged"] else 0) and native(core) == row["native"],
         "duplicate return, changing closure, underfunded HOME or serial publisher")
    return whole
