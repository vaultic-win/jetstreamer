"""Qualify the seventh epoch 162 gate with the three real, read-only compact indexes."""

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
from seventh162_operator import PKG, STATIC, SCOPE, merged_source
from seventh162_scope import BASE, INVOCATION, PAIR, PRIOR, STATE, UNIT

FIXTURE_UNIT = "horizon-162-seventh-held-index-fixture.service"
INTERFACE = dict(path=str(BASE / "INTERFACE_54.json"),
                 sha256="586977e681d951b899c9ef557dc092848e2a36aa79956cb542cb2b5be6002c20")
PRIOR_INDEXES = dict(path=str(PRIOR / "HELD_INDEX_ACCESS.json"),
                     sha256="3a08f8851f1dc50208d50aa738eb7c4795dd2e727dac901ddf1d3d0a4fb1d89f")
INPUT_OPERATOR = STATE / "input-operator-v2/seventh162_input.py"
INPUT_OPERATOR_SHA = "1afce2cd7596732a75d2b31e7d6fcea28d383e2b8fb0f1374e4d2fae45967e37"


def index_identities(access):
    return [(row["source"], row["identity"], row["header"], row["position"]) for row in access["indexes"]]


def qualify():
    info, pair, prior = map(bind, (INTERFACE, PAIR, PRIOR_INDEXES))
    need(info["scope"] == SCOPE and info["guard_validation"] == STATIC
         and info["previous"] == pair["predecessor_custody"] and info["unit"] == UNIT
         and info["provider"] == reference(PKG / "deployment-seal-receipt.json"),
         "different interval-seven interface or retained predecessor")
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
    need(not any(os.path.lexists(path) for path in paths), "seventh production paths are occupied")
    for unit in (FIXTURE_UNIT, UNIT, layout.TIMER, layout.TIMER.replace(".timer", ".service")):
        state = layout.manager(unit)
        need(state["ActiveState"] in ("inactive", "failed") and not state["Job"] and not state.get("ControlGroup"),
             "active seventh producer, guard or fixture " + unit)

    need(reference(INPUT_OPERATOR)["sha256"] == INPUT_OPERATOR_SHA, "different sealed input operator")
    input_api = runpy.run_path(str(INPUT_OPERATOR))
    common = input_api["common"]()
    with input_api["LOCK"].open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        _, custody169, _, _ = common["inputs"]()
        roster, room = common["funding"](custody169)
        ram, cpu = fixture.CAP + (64 << 20), 500000
        error = None
        try:
            adjusted, loan = input_api["serial_room"](common, roster, room, ram, INVOCATION)
        except ValueError as refused:
            adjusted, loan, error = room, None, str(refused)
        margin = dict(home=room["available_for_input"] - fixture.HOME_BUDGET,
                      ram=adjusted["ram_after_other_bookings"] - ram,
                      cpu=room["cpu_after_other_bookings"] - cpu)
        timer = common["read"](room["fleet"])["sole_next_timer"]
        next_tick = subprocess.check_output(["systemctl", "show", timer, "-p",
                                             "NextElapseUSecRealtime", "--value"], text=True).strip()
        deadline = int(subprocess.check_output(["date", "-u", "-d", next_tick, "+%s"], text=True))
        stamp = time.time_ns()
        fit = roster["fits"] and min(margin.values()) >= 0 and error is None and deadline - time.time() > 210
        save = common["save"]
        booking = save(BASE / f"HELD_INDEX_BOOKING_{stamp}.json", dict(
            interface=INTERFACE, previous=info["previous"], native=STATIC,
            roster=save(BASE / f"HELD_INDEX_ROSTER_{stamp}.json", roster), room=room, loan=loan, loan_error=error,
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
             and not any(os.path.lexists(path) for path in paths), "wrong seventh gate, index identity or sandbox drain")
        return save(receipt, dict(interface=INTERFACE, native=STATIC, previous=info["previous"],
                    predecessor_indexes=PRIOR_INDEXES, booking=booking, helper=reference(helper),
                    seed=seed, actual=actual, guard=guard, guard_plan=plan, pid1=event,
                    fixture_unit=FIXTURE_UNIT, production_unit=UNIT, production_started=False))


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "run the seventh index fixture as the operator")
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
