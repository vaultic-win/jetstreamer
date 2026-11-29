"""Read the three retained compact indexes in the sealed sixth gate as the replay user."""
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
import sixth162_operator as op
import qualify_held169_indexes as fixture
from checkpoint169_registration import frozen, need, read, shared
from following_prepare import git, save

UNIT = "horizon-162-sixth-held-index-fixture.service"
INTERFACE = dict(path=str(op.INTERFACE_FILE), sha256="61bf822b3cd2363e6dc5c842cb9f0e3c764dce7e12d6b95b97f4b9836744568b")
FIFTH_ACCESS = dict(path=str(op.OLD / "HELD_INDEX_ACCESS.json"), sha256="6c8f5191f5a45952988a6a1e221dfc0ff40772ee935c26afea3de318936fba33")


def index_identities(access):
    return [(r["source"], r["identity"], r["header"], r["position"]) for r in access["indexes"]]


def qualify():
    info = read(INTERFACE)
    fifth = read(FIFTH_ACCESS)
    *_, collection, terminal = op.predecessor()
    closed = read(terminal)
    need(info["previous_collection"] == collection and info["previous"] == terminal
         and info["previous_interface"] == fifth["interface"] == op.PRIOR
         and info["scope"] == op.SCOPE and info["guard_validation"] == op.STATIC
         and info["provider"] == frozen(op.PKG / "deployment-seal-receipt.json"), "different predecessor or sixth deployment")

    receipt = op.BASE / "HELD_INDEX_ACCESS.json"
    if receipt.exists():
        pin = frozen(receipt)
        proof = read(pin)
        need(proof["interface"] == INTERFACE and proof["native"] == op.STATIC and proof["previous"] == terminal
             and proof["predecessor_indexes"] == FIFTH_ACCESS and proof["fixture_unit"] == UNIT
             and proof["actual"]["invocation"] == proof["pid1"]["INVOCATION_ID"]
             and proof["pid1"]["MESSAGE_ID"] == op.SUCCESS and not proof["production_started"]
             and index_identities(proof["actual"]) == index_identities(fifth["actual"]), "different existing sixth index witness")
        return pin

    layout = SimpleNamespace(**runpy.run_path(str(op.PKG / "layout.py")))
    for unit in (UNIT, layout.UNIT, layout.TIMER, layout.TIMER.replace(".timer", ".service")):
        state = layout.manager(unit)
        need(state["ActiveState"] in ("inactive", "failed") and not state["Job"] and not state.get("ControlGroup"),
             "occupied " + unit)
    production_paths = (layout.DATA, layout.RUN, layout.ALLOW.parent)
    need(not any(os.path.lexists(p) for p in production_paths), "sixth production path is occupied")

    _, directory, price, _, writer, _, _ = shared.current()
    roster = runpy.run_path(str(directory / "capacity.py"))["complete_roster"](False, active143_for_retry=True)
    native = roster["base_169"]["native"]
    loan = native["fourth162_effective_cap"]
    preceding = roster["fifth_162_third_accounting"]
    owner = preceding["owner"]
    need(roster["package"] == price and roster["writer"] == writer and roster["resource_credit_bytes"] == 0
         and loan["selected"] and loan["producer_max"] == 54 << 30 and loan["guard_max"] == 1 << 30
         and loan["resource_credit_bytes"] == 0 and all(r["epoch"] != 162 for r in native["observed_actors"])
         and preceding["charged"] and preceding["phase"] == "terminal" and preceding["additional_home"] == (3 << 30) + (64 << 20)
         and (owner["invocation_id"], owner["actor"], owner["lease"], owner["terminal"])
            == (op.IID, info["previous_held"], info["previous_lease"], closed["pid1"])
         and roster["private_verification167"] and roster["publication168_allocation"]
         and roster["original_172_accounting"]["retained_home_cap"] == 288 << 30,
         "sixth fixture requires the idle 162 allocation and all predecessor and sibling bookings")
    disk = os.statvfs(op.BASE)
    floor = max(roster["required_home"], roster["epoch143_protected_runway_required_home"],
                *roster["observed_sibling_guard_floors"], *(v for k, v in roster.items() if k.endswith("_joint_guard_requirement")))
    home_margin = min(roster["home_margin"], disk.f_bavail * disk.f_frsize - floor) - fixture.HOME_BUDGET
    # The fixture and its controller occupy part of the already reserved, idle 162 allocation.
    ram_margin = min(roster["ram_margin"], roster["available_ram"] - roster["required_ram"]) + loan["producer_max"] - fixture.CAP - (64 << 20)
    need(min(home_margin, ram_margin) >= 0, "insufficient HOME or RAM for the sixth held-index fixture")

    stage = op.BASE / f"held-index-fixture-{time.time_ns()}"
    stage.mkdir(mode=0o700)
    booking = save(stage / "BOOKING.json", dict(whole=roster, price=price, writer=writer, previous=terminal,
                   idle_162_loan=loan, unit=UNIT, cpu_micros=500000, ram=fixture.CAP, controller_ram=64 << 20,
                   home=fixture.HOME_BUDGET, home_margin=home_margin, ram_margin=ram_margin))
    helper = op.PKG / "held162_outcome.py"
    actual, guard, plan, pid1 = fixture.observe_fixture(layout, stage, UNIT, Path(__file__).resolve(), helper)
    seed = frozen(stage / "SEED.json")
    case, = read(seed)["cases"]
    need(case["exit"] == 0 and (case["producer_uid"], case["producer_gid"], case["projections"]) == (1001, 1003, 3)
         and (actual["uid"], actual["gid"], len(actual["indexes"])) == (1001, 1003, 3)
         and actual["unit"] == UNIT and pid1["INVOCATION_ID"] == actual["invocation"]
         and index_identities(actual) == index_identities(fifth["actual"])
         and guard["unit"] == info["unit"] and guard["self_sha256"] == info["guard"]["sha256"]
         and not any(os.path.lexists(p) for p in production_paths), "invalid sealed indexes, guard, or fixture drain")
    return save(receipt, dict(interface=INTERFACE, native=op.STATIC, previous=terminal,
                predecessor_indexes=FIFTH_ACCESS, booking=booking, helper=frozen(helper), seed=seed, actual=actual,
                guard=guard, guard_plan=plan, pid1=pid1, fixture_unit=UNIT, production_unit=layout.UNIT, production_started=False))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "inside":
        fixture.inside(Path(sys.argv[2]), package=op.PKG, unit=UNIT)
    else:
        need(len(sys.argv) == 1 and os.geteuid() == 0 and __debug__, "use the private index qualification controller")
        os.umask(0o077)
        repo = HERE.parents[1]
        head = git(repo, "rev-parse", "HEAD").decode().strip()
        git(repo, "merge-base", "--is-ancestor", head, "origin/account-updates")
        for path in (Path(__file__).resolve(), Path(fixture.__file__).resolve(), Path(op.__file__).resolve()):
            need(git(repo, "show", head + ":" + str(path.relative_to(repo))) == path.read_bytes(), "unpublished " + path.name)
        with shared.LOCK.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            print(json.dumps(qualify(), sort_keys=True), flush=True)
