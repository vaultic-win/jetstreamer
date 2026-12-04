"""Project Foundation's verified epoch 230 close through slot 99,556,007."""

import math
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
CYCLE = CONTROL / "cycle-epoch266-115069270-v2.py"
CYCLE_SHA = "401d6417ed2221da0fa5975f35e82dc22c5ff0bd0b36876df93fa11a917c965d"
UNIT = "horizon-qualify-230-following-99547701-v1.service"
DRAIN = {
    "path": str(BASE / "horizon230-following-99547701-runtime-v1/terminal.json"),
    "sha256": "d25a3c195a009cf879ab5d921a6515b052b1d2dbb094ebfeea00a2aca3dc1a45",
}
PLAYBACK = {
    "path": str(BASE / "horizon230-through-99556007-full-poh-v1/receipt.json"),
    "sha256": "72d112edbf288adc504aab9541270c044c238934901e9a1949b2080546285d8a",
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
    assert closed["schema"] == "foundation-epoch230-following-99547701-drain-v1"
    assert closed["guard_drained"] and closed["state"] == "local-segment-committed"
    assert native["native_manifest_complete_verified"] and native["producer_drained"]
    assert native["producer_exit_status"] == 0 and native["launch"] == closed["launch"]
    assert native["pid1_exit"] == closed["pid1_exit"] and closed["launch"] in intent["evidence"]
    assert closed["publication_authorized"] is native["publication_authorized"] is playback["publication_authorized"] is False
    assert owner["Id"] == native["unit"] == closed["unit"] == launch["unit"] == manager["Id"] == UNIT
    assert owner["InvocationID"] == native["invocation_id"] == closed["invocation_id"] == launch["invocation_id"] == manager["InvocationID"]
    assert (manager["ExecMainCode"], manager["ExecMainStatus"], manager["Result"]) == ("1", "0", "success")
    assert (native["first_slot"], native["last_slot"], native["slot_count"]) == (99_547_702, 99_556_007, 8_306)
    edges = native["adjacent_checkpoints"]
    assert edges["bootstrap_consensus_fields_match"] and edges["terminal_blockhash_matches"]
    assert playback["schema"] == "foundation-epoch230-99556007-full-poh-v1"
    assert (playback["first_slot"], playback["last_slot"], playback["positions"], playback["poh_blocks"]) == (99_547_702, 99_556_007, 8_306, 7_800)
    assert playback["native_terminal"] == start["native_terminal"] == closed["native_terminal"]
    assert playback["archive"] == start["archive"] == native["archive"]
    assert playback["invocation_id"] == start["invocation_id"]
    forecast = intent["forecast"]
    first, last = forecast["remaining_slot_range"]
    assert (first, last, forecast["completed_window_positions"], forecast["window_positions_credited"]) == (99_437_434, 99_791_404, 110_268, 0)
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
    basis = ("The private replay reached slot 99,556,007, and full PoH readback verified all "
             "8,306 positions. The remaining estimate uses the prior measured replay rate "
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
