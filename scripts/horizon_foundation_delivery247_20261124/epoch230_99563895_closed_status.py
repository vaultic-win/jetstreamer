"""Project Foundation's verified epoch 230 close through slot 99,563,895."""

import math
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PRIOR = CONTROL / "epoch212_91593602_cadence.py"
PRIOR_SHA = "cf37e59d0af0572f965848723a388680393ecee268fd503777e44b74c9ef5792"
CYCLE = CONTROL / "cycle-epoch212-91593602-v1.py"
CYCLE_SHA = "223ff50fc3b909a4b95eb61418a65730cadd4fa5fc049bc156fae37e6077ca0b"
UNIT = "horizon-qualify-230-following-99556007-v1.service"
DRAIN = {
    "path": str(BASE / "horizon230-following-99556007-runtime-v1/terminal.json"),
    "sha256": "f3bef05f349f3a9110629ee608c815aa80ef2f6a3be235a8f6c9d48984524750",
}
PLAYBACK = {
    "path": str(BASE / "horizon230-through-99563895-full-poh-v1/receipt.json"),
    "sha256": "ce35ef359ee38479ec49fab530e50bb45576549d28e8f064462a7729e7c70d3c",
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
    assert closed["schema"] == "foundation-epoch230-following-99556007-drain-v1"
    assert closed["guard_drained"] and closed["state"] == "local-segment-committed"
    assert native["native_manifest_complete_verified"] and native["producer_drained"]
    assert native["producer_exit_status"] == 0 and native["launch"] == closed["launch"]
    assert native["pid1_exit"] == closed["pid1_exit"] and closed["launch"] in intent["evidence"]
    assert closed["publication_authorized"] is native["publication_authorized"] is playback["publication_authorized"] is False
    assert owner["Id"] == native["unit"] == closed["unit"] == launch["unit"] == manager["Id"] == UNIT
    assert owner["InvocationID"] == native["invocation_id"] == closed["invocation_id"] == launch["invocation_id"] == manager["InvocationID"]
    assert (manager["ExecMainCode"], manager["ExecMainStatus"], manager["Result"]) == ("1", "0", "success")
    assert (native["first_slot"], native["last_slot"], native["slot_count"]) == (99_556_008, 99_563_895, 7_888)
    edges = native["adjacent_checkpoints"]
    assert edges["bootstrap_consensus_fields_match"] and edges["terminal_blockhash_matches"]
    assert playback["schema"] == "foundation-epoch230-99563895-full-poh-v1"
    assert (playback["first_slot"], playback["last_slot"], playback["positions"], playback["poh_blocks"]) == (99_556_008, 99_563_895, 7_888, 7_400)
    assert playback["native_terminal"] == start["native_terminal"] == closed["native_terminal"]
    assert playback["archive"] == start["archive"] == native["archive"]
    assert playback["invocation_id"] == start["invocation_id"]
    forecast = intent["forecast"]
    first, last = forecast["remaining_slot_range"]
    assert (first, last, forecast["completed_window_positions"], forecast["window_positions_credited"]) == (99_437_434, 99_791_404, 118_574, 0)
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
    basis = ("The private replay reached slot 99,563,895, and full PoH readback verified all "
             "7,888 positions. The remaining estimate uses the prior measured replay rate "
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

    assert __debug__ and sys.argv[1:] == ["run"]
    assert ref(CYCLE)["sha256"] == CYCLE_SHA and ref(PRIOR)["sha256"] == PRIOR_SHA
    install(seven_status)
    sys.argv[0] = str(PRIOR)
    runpy.run_path(str(PRIOR), run_name="__main__")
