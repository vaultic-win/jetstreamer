"""Account for the drained epoch 146 replay and retain its verifier's allowance."""

import json
from pathlib import Path
import subprocess

GIB = 1 << 30
FIELD = "closed146_compute_return"
ROOT = Path("/var/lib/jetstreamer/horizon_runtime_data")
STATE = ROOT / "epoch146-full-local-admission-20261126-v1"
VERIFY = STATE / "current-reader-verification-v1"
PRODUCER = "horizon-qualify-146-full-local-20261126-v1.service"
INVOCATION = "8335cc04ab4947109edac899552ac2f8"
GUARD = "horizon-guard-146-full-local-20261126-v1"
PRODUCER_RAM, GUARD_RAM, VERIFIER_RAM = 68 * GIB, GIB, 6 * GIB
RETURNED_RAM = PRODUCER_RAM - VERIFIER_RAM
TERMINAL = dict(path=str(STATE / "FULL146_STATUS_TERMINAL.json"),
                sha256="553f105bb829be2f5c77c57f9b3b290592c6f359c08dcd3e2d05a750fa39d264")
ORIGINAL_PRICE = dict(path=str(STATE / "FULL146_POST_GUARD_CAPACITY.json"),
                      sha256="2d8ac8beef9fb4c35ca5a5da18979fcb5789ccabe0a80ae9c8feff32862ea056")
SIX = dict(path=str(ROOT / "epoch172-full-half-core-20261120-v1/POST_GUARD_CAPACITY.json"),
           sha256="e94d1b2cb8eed6c1df6ffa4e5958a24e660ef25fbd7e9a80e99a1cf914afc9eb")
PLAN = dict(path=str(VERIFY / "FULL_VERIFY_PLAN.json"),
            sha256="9d343cefd9c81ab1a4d37d090d5bcdc2ec30862ededa09c82243cd7f28a828cc")
DISPATCH = dict(path=str(VERIFY / "FULL_VERIFY_DISPATCH.json"),
                sha256="250f8332a8332c54e577b615e21d0a3598ffead78e6c465be3f80cd9f8dd8399")


def native(unit):
    fields = "Id,ActiveState,SubState,Job,MainPID,ControlPID,ControlGroup,InvocationID,MemoryMax,MemorySwapMax,CPUQuotaPerSecUSec"
    output = subprocess.check_output(["/usr/bin/systemctl", "show", "--all", "-p", fields, unit],
                                     text=True, timeout=15)
    return dict(line.split("=", 1) for line in output.splitlines())


def prove(whole, read, need):
    native_price = whole["base_169"]["native"]
    original = native_price["raw"]["joint"]["original_146_accounting"]
    terminal = read(TERMINAL)
    fleet = read(whole["fleet"])
    row = fleet["current_full146"]
    history = whole["base_169"]["accounting"]["old_six_owner_lineage"]
    paid = read(ORIGINAL_PRICE)
    source = paid["native_successor_quote"]
    inherited = read(SIX)
    archived = terminal["archive"]
    need(original["phase"] == row["phase"] == "terminal" and original["invocation"] == INVOCATION
         and original["unit"] == PRODUCER and original["terminal"] == row["terminal"] == TERMINAL
         and original["archive"] == archived and original["resident"] == 0 and not original["sample"]
         and not any(actor["epoch"] == 146 for actor in native_price["observed_actors"])
         and terminal["disposition"] == "local-complete"
         and not terminal["archive_publication_authorized"] and not terminal["resource_credit_bytes"]
         and successful_exit(terminal["pid1_terminal_event"]), "different drained epoch 146 replay")
    need(ORIGINAL_PRICE in history["references"] and SIX in history["references"]
         and history["same_169_compute"] and history["original_146_donor_epoch"] == 168
         and history["static_169_memory"] == history["retained_146_donor_memory"]
             == paid["fit"]["donor_memory_bytes_used"] == PRODUCER_RAM + GUARD_RAM
         and paid["active_full146"]["actor"]["producer_invocation_id"] == INVOCATION
         and read(paid["proposal"])["reuse_ended_epoch168_compute"]
         and source["registered_host_equation"]["source"] == SIX
         and source["complete_memory_plus_reserve_bytes"] == inherited["complete_memory_plus_reserve_bytes"]
         and history["bounded_167_base"] == inherited["complete_memory_plus_reserve_bytes"] - 16 * GIB + 200 * (1 << 20)
         and "closed172_compute_return" in whole, "epoch 146 booking is absent from the inherited price")
    for unit in (PRODUCER, GUARD + ".service", GUARD + ".timer"):
        state = native(unit)
        need(state["Id"] == unit and state["ActiveState"] == "inactive" and not state["Job"]
             and not state.get("ControlGroup") and state.get("MainPID", "0") == state.get("ControlPID", "0") == "0"
             and not Path("/sys/fs/cgroup/system.slice", unit).exists(), "undrained epoch 146 unit " + unit)
    plan, dispatch = read(PLAN), read(DISPATCH)
    verifier = native(plan["unit"])
    need(plan["terminal"] == TERMINAL and plan["archive"] == archived
         and dispatch["argv"] == ["/usr/bin/env", *plan["argv"]]
         and plan["memory_max"] == VERIFIER_RAM and plan["cpu_quota_micros_per_second"] == 1_000_000
         and verifier["Id"] == dispatch["unit"]["Id"] == plan["unit"]
         and not verifier["Job"] and not plan["archive_publication_authorized"],
         "different epoch 146 verifier booking")
    if verifier["ActiveState"] == "active":
        need(verifier["InvocationID"] == dispatch["unit"]["InvocationID"]
             and verifier["MainPID"] == dispatch["unit"]["MainPID"]
             and verifier["MemoryMax"] == str(VERIFIER_RAM) and verifier["MemorySwapMax"] == "0"
             and verifier["CPUQuotaPerSecUSec"] == "1s", "different live epoch 146 verifier limits")
    else:
        need(verifier["ActiveState"] in ("inactive", "failed") and verifier["MainPID"] == "0"
             and not verifier["ControlGroup"], "epoch 146 verifier changed phase during pricing")
    return dict(terminal=TERMINAL, source_quote=ORIGINAL_PRICE, inherited_quote=SIX, verification_plan=PLAN,
                verifier_dispatch=DISPATCH, verifier_ram=VERIFIER_RAM, retained_guard_ram=GUARD_RAM,
                returned_ram=RETURNED_RAM, returned_cpu=0, physical_credit_bytes=0)


def successful_exit(event):
    return (event.get("_PID"), event.get("_UID"), event.get("UNIT"), event.get("INVOCATION_ID"), event.get("MESSAGE_ID")) == (
        "1", "0", PRODUCER, INVOCATION, "7ad2d189f7e94e70a38c781354912448")


def settle(whole, read, need):
    required, available = whole["required_ram"], whole["available_ram"]
    need(FIELD not in whole and whole["resource_credit_bytes"] == 0 and required >= PRODUCER_RAM + GUARD_RAM
         and whole["ram_margin"] == available - required
         and whole["fits"] == (whole["home_margin"] >= 0 and available >= required),
         "unexpected or already settled epoch 146 price")
    settled = required - RETURNED_RAM
    evidence = dict(prove(whole, read, need), previous_required_ram=required, required_ram=settled)
    return dict(whole, **{FIELD: evidence}, required_ram=settled, ram_margin=available - settled,
                fits=whole["home_margin"] >= 0 and available >= settled)
