"""Continue the verified epoch 169 checkpoint to the first guarded work."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checkpoint169_turnover as turnover
from checkpoint169_registration import frozen, need, read, shared
from following_prepare import git
from next169_first_progress import first
import registered169_after_73375639 as previous

PYTHON = ["/usr/bin/python3", "-IB"]
ENTRY = str(HERE / "checkpoint169_turnover.py")


def result(command):
    # Keep every stage's output in the controller journal, including before an error.
    job = subprocess.Popen(command, text=True, stdout=subprocess.PIPE)
    last = ""
    with job.stdout:
        for line in job.stdout:
            print(line, end="", flush=True)
            if line.strip():
                last = line
    status = job.wait()
    if status:
        raise subprocess.CalledProcessError(status, command)
    return json.loads(last)


def qualify(contract, current, revision, args, registration):
    pv, pdir, price, _, owner, _, _ = current
    key, route = registration.KEY, registration.ROUTE
    if read(frozen(pdir / "SOURCE.json")).get(key + "_interface") == contract.interface:
        for path in sorted(route.base.glob("CHECKPOINT169_REGISTRATION_QA_*.json"), reverse=True):
            pin = frozen(path)
            proof = read(pin)
            if (proof["revision"] == revision and proof["writer_parent"] == owner
                    and proof["price_parent"] == frozen(
                        pdir.with_name(f"issued-price-v{pv-1}") / "deployment-seal-receipt.json")):
                turnover.check_proof(pin, contract, revision)
                turnover.confirm_price(price, proof, contract)
                return pin
        raise ValueError("issued epoch 169 price lacks a matching registration receipt")
    runtime = getattr(registration, "QUALIFICATION_RUNTIME", "9min")
    qualified = result([
        "/usr/bin/systemd-run", "--quiet", "--collect", "--wait", "--pipe", "--service-type=exec",
        f"--unit=horizon-169-{route.first - 1}-registration-{time.time_ns()}.service",
        "--property=CPUQuota=175%", "--property=MemoryMax=512M", "--property=MemorySwapMax=0",
        "--property=TasksMax=96", "--property=PrivateMounts=yes", f"--property=RuntimeMaxSec={runtime}",
        "--", "/usr/bin/unshare", "--mount", "--propagation", "private",
        *PYTHON, ENTRY, "fixture", *args,
    ])
    need(qualified["fits"], "epoch 169 registration did not fit the accepted roster")
    return qualified["qualification"]


def advance(registration=previous):
    route = registration.ROUTE
    interface = frozen(route.base / "INTERFACE_48.json")["sha256"]
    package = frozen(route.base / "PRIVATE_PACKAGE_COMPLETE.json")["sha256"]
    indexes = frozen(route.base / "HELD_INDEX_ACCESS.json")["sha256"]
    terminal = registration.TERMINAL["sha256"]
    contract = registration.Contract(interface, terminal, package_sha=package, indexes_sha=indexes)
    args = [f"--after-{route.first - 1}", interface, terminal, "--sealed", package, indexes]
    current = shared.current()
    revision = git(HERE.parents[1], "rev-parse", "HEAD").decode().strip()
    if current[-1].get(registration.KEY + "_interface") != contract.interface:
        qualification = qualify(contract, current, revision, args, registration)
        options = ["--qualification", qualification["path"], qualification["sha256"]]
        for mode in ("issue-price", "issue-writer"):
            result([*PYTHON, ENTRY, mode, *args, *options])
        ready = result([*PYTHON, ENTRY, "ready", *args, *options])
        writer = read(ready)["package"]
        version = current[3] + 1
        cutover = Path(writer["path"]).with_name(f"cutover{version}.py")
        member, = (row for row in read(writer)["members"] if row["name"] == cutover.name)
        need(frozen(cutover)["sha256"] == member["sha256"], "changed sealed writer cutover")
        result([*PYTHON, str(cutover), "--cutover", ready["path"]])
    launch = result([*PYTHON, ENTRY, "launch", *args])
    need(launch.get("fits", True), "guarded epoch 169 launch did not fit the current roster")
    actor = launch.get("launch", launch)
    invocation = actor.get("invocation") or actor["invocation_id"]
    block = first(invocation, bootstrap_slot=route.first - 1, interface_sha256=interface)
    print(json.dumps(block, sort_keys=True), flush=True)
    progress = first(invocation, transactions=True, bootstrap_slot=route.first - 1, interface_sha256=interface)
    print(json.dumps(progress, sort_keys=True), flush=True)


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "use the verified checkpoint controller")
    os.umask(0o077)
    advance()
