"""Finish the existing epoch 266 overlap and seal the next window's source."""

import json
import os
import re
import subprocess
import sys
import time

from epoch266_extension_overlap import WINDOW_115028054 as WINDOW, bound, finish
from epoch266_115021104_source import AFTER_115028054, checked_inputs, seal_source, source_after_overlap


SUCCESS = "7ad2d189f7e94e70a38c781354912448"
FAILURE = "d9b373ed55a64feb8242e02dbe79a49c"


def wait_for_exit(invocation):
    # The service runtime bounds this follow. A completed invocation is read from
    # the current boot's journal immediately, including after a controller restart.
    with subprocess.Popen(
        ["/usr/bin/journalctl", "--boot", "--follow", "--lines=1", "--no-pager",
         "--output=json", "_PID=1", "_UID=0", f"UNIT={WINDOW.unit}",
         f"INVOCATION_ID={invocation}", f"MESSAGE_ID={SUCCESS}", f"MESSAGE_ID={FAILURE}"],
        stdout=subprocess.PIPE, text=True,
    ) as reader:
        try:
            line = reader.stdout.readline()
        finally:
            reader.terminate()
    if not line:
        raise RuntimeError(f"journal ended before overlap invocation {invocation} exited")
    event = json.loads(line)
    if event["MESSAGE_ID"] != SUCCESS:
        raise RuntimeError(f"overlap invocation {invocation} failed: {event['MESSAGE']}")


def wait_for_drain(invocation):
    for _ in range(6):
        try:
            output = subprocess.check_output(
                ["/usr/bin/systemctl", "show", WINDOW.unit, "-p",
                 "ActiveState,InvocationID,MainPID,ControlGroup"],
                text=True, timeout=15,
            )
        except subprocess.TimeoutExpired:
            continue
        owner = dict(line.split("=", 1) for line in output.splitlines())
        if owner["InvocationID"] not in ("", invocation):
            raise RuntimeError(f"{WINDOW.unit} changed invocation after exit")
        if (owner["ActiveState"], owner["MainPID"], owner["ControlGroup"]) == ("inactive", "0", ""):
            return
        time.sleep(3)
    raise RuntimeError(f"{WINDOW.unit} did not drain after invocation {invocation} exited")


def main(launch_sha):
    assert __debug__ and os.geteuid() == 0 and re.fullmatch(r"[0-9a-f]{64}", launch_sha)
    os.umask(0o077)
    launched = bound({"path": str(WINDOW.state / "launch.json"), "sha256": launch_sha})
    assert launched["schema"] == "foundation-epoch266-extension-overlap-launch-v1"
    assert launched["publication_authorized"] is False
    owner = launched["owner"]
    invocation = owner["InvocationID"]
    assert owner["Id"] == WINDOW.unit and re.fullmatch(r"[0-9a-f]{32}", invocation)
    wait_for_exit(invocation)
    wait_for_drain(invocation)
    completion = finish(WINDOW)
    window = AFTER_115028054
    prior, terminal = checked_inputs(window)
    source = seal_source(window.state, source_after_overlap(prior, terminal, window))
    print(json.dumps({"comparison": completion, "source": source}, sort_keys=True))


if __name__ == "__main__":
    main(*sys.argv[1:])
