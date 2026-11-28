"""Replay the exact prestart price and six native guard measurements without inferring a missing quote."""
import ast
from copy import deepcopy
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fifth162_retry_operator as retry
from fifth162_retry_geometry import headroom, DRAWDOWN


def operator_refusal(margin, ram):
    source=retry.change_launcher((retry.first.PACKAGE/"launch.py").read_text())
    functions={n.name:n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)}
    code=ast.fix_missing_locations(ast.Module(body=[functions["price"],functions["validate_quote"]],type_ignores=[]))
    saved=[]
    class Layout:
        DATA=Path("/private-fixture")
        @staticmethod
        def save(path,value):
            saved.append((path,value))
        @staticmethod
        def need(condition,why):
            if not condition:raise ValueError(why)
    proposal=dict(schema="horizon-162-split-fleet-price-v1",phase="postguard",fits=False,home_margin=margin,ram_margin=ram)
    from types import SimpleNamespace
    scope=dict(PROFILE={},l=Layout,enrollment=lambda:({"capacity":{}},{}),sealed_program=lambda _:Path("fixture"),
               runpy=SimpleNamespace(run_path=lambda _:dict(quote=lambda **kw:proposal)))
    exec(compile(code,'actual-launcher-price.py','exec'),scope)
    try:scope["price"]("postguard","1"*32)
    except ValueError as err:
        assert str(err)=="no current positive 162 fleet, donor and 169 booking"
    else:raise ValueError("failed postguard was accepted")
    assert saved==[(Layout.DATA/"POST_GUARD_OBSERVED.json",proposal)]
    return dict(negative_disk=margin<0,negative_ram=ram<0,saved=proposal,grant_created=False)


def run():
    history=retry.closure();p=retry.bind(retry.PRESTART);q=p["whole_roster"];j=q["fifth162_simultaneous_runways"]
    floor,growth,ram=j["minimum_floor"],j["total"],p["available_ram"]
    def price(state,io,mem,armed=0,credit=0):
        return headroom(state,floor,growth-credit,io,mem,armed,retry.OLD_IID if armed else None,DRAWDOWN)
    pre=price(q,p["current_free_home"],ram)
    assert p["home_margin"]==0 and pre["fits"] and pre["unarmed_home_margin"]==11_145_593_334
    assert pre["prestart_armed_cushion"]==pre["home_margin"]==5_572_796_667
    held=[price(q,retry.bind(s)["available_bytes"],ram,pre["guard_floor"],history["physically_allocated"])
          for s in history["samples"]]
    assert all(t["fits"] for t in held) and held[-1]["home_margin"]==3_950_141_691
    adverse={}
    bad=price(q,pre["minimum_fair_floor"]+growth+DRAWDOWN-1,ram)
    adverse["missing_disk"]=not bad["fits"] and bad["home_margin"]==-1
    bad=price(q,p["current_free_home"],q["required_ram"]-1)
    adverse["missing_ram"]=not bad["fits"] and bad["ram_margin"]==-1
    for name,value in (("zero",0),("one",1)):
        bad=price(q,floor+growth+DRAWDOWN+value,ram);adverse[name+"_unsplit"]=not bad["fits"]
    stricter=deepcopy(q);stricter["ram_margin"]=-42
    bad=price(stricter,p["current_free_home"],ram);adverse["protected_ram"]=not bad["fits"] and bad["ram_margin"]==-42
    bad=price(q,p["current_free_home"],ram,pre["minimum_fair_floor"]-1)
    adverse["held_below_fair"]=not bad["fits"]
    assert all(adverse.values())
    return dict(old_prestart=retry.PRESTART,closed=history["terminal"],measured_drawdown=DRAWDOWN,
                old_last_sample_shortfall_bound=history["last_sample_counterfactual_shortfall"],
                prestart=pre,repriced_six_sample_bounds=held,adverse=adverse,
                negative_operator_quotes=[operator_refusal(-1,1),operator_refusal(1,-1)],production_started=False)


if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True))
