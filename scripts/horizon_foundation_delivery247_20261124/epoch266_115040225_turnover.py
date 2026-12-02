"""Verify the drained epoch 266 interval and seal the next retained source."""

import json
import os
from pathlib import Path
import subprocess
import sys
import time

from epoch266_115021104_source import (
    AFTER_115040225,
    AFTER_115046201,
    checked_inputs,
    read_pinned,
    seal_source,
    source_after_overlap,
)
from epoch266_extension_overlap import (
    BASE,
    binding,
    bound,
    finish,
    launch,
    properties,
    scope_for,
)


SUCCESS = "7ad2d189f7e94e70a38c781354912448"
FAILURE = "d9b373ed55a64feb8242e02dbe79a49c"


def check_tools(window, roster):
    comparison = window.overlap
    release = bound(binding(comparison.image.parent / "acceptance.json"))
    assert release["schema"] == f"foundation-epoch266-{window.previous_slot}-overlap-tool-qualification-v1"
    assert release["image"] == binding(comparison.image) and release["roster"] == binding(roster)
    assert release["shared_positions"] == comparison.slot_count
    assert release["missing_terminal_refused"] is True and release["publication_authorized"] is False
    assert release["source_preparation"] == window.preparation
    return checked_inputs(window)


def fit_after_drain(roster, closed):
    until = time.monotonic() + 120
    while True:
        target = BASE / f"horizon262-foundation-roster-266-{closed}-overlap-{time.time_ns()}"
        result = subprocess.run([roster, target, f"--verify266-{closed}-overlap-quote"],
                                capture_output=True, text=True, timeout=60)
        if result.returncode == 0:
            reference = json.loads(result.stdout)
            assert reference == binding(target / "roster.json")
            return reference
        if time.monotonic() >= until or "Foundation cadence lock is busy" not in result.stderr:
            raise RuntimeError(result.stderr.strip())
        time.sleep(2)


def launch_after_drain(roster, window):
    comparison = window.overlap
    release = read_pinned(window.preparation)
    reference = binding(window.previous_runtime / "terminal.json")
    receipt = bound(reference)
    assert receipt["launch"] == release["predecessor_launch"]
    assert receipt["invocation_id"] == window.replay_invocation
    assert receipt["state"] == "local-segment-committed" and receipt["guard_drained"] is True
    assert receipt["publication_authorized"] is False
    recorded = comparison.state / "launch.json"
    if recorded.is_file():
        launched = bound(binding(recorded))
        _, scope = scope_for(launched["roster"], comparison)
        assert scope["current_drain"] == reference and launched["owner"]["Id"] == comparison.unit
        result = binding(recorded)
    else:
        fit = fit_after_drain(roster, window.previous_slot)
        _, scope = scope_for(fit, comparison)
        assert scope["current_drain"] == reference
        result = launch(fit, comparison)
    subprocess.run(["systemctl", "stop", f"epoch266-{window.previous_slot}-overlap-after-drain-v1.path"],
                   check=True, timeout=15)
    return result


def finish_after_exit(prior, terminal, window):
    comparison = window.overlap
    recorded = bound(binding(comparison.state / "launch.json"))
    assert recorded["owner"]["Id"] == comparison.unit and recorded["publication_authorized"] is False
    invocation = recorded["owner"]["InvocationID"]
    assert len(invocation) == 32
    with subprocess.Popen(
        ["journalctl", "--boot", "--follow", "--lines=1", "--no-pager", "--output=json",
         "_PID=1", "_UID=0", f"UNIT={comparison.unit}", f"INVOCATION_ID={invocation}",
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
        owner = properties(comparison.unit)
        assert owner["InvocationID"] in ("", invocation)
        if (owner["ActiveState"], owner["MainPID"], owner["ControlGroup"]) == ("inactive", "0", ""):
            break
        assert time.monotonic() <= until
        time.sleep(0.25)
    verified = finish(comparison)
    source = seal_source(window.state, source_after_overlap(prior, terminal, window))
    subprocess.run(["systemctl", "stop", f"epoch266-{window.previous_slot}-next-source-v1.path"],
                   check=True, timeout=15)
    return {"comparison": verified, "source": source}


def main(action, roster_path=None, roster_sha256=None, *, window=AFTER_115040225):
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    comparison = window.overlap
    roster = comparison.image.parent / "horizon-native262-foundation-roster"
    prior, terminal = check_tools(window, roster)
    if roster_path is not None:
        assert action in ("--launch", "--check-pending")
        roster = Path(roster_path)
        assert binding(roster) == {"path": roster_path, "sha256": roster_sha256}
    if action == "--check-pending":
        drain = window.previous_runtime / "terminal.json"
        assert not drain.exists() and not comparison.state.exists() and not window.state.exists()
        owner = properties(window.replay_unit)
        assert owner["ActiveState"] == "active" and owner["InvocationID"] == window.replay_invocation
        result = {"wait_for": str(drain), "overlap_positions": comparison.slot_count,
                  "next_slot": terminal["slot"], "replay_admission_issued": False}
    elif action == "--launch":
        result = launch_after_drain(roster, window)
    elif action == "--finish":
        result = finish_after_exit(prior, terminal, window)
    else:
        raise ValueError(f"Unsupported turnover action {action}")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    arguments = sys.argv[1:]
    if arguments[:1] == ["--window-115052244"]:
        main(*arguments[1:], window=AFTER_115046201)
    else:
        main(*arguments)
