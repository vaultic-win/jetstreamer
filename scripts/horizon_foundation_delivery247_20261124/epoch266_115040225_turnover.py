"""Verify the drained epoch 266 interval and seal the next retained source."""

import json
import os
from pathlib import Path
import subprocess
import sys
import time

from epoch266_115021104_source import (
    AFTER_115040225,
    checked_inputs,
    read_pinned,
    seal_source,
    source_after_overlap,
)
from epoch266_extension_overlap import (
    BASE,
    WINDOW_115040225,
    binding,
    bound,
    finish,
    launch,
    properties,
    scope_for,
)


WINDOW = AFTER_115040225
COMPARE = WINDOW_115040225
TOOLS = BASE / "horizon266-window-115040225-overlap-tools-v1"
ROSTER = TOOLS / "horizon-native262-foundation-roster"
DRAIN = WINDOW.previous_runtime / "terminal.json"
LAUNCH_PATH = "epoch266-115040225-overlap-after-drain-v1.path"
FINISH_PATH = "epoch266-115040225-next-source-v1.path"
SUCCESS = "7ad2d189f7e94e70a38c781354912448"
FAILURE = "d9b373ed55a64feb8242e02dbe79a49c"


def check_tools():
    release = bound(binding(TOOLS / "acceptance.json"))
    assert release["schema"] == "foundation-epoch266-115040225-overlap-tool-qualification-v1"
    assert release["image"] == binding(COMPARE.image) and release["roster"] == binding(ROSTER)
    assert release["shared_positions"] == COMPARE.slot_count == 45_747
    assert release["missing_terminal_refused"] is True and release["publication_authorized"] is False
    assert release["source_preparation"] == WINDOW.preparation
    return checked_inputs(WINDOW)


def fit_after_drain(roster):
    until = time.monotonic() + 120
    while True:
        target = BASE / f"horizon262-foundation-roster-266-115040225-overlap-{time.time_ns()}"
        result = subprocess.run([roster, target, "--verify266-115040225-overlap-quote"],
                                capture_output=True, text=True, timeout=60)
        if result.returncode == 0:
            reference = json.loads(result.stdout)
            assert reference == binding(target / "roster.json")
            return reference
        if time.monotonic() >= until or "Foundation cadence lock is busy" not in result.stderr:
            raise RuntimeError(result.stderr.strip())
        time.sleep(2)


def launch_after_drain(roster):
    release = read_pinned(WINDOW.preparation)
    reference = binding(DRAIN)
    receipt = bound(reference)
    assert receipt["launch"] == release["predecessor_launch"]
    assert receipt["invocation_id"] == WINDOW.replay_invocation
    assert receipt["state"] == "local-segment-committed" and receipt["guard_drained"] is True
    assert receipt["publication_authorized"] is False
    recorded = COMPARE.state / "launch.json"
    if recorded.is_file():
        launched = bound(binding(recorded))
        _, scope = scope_for(launched["roster"], COMPARE)
        assert scope["current_drain"] == reference and launched["owner"]["Id"] == COMPARE.unit
        result = binding(recorded)
    else:
        fit = fit_after_drain(roster)
        _, scope = scope_for(fit, COMPARE)
        assert scope["current_drain"] == reference
        result = launch(fit, COMPARE)
    subprocess.run(["systemctl", "stop", LAUNCH_PATH], check=True, timeout=15)
    return result


def finish_after_exit(prior, terminal):
    recorded = bound(binding(COMPARE.state / "launch.json"))
    assert recorded["owner"]["Id"] == COMPARE.unit and recorded["publication_authorized"] is False
    invocation = recorded["owner"]["InvocationID"]
    assert len(invocation) == 32
    with subprocess.Popen(
        ["journalctl", "--boot", "--follow", "--lines=1", "--no-pager", "--output=json",
         "_PID=1", "_UID=0", f"UNIT={COMPARE.unit}", f"INVOCATION_ID={invocation}",
         f"MESSAGE_ID={SUCCESS}", f"MESSAGE_ID={FAILURE}"],
        stdout=subprocess.PIPE, text=True,
    ) as journal:
        try:
            event = json.loads(journal.stdout.readline())
        finally:
            journal.terminate()
    assert event["MESSAGE_ID"] == SUCCESS
    until = time.monotonic() + 30
    while True:
        owner = properties(COMPARE.unit)
        assert owner["InvocationID"] in ("", invocation)
        if (owner["ActiveState"], owner["MainPID"], owner["ControlGroup"]) == ("inactive", "0", ""):
            break
        assert time.monotonic() <= until
        time.sleep(0.25)
    comparison = finish(COMPARE)
    source = seal_source(WINDOW.state, source_after_overlap(prior, terminal, WINDOW))
    subprocess.run(["systemctl", "stop", FINISH_PATH], check=True, timeout=15)
    return {"comparison": comparison, "source": source}


def main(action, roster_path=None, roster_sha256=None):
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    prior, terminal = check_tools()
    roster = ROSTER
    if roster_path is not None:
        assert action in ("--launch", "--check-pending")
        roster = Path(roster_path)
        assert binding(roster) == {"path": roster_path, "sha256": roster_sha256}
    if action == "--check-pending":
        assert not DRAIN.exists() and not COMPARE.state.exists() and not WINDOW.state.exists()
        owner = properties(WINDOW.replay_unit)
        assert owner["ActiveState"] == "active" and owner["InvocationID"] == WINDOW.replay_invocation
        result = {"wait_for": str(DRAIN), "overlap_positions": COMPARE.slot_count,
                  "next_slot": terminal["slot"], "replay_admission_issued": False}
    elif action == "--launch":
        result = launch_after_drain(roster)
    else:
        assert action == "--finish"
        result = finish_after_exit(prior, terminal)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main(*sys.argv[1:])
