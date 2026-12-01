"""Release the bounded epoch 147 producer after its native guard and enrollments agree."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from guarded_fixture import guard_command, next_native_sample
import production_profile as profile
from production_quote import PROFILE, PROFILE_SHA, GUARD_QA, GUARD_QA_SHA, current, tool
from following_prepare import git, need, read, reference, save

DATA, UNIT = profile.DATA, profile.UNIT
GUARD = "horizon-guard-147-first-hourly-20261201-v1"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
CONTROL = DATA / "control-v1"
GUARD_RECEIPTS = DATA / "guard-receipts"
HELD = DATA / "HELD_OWNER.json"
PERMIT = CONTROL / "PERMIT.json"
PROFILE_REF = dict(path=str(PROFILE), sha256=PROFILE_SHA)
GUARD_QA_REF = dict(path=str(GUARD_QA), sha256=GUARD_QA_SHA)
OWNER_FIELDS = ("Id", "InvocationID", "MainPID", "ActiveState", "SubState", "ControlGroup")


def command(*args, timeout=45):
    return subprocess.check_output(args, text=True, timeout=timeout).strip()


def properties(unit, fields):
    output = command("/usr/bin/systemctl", "show", "--all", "-p", ",".join(fields), "--", unit)
    return dict(line.split("=", 1) for line in output.splitlines())


def static_inputs():
    plan = read(PROFILE_REF)
    checked = read(GUARD_QA_REF)
    guard_plan = read(checked["guard_plan"])
    need(plan == profile.layout(DATA / "run-v1", UNIT) and checked["profile"] == PROFILE_REF
         and not checked["worker_started"] and checked["guard_validation"]["validated"]
         and checked["guard_validation"]["plan_sha256"] == checked["guard_plan"]["sha256"]
         and guard_plan["unit"] == UNIT and guard_plan["worker_root"] == plan["root"]
         and guard_plan["maximum_root_physical_bytes"] == plan["scratch_with_output_bytes"]
         and guard_plan["receipt_directory"] == str(GUARD_RECEIPTS), "different sealed profile or static guard")
    return plan, guard_plan


def enrolled_quote():
    provider, writer = current()
    source = read(reference(Path(provider["path"]).with_name("SOURCE.json")))
    activation = read(writer)
    ready = read(activation["ready"])
    scope = source.get("production147_profile")
    need(scope == ready.get("production147_profile") == PROFILE_REF
         and not activation["producer_mutations"], "epoch 147 needs the matching production reservation and writer")
    quote = tool(provider, "capacity.py")["production147_quote"]()
    need(quote["profile"] == scope and quote["guard_qa"] == GUARD_QA_REF
         and quote["production_reserved"] and quote["fits"]
         and quote["provider"] == provider and quote["writer"] == writer
         and current() == (provider, writer) and not quote["resource_credit_bytes"],
         "epoch 147 reservation changed or no longer fits")
    return quote


def held_identity():
    end = time.monotonic() + 25
    while time.monotonic() < end:
        state = properties(UNIT, OWNER_FIELDS)
        invocation = state["InvocationID"]
        pid = int(state["MainPID"])
        need(state["Id"] == UNIT and state["ActiveState"] in ("activating", "active")
             and re.fullmatch("[0-9a-f]{32}", invocation), "epoch 147 stopped before guard release")
        lines = command("/usr/bin/journalctl", "-q", "--no-pager", "-o", "cat", "-n", "5",
                        f"_SYSTEMD_UNIT={UNIT}", f"_SYSTEMD_INVOCATION_ID={invocation}",
                        f"_PID={pid}", timeout=10)
        for line in lines.splitlines():
            if not line.startswith('{"held_producer": '):
                continue
            message = json.loads(line)
            ticks = int(Path(f"/proc/{pid}/stat").read_text().rsplit(") ", 1)[1].split()[19])
            actor = dict(unit=UNIT, profile_sha256=PROFILE_SHA, invocation=invocation, pid=pid, start_ticks=ticks)
            need(message == dict(held_producer=actor, worker_executed=False)
                 and state["SubState"] == "running" and state["ControlGroup"] == f"/system.slice/{UNIT}"
                 and properties(UNIT, OWNER_FIELDS) == state, "held epoch 147 actor changed")
            return actor
        time.sleep(0.25)
    raise ValueError("the invocation supplied no pinned held-entry receipt")


def observer_assignment(actor):
    invocation = actor["invocation"]
    need(actor["unit"] == UNIT and actor["profile_sha256"] == PROFILE_SHA
         and re.fullmatch("[0-9a-f]{32}", invocation) and actor["pid"] > 1,
         "different epoch 147 observation owner")
    return dict(range="147", controller_unit=UNIT, producer_unit=UNIT,
                expected_controller_invocation_id=invocation, expected_producer_invocation_id=invocation,
                scratch_path=str(DATA / "run-v1"), worker_executable_basename="historical-worker")


def active_observer():
    if not PERMIT.exists():
        return None
    held = reference(HELD)
    permit = read(reference(PERMIT))
    owner = read(held)
    actor = owner["actor"]
    assignment = observer_assignment(actor)
    guard = read(owner["guard_plan"])
    need(permit["held_owner"] == held and permit["actor"] == actor
         and permit["schema"] == "horizon-147-guarded-permit-v1"
         and permit["production_reservation_current"] is True
         and permit["archive_publication_authorized"] is False
         and permit["guard_plan_sha256"] == owner["guard_plan"]["sha256"]
         and guard["unit"] == UNIT and guard["invocation_id"] == actor["invocation"]
         and guard["worker_root"] == assignment["scratch_path"]
         and owner["observer_config"] == assignment, "different epoch 147 release or observer binding")
    state = properties(UNIT, OWNER_FIELDS)
    if state["ActiveState"] in ("inactive", "failed") and state["MainPID"] == "0" and not state["ControlGroup"]:
        return None
    timer = owner["guard_timer"]
    timer_fields = ("Id", "ActiveState", "InvocationID", "BindsTo")
    need(state == dict(Id=UNIT, InvocationID=actor["invocation"], MainPID=str(actor["pid"]),
                       ActiveState="active", SubState="running", ControlGroup=f"/system.slice/{UNIT}")
         and int(Path(f"/proc/{actor['pid']}/stat").read_text().rsplit(")", 1)[1].split()[19]) == actor["start_ticks"]
         and timer["Id"] == GUARD + ".timer" and timer["ActiveState"] == "active"
         and timer["BindsTo"] == UNIT and properties(timer["Id"], timer_fields) == timer
         and properties(UNIT, OWNER_FIELDS) == state, "epoch 147 observer owner changed")
    return assignment


def launch(*, car_transport=False):
    plan, static = static_inputs()
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for member in (Path(__file__).resolve(), Path(profile.__file__).resolve(),
                   HERE / "aggregate_entry.py", HERE / "guarded_fixture.py", HERE / "production_quote.py"):
        need(member.read_bytes() == git(repo, "show", f"{revision}:{member.relative_to(repo)}"),
             "unpublished epoch 147 launch source")
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        quote = enrolled_quote()
        need(not HELD.exists() and not any(CONTROL.iterdir())
             and not any(GUARD_RECEIPTS.iterdir()), "epoch 147 workspace needs owner reconciliation")
        command("/usr/sbin/runuser", "-u", "sol", "--", "/usr/bin/test", "-r", str(PROFILE))
        booking_path = DATA / f"PRODUCTION_BOOKING_{quote['quote_unix_ns']}.json"
        booked = save(booking_path, dict(quote, revision=revision, unit=UNIT, car_transport=car_transport))
        opts = profile.properties(plan, PROFILE, CONTROL, car_transport=car_transport)
        transport_args = ("--car-transport",) if car_transport else ()
        command("/usr/bin/systemd-run", "--unit=" + UNIT, "--service-type=exec",
                *["--property=" + item for item in opts], "--", "/usr/bin/python3", "-IB",
                str(profile.PROGRAM), "hold", PROFILE_SHA, *transport_args)
        actor = held_identity()
        try:
            return release(plan, static, quote, booked, actor)
        except Exception:
            # A failed admission may stop only the still-held invocation from this launch.
            identity = properties(UNIT, ("InvocationID", "MainPID"))
            if not PERMIT.exists() and identity == {
                "InvocationID": actor["invocation"], "MainPID": str(actor["pid"]),
            }:
                command("/usr/bin/systemctl", "stop", "--", UNIT)
            raise


def expose(path, document):
    need(not path.exists(), "release document is already present")
    descriptor, temporary = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write((json.dumps(document, indent=2) + "\n").encode())
            stream.flush()
            os.fchmod(stream.fileno(), 0o444)
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        Path(temporary).unlink(missing_ok=True)
    return reference(path)


def release(plan, static, quote, booked, actor):
    guard_plan = save(DATA / "GUARD_PLAN.json", dict(static, invocation_id=actor["invocation"],
                                                     minimum_free_bytes=quote["guard_floor"]))
    guard_args = list(map(str, guard_command(Path(guard_plan["path"]))))
    validation = json.loads(command(*guard_args, "--validate-plan-only"))
    need(validation["validated"] and validation["plan_sha256"] == guard_plan["sha256"],
         "native guard refused the live 147 plan")
    timer = GUARD + ".timer"
    command("/usr/bin/systemd-run", "--unit=" + GUARD, "--on-active=0.1s", "--on-unit-inactive=10s",
            "--timer-property=AccuracySec=100ms", "--timer-property=BindsTo=" + UNIT,
            "--timer-property=After=" + UNIT, "--property=MemoryMax=" + str(profile.GUARD_MEMORY),
            "--property=MemorySwapMax=0", "--property=CPUQuota=50%", "--property=RuntimeMaxSec=30s",
            "--", *guard_args)
    manager = properties(timer, ("Id", "ActiveState", "InvocationID", "BindsTo"))
    need(manager["Id"] == timer and manager["ActiveState"] == "active" and manager["BindsTo"] == UNIT,
         "different guard timer for held epoch 147")
    sample_path, sample = next_native_sample(Path(guard_plan["path"]), actor["invocation"], set(),
                                             lambda row: row["trip_reason"] is None)
    need(sample["producer_stop_enabled"] and sample["producer"]["pid"] == actor["pid"]
         and not sample["workers"] and held_identity() == actor
         and current() == (quote["provider"], quote["writer"]), "guard, booking or held owner changed")
    accepted = expose(CONTROL / "GUARD_ACCEPTED.json", sample)
    held = save(HELD, dict(actor=actor, booking=booked, guard_plan=guard_plan, guard_timer=manager,
                          guard_sample=reference(sample_path), observer_config=observer_assignment(actor)))
    permit = dict(schema="horizon-147-guarded-permit-v1", actor=actor, guard_plan_sha256=guard_plan["sha256"],
                  guard_sample_sha256=accepted["sha256"], production_reservation_current=True,
                  archive_publication_authorized=False, held_owner=held)
    profile.validate_permit(permit, sample, accepted["sha256"], actor, plan, time.time())
    released = expose(PERMIT, permit)
    return dict(held=held, permit=released)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "launch", "observe-owner"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact epoch 147 controller")
    os.umask(0o077)
    if args.mode == "check":
        plan, guard = static_inputs()
        result = dict(profile=PROFILE_REF, guard_qa=GUARD_QA_REF, epoch=plan["epoch"], unit=guard["unit"])
    elif args.mode == "observe-owner":
        result = active_observer()
    else:
        result = launch()
    print(json.dumps(result, sort_keys=True), flush=True)
