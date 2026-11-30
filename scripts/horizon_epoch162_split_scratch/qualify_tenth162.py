"""Exercise the tenth roster and sole-writer handoff in a disposable mount namespace."""

from copy import deepcopy
import datetime as dt
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time
from types import SimpleNamespace

import tenth162_turnover as deploy
from tenth162_turnover import INDEX, INTERFACE, PREVIOUS_INTERFACE, BASE, DATA, INVOCATION, UNIT
from tenth162_turnover import latest_fleet, need, read, save, sealed_values, shared
import fixture_writer_cutover
from qualify_adjacent_hourly170 import overlay
from qualify_fifth162_retry import compare_assignments, refusal

G = 1 << 30


def wire_turnover(directory, head, scratch):
    api = runpy.run_path(str(directory / "status_cycle.py"))
    route = api["second162_route"]
    fleet = read(head)
    previous = route.completed_ninth(fleet)
    need(route.current(fleet) == previous and previous["producer_invocation_id"] == INVOCATION
         and not route.fifth.current(fleet), "different ninth or tenth wire owner")
    event = fleet["complete_active_status_receipts"]["162"]
    old = read(event)
    capture = read(INDEX)["actual"]
    iid = capture["invocation"]
    held = save(scratch / "NEXT_HELD.json", dict(producer_invocation_id=iid, start_ticks=capture["start_ticks"]))
    row = dict(epoch=162, unit=dict(Id=UNIT, InvocationID=iid), actor=dict(producer_unit=UNIT),
               held_owner=held, producer_invocation_id=iid, phase="held", worker=None, native_diagnostic=None,
               canonical_replay_claimed=False, archive_publication_authorized=False)
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    context = SimpleNamespace(fleet=fleet, now=now, stamp=now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                              prior=read(fleet["authenticated_status_audit"]))
    after, extra = route.forecast(context, row, old["after_status"], old, event, api["delivery_eta"].estimate)
    turnover = extra["private162_tenth_turnover"]
    need(extra[route.STATUS_KEY] == held and extra["producer_invocation_id"] == iid
         and turnover["previous_receipt"] == event and turnover["completed_ninth"] == route.TERMINAL
         and after["phase"] == "verification", "tenth wire update lost the previous custody")
    return turnover


def prices(model, issuer, incumbent169):
    def quote(whole, phase="prestart", invocation=None, proposal=True):
        return issuer["geometry"](whole, phase, invocation, whole["available_home"], whole["available_ram"],
                                  issuer["MEASURED"], proposal=proposal)

    physical = quote(model)
    checks = dict(no_unregistered_producer=refusal(lambda: quote(model, proposal=False), "unbooked tenth"))
    short = dict(model, available_home=model["required_home"]-1)
    checks["underfunded_home"] = not quote(short)["fits"] and quote(short)["home_margin"] < 0
    short = dict(model, available_ram=model["required_ram"]-1)
    checks["underfunded_ram"] = not quote(short)["fits"] and quote(short)["ram_margin"] == -1
    bad = deepcopy(model)
    bad["ninth_162_accounting"]["additional_home"] -= 1
    checks["underpaid_ninth"] = refusal(lambda: quote(bad), "ninth checkpoint custody")
    funded = deepcopy(model)
    funded.update(fits=True, home_margin=128*G, available_home=model["available_home"]+128*G,
                  ram_margin=8*G, available_ram=model["required_ram"]+8*G)
    pre = quote(funded)
    need(pre["fits"] and pre["prestart_armed_cushion"] > 0, "funded tenth fixture cannot arm a guard")
    floor = pre["guard_floor"]
    iid = read(INDEX)["actual"]["invocation"]
    funded["tenth_162_accounting"].update(
        phase="held", observed_floor=floor, writer_enrolled=True, enrollment=dict(fixture=True),
        owner=dict(phase="held", unit=dict(Id=UNIT), invocation_id=iid, actor={"fixture":"tenth"},
                   lease={"fixture":"lease"}, guard_plan={"fixture":"tenth guard"}, release=None))
    joint = funded["fifth162_simultaneous_runways"]
    inclusive = floor + (64 << 20)
    joint["minimum_floor"] = inclusive
    funded["fifth162_joint_guard_requirement"] = inclusive + joint["total"]
    comparison = dict(epoch=162, invocation=iid, installed=floor, independent=floor-1, inclusive=inclusive)
    funded["held_guard_floor_comparisons"]["comparisons"][UNIT] = comparison
    post = quote(funded, "postguard", iid)
    checks["inclusive_home_and_independent_floor"] = (
        post["fits"] and post["guard_floor"] == floor and post["required_home"] >= inclusive+joint["total"]
        and post["startup_drawdown_bytes"] == issuer["MEASURED"])
    checks["foreign_held"] = refusal(lambda: quote(funded, "postguard", "0"*32), "different held tenth")
    comparison["independent"] = floor+1
    changed = quote(funded, "postguard", iid)
    checks["stronger_independent_guard"] = not changed["fits"] and changed["guard_floor"] > floor
    folder = Path(read(INTERFACE)["provider"]["path"]).parent
    launcher = runpy.run_path(str(folder / "launch.py"))
    confirm = runpy.run_path(str(folder / "fifth162_gate_census.py"))["current_release"]
    supplied = dict(fleet=model["fleet"], whole_roster=model, peers={"169":incumbent169})
    confirm(launcher["l"], supplied)
    checks["current_169_borrower"] = True
    need(all(checks.values()), "incomplete tenth refusal checks")
    return physical, pre, post, checks


def qualify(current, revision):
    pv, directory, price, wv, owner, active, ready = current
    need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt")
         and not os.path.lexists(DATA), "use a private tenth registration fixture")
    baseline = runpy.run_path(str(directory / "capacity.py"))["complete_roster"](False, active143_for_retry=True)
    group = Path("/sys/fs/cgroup") / Path(Path("/proc/self/cgroup").read_text().strip().removeprefix("0::/"))
    limit = int((group / "memory.max").read_text())
    quota, period = map(int, (group / "cpu.max").read_text().split())
    loan = baseline["base_169"]["native"]["fourth162_effective_cap"]
    need(baseline["package"] == price and baseline["writer"] == owner and loan["selected"]
         and loan["producer_max"] == 54*G and not loan["resource_credit_bytes"]
         and baseline["ninth_162_accounting"]["phase"] == "terminal"
         and baseline["ninth_162_accounting"]["owner"]["invocation_id"] == INVOCATION
         and not any(actor["epoch"] in (162,166) for actor in baseline["base_169"]["native"]["observed_actors"])
         and limit <= 512 << 20 and int((group / "memory.swap.max").read_text()) == 0 and quota <= 2*period
         and baseline["home_margin"] >= 2 << 20
         and baseline["available_ram"] >= baseline["required_ram"]-loan["producer_max"]+limit+(64 << 20),
         "occupied or underfunded tenth fixture")
    subprocess.run(["/usr/bin/mount", "-t", "tmpfs", "-o", "size=96M,noswap,mode=0700", "tmpfs", "/tmp"], check=True)
    scratch = Path("/tmp")
    for parent in (shared.price.PRICE_ROOT, shared.price.WRITER_ROOT):
        overlay(scratch, parent)
    proposed_price = deploy.stage("price", current, revision, scratch)
    proposed_writer = deploy.stage("writer", current, revision, scratch)
    pd, wd = (Path(pin["path"]).parent for pin in (proposed_price, proposed_writer))
    model = runpy.run_path(str(pd / "capacity.py"))["complete_roster"](False, tenth162=True, active143_for_retry=True)
    lane = model["tenth_162_accounting"]
    head = model["fleet"]
    retained = [model[key] for key in ("closed_fifth_162_accounting", "fifth_162_retry_accounting",
                                      "fifth_162_third_accounting", "sixth_162_accounting", "seventh_162_accounting",
                                      "eighth_162_accounting", "ninth_162_accounting")]
    need(model["package"] == proposed_price and model["writer"] == owner and head == latest_fleet()
         and lane["charged"] and lane["phase"] == "precharged" and not lane["owner"] and not lane["writer_enrolled"]
         and lane["remaining_output"] == 3*G == model["fifth162_simultaneous_runways"]["epoch162"]
         and all(row["charged"] and row["additional_home"] == 3*G+(64 << 20) and row["phase"] == "terminal"
                 and not row["resident_credit"] for row in retained)
         and len({row["owner"]["invocation_id"] for row in retained}) == 7
         and model["private_verification167"] and model["publication168_allocation"]
         and model["original_172_accounting"]["retained_home_cap"] == 288*G,
         "tenth booking omits predecessor custody or incumbent work")
    incumbent169 = runpy.run_path(str(pd / "fifth162_runways.py"))["report169"](model, read)
    physical, pre, post, checks = prices(model, runpy.run_path(str(pd / "tenth162_price.py")), incumbent169)
    handoff = deploy.proposal(wd, wv+1, owner, head, proposed_writer)
    siblings = compare_assignments(model, handoff)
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
    checks["previous_162"] = handoff["terminal_private_invocations"][read(PREVIOUS_INTERFACE)["unit"]] == INVOCATION
    wire = wire_turnover(wd, head, scratch)
    checks["wire_predecessor"] = wire["completed_ninth"] == lane["previous"]["terminal"]
    # Capacity providers import historical copies of some observer modules by
    # name. Run the fixture in its own interpreter so it loads the sealed
    # candidate's modules, as the real cutover CLI does.
    exercise_args = dict(proposal=save(scratch / "HANDOFF.json", handoff), pre=active["new"],
                         old_dir=str(Path(active["new"]["program"]).parent), new_dir=str(wd),
                         operation_lock=str(shared.LOCK), head=head)
    cycle = json.loads(subprocess.check_output(
        [sys.executable, "-IB", str(fixture_writer_cutover.THIS), "exercise", str(scratch)],
        input=json.dumps(exercise_args), text=True, timeout=120,
    ))
    report = dict(revision=revision, interface=INTERFACE, indexes=INDEX, fleet=head, private_mounts=True,
                  price_parent=price, writer_parent=owner, writer_parent_package=ready["package"],
                  price_members=sealed_values(proposed_price), writer_members=sealed_values(proposed_writer),
                  handoff=handoff, peer_169=incumbent169, checked_siblings=siblings,
                  runways=model["fifth162_simultaneous_runways"], lane=lane, physical_price=physical,
                  funded_prestart=pre, funded_postguard=post, checks=checks, cutover=cycle, wire_turnover=wire,
                  production_started=False)
    receipt = save(BASE / f"TENTH162_REGISTRATION_QA_{time.time_ns()}.json", report)
    deploy.validated(receipt, revision)
    return dict(qualification=receipt, price_parent=price, writer_parent=owner, price_version=pv+1, writer_version=wv+1,
                **{key:physical[key] for key in ("fits", "home_margin", "ram_margin", "guard_floor")})
