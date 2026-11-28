"""Exercise the new gate under its real UID with all three compact-index mounts."""
import fcntl
import json
import os
from pathlib import Path
import runpy
import sys
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import checkpoint169_after_73272879 as op
from checkpoint169_registration import frozen, need, read, shared
from following_prepare import save
import qualify_held169_indexes as fixture

UNIT = "horizon-169-from-73272879-held-index-fixture.service"


def qualify(*, postguard=False):
    _, root, price, _, writer, _, ready = shared.current()
    whole = runpy.run_path(str(root/"capacity.py"))["complete_roster"](False, active143_for_retry=True)
    pair, pins, info = op.predecessor()
    census = whole[op.incumbent.op.ACCOUNT+"_accounting"]
    previous_access = pins["index_qualification"]
    base, package, unit = op.BASE, op.Route.pkg, UNIT
    if postguard:
        import following169_postguard as retry
        first, _, closed = retry.previous_attempt()
        lane = whole[op.ACCOUNT + "_accounting"]
        need(lane["charged"] and lane["phase"] == "terminal" and lane["owner"]["invocation_id"] == retry.IID
             and lane["owner"]["actor"] == closed["held"] and lane["owner"]["lease"] == closed["lease"]
             and lane["owner"]["unreleased_guard_closure"] == retry.CLOSURE
             and lane["additional_home"] == (4<<30)+(64<<20) and not lane["resident_bytes"],
             "missing retained first-attempt image")
        base, package = retry.BASE, retry.PKG
        unit = "horizon-169-from-73272879-postguard-held-index-fixture.service"
        previous_access = first.additional["held_index_access"]
    interface = frozen(base/"INTERFACE_48.json")
    model = read(interface)
    previous = model["previous"]
    route = op.Route(frozen(op.PREP)["sha256"], previous["sha256"])
    route.history()
    need(whole["package"] == price and whole["writer"] == writer and census["charged"]
         and census["phase"] == "terminal" and census["owner"]["invocation_id"] == pins["invocation"]
         and census["owner"]["actor"] == pins["held"] and census["owner"]["lease"] == pins["lease"]
         and census["additional_home"] == (4<<30)+(64<<20) and not census["resident_bytes"] and
         not any(r["epoch"] == 169 for r in whole["base_169"]["observed_actors"]), "169 compute is still occupied")
    layout = SimpleNamespace(**runpy.run_path(str(package/"layout.py")))
    for name in (layout.UNIT,layout.TIMER,layout.TIMER.replace(".timer",".service"),unit):
        state = layout.manager(name)
        need(state["ActiveState"] in ("inactive","failed") and not state["Job"] and not state.get("ControlGroup"), "occupied "+name)
    need(all(not os.path.lexists(p) for p in (layout.DATA,layout.RUN,layout.ALLOW.parent)), "native destination present")
    loan = whole["base_169"]["native"]["adjacent_169_effective_cap"]
    need(loan["selected"] and loan["producer_max"] == 48<<30 and loan["guard_max"] == 1<<30
         and not loan["resource_credit_bytes"] and not whole["resource_credit_bytes"], "different idle 169 loan")
    fs = os.statvfs(base)
    floor = max(whole["required_home"],whole["epoch143_protected_runway_required_home"],*whole["observed_sibling_guard_floors"],
                *(v for k,v in whole.items() if k.endswith("_joint_guard_requirement")))
    disk = min(whole["home_margin"],fs.f_bavail*fs.f_frsize-floor) - fixture.HOME_BUDGET
    ram = whole["available_ram"]-(whole["required_ram"]-loan["producer_max"]+fixture.CAP+(64<<20))
    need(min(disk,ram) >= 0, "no fit for the held-index witness")
    stage = base/f"held-index-fixture-{time.time_ns()}"
    stage.mkdir(mode=0o700)
    book = save(stage/"BOOKING.json",dict(whole=whole,price=price,writer=writer,previous=previous,one_idle_169_allocation=loan,
                unit=unit,cpu_micros=500000,ram=fixture.CAP,home=fixture.HOME_BUDGET,home_margin=disk,ram_margin=ram))
    helper = package/"held169_outcome.py"
    actual, guard, plan, pid1 = fixture.observe_fixture(layout,stage,unit,Path(__file__).resolve(),helper,
                                                         inside_action="inside-postguard" if postguard else "inside")
    seed = frozen(stage/"SEED.json")
    check, = read(seed)["cases"]
    need(check["exit"] == 0 and check["projections"] == 3 and (check["producer_uid"],check["producer_gid"]) == (1001,1003)
         and len(actual["indexes"]) == 3 and all(not os.path.lexists(p) for p in (layout.DATA,layout.RUN,layout.ALLOW.parent)),
         "different mounted indexes or fixture drain")
    return save(base/"HELD_INDEX_ACCESS.json",dict(interface=interface,native=model["guard_validation"],booking=book,helper=frozen(helper),
                predecessor_indexes=previous_access,seed=seed,actual=actual,guard=guard,guard_plan=plan,pid1=pid1,
                fixture_unit=unit,production_unit=layout.UNIT,production_started=False))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "inside":
        fixture.inside(Path(sys.argv[2]),package=op.Route.pkg,unit=UNIT)
    elif len(sys.argv) == 3 and sys.argv[1] == "inside-postguard":
        from following169_postguard import PKG
        fixture.inside(Path(sys.argv[2]), package=PKG, unit="horizon-169-from-73272879-postguard-held-index-fixture.service")
    else:
        need(sys.argv[1:] in ([], ["--postguard"]) and os.geteuid() == 0 and __debug__, "use the private index qualification controller")
        with shared.LOCK.open("rb") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            print(json.dumps(qualify(postguard=bool(sys.argv[1:])),sort_keys=True),flush=True)
