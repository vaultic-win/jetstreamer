"""Reconcile the real saved status wave and verify the reconstructed fleet in private mounts."""

import os
from pathlib import Path
import sys


def run():
    directory, binding, sha = sys.argv[1:]
    sys.path.insert(0, directory)
    import status_cycle as writer

    writer.need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"),
                "recovery qualification needs private mounts")
    stopped = writer.checked(dict(path=binding, sha256=sha))
    before = writer.checked(stopped["fleet"])
    result = writer.one_cycle(stopped["fleet"], before["sole_next_observer"],
                              writer.handoff(), stopped["sample"])
    fleet = writer.checked(result)
    bridge = writer.checked(stopped["statuses"])["receipts"]["169"]
    sampled = writer.checked(bridge)["short_repair169_sample"]
    lane, = (actor for actor in fleet["actual_active_private_diagnostics"] if actor["epoch"] == 169)
    row = fleet["current_private169_short_repair"]
    writer.need(fleet["observer"] == stopped["sample"] and fleet["sole_next_timer"] == stopped["successor_timer"]
                and fleet["sole_next_observer"] == stopped["successor_config"]
                and lane["unit"]["InvocationID"] == row["invocation"]
                and lane["transaction_replay_claimed"] and row == sampled
                and fleet["complete_active_status_receipts"]["169"] == bridge
                and writer.timer_names() == [stopped["successor_timer"]], "fixture changed the sample, bridge or clock")
    print(result, flush=True)


if __name__ == "__main__":
    run()
