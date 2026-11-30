"""Qualify the twelfth epoch 162 gate with the three real, read-only compact indexes."""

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
from twelfth162_operator import BASE, UNIT, EXTRA
from eleventh162_operator import merged_source
from twelfth162_scope import TWELFTH
from twelfth162_read import PACKET
PRIOR, IID = TWELFTH.predecessor, TWELFTH.invocation
PKG = BASE / "operator-54-v1"
STATIC = BASE / "static-proof-v1/NATIVE_GUARD_VALIDATED.json"
SCOPE = BASE / "SCOPE_54.json"

FIXTURE_UNIT = "horizon-162-twelfth-held-index-fixture.service"
INTERFACE = dict(path=str(BASE / "INTERFACE_54.json"),
                 sha256="9f6f2d1d1935025f5637376b6bba2c2452116bdfd9ddbaaf1dcf9f41ba39ccf8")
PRIOR_INDEXES = dict(path=str(PRIOR / "HELD_INDEX_ACCESS.json"),
                     sha256="465225a502af3212c8cba069600321333b7fecf1075c4af37cc8a8188e422d49")
RUNTIME = BASE.parent
COMMON = RUNTIME / "epoch169-from-73293577-20261129-v1/input-operator-v1/stage.py"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")


def physical_floor(api, directory, roster):
    source = RUNTIME / "epoch143-fifth-hourly-20261129-v1/parent-operator-v6/compiler_funding.py"
    need(reference(source)["sha256"] == "c8f3d27737acfeee31efbe35c1a71ce87808575a574cab677ad7461ff184134f",
         "different qualified physical ledger")
    return runpy.run_path(str(source))["compiler_disk"](api, directory, roster)


def funding(api, info, ram, cpu):
    versions = api["current"]()
    (price_version, directory), (writer_version, _) = versions
    need(price_version >= 93 and writer_version >= 118, "parent provider or cadence predates the current Anza fleet")
    roster = runpy.run_path(str(directory / "capacity.py"))["complete_roster"](False, active143_for_retry=True)
    head = bind(roster["fleet"])
    latest = max(RUNTIME.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
                 key=lambda p: p.stat().st_mtime_ns)
    prior = roster["eleventh_162_accounting"]
    effective = roster["base_169"]["native"]["fourth162_effective_cap"]
    reserve = roster["prospective_162_interval_two"]
    need(api["current"]() == versions and reference(latest) == roster["fleet"] and head["owner"] == "/root"
         and roster["package"] == api["package"](directory) and roster["writer"] == reference(versions[1][1])
         and not roster["preparation_only"] and not roster["resource_credit_bytes"]
         and roster["realized_162_ram"] == 0 and prior["charged"] and prior["phase"] == "terminal"
         and prior["owner"]["invocation_id"] == IID
         and prior["owner"]["terminal"] == bind(info["previous"])["pid1"]
         and not prior["owner"]["unit"]["ControlGroup"]
         and not any(actor["epoch"] in (162, 166) for actor in roster["base_169"]["observed_actors"])
         and reserve["producer_and_guard_already_charged"] and not reserve["live_owner_admitted"]
         and reserve["additional_compute"] == 0 and effective["selected"]
         and effective["producer_max"] == 54 << 30 and effective["guard_max"] == 1 << 30
         and not effective["resource_credit_bytes"], "current roster does not retain exclusive idle 162 capacity")
    fs = os.statvfs("/home/sol")
    mem = next(int(row.split()[1]) * 1024 for row in Path("/proc/meminfo").read_text().splitlines()
               if row.startswith("MemAvailable:"))
    physical = physical_floor(api, directory, roster)
    floor = physical["required"]
    margin = {
        "home": min(roster["available_home"], fs.f_bavail * fs.f_frsize) - floor - (82 << 20) - fixture.HOME_BUDGET,
        "ram": min(roster["ram_margin"], min(roster["available_ram"], mem) - roster["required_ram"]) - ((2048 + 128 + 768 + 64) << 20) - ram,
        "cpu": min(roster[k]["remaining_donor_cpu_micros"]
                   for k in ("third143_exit_recorder", "fifth162_exit_recorder")) - 750_000 - cpu,
    }
    loan = ram if margin["ram"] < 0 else 0
    fit = margin["home"] >= 0 and margin["cpu"] >= 0 and (
        margin["ram"] >= 0 or 0 < ram <= 768 << 20 and margin["ram"] + effective["producer_max"] >= 0)
    return roster, head, margin, loan, fit, physical


def index_identities(access):
    return [(row["source"], row["identity"], row["header"], row["position"]) for row in access["indexes"]]


def qualify():
    scope, static = reference(SCOPE), reference(STATIC)
    pair_pin = reference(PACKET / "CHECKPOINT_PAIR_METADATA.json")
    info, pair, prior = map(bind, (INTERFACE, pair_pin, PRIOR_INDEXES))
    need(info["scope"] == scope and info["guard_validation"] == static
         and info["previous"] == pair["eleventh_closure"] and info["unit"] == UNIT
         and info["provider"] == reference(PKG / "deployment-seal-receipt.json"),
         "different interval-twelve interface or retained predecessor")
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
    need(not any(os.path.lexists(path) for path in paths), "twelfth production paths are occupied")
    for unit in (FIXTURE_UNIT, UNIT, layout.TIMER, layout.TIMER.replace(".timer", ".service")):
        state = layout.manager(unit)
        need(state["ActiveState"] in ("inactive", "failed") and not state["Job"] and not state.get("ControlGroup"),
             "active twelfth producer, guard or fixture " + unit)

    common = runpy.run_path(str(COMMON))
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        ram, cpu = fixture.CAP + (64 << 20), 500000
        roster, head, margin, loan, fit, physical = funding(common, info, ram, cpu)
        next_tick = subprocess.check_output(
            ["systemctl", "show", head["sole_next_timer"], "-p",
             "NextElapseUSecRealtime", "--value"], text=True).strip()
        deadline = int(subprocess.check_output(["date", "-u", "-d", next_tick, "+%s"], text=True))
        stamp = time.time_ns()
        fit = fit and deadline - time.time() > 210
        save = common["save"]
        booking = save(BASE / f"HELD_INDEX_BOOKING_{stamp}.json", dict(
            interface=INTERFACE, previous=info["previous"], native=static,
            roster=save(BASE / f"HELD_INDEX_ROSTER_{stamp}.json", roster), loan=loan,
            physical=physical, unit=FIXTURE_UNIT, cpu_micros=cpu, home=fixture.HOME_BUDGET, ram=ram, margin=margin,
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
             and not any(os.path.lexists(path) for path in paths), "wrong twelfth gate, index identity or sandbox drain")
        return save(receipt, dict(interface=INTERFACE, native=static, previous=info["previous"],
                    predecessor_indexes=PRIOR_INDEXES, booking=booking, helper=reference(helper),
                    seed=seed, actual=actual, guard=guard, guard_plan=plan, pid1=event,
                    fixture_unit=FIXTURE_UNIT, production_unit=UNIT, production_started=False))


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "run the twelfth index fixture as the operator")
    os.umask(0o077)
    if len(sys.argv) == 3 and sys.argv[1] == "inside":
        fixture.inside(Path(sys.argv[2]), package=PKG, unit=FIXTURE_UNIT)
    else:
        need(len(sys.argv) == 1, "unexpected fixture arguments")
        merged_source(EXTRA)
        repo = HERE.parents[1]
        git = ["/usr/bin/git", "-c", "safe.directory=" + str(repo), "-C", str(repo)]
        head = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
        subprocess.run([*git, "merge-base", "--is-ancestor", head, "origin/account-updates"], check=True)
        for path in (Path(__file__).resolve(), Path(fixture.__file__).resolve()):
            need(subprocess.check_output([*git, "show", head + ":" + str(path.relative_to(repo))]) == path.read_bytes(),
                 "unmerged fixture source " + str(path))
        print(json.dumps(qualify(), sort_keys=True), flush=True)
