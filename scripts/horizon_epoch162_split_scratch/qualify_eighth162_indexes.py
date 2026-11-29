"""Qualify the eighth epoch 162 gate with the three real, read-only compact indexes."""

import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch169_hourly_retry")]

import qualify_held169_indexes as fixture
from second_interval import bind, need, reference
from eighth162_operator import PKG, STATIC, SCOPE, merged_source
from eighth162_scope import BASE, INVOCATION, PAIR, PRIOR, STATE, UNIT

FIXTURE_UNIT = "horizon-162-eighth-held-index-fixture.service"
INTERFACE = dict(path=str(BASE / "INTERFACE_54.json"),
                 sha256="c26a10db8c91a921c02182bb36ba5b58675d1aad459d21284f82229117fa3897")
PRIOR_INDEXES = dict(path=str(PRIOR / "HELD_INDEX_ACCESS.json"),
                     sha256="1a5db49b3b13d777a63f8c4df40f6ba196e7c22e3a3512bb447243347ee71f44")
RUNTIME = BASE.parent
COMMON = RUNTIME / "epoch169-from-73279774-20261129-v1/input-operator-v2/stage.py"
P70 = RUNTIME / "epoch162-first-hourly-completion-20261127-v2/issued-price-v70"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
FLOOR169 = {
    "path": str(RUNTIME / "epoch169-from-73279774-20261129-v1/split-v1/GUARD_PLAN.json"),
    "sha256": "1c1ee6e515fbd066d7120c8c91445e3c051bb4f6d8405c9654df93fce319918a",
}


def funding(api, info, ram, cpu):
    versions = api["current"]()
    need(versions[0] == (70, P70) and versions[1][0] == 101, "active provider or cadence changed")
    roster = runpy.run_path(str(P70 / "capacity.py"))["complete_roster"](False, active143_for_retry=True)
    head = bind(roster["fleet"])
    latest = max(RUNTIME.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
                 key=lambda p: p.stat().st_mtime_ns)
    prior = roster["seventh_162_accounting"]
    effective = roster["base_169"]["native"]["fourth162_effective_cap"]
    reserve = roster["prospective_162_interval_two"]
    need(api["current"]() == versions and reference(latest) == roster["fleet"] and head["owner"] == "/root"
         and roster["package"] == api["package"](P70) and roster["writer"] == reference(versions[1][1])
         and not roster["preparation_only"] and not roster["resource_credit_bytes"]
         and roster["realized_162_ram"] == 0 and prior["charged"] and prior["phase"] == "terminal"
         and prior["owner"]["invocation_id"] == INVOCATION
         and prior["owner"]["terminal"] == bind(info["previous"])["pid1"]
         and not prior["owner"]["unit"]["ControlGroup"]
         and not any(actor["epoch"] in (162, 166) for actor in roster["base_169"]["observed_actors"])
         and reserve["producer_and_guard_already_charged"] and not reserve["live_owner_admitted"]
         and reserve["additional_compute"] == 0 and effective["selected"]
         and effective["producer_max"] == 54 << 30 and effective["guard_max"] == 1 << 30
         and not effective["resource_credit_bytes"], "current roster does not retain exclusive idle 162 capacity")
    guard = bind(FLOOR169)
    active169 = roster["checkpoint_169_73279774_accounting"]
    need(active169["owner"]["invocation_id"] == guard["invocation_id"] and active169["phase"] in ("worker", "terminal"),
         "unexpected 169 owner during the index qualification")
    fs = os.statvfs("/home/sol")
    mem = next(int(row.split()[1]) * 1024 for row in Path("/proc/meminfo").read_text().splitlines()
               if row.startswith("MemAvailable:"))
    joint = roster["fifth162_simultaneous_runways"]["total"]
    floor = max(roster["required_home"], roster["guard_floor"], roster["available_home"] - roster["home_margin"],
                guard["minimum_free_bytes"] + joint + 20_011_974_656,
                *(v for k, v in roster.items() if k.endswith("_joint_guard_requirement")))
    margin = {
        "home": min(roster["available_home"], fs.f_bavail * fs.f_frsize) - floor - (82 << 20) - fixture.HOME_BUDGET,
        "ram": min(roster["ram_margin"], mem - roster["required_ram"]) - ((2048 + 128 + 768 + 64) << 20) - ram,
        "cpu": min(roster[k]["remaining_donor_cpu_micros"]
                   for k in ("third143_exit_recorder", "fifth162_exit_recorder")) - 750_000 - cpu,
    }
    loan = ram if margin["ram"] < 0 else 0
    fit = roster["fits"] and margin["home"] >= 0 and margin["cpu"] >= 0 and (
        margin["ram"] >= 0 or 0 < ram <= 768 << 20 and margin["ram"] + effective["producer_max"] >= 0)
    return roster, head, margin, loan, fit


def index_identities(access):
    return [(row["source"], row["identity"], row["header"], row["position"]) for row in access["indexes"]]


def qualify():
    info, pair, prior = map(bind, (INTERFACE, PAIR, PRIOR_INDEXES))
    need(info["scope"] == SCOPE and info["guard_validation"] == STATIC
         and info["previous"] == pair["seventh_closure"] and info["unit"] == UNIT
         and info["provider"] == reference(PKG / "deployment-seal-receipt.json"),
         "different interval-eight interface or retained predecessor")
    receipt = BASE / "HELD_INDEX_ACCESS.json"
    if receipt.exists():
        pin = reference(receipt)
        value = bind(pin)
        need(value["interface"] == INTERFACE and value["predecessor_indexes"] == PRIOR_INDEXES
             and value["fixture_unit"] == FIXTURE_UNIT and value["actual"]["invocation"] == value["pid1"]["INVOCATION_ID"]
             and index_identities(value["actual"]) == index_identities(prior["actual"])
             and not value["production_started"], "different retained index evidence")
        return pin

    layout = SimpleNamespace(**runpy.run_path(str(PKG / "layout.py")))
    paths = (layout.DATA, layout.RUN, layout.ALLOW.parent)
    need(not any(os.path.lexists(path) for path in paths), "eighth production paths are occupied")
    for unit in (FIXTURE_UNIT, UNIT, layout.TIMER, layout.TIMER.replace(".timer", ".service")):
        state = layout.manager(unit)
        need(state["ActiveState"] in ("inactive", "failed") and not state["Job"] and not state.get("ControlGroup"),
             "active eighth producer, guard or fixture " + unit)

    common = runpy.run_path(str(COMMON))
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        ram, cpu = fixture.CAP + (64 << 20), 500000
        roster, head, margin, loan, fit = funding(common, info, ram, cpu)
        next_tick = subprocess.check_output(
            ["systemctl", "show", head["sole_next_timer"], "-p",
             "NextElapseUSecRealtime", "--value"], text=True).strip()
        deadline = int(subprocess.check_output(["date", "-u", "-d", next_tick, "+%s"], text=True))
        stamp = time.time_ns()
        fit = fit and deadline - time.time() > 210
        save = common["save"]
        booking = save(BASE / f"HELD_INDEX_BOOKING_{stamp}.json", dict(
            interface=INTERFACE, previous=info["previous"], native=STATIC,
            roster=save(BASE / f"HELD_INDEX_ROSTER_{stamp}.json", roster), loan=loan,
            unit=FIXTURE_UNIT, cpu_micros=cpu, home=fixture.HOME_BUDGET, ram=ram, margin=margin,
            observer_deadline=deadline, fit=fit, exclusive_lock_through_exit=True))
        print(json.dumps(dict(booking=booking, margin=margin, fit=fit)), flush=True)
        need(fit, "retained index fixture does not fit the whole roster or observer window")
        stage = BASE / f"held-index-fixture-{stamp}"
        stage.mkdir(mode=0o700)
        helper = PKG / "held162_outcome.py"
        actual, guard, plan, event = fixture.observe_fixture(layout, stage, FIXTURE_UNIT, Path(__file__).resolve(), helper)
        seed = reference(stage / "SEED.json")
        case, = bind(seed)["cases"]
        need(case["exit"] == 0 and (case["producer_uid"], case["producer_gid"], case["projections"]) == (1001, 1003, 3)
             and (actual["uid"], actual["gid"], len(actual["indexes"])) == (1001, 1003, 3)
             and actual["unit"] == FIXTURE_UNIT and event["INVOCATION_ID"] == actual["invocation"]
             and index_identities(actual) == index_identities(prior["actual"])
             and guard["unit"] == UNIT and guard["self_sha256"] == info["guard"]["sha256"]
             and not any(os.path.lexists(path) for path in paths), "wrong eighth gate, index identity or sandbox drain")
        return save(receipt, dict(interface=INTERFACE, native=STATIC, previous=info["previous"],
                    predecessor_indexes=PRIOR_INDEXES, booking=booking, helper=reference(helper),
                    seed=seed, actual=actual, guard=guard, guard_plan=plan, pid1=event,
                    fixture_unit=FIXTURE_UNIT, production_unit=UNIT, production_started=False))


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "run the eighth index fixture as the operator")
    os.umask(0o077)
    if len(sys.argv) == 3 and sys.argv[1] == "inside":
        fixture.inside(Path(sys.argv[2]), package=PKG, unit=FIXTURE_UNIT)
    else:
        need(len(sys.argv) == 1, "unexpected fixture arguments")
        merged_source()
        repo = HERE.parents[1]
        git = ["/usr/bin/git", "-c", "safe.directory=" + str(repo), "-C", str(repo)]
        head = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
        subprocess.run([*git, "merge-base", "--is-ancestor", head, "origin/account-updates"], check=True)
        for path in (Path(__file__).resolve(), Path(fixture.__file__).resolve()):
            need(subprocess.check_output([*git, "show", head + ":" + str(path.relative_to(repo))]) == path.read_bytes(),
                 "unmerged fixture source " + str(path))
        print(json.dumps(qualify(), sort_keys=True), flush=True)
