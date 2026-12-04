"""Advance the sealed twenty-fourth replay from its predecessor and accepted roster receipts."""

import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from checkpoint162_registration import bind, need, reference
from checkpoint169_registration import shared
from checkpoint169_turnover import latest_fleet
from qualify_twentyfourth162_indexes import BASE, PREVIOUS

PYTHON = ["/usr/bin/python3", "-IB"]
NAME = "twentyfourth"
ENTRY = [*PYTHON, str(HERE / "thirteenth162_turnover.py")]
# The twenty-seventh interval spent 288 seconds from dispatch through guard release.
LAUNCH_WINDOW = 330


def invoke(command):
    result = subprocess.run(command, stdout=subprocess.PIPE, text=True)
    print(result.stdout, end="", flush=True)
    result.check_returncode()
    return json.loads(result.stdout.strip().splitlines()[-1])


def registration_proof(current, interface, indexes, args, *, name, base):
    key = name + "162"
    pv, directory, price, _, owner, _, _ = current
    ledger = bind(reference(directory / "SOURCE.json"))
    if ledger.get(key + "_interface") == interface:
        previous = reference(directory.with_name(f"issued-price-v{pv - 1}") / "deployment-seal-receipt.json")
        for path in sorted(base.glob(key.upper() + "_REGISTRATION_QA_*.json"), reverse=True):
            pin = reference(path)
            proof = bind(pin)
            if (proof["interface"] == interface and proof["indexes"] == indexes
                    and proof["revision"] == ledger[key + "_revision"]
                    and proof["writer_parent"] == owner and proof["price_parent"] == previous):
                return pin
        raise ValueError(f"issued epoch 162 price {price['sha256']} lacks its registration fixture")
    runtime_limit = "25min" if name == "thirtyeighth" else "20min"
    fixture = invoke([
        "/usr/bin/systemd-run", "--quiet", "--collect", "--wait", "--pipe", "--service-type=exec",
        f"--unit=horizon-epoch162-{name}-registration-{time.time_ns()}.service",
        "--property=CPUQuota=200%", "--property=MemoryMax=768M", "--property=MemorySwapMax=0",
        # The rehearsal projects its own operation lock inside this mount namespace.
        "--property=TasksMax=96", "--property=PrivateMounts=yes", f"--property=RuntimeMaxSec={runtime_limit}",
        "--", *ENTRY, "fixture", *args,
    ])
    need(fixture["fits"], "epoch 162 registration did not fit the accepted roster")
    return fixture["qualification"]


def wait_for_launch_window():
    """Wait outside the operation lock so the cadence can accept its next fleet."""
    limit = time.monotonic() + 9 * 60
    previous = None
    while time.monotonic() < limit:
        fleet = latest_fleet()
        if fleet != previous:
            previous = fleet
            timer = bind(fleet)["sole_next_timer"]
            need(timer.startswith("horizon-observer-") and timer.endswith(".timer") and "/" not in timer,
                 "different observation timer")
            raw = subprocess.check_output(
                ["/usr/bin/systemctl", "show", timer, "-p", "NextElapseUSecRealtime", "--value"],
                text=True, timeout=10, env=dict(os.environ, LC_ALL="C", TZ="UTC"),
            ).strip()
            if raw and raw != "n/a":
                deadline = int(subprocess.check_output(["/usr/bin/date", "-u", "-d", raw, "+%s"], timeout=5))
                if deadline - time.time() > LAUNCH_WINDOW:
                    return
            print(json.dumps({"waiting_for_next_accepted_fleet": fleet}), flush=True)
        time.sleep(2)
    raise TimeoutError("no accepted fleet with enough time for guarded launch")


def advance(*, name=NAME, base=BASE, previous=PREVIOUS, interface_name="INTERFACE_54.json",
            previous_index_name="HELD_INDEX_ACCESS.json"):
    key = name + "162"
    interface = reference(base / interface_name)
    prior_indexes = reference(previous / previous_index_name)
    indexes = invoke([
        *PYTHON, str(HERE / f"qualify_{name}162_indexes.py"),
        "--previous-index-sha256", prior_indexes["sha256"], "--interface-sha256", interface["sha256"],
    ])
    args = ["--interval", name, "--interface-sha256", interface["sha256"], "--indexes-sha256", indexes["sha256"]]
    current = shared.current()
    if current[-1].get(key + "_interface") != interface:
        proof = registration_proof(current, interface, indexes, args, name=name, base=base)
        options = ["--qualification", proof["path"], proof["sha256"]]
        for mode in ("issue-price", "issue-writer"):
            invoke([*ENTRY, mode, *args, *options])
        # Qualification can finish beside a scheduled sample. Let the incumbent
        # finish that observation before binding the new writer to an armed clock.
        wait_for_launch_window()
        ready = invoke([*ENTRY, "ready", *args, *options])
        writer = bind(ready)["package"]
        cutover = Path(writer["path"]).with_name(f"cutover{current[3] + 1}.py")
        member, = (row for row in bind(writer)["members"] if row["name"] == cutover.name)
        need(reference(cutover)["sha256"] == member["sha256"], "changed sealed writer cutover")
        subprocess.run([*PYTHON, str(cutover), "--cutover", ready["path"]], check=True)
    if not (base / "split-v1").exists():
        wait_for_launch_window()
    launch = invoke([*ENTRY, "launch", *args])
    need(launch.get("fits", True) and "unreleased_closure" not in launch,
         "the epoch 162 replay did not receive its guarded grant")
    actor = launch.get("launch", launch)
    invocation = actor.get("invocation") or actor["invocation_id"]
    progress = [*PYTHON, str(HERE / "fourth162_first_progress.py"), invocation, "--interval", name]
    if not (base / (key.upper() + "_FIRST_PROTECTED_BLOCK.json")).exists():
        invoke(progress)
    invoke([*progress, "--transactions"])


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "use the verified checkpoint controller")
    os.umask(0o077)
    advance()
