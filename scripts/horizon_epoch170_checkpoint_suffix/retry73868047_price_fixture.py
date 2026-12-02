"""Replay the pre-guard refusal and its funding cases in memory with the sealed inputs."""
import ast
from copy import deepcopy
from hashlib import sha256
import json
import os
import sys
from pathlib import Path
import time
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from following_prepare import need, read, reference
from stage_next_hourly170_cadence import read_package
import retry73868047_price as p
import retry73868047_issuer as i

FLEET_ROOT = p.BASE.parent
PRICE_PARENT = FLEET_ROOT / "epoch162-first-hourly-completion-20261127-v2/issued-price-v165"
RECEIVER = dict(path=str(p.CONTROL / "observer-modules/deployment-seal-receipt.json"), sha256="a"*64)
ACTOR = "13"*16


def reject(callback):
    try:
        callback()
    except ValueError:
        return
    raise AssertionError("invalid negative fixture passed")


def functions(source, names):
    tree = ast.parse(source)
    tree.body = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
    need({node.name for node in tree.body} == set(names), "fixture function missing")
    return compile(tree, "<generated functions>", "exec")


def nested_disk(physical, whole, actor, checked):
    """Run the exact nested publication/production disk formula on synthetic guard observations."""
    raw = {}
    exec(physical, raw)
    sibling = dict(epoch=169, unit="fixture-169.service", invocation_id="22"*16)
    guard = dict(epoch=169, invocation=sibling["invocation_id"], installed=13 << 30)
    whole = deepcopy(whole)
    whole["base_169"]["native"]["observed_actors"] = [sibling, actor]
    whole["held_guard_floor_comparisons"]["observed"] = {sibling["unit"]:guard}
    whole["recorded_unix_seconds"] = time.time()
    import physical170_price
    helper = dict(common=dict(century_reserve=lambda fleet:dict(minimum=10 << 30),
                              physical_floor=physical170_price.physical_floor),
                  named_writes=lambda _: {"metadata":1024},
                  sibling_budget=lambda actual, *args: dict(epoch=169, unit=sibling["unit"],
                        invocation=sibling["invocation_id"], minimum_free=13 << 30, remaining_cap=256 << 20))
    raw["runpy"] = SimpleNamespace(run_path=lambda _:helper)
    api = dict(ref=reference, read=checked)
    budget = raw["compiler_disk"](api, PRICE_PARENT, whole)
    sibling_cost, retry = budget["lanes"]
    assert sibling_cost["remaining_cap"] == sibling_cost["overlap_growth"] == 256 << 20
    assert retry["remaining_cap"] == retry["overlap_growth"] == 8 << 30
    assert budget["required"] == budget["live_floor"] + sum(budget["writes"].values()) + (8 << 30) + (256 << 20)
    stale = dict(whole, recorded_unix_seconds=time.time()-95)
    reject(lambda: raw["compiler_disk"](api, PRICE_PARENT, stale))
    del whole["held_guard_floor_comparisons"]["observed"][sibling["unit"]]
    reject(lambda: raw["compiler_disk"](api, PRICE_PARENT, whole))


def fixture():
    parent = reference(PRICE_PARENT / "deployment-seal-receipt.json")
    pfiles = read_package(PRICE_PARENT, parent["sha256"])
    price = p.derive(pfiles, parent, "fixture", RECEIVER)
    ifiles = read_package(p.BASE / "operator-v1", i.ORIGINAL_OPERATOR["sha256"])
    issuer = i.derive(ifiles, parent, {}, RECEIVER, "fixture")
    for name, (data, _) in list(price.items()) + list(issuer.items()):
        if name.endswith(".py"):
            compile(data, name, "exec")
    scope = read(p.SCOPE)
    q = SimpleNamespace(scope=lambda: (scope,p.SCOPE), bound=read, BINDING={"failed_attempt":p.FAILED})
    namespace = dict(q=q, need=need, Path=Path, D=p.CONTROL, UNIT=p.UNIT, os=os,
                     digest=lambda path: reference(path)["sha256"])
    exec(functions(issuer["bounded_successor.py"][0], {"static"}), namespace)
    assert namespace["static"]() == (scope,p.SCOPE)
    source = json.loads(price["SOURCE.json"][0])
    binding = json.loads(issuer["binding.json"][0])
    assert source[p.READY] == binding["interface"] == p.SCOPE
    assert source[p.PREFIX + "_retry_receiver"] == binding["receiver"] == RECEIVER
    assert source[p.PREFIX + "_interface"] == binding["original_interface"] == p.ORIGINAL

    drain = read(p.FAILED)
    original_fit = read(reference(p.BASE / "SUCCESSOR_START_FIT.json"))
    basis = read(reference(p.BASE / "PREFLIGHT_FIT_1796163629887032782.json"))["whole_roster"]
    original_row = dict(unit=p.UNIT, invocation=p.IID, phase="terminal", actor=drain["owner"],
                        interface=p.ORIGINAL, release=None, guard_plan=None, native_terminal=drain["native_terminal"])
    basis[p.ACCOUNT] = dict(scope=p.ORIGINAL, actor=original_row, intent=drain["start"], producer_booking_reused=True,
                            home_growth=8 << 30, producer_memory=56 << 30, guard_memory=1 << 30,
                            additional_home=0, additional_ram=0, resident_credit=0)
    funding = {}
    exec(issuer["funding_73868047.py"][0], funding)
    disk = original_fit["physical_disk"]
    start_fit = funding["evaluate_retry"](basis,p.SCOPE,scope,disk,"start")
    assert start_fit["retained170_booking"] == drain["owner"] and start_fit["fits"] and start_fit["actor"] is None
    insufficient = funding["evaluate_retry"](basis,p.SCOPE,scope,dict(disk,margin=-1),"start")
    assert insufficient["fits"] is False
    wrong = deepcopy(basis)
    wrong[p.ACCOUNT]["actor"]["invocation"] = ACTOR
    reject(lambda: funding["evaluate_retry"](wrong,p.SCOPE,scope,disk,"start"))

    simulated = {}
    def pin(path, doc):
        digest = sha256(json.dumps(doc).encode()).hexdigest()
        ref = {"path":str(path),"sha256":digest}
        simulated[str(path)] = (doc,ref)
        return ref
    def checked(ref):
        if ref["path"] in simulated:
            doc, actual = simulated[ref["path"]]
            need(actual == ref,"different fixture seal")
            return doc
        return read(ref)
    def loadfile(path):
        if str(path) in simulated:
            return simulated[str(path)]
        ref = reference(path)
        return read(ref),ref
    core = SimpleNamespace(need=need, read=loadfile, bound=checked)
    roster = {}
    exec(price[p.ROSTER][0], roster)
    start_fit.update(writer_ready=True, preliminary=False)
    fit_pin = pin(p.CONTROL / "SUCCESSOR_START_FIT.json", start_fit)
    intent = dict(read(drain["start"]), prior_drain=p.FAILED, interface=p.SCOPE, price=fit_pin,
                  guard_floor=start_fit["guard_floor"], guard_cap=start_fit["guard_cap"])
    intent_ref = pin(p.CONTROL / "SUCCESSOR_START_INTENT.json",intent)
    held_doc = dict(read(drain["owner"]),interface=p.SCOPE,producer_invocation_id=ACTOR)
    held_pin = pin(scope["actor_path"],held_doc)
    held_row = dict(unit=p.UNIT, invocation=ACTOR, pid=held_doc["producer_pid"], phase="held", actor=held_pin,
                    interface=p.SCOPE, release=None, guard_plan=None, floor=None, closed_comparison=scope["retained_comparison"])
    ident = dict(epoch=170,unit=p.UNIT,invocation_id=ACTOR)
    basis["base_169"]["native"]["hourly170_from_73868047"] = held_row
    basis["base_169"]["native"]["hourly170_from_73868047_residency"] = dict(realized_bytes=0)
    basis["base_169"]["native"]["observed_actors"].append(ident)
    ready = pin("/fixture/ready",{p.READY:p.SCOPE,p.PREFIX+"_retry_drain":p.FAILED})
    basis["writer"] = pin("/fixture/writer",{"ready":ready})
    whole = roster["register"](core,basis)
    assert whole[p.ACCOUNT]["intent"] == intent_ref and whole[p.ACCOUNT]["original_intent"] == drain["start"]
    funding["read"] = checked
    held_fit = funding["evaluate_retry"](whole,p.SCOPE,scope,disk,"held")
    assert held_fit["actor"] == held_fit["retained170_booking"] == held_pin
    physical = {}
    exec(price["compiler_funding_146.py"][0],physical)
    actors = whole["base_169"]["native"]["observed_actors"]
    unarmed = physical["retry_held_budget"]({"read":checked},whole,actors,{})
    assert unarmed["cap"] == unarmed["remaining_cap"] == unarmed["overlap_growth"] == 8 << 30
    assert unarmed["guard"] is unarmed["sample"] is None and unarmed["minimum_free"] == intent["guard_floor"]
    reject(lambda: physical["retry_held_budget"]({"read":checked},whole,actors+[ident],{}))
    reject(lambda: physical["retry_held_budget"]({"read":checked},whole,actors,{p.UNIT:{}}))
    nested_disk(price["compiler_funding_146.py"][0],whole,ident,checked)
    plan = dict(minimum_free_bytes=held_fit["guard_floor"], maximum_root_physical_bytes=intent["guard_cap"],
                worker_root=scope["run"], filesystem="/home/sol", receipt_directory=scope["guard_receipts"],
                unit=p.UNIT, invocation_id=ACTOR)
    held_row.update(guard_plan=pin(scope["plan_path"],plan),floor=plan["minimum_free_bytes"])
    guard = dict(epoch=170,invocation=ACTOR,installed=held_row["floor"])
    armed = physical["retry_held_budget"]({"read":checked},whole,actors,{p.UNIT:guard})
    assert armed == dict(unarmed,guard=held_row["guard_plan"],minimum_free=held_row["floor"])
    reject(lambda: physical["retry_held_budget"]({"read":checked},whole,actors,{}))
    reject(lambda: physical["retry_held_budget"]({"read":checked},whole,actors,{p.UNIT:dict(guard,invocation=p.IID)}))
    print(json.dumps(dict(provider_members=len(price), operator_members=len(issuer), source=parent, interface=p.SCOPE,
                          original_exit=p.IID, held_full_cap_bytes=unarmed["cap"], native_operations=False)))


if __name__ == "__main__":
    fixture()
