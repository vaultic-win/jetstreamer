"""Project Foundation's verified epoch 230 close through slot 99,540,161."""

import math
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
CYCLE = CONTROL / "cycle-epoch227-98148166-v1.py"
CYCLE_SHA = "72fa708d26ba1894394658718b997b5b32aeb765cb25b3ac95bb1c63afd4f22b"
UNIT = "horizon-qualify-230-following-99532078-v1.service"
DRAIN = {
    "path": str(BASE / "horizon230-following-99532078-runtime-v1/terminal.json"),
    "sha256": "6f764b2cf60ac71d51a606eae2ad491d80cbb7f90b25a46bdea1ad1682e4e176",
}
PLAYBACK = {
    "path": str(BASE / "horizon230-through-99540161-full-poh-v1/receipt.json"),
    "sha256": "794dc3f6844d31b4eda02b4cd332c4c38409ab1eb6ffc91f22d76b59aa08d29d",
}


def closed_comparison(intent):
    from ordinary249.delivery248 import bound

    closed = bound(DRAIN)
    native = bound(closed["native_terminal"])
    launch = bound(closed["launch"])
    playback = bound(PLAYBACK)
    start = bound(playback["start"])
    manager = bound(closed["pid1_exit"])["properties"]
    owner = intent["owner"]
    assert closed["schema"] == "foundation-epoch230-following-99532078-drain-v1"
    assert closed["guard_drained"] and closed["state"] == "local-segment-committed"
    assert native["native_manifest_complete_verified"] and native["producer_drained"]
    assert native["producer_exit_status"] == 0 and native["launch"] == closed["launch"]
    assert native["pid1_exit"] == closed["pid1_exit"] and closed["launch"] in intent["evidence"]
    assert closed["publication_authorized"] is native["publication_authorized"] is playback["publication_authorized"] is False
    assert owner["Id"] == native["unit"] == closed["unit"] == launch["unit"] == manager["Id"] == UNIT
    assert owner["InvocationID"] == native["invocation_id"] == closed["invocation_id"] == launch["invocation_id"] == manager["InvocationID"]
    assert (manager["ExecMainCode"], manager["ExecMainStatus"], manager["Result"]) == ("1", "0", "success")
    assert (native["first_slot"], native["last_slot"], native["slot_count"]) == (99_532_079, 99_540_161, 8_083)
    edges = native["adjacent_checkpoints"]
    assert edges["bootstrap_consensus_fields_match"] and edges["terminal_blockhash_matches"]
    assert playback["schema"] == "foundation-epoch230-99540161-full-poh-v1"
    assert (playback["first_slot"], playback["last_slot"], playback["positions"], playback["poh_blocks"]) == (99_532_079, 99_540_161, 8_083, 7_600)
    assert playback["native_terminal"] == start["native_terminal"] == closed["native_terminal"]
    assert playback["archive"] == start["archive"] == native["archive"]
    assert playback["invocation_id"] == start["invocation_id"]
    forecast = intent["forecast"]
    first, last = forecast["remaining_slot_range"]
    assert (first, last, forecast["completed_window_positions"], forecast["window_positions_credited"]) == (99_437_434, 99_791_404, 94_645, 0)
    assert first + forecast["completed_window_positions"] == native["first_slot"]
    runtime = int(manager["ExecMainExitTimestampMonotonic"]) - int(manager["ExecMainStartTimestampMonotonic"])
    rate = forecast["replay_slots_per_sec"]
    assert runtime > 0 and math.isfinite(rate) and rate > 0
    remaining = last - native["last_slot"]
    seconds = (math.ceil(remaining / rate) + forecast["repair_and_turnover_seconds"]
               + forecast["delivery_seconds"])
    preparation = {
        "phase": "verification",
        "jet_size_bytes": native["archive"]["identity"]["bytes"],
        "elapsed_execution_millis": runtime // 1000,
        "estimated_remaining_millis": seconds * 1000,
    }
    basis = ("The private replay reached slot 99,540,161, and full PoH readback verified all "
             "8,083 positions. The remaining estimate uses the prior measured replay rate "
             "and existing turnover and delivery allowances.")
    return [DRAIN, closed["native_terminal"], closed["pid1_exit"], PLAYBACK], preparation, basis


def install(status):
    previous = status.closed_230_comparison

    def comparison(intent):
        if intent["owner"]["Id"] == UNIT:
            return closed_comparison(intent)
        return previous(intent)

    status.closed_230_comparison = comparison


if __name__ == "__main__":
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    from ordinary249.delivery248 import ref
    import seven_status

    assert ref(CYCLE)["sha256"] == CYCLE_SHA
    install(seven_status)
    runpy.run_path(str(CYCLE), run_name="__main__")
