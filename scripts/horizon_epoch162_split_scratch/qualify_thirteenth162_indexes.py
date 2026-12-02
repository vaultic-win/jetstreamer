"""Run the successor's sealed gate against the three real index projections after the predecessor drains."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import sys
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch169_hourly_retry")]
import qualify_held169_indexes as fixture
from following_prepare import git
from qualify_twelfth162_indexes import COMMON, LOCK, index_identities
from second_interval import bind, need, reference
from thirteenth162_inputs import INTERFACE as PREVIOUS_INTERFACE, following_interval
from thirteenth162_operator import replay_root
from twelfth162_inputs import input_funding

PRIOR_INDEX_SHA = "29341cb057e0e7113d2762da81d1334c82b8fdad45061d797313ad8515ad140c"
FIXTURE_UNIT = "horizon-162-thirteenth-held-index-fixture.service"
RAM = fixture.CAP + (64 << 20)
CPU = 500_000


def fixture_fit(quote, roster, interval, info, *, cpu_quota=CPU):
    lane = roster[f"{interval.previous}_162_accounting"]
    effective = roster["base_169"]["native"]["fourth162_effective_cap"]
    reserve = roster["prospective_162_interval_two"]
    need(not roster["preparation_only"] and not roster["resource_credit_bytes"]
         and roster["realized_162_ram"] == 0 and lane["writer_enrolled"] and lane["charged"]
         and lane["phase"] == "terminal" and lane["owner"]["invocation_id"] == interval.invocation
         and lane["owner"]["actor"] == interval.held and lane["owner"]["terminal"] == bind(info["previous"])["pid1"]
         and not lane["owner"]["unit"]["ControlGroup"]
         and all(actor["epoch"] not in (162, 166) for actor in roster["base_169"]["observed_actors"])
         and reserve["producer_and_guard_already_charged"] and not reserve["live_owner_admitted"]
         and reserve["additional_compute"] == 0 and effective["selected"]
         and effective["producer_max"] == 54 << 30 and effective["guard_max"] == 1 << 30
         and not effective["resource_credit_bytes"], "predecessor still occupies the epoch 162 reservation")
    caps = {"home": fixture.HOME_BUDGET, "ram": RAM, "cpu": cpu_quota}
    margin = {k: quote["margins"][k] + quote["caps"][k] - cap for k, cap in caps.items()}
    loan = RAM if margin["ram"] < 0 else 0
    fits = margin["home"] >= 0 and margin["cpu"] >= 0 and (
        margin["ram"] >= 0 or RAM <= 768 << 20 and margin["ram"] + effective["producer_max"] >= 0)
    return margin, loan, fits


def source_revision():
    repo = HERE.parents[1]
    paths = {Path(__file__).resolve()}
    for module in tuple(sys.modules.values()):
        filename = getattr(module, "__file__", None)
        if filename and Path(filename).is_relative_to(repo):
            paths.add(Path(filename).resolve())
    names = sorted(str(path.relative_to(repo)) for path in paths)
    revision = git(repo, "log", "-1", "--format=%H", "HEAD", "--", *names).decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for name in names:
        need(git(repo, "show", revision + ":" + name) == (repo / name).read_bytes(), "unmerged fixture input " + name)
    return revision


def qualify(interval, interface, revision, *, previous_interface=PREVIOUS_INTERFACE,
            prior_index_sha=PRIOR_INDEX_SHA, program=Path(__file__).resolve(), cpu_quota=CPU, generation=1,
            prior_generation=1):
    base = replay_root(interval)
    package = base / f"operator-54-v{generation}"
    info = bind(interface)
    need(prior_generation in (1, 2), "unknown predecessor index generation")
    prior_name = "HELD_INDEX_ACCESS.json" if prior_generation == 1 else "HELD_INDEX_ACCESS_V2.json"
    prior_pin = dict(path=str(interval.predecessor / prior_name), sha256=prior_index_sha)
    prior = bind(prior_pin)
    closure = reference(interval.predecessor / "split-v1/TERMINAL.json")
    static = reference(base / "static-proof-v1/NATIVE_GUARD_VALIDATED.json")
    unit = f"horizon-qualify-{base.name.removeprefix('epoch')}.service"
    fixture_unit = f"horizon-162-{interval.name}-held-index-fixture.service"
    need(info["scope"] == reference(base / "SCOPE_54.json") and info["previous_interface"] == previous_interface
         and info["previous_held"] == interval.held and info["previous_grant"] == interval.grant
         and info["previous"] == closure and info["guard_validation"] == static and info["unit"] == unit
         and info["provider"] == reference(package / "deployment-seal-receipt.json")
         and prior["interface"] == previous_interface, "different operator, predecessor or native gate")
    layout = SimpleNamespace(**runpy.run_path(str(package / "layout.py")))
    paths = (layout.DATA, layout.RUN, layout.ALLOW.parent)
    receipt = base / ("HELD_INDEX_ACCESS.json" if generation == 1 else "HELD_INDEX_ACCESS_V2.json")
    stage_api = runpy.run_path(str(COMMON))
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if receipt.exists():
            pin = reference(receipt)
            past = bind(pin)
            need(past["interface"] == interface and past["previous"] == closure and past["native"] == static
                 and past["predecessor_indexes"] == prior_pin and past["fixture_unit"] == fixture_unit
                 and past["production_unit"] == unit and past["actual"]["invocation"] == past["pid1"]["INVOCATION_ID"]
                 and index_identities(past["actual"]) == index_identities(prior["actual"])
                 and not past["production_started"], "different completed held-index fixture")
            return pin
        need(not any(os.path.lexists(p) for p in paths), interval.name + " replay has occupied its production paths")
        for name in (unit, fixture_unit, layout.TIMER, layout.TIMER.replace(".timer", ".service")):
            state = layout.manager(name)
            need(state["ActiveState"] in ("failed", "inactive") and not state["Job"] and not state.get("ControlGroup"),
                 "active replay or fixture " + name)
        quote, roster = input_funding(stage_api, {"prior_held": interval.held},
                                      previous=interval.previous, invocation=interval.invocation)
        margin, loan, fits = fixture_fit(quote, roster, interval, info, cpu_quota=cpu_quota)
        fits = fits and quote["observer_deadline"] - time.time() > 210
        stamp = time.time_ns()
        save = stage_api["save"]
        booking = save(base / f"HELD_INDEX_BOOKING_{stamp}.json", dict(
            interface=interface, previous=closure, native=static, source_revision=revision, unit=fixture_unit,
            ram=RAM, cpu_micros=cpu_quota,
            home=fixture.HOME_BUDGET, margin=margin, loan=loan, fit=fits, exclusive_lock_through_exit=True,
            physical=quote["physical"], observer_deadline=quote["observer_deadline"],
            roster=save(base / f"HELD_INDEX_ROSTER_{stamp}.json", roster)))
        print(json.dumps(dict(booking=booking, margin=margin, fit=fits)), flush=True)
        need(fits, "fixture exceeds whole-roster headroom or the time to the next observation")
        stage = base / f"held-index-fixture-{stamp}"
        stage.mkdir(mode=0o700)
        helper = package / "held162_outcome.py"
        actual, guard, plan, event = fixture.observe_fixture(
            layout, stage, fixture_unit, program, helper, cpu_quota=cpu_quota // 10_000)
        seed = reference(stage / "SEED.json")
        case, = bind(seed)["cases"]
        need(case["exit"] == 0 and (case["producer_uid"], case["producer_gid"], case["projections"]) == (1001, 1003, 3)
             and (actual["uid"], actual["gid"], len(actual["indexes"])) == (1001, 1003, 3)
             and index_identities(actual) == index_identities(prior["actual"])
             and actual["unit"] == event["UNIT"] == fixture_unit and event["INVOCATION_ID"] == actual["invocation"]
             and guard["validated"] and guard["unit"] == unit and guard["self_sha256"] == info["guard"]["sha256"]
             and not any(os.path.lexists(p) for p in paths), "different held indexes, guard, fixture owner or drain")
        return save(receipt, dict(interface=interface, native=static, previous=closure, predecessor_indexes=prior_pin,
                                  booking=booking, helper=reference(helper), seed=seed, actual=actual, guard=guard,
                                  guard_plan=plan, pid1=event, fixture_unit=fixture_unit, production_unit=unit,
                                  production_started=False))


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "run as the checkpoint operator")
    os.umask(0o077)
    interval = following_interval()
    base = replay_root(interval)
    if len(sys.argv) == 3 and sys.argv[1] == "inside":
        fixture.inside(Path(sys.argv[2]), package=base / "operator-54-v1", unit=FIXTURE_UNIT)
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--interface-sha256", required=True)
        args = parser.parse_args()
        interface = dict(path=str(base / "INTERFACE_54.json"), sha256=args.interface_sha256)
        print(json.dumps(qualify(interval, interface, source_revision())), flush=True)
