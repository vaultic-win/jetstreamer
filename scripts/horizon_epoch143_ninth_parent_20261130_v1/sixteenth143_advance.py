"""Qualify and start epoch 143’s sixteenth replay from its sealed launch package."""

import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sixteenth143_registration as registration

PYTHON = ["/usr/bin/python3", "-IB"]
ENTRY = str(HERE / "sixteenth143_registration.py")
need, read, frozen = registration.need, registration.read, registration.frozen


def result(command, *, last_line=False):
    response = subprocess.check_output(command, text=True)
    print(response, end="", flush=True)
    return json.loads(response.strip().splitlines()[-1] if last_line else response)


def run_guarded(command):
    process = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    print(process.stdout, end="", flush=True)
    print(process.stderr, end="", file=sys.stderr, flush=True)
    if process.returncode == 0:
        return True
    if ("fcntl.LOCK_EX | fcntl.LOCK_NB" not in process.stderr
            or "BlockingIOError: [Errno 11]" not in process.stderr):
        process.check_returncode()
    # The next attempt must use the roster and owner current after the active admission.
    with registration.shared.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
    return False


def qualification(current, revision, scope=registration.SCOPE, entry=ENTRY):
    price, owner = current[2], current[4]
    static = frozen(scope.static)
    for path in sorted(scope.base.glob(f"{scope.name.upper()}_REGISTRATION_QA_*.json"), reverse=True):
        pin = frozen(path)
        proof = read(pin)
        if proof["static"] != static or proof["writer_parent"] != owner:
            continue
        issued = (price["path"] == proof["fixture_price"]["path"]
                  and registration.signature(registration.members(price)) == proof["price_members"])
        if proof["source"] == revision and (price == proof["price_parent"] or issued):
            return pin, entry
    proof = result([
        "/usr/bin/systemd-run", "--quiet", "--collect", "--wait", "--pipe", "--service-type=exec",
        f"--unit=horizon-epoch143-{scope.name}-registration-{time.time_ns()}.service",
        "--property=CPUQuota=175%", "--property=MemoryMax=512M", "--property=MemorySwapMax=0",
        # The fixture first acquires the shared operation lock, then runs its bounded rehearsal.
        "--property=TasksMax=96", "--property=PrivateMounts=yes", "--property=RuntimeMaxSec=16min",
        "--", *PYTHON, entry, "qualify",
    ], last_line=True)
    return proof, entry


def advance(scope=registration.SCOPE, entry=ENTRY, *, source=__file__):
    scope.intake.previous.published_source(__file__, source)
    revision = registration.revision(scope)
    static, _ = registration.static_inputs(scope)
    current = registration.shared.current()
    key = f"{scope.name}_hourly143_contract"
    if key not in current[-1]:
        proof, entry = qualification(current, revision, scope, entry)
        need(read(proof)["price"]["fits"], "epoch 143’s next guarded replay does not fit")
        args = ["--proof", proof["path"], proof["sha256"]]
        for mode in ("issue-price", "issue-writer"):
            result([*PYTHON, entry, mode, *args], last_line=True)
        while True:
            handoff = result([*PYTHON, entry, "ready", *args], last_line=True)
            writer = read(handoff)["package"]
            operator = registration.sealed_member(writer, f"cutover{current[3] + 1}.py")
            if run_guarded([*PYTHON, operator["path"], "--cutover", handoff["path"]]):
                break
    held = scope.base / "HELD_OWNER.json"
    permit = scope.base / "barrier/allow"
    while not held.exists():
        current = registration.shared.current()
        price, owner, ready = current[2], current[4], current[-1]
        need(ready[key] == static["contract"]
             and read(frozen(Path(price["path"]).with_name("SOURCE.json")))[key] == static["contract"],
             "active writer or capacity provider enrolled a different replay")
        launcher = registration.sealed_member(static["operator"], f"launch_{scope.name}_hourly143.py")
        values = [value for pin in (static["contract"], owner, price, static["guard"])
                  for value in (pin["path"], pin["sha256"])]
        if run_guarded([*PYTHON, launcher["path"], *values]):
            break
    actor = read(frozen(held))
    need(permit.read_text() == actor["producer_invocation_id"] and actor["contract"] == static["contract"],
         "the next replay has no permit for its exact guarded invocation")
    progress = scope.base / "FIRST_PROTECTED_PROGRESS.json"
    listener = f"horizon-epoch143-{scope.name}-first-progress"
    if not progress.exists() and subprocess.run(["systemctl", "is-active", "--quiet", listener + ".path"]).returncode:
        capture = registration.sealed_member(static["operator"], f"capture_{scope.name}_hourly143.py")
        subprocess.run(["systemd-run", "--quiet", "--unit=" + listener, "--service-type=oneshot",
                        "--path-property=PathChanged=" + str(scope.base / "guard-receipts"),
                        "--property=ConditionPathExists=!" + str(progress),
                        "--property=TimeoutStartSec=30s", "--", *PYTHON, capture["path"]], check=True)
    return dict(invocation=actor["producer_invocation_id"], permit=frozen(permit), first_progress_pending=not progress.exists())


if __name__ == "__main__":
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "use the verified checkpoint controller")
    print(json.dumps(advance(), sort_keys=True), flush=True)
