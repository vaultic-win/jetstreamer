"""Exercise a checkpoint roster and sole-writer handoff in a disposable mount namespace."""

from copy import deepcopy
from contextlib import ExitStack, contextmanager
import datetime as dt
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time
from types import SimpleNamespace

from checkpoint162_registration import REGISTRATIONS, bind as read, need, reference
from checkpoint169_registration import shared
from checkpoint169_turnover import latest_fleet, sealed_values
from following_prepare import save
from thirteenth162_turnover import siblings as sibling_registrations
import fixture_writer_cutover
from qualify_adjacent_hourly170 import overlay
from qualify_fifth162_retry import compare_assignments, refusal

G = 1 << 30


def mount(*args):
    subprocess.run(["/usr/bin/mount", *map(str, args)], check=True)


def unmount(*args):
    subprocess.run(["/usr/bin/umount", *map(str, args)], check=True)


def require_shadow(path, private):
    live = Path("/proc/1/root") / path.relative_to("/")
    need(path.samefile(private) and not path.samefile(live), "checkpoint fixture lacks its private operation lock")


@contextmanager
def rehearsal_mounts(operation_lock):
    need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "use a private checkpoint registration mount namespace")
    mount("--make-rprivate", "/")
    scratch = Path("/tmp")
    with ExitStack() as cleanup:
        mount("-t", "tmpfs", "-o", "size=96M,noswap,mode=0700", "tmpfs", scratch)
        cleanup.callback(unmount, "--recursive", scratch)
        private = scratch / "operation.lock"
        private.touch(mode=0o600, exist_ok=False)
        mount("--bind", private, operation_lock)
        cleanup.callback(unmount, operation_lock)
        require_shadow(operation_lock, private)
        yield scratch
        require_shadow(operation_lock, private)


def manager(unit, fields):
    output = subprocess.check_output(
        ["/usr/bin/systemctl", "show", "--all", "-p", ",".join(fields), "--", unit],
        text=True, timeout=10, env=dict(os.environ, LC_ALL="C", TZ="UTC"),
    )
    return dict(line.split("=", 1) for line in output.splitlines())


def incumbent_writer(actor):
    unit = fixture_writer_cutover.UNIT
    actual = manager(unit, ("Id", "InvocationID", "MainPID", "ActiveState", "SubState", "Job"))
    need(actual == dict(Id=unit, InvocationID=actor["invocation_id"], MainPID=str(actor["pid"]),
                        ActiveState="active", SubState="running", Job=""),
         "incumbent checkpoint writer changed")
    proc = Path("/proc") / str(actor["pid"])
    lock = actor["lock"]
    held = (proc / "fd" / str(lock["fd"])).stat()
    need(fixture_writer_cutover.ticks(actor["pid"]) == actor["start_ticks"]
         and (held.st_dev, held.st_ino) == (lock["device"], lock["inode"])
         and os.fsencode(actor["program"]) in (proc / "cmdline").read_bytes().split(b"\0"),
         "incumbent checkpoint writer lost its process or lock identity")


def observer_timer(head, ready):
    fleet = read(head)
    recovery = ready.get("sixteenth162_recovery_clock")
    if recovery and recovery["fleet"] == head and recovery["original"] == fleet["sole_next_observer"]:
        need(read(recovery["registration"])["config"] == recovery["config"] and read(recovery["config"]),
             "different checkpoint fixture recovery clock")
        return recovery["timer"]
    return fleet["sole_next_timer"]


def observer_clock(timer):
    need(timer.startswith("horizon-observer-") and timer.endswith(".timer") and "/" not in timer,
         "different checkpoint fixture timer")
    actual = manager(timer, ("Id", "InvocationID", "ActiveState", "SubState", "NextElapseUSecRealtime"))
    due = actual["NextElapseUSecRealtime"]
    need(actual["Id"] == timer and actual["ActiveState"] == "active" and actual["SubState"] == "waiting"
         and actual["InvocationID"] and due and due != "n/a", "checkpoint fixture clock is no longer armed")
    deadline = int(subprocess.check_output(["/usr/bin/date", "-u", "-d", due, "+%s"], timeout=5))
    need(time.time() < deadline, "checkpoint fixture crossed the observation clock")
    return actual


def wire_turnover(directory, head, scratch, c):
    api = runpy.run_path(str(directory / "status_cycle.py"))
    route = api["second162_route"]
    fleet = read(head)
    previous = getattr(route, "completed_"+c.previous)(fleet)
    need(route.current(fleet) == previous and previous["producer_invocation_id"] == c.iid
         and not route.fifth.current(fleet), "different predecessor or proposed wire owner")
    event = fleet["complete_active_status_receipts"]["162"]
    old = read(event)
    capture = read(c.indexes)["actual"]
    iid = capture["invocation"]
    held = save(scratch / "NEXT_HELD.json", dict(producer_invocation_id=iid, start_ticks=capture["start_ticks"]))
    row = dict(epoch=162, unit=dict(Id=c.unit, InvocationID=iid), actor=dict(producer_unit=c.unit),
               held_owner=held, producer_invocation_id=iid, phase="held", worker=None, native_diagnostic=None,
               canonical_replay_claimed=False, archive_publication_authorized=False)
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    context = SimpleNamespace(fleet=fleet, now=now, stamp=now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                              prior=read(fleet["authenticated_status_audit"]))
    after, extra = route.forecast(context, row, old["after_status"], old, event, api["delivery_eta"].estimate)
    turnover = extra["private162_"+c.name+"_turnover"]
    need(extra[route.STATUS_KEY] == held and extra["producer_invocation_id"] == iid
         and turnover["previous_receipt"] == event and turnover["completed_"+c.previous] == route.TERMINAL
         and after["phase"] == "verification", "checkpoint wire update lost the previous custody")
    return turnover


def prices(model, issuer, incumbent169, c):
    def quote(whole, *, proposal=True, home=None, ram=None):
        return issuer["geometry"](whole, "prestart", None,
            whole["available_home"] if home is None else home,
            whole["available_ram"] if ram is None else ram, issuer["FIXTURE_PROFILE"], proposal=proposal)

    price = quote(model)
    need(price["fits"] and price["guard_floor"] == price["physical_disk"]["inventory"]["minimum"],
         "live physical price does not fund the next bounded 162 interval")
    # Each geometry call reads fresh sibling guard samples. The live growth
    # allowance can shrink as those siblings allocate their booked bytes.
    checks = dict(no_unregistered_producer=refusal(lambda: quote(model,proposal=False),"unbooked "+c.name),
                  insufficient_home=not quote(model,home=price["guard_floor"]-1)["fits"],
                  insufficient_ram=not quote(model,ram=price["required_ram"]-1)["fits"])
    foreign=deepcopy(model)
    foreign[c.previous+"_162_accounting"]["owner"]["invocation_id"]="0"*32
    checks["foreign_predecessor"] = refusal(lambda: quote(foreign),"different retained "+c.previous)
    native=read(c.indexes)
    plan=read(native["guard_plan"])
    plan_rows = read(plan["archive_inventory"])["entries"]
    live_rows = read(price["physical_disk"]["inventory"]["inventory"])["entries"]
    def ready_pairs(rows):
        return [(row["epoch"],row["archive_length"],row["sidecar_sha256"])
                for row in rows if row["state"] == "ready-pair"]
    guard_check = dict(plan=native["guard_plan"], separate_native_fixture=True)
    if c.package.name == "operator-54-v2":
        from live_inventory162 import qualify_current_plan
        guard_check = qualify_current_plan(c, price, model, native, plan)
        checks["exact_native_guard_floor"] = True
    else:
        checks["exact_native_guard_floor"] = (native["guard"]["validated"] and
            plan["minimum_free_bytes"] == price["guard_floor"] and ready_pairs(plan_rows) == ready_pairs(live_rows))
    folder = c.package
    launcher = runpy.run_path(str(folder / "launch.py"))
    confirm = runpy.run_path(str(folder / "fifth162_gate_census.py"))["current_release"]
    confirm(launcher["l"], dict(fleet=model["fleet"],whole_roster=model,peers={"169":incumbent169}))
    checks["current_169_borrower"] = True
    failed = [name for name, passed in checks.items() if not passed]
    need(not failed, "incomplete checkpoint refusal or native checks: " + ", ".join(failed))
    return price, price, guard_check, checks


def publisher_account(directory, allocation, owner):
    # Load the adoption logic from the candidate writer, including its current-reader
    # binding when enrollment 167 has already happened. The roster loads older modules
    # with these same names in this process.
    script = """import json, runpy, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
runpy.run_path(str(Path(sys.argv[1]) / "status_cycle.py"))
from adopt167_169 import accounting
from evidence import checked, need
allocation, owner = json.load(sys.stdin)
print(json.dumps(accounting(allocation, owner, checked, need)))
"""
    result = subprocess.check_output([sys.executable, "-IB", "-c", script, str(directory)],
                                     input=json.dumps([allocation, owner]), text=True, timeout=45)
    return json.loads(result)


def qualify(deploy, current):
    c = deploy.c
    need(not os.path.lexists(c.base/"split-v1"), "checkpoint already has a producer")
    actor, ready = current[5]["new"], current[6]
    with rehearsal_mounts(shared.LOCK) as scratch:
        head = latest_fleet()
        incumbent_writer(actor)
        timer = observer_timer(head, ready)
        clock = observer_clock(timer)
        report = rehearse(deploy, current, head, scratch)
    # The overlays can hide a concurrent package with the same version. Check
    # the real parents after removing them, alongside the accepted fleet and clock.
    need(shared.current() == current, "checkpoint fixture parents advanced")
    need(latest_fleet() == head and observer_clock(timer) == clock
         and report["cutover"]["source_clock"] == clock == report["cutover"]["end_clock"],
         "checkpoint fixture crossed the observation clock")
    incumbent_writer(actor)
    need(not os.path.lexists(c.base/"split-v1"), "checkpoint acquired a live producer during rehearsal")
    report["clock"] = clock
    receipt = save(c.base / f"{c.name.upper()}162_REGISTRATION_QA_{time.time_ns()}.json", report)
    deploy.validate(receipt)
    physical = report["physical_price"]
    return dict(qualification=receipt, price_parent=current[2], writer_parent=current[4],
                price_version=current[0]+1, writer_version=current[3]+1,
                **{key:physical[key] for key in ("fits", "home_margin", "ram_margin", "guard_floor")})


def rehearse(deploy, current, head, scratch):
    c = deploy.c
    _, directory, price, _, owner, _, _ = current
    baseline = runpy.run_path(str(directory / "capacity.py"))["complete_roster"](False, active143_for_retry=True)
    group = Path("/sys/fs/cgroup") / Path(Path("/proc/self/cgroup").read_text().strip().removeprefix("0::/"))
    limit = int((group / "memory.max").read_text())
    quota, period = map(int, (group / "cpu.max").read_text().split())
    loan = baseline["base_169"]["native"]["fourth162_effective_cap"]
    # The overlay lives on the fixture's tmpfs. Only its final receipt reaches HOME.
    from qualify_twelfth162_indexes import COMMON, physical_floor
    booking = physical_floor(runpy.run_path(str(COMMON)), directory, baseline)
    fs = os.statvfs(c.base)
    free = min(baseline["available_home"], fs.f_bavail*fs.f_frsize)
    need(baseline["fleet"] == head, "checkpoint fixture crossed the observation clock")
    need(limit <= 768 << 20 and int((group / "memory.swap.max").read_text()) == 0 and quota <= 2*period,
         "checkpoint fixture exceeds its bounded compiler and rehearsal resources")
    need(baseline["package"] == price and baseline["writer"] == owner and loan["selected"]
         and loan["producer_max"] == 54*G and not loan["resource_credit_bytes"]
         and baseline[c.previous+"_162_accounting"]["phase"] == "terminal"
         and baseline[c.previous+"_162_accounting"]["owner"]["invocation_id"] == c.iid
         and baseline[c.previous+"_162_accounting"]["owner"]["actor"] == c.info["previous_held"]
         and baseline[c.previous+"_162_accounting"]["owner"]["terminal"] == c.closure["pid1"]
         and not any(actor["epoch"] in (162,166) for actor in baseline["base_169"]["native"]["observed_actors"])
         and free - booking["required"] >= 2 << 20
         and baseline["available_ram"] >= baseline["required_ram"]-loan["producer_max"]+limit+(64 << 20),
         "occupied or underfunded checkpoint fixture")
    with ExitStack() as cleanup:
        for parent in (shared.price.PRICE_ROOT, shared.price.WRITER_ROOT):
            overlay(scratch, parent)
            cleanup.callback(unmount, "--recursive", parent)
        return rehearsal_cutover(deploy, current, head, scratch)


def rehearsal_cutover(deploy, current, head, scratch):
    c, revision = deploy.c, deploy.revision
    _, directory, price, wv, owner, active, ready = current
    proposed_price = deploy.stage("price", current, scratch)
    proposed_writer = deploy.stage("writer", current, scratch)
    pd, wd = (Path(pin["path"]).parent for pin in (proposed_price, proposed_writer))
    model = runpy.run_path(str(pd / "capacity.py"))["complete_roster"](False, active143_for_retry=True, **{c.name+"162": True})
    lane = model[c.name+"_162_accounting"]
    retained_keys = [
        "closed_fifth_162_accounting", "fifth_162_retry_accounting", "fifth_162_third_accounting",
        "sixth_162_accounting", "seventh_162_accounting", "eighth_162_accounting", "ninth_162_accounting",
        "tenth_162_accounting", "eleventh_162_accounting", "twelfth_162_accounting",
    ]
    for earlier in REGISTRATIONS:
        if earlier == c.name:
            break
        retained_keys.append(earlier + "_162_accounting")
    retained = [model[key] for key in retained_keys]
    need(model["fleet"] == head == latest_fleet(), "checkpoint fixture crossed the observation clock")
    need(model["package"] == proposed_price and model["writer"] == owner
         and lane["charged"] and lane["phase"] == "precharged" and not lane["owner"] and not lane["writer_enrolled"]
         and lane["remaining_output"] == 3*G == model["fifth162_simultaneous_runways"]["epoch162"]
         and all(row["charged"] and row["additional_home"] == 3*G+(64 << 20) and row["phase"] == "terminal"
                 and not row["resident_credit"] for row in retained)
         and len({row["owner"]["invocation_id"] for row in retained}) == len(retained)
         and model["private_verification167"] and model["publication168_allocation"]
         and model["original_172_accounting"]["retained_home_cap"] == 288*G,
         "checkpoint booking omits predecessor custody or incumbent work")
    incumbent169 = runpy.run_path(str(pd / "fifth162_runways.py"))["report169"](model, read)
    issuer = runpy.run_path(str(pd / (c.name+"162_price.py")))
    issuer["FIXTURE_PROFILE"] = read(c.info["previous_lease"])["profile"]
    physical, pre, post, checks = prices(model, issuer, incumbent169, c)
    handoff = deploy.proposal(wd, wv+1, owner, head, proposed_writer)
    parent_contracts = sibling_registrations(read(reference(directory/"SOURCE.json")), ready)
    installed_contracts = sibling_registrations(read(reference(pd/"SOURCE.json")), handoff)
    checks["incumbent_registrations"] = installed_contracts == parent_contracts
    need(checks["incumbent_registrations"], "another epoch registration changed")
    siblings = compare_assignments(model, handoff)
    siblings["publication167"] = publisher_account(wd, model["publication167_allocation"], handoff["protected_167_publisher"])
    checks["current_167_publisher"] = siblings["publication167"]["owner"] == handoff["protected_167_publisher"]
    if "publication172" in ready:
        from following169_retry_fixture import preserved172
        siblings["publication172"] = preserved172(model["publication172_allocation"], handoff["publication172"],
                                                 handoff["protected_172_publisher"])
    fleet = read(head)
    canonical = {row["unit"]["Id"]:row for row in fleet["actual_executing_replays"] + fleet["actual_active_bootstraps"]}
    need(handoff["config"] == fleet["sole_next_observer"], "different next coordinated observer")
    for actor in model["base_169"]["native"]["observed_actors"]:
        unit = actor["unit"]
        if unit in canonical:
            row = canonical[unit]
            need(row["unit"]["InvocationID"] == row["actor"]["producer_invocation_id"] == actor["invocation_id"]
                 and row["observer_config"]["expected_producer_invocation_id"] == actor["invocation_id"],
                 "different canonical owner")
            captured = dict(iid=actor["invocation_id"], unit=unit, phase=row["phase"])
        else:
            captured = handoff["protected_private_assignments"][unit]
            need(captured["iid"] == actor["invocation_id"], "writer and price diverge on " + unit)
        siblings[unit] = captured
    checks["previous_162"] = handoff["terminal_private_invocations"][c.old["unit"]] == c.iid
    wire = wire_turnover(wd, head, scratch, c)
    checks["wire_predecessor"] = wire["completed_"+c.previous] == lane["previous"]["terminal"]
    # Capacity providers import historical copies of some observer modules by
    # name. Run the fixture in its own interpreter so it loads the sealed
    # candidate's modules, as the real cutover CLI does.
    exercise_args = dict(proposal=save(scratch / "HANDOFF.json", handoff), pre=active["new"],
                         old_dir=str(Path(active["new"]["program"]).parent), new_dir=str(wd),
                         operation_lock=str(shared.LOCK), head=head)
    exercise_timeout = 120
    if c.name in ("twentythird", "twentyfourth", "twentyfifth", "twentysixth"):
        # This writer rechecks the enlarged inherited roster after its fixture restart.
        exercise_args["cutover_timeout"] = 120
        exercise_timeout = 180
    elif c.name == "twentyseventh":
        exercise_args["cutover_timeout"] = 150
        exercise_timeout = 220
    elif c.name in ("twentyeighth", "twentyninth", "thirtieth"):
        exercise_args["cutover_timeout"] = 150
        exercise_timeout = 320
    elif c.name in ("thirtyfirst", "thirtysecond", "thirtythird", "thirtyfourth", "thirtyfifth", "thirtysixth", "thirtyseventh"):
        exercise_args["cutover_timeout"] = 300
        exercise_timeout = 420
    elif c.name == "thirtyeighth":
        # The enlarged writer also checks the full native endpoint roster before and after the cutover CLI.
        exercise_args["cutover_timeout"] = 540
        exercise_timeout = 750
    cycle = json.loads(subprocess.check_output(
        [sys.executable, "-IB", str(fixture_writer_cutover.THIS), "exercise", str(scratch)],
        input=json.dumps(exercise_args), text=True, timeout=exercise_timeout,
    ))
    if "publication172" in ready:
        need(cycle["endpoints"]["publication172"] == handoff["protected_172_publisher"],
             "172 publisher changed during checkpoint cutover")
    return dict(revision=revision, interface=c.interface, indexes=c.indexes, fleet=head, private_mounts=True,
                  price_parent=price, writer_parent=owner, writer_parent_package=ready["package"],
                  price_members=sealed_values(proposed_price), writer_members=sealed_values(proposed_writer),
                  handoff=handoff, peer_169=incumbent169, checked_siblings=siblings,
                  runways=model["fifth162_simultaneous_runways"], lane=lane, physical_price=physical,
                  funded_prestart=pre, funded_postguard=post, checks=checks, cutover=cycle, wire_turnover=wire,
                  production_started=False)
