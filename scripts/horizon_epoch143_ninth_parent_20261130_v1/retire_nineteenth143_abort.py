"""Retire the reusable controls of the exact unreleased nineteenth-interval hold."""

import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from nineteenth143_registration import SCOPE, shared as registration

need, read, frozen, save = registration.need, registration.read, registration.frozen, registration.save
BASE = SCOPE.base
UNIT = SCOPE.unit
GUARD = UNIT.replace("horizon-qualify-", "horizon-guard-")
# Read the exact private binding without importing writer-only modules.
import ast

adapter = ast.parse((HERE / "nineteenth143_abort_observer.py").read_bytes())
pins = {node.targets[0].id: ast.literal_eval(node.value) for node in adapter.body
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id in ("ABORT", "ABORT_INVOCATION", "HISTORY")}
ABORT, IID, READY_FIELD = (pins[name] for name in ("ABORT", "ABORT_INVOCATION", "HISTORY"))

FIELD = "current_private143_nineteenth_hourly"
RESET = BASE / "RETRY_CONTROLS_CLEARED.json"
FIXED = (
    "PRESTART_SCREEN.json", "NATIVE_PLAN.json", "STATIC_GUARD_PLAN.json",
    "STATIC_GUARD_VALIDATED.json", "ACTUAL_GUARD_PLAN.json", "HELD_OWNER.json",
)


def unit_state(unit):
    fields = "Id,LoadState,ActiveState,MainPID,ControlPID,ControlGroup,Job"
    rows = subprocess.run(
        ["/usr/bin/systemctl", "show", "--all", "-p", fields, "--", unit],
        capture_output=True, text=True, timeout=15,
    ).stdout.splitlines()
    return dict(row.split("=", 1) for row in rows)


def ensure_drained():
    for unit in (UNIT, GUARD, GUARD.removesuffix(".service") + ".timer"):
        current = unit_state(unit)
        expected = dict(Id=unit, LoadState="not-found", ActiveState="inactive", Job="")
        if unit.endswith(".service"):
            expected.update(MainPID="0", ControlPID="0", ControlGroup="")
        need(all(current.get(key) == value for key, value in expected.items()),
             f"{unit} is still present")


def stable_bytes(path, *, writable=False):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as handle:
        info = os.fstat(handle.fileno())
        need(stat.S_ISREG(info.st_mode) and info.st_uid == 0 and info.st_nlink == 1
             and not info.st_mode & (0o022 if writable else 0o222)
             and Path(path).resolve(strict=True) == path, f"untrusted 143 control {path}")
        return handle.read()


def sync(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def controls():
    pin = ABORT
    accepted = read(pin)
    archive = read(accepted["failure"])
    fleet = read(accepted["fleet"])
    terminal = fleet[FIELD]
    need(accepted["epoch"] == 143 and archive["invocation"] == accepted["invocation"] == IID
         and not accepted["retry_authorized"] and not archive["gate_released"] and not archive["replay_started"]
         and terminal["phase"] == "terminal" and terminal["native_terminal"] == accepted["terminal"]
         and terminal["actor"]["producer_invocation_id"] == IID and not terminal["transaction_replay_claimed"]
         and not terminal["archive_publication_authorized"] and fleet["all_active_status_reports_authenticated_readback"],
         "archive does not bind the accepted unreleased terminal")
    copied = {}
    for name, item in archive["copies"].items():
        original, preserved = Path(item["original"]["path"]), Path(item["archived"]["path"])
        need(original == BASE / name and original.is_relative_to(BASE)
             and preserved == Path(accepted["failure"]["path"]).parent / name
             and original not in copied and sha256(stable_bytes(preserved)).hexdigest()
             == item["original"]["sha256"] == item["archived"]["sha256"],
             "different archived nineteenth control")
        copied[original] = item["original"]["sha256"]
    held = BASE / FIXED[-1]
    need(copied[held] == terminal["held_owner"]["sha256"]
         and json.loads(stable_bytes(Path(accepted["archived_held"]["path"]))) == terminal["actor"],
         "archived held owner changed")
    contract = read(terminal["actor"]["contract"])
    need(not os.path.lexists(contract["prepared_output_file"])
         and not os.path.lexists(BASE / "FIRST_PROTECTED_PROGRESS.json")
         and not os.path.lexists(BASE / "POST_GUARD_SCREEN.json"),
         "the unreleased attempt gained output or a guard permit")
    receipts = BASE / "guard-receipts"
    samples = sorted(p for p in copied if p.parent == receipts and re.fullmatch(r"sample-[a-f0-9]{32}\.json", p.name))
    need(receipts.resolve(strict=True) == receipts and receipts.stat().st_uid == 0
         and set(receipts.iterdir()).issubset(samples) and samples, "foreign guard receipt")
    barrier = BASE / "barrier"
    if os.path.lexists(barrier):
        need(barrier.resolve(strict=True) == barrier and barrier.stat().st_uid == 0
             and not list(barrier.iterdir()), "the nineteenth barrier is occupied")
    paths = [*samples, *(BASE / name for name in FIXED)]
    for path in paths:
        need(path in copied and (not os.path.lexists(path)
             or sha256(stable_bytes(path, writable=path.parent == receipts)).hexdigest() == copied[path]),
             f"live control differs from the archive at {path}")
    return pin, paths, barrier, receipts, copied


def retire(apply):
    ensure_drained()
    pin, paths, barrier, receipts, copied = controls()
    _, _, provider, _, owner, _, ready = registration.shared.current()
    pending = [str(path) for path in paths if os.path.lexists(path)]
    report = dict(archive=pin, invocation=IID, provider=provider, writer=owner, controls=pending)
    writer_retains = ready.get(READY_FIELD) == pin
    provider_retains = read(frozen(Path(provider["path"]).with_name("SOURCE.json"))).get(READY_FIELD) == pin
    if not apply:
        return dict(report, writer_retains_abort=writer_retains, provider_retains_abort=provider_retains)
    need(writer_retains and provider_retains, "the active provider and writer must retain the exact abort")
    if RESET.exists():
        proof = read(frozen(RESET))
        need(proof["archive"] == pin and not pending and not os.path.lexists(barrier),
             "the retry controls changed after retirement")
        return frozen(RESET)
    for path in paths:
        if os.path.lexists(path):
            need(sha256(stable_bytes(path, writable=path.parent == receipts)).hexdigest() == copied[path],
                 f"live control changed before retirement at {path}")
            path.unlink()
    if os.path.lexists(barrier):
        barrier.rmdir()
    sync(receipts)
    sync(BASE)
    return save(RESET, dict(report, schema="horizon-143-nineteenth-abort-controls-cleared-v1"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact epoch 143 custody owner")
    if args.apply:
        SCOPE.intake.previous.published_source(__file__, HERE / "nineteenth143_abort_observer.py")
    with registration.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        print(json.dumps(retire(args.apply), sort_keys=True))
