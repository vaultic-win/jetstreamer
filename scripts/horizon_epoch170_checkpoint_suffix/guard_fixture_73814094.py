"""Exercise both phases in the actual shared guard-floor projection for the eighth 170 route."""
import runpy
from types import SimpleNamespace

from following_prepare import need
import receiver_73814094 as receiver


def exercise(provider, whole, *, receiver=receiver, ordinal="eighth"):
    protect = runpy.run_path(str(provider/"price143_floor_retry.py"))["protect"]
    unit = receiver.route.UNIT
    iid = "80d4fd91000000000000000000000001"
    floor = 9_600_000_000_000
    pin = {"fixture": ordinal + "-170-plan"}
    plan = dict(unit=unit, invocation_id=iid, minimum_free_bytes=floor)

    def bound(ref):
        need(ref == pin, "unexpected guard plan in the isolated 170 floor fixture")
        return plan

    def observed(phase, identity=iid):
        # Keep the published accounting keys, with all sibling producers idle in this fixture.
        test = dict(whole)
        raw = dict(replacement143=None, guarded_hourly_remaining=64<<30, joint={"guard_samples": {}})
        raw.update({key:None for key in whole["base_169"]["native"]["raw"] if key.endswith("_143_owner")})
        row = dict(unit=unit,invocation=iid,phase=phase,guard_plan=pin if phase=="worker" else None,
                   release=pin if phase=="worker" else None)
        native = dict(raw=raw, observed_actors=[dict(epoch=170,unit=unit,invocation_id=identity)])
        native[receiver.OLD] = dict(unit=receiver.route.prior.UNIT,phase="terminal",guard_plan=None)
        native[receiver.PREFIX] = row
        test["base_169"] = dict(native=native)
        for key in test:
            if "_162_" in key and key.endswith("_accounting"):
                test[key] = dict(phase="idle",charged=False)
        test.update(closed_143={"retained_home":(64<<30)+(64<<20)},resource_credit_bytes=0,
                    required_home=0,available_home=floor+(100<<30),home_margin=floor,fits=True)
        test.pop("held_guard_floor_comparisons",None)
        return protect(SimpleNamespace(need=need,bound=bound),test)["held_guard_floor_comparisons"]["observed"]

    need(observed("held") == {} and observed("worker") == {unit:dict(epoch=170,invocation=iid,installed=floor)},
         f"{ordinal} 170 floor missing or counted twice")
    for phase in ("held","worker"):
        try:
            observed(phase,"90d4fd91000000000000000000000002")
        except ValueError:
            continue
        raise ValueError(f"{ordinal} 170 accepted a foreign {phase} identity")
    return True
