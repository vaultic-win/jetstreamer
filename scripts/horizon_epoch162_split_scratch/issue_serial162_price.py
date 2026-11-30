"""Seal the serial 162 quote with the current shared price and writer intact."""
import ast
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"horizon_epoch169_hourly_retry")]
from checkpoint169_registration import shared
from checkpoint169_turnover import member_values, sealed_values
from derive143_bootstrap_retry import read_package
from following_prepare import seal
from stage_adjacent_hourly170 import persist_members

from tenth162_scope import BASE


def need(ok,message):
    if not ok:
        raise ValueError(message)


def main():
    need(os.geteuid()==0 and len(sys.argv)==1,"use the 162 price operator")
    repo=HERE.parents[1]
    git=["git","-c",f"safe.directory={repo}","-C",str(repo)]
    names=[str(p.relative_to(repo)) for p in (Path(__file__).resolve(),HERE/"serial162_price.py")]
    revision=subprocess.check_output([*git,"log","-1","--format=%H","HEAD","--",*names],text=True).strip()
    subprocess.run([*git,"merge-base","--is-ancestor",revision,"origin/account-updates"],check=True)
    for name in names:
        need((repo/name).read_bytes()==subprocess.check_output([*git,"show",f"{revision}:{name}"]),
             "unmerged serial 162 provider source")
    with shared.LOCK.open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        pv,parent,old,wv,owner,_,ready=shared.current()
        need(pv>=83 and wv>=112 and ready.get("tenth162_interface"),"tenth 162 is not registered")
        active=read_package(parent,old["sha256"])
        source=json.loads(active["SOURCE.json"][0])
        if source.get("serial162_policy")==revision:
            print(json.dumps(old,sort_keys=True))
            return
        target=parent.with_name(f"issued-price-v{pv+1}")
        files={name:(data.replace(bytes(parent),bytes(target)) if name.endswith(".py") else data,mode)
               for name,(data,mode) in active.items() if name!="SHA256SUMS"}
        prior,mode=files["tenth162_price.py"]
        program=prior.decode()
        anchor='    return dict(schema="horizon-162-split-fleet-price-v1"'
        need(program.count(anchor)==1,"unexpected tenth provider")
        external='''    serial = runpy.run_path(str(Path(__file__).with_name("serial162_price.py")))
    if not serial["active_170"](whole):
        installed = whole["tenth_162_accounting"]["observed_floor"]
        initial = layout["pinned"](layout["DATA"] / "PRESTART.json")[0] if phase == "postguard" else None
        result = serial["geometry"](whole, result, phase, free,
                                    history["worst_observed_90s_free_byte_decrease"], installed, initial)
'''
        inline=external.replace('    serial = runpy.run_path(str(Path(__file__).with_name("serial162_price.py")))\n',"")
        inline=inline.replace('serial["active_170"]','active_170').replace('serial["geometry"]','serial_geometry')
        program=program.replace(external,"").replace(inline,"")
        if 'def serial_geometry(' in program:
            marker="\nimport subprocess\n\n\nRANGE_FLOOR = "
            need(program.count(marker)==1,"unrecognized bundled 162 pricing policy")
            program=program.split(marker,1)[0]
        helper=(HERE/"serial162_price.py").read_text().split('import subprocess\n',1)[1]
        helper=helper.replace('def geometry(', 'def serial_geometry(')
        helper=helper.replace('def need(condition, message):\n    if not condition:\n        raise ValueError(message)\n\n\n','')
        files["tenth162_price.py"]=((program.replace(anchor,inline+anchor)+"\nimport subprocess\n"+helper).encode(),mode)
        files.pop("serial162_price.py",None)
        source.update(revision=revision,prior_shared_price=old,serial162_policy=revision,
                      serial162_writer=owner)
        files["SOURCE.json"]=((json.dumps(source,indent=2,sort_keys=True)+"\n").encode(),0o444)
        for name,(data,_) in files.items():
            if name.endswith(".py"):
                ast.parse(data,filename=name)
        stage=BASE/("serial-162-"+target.name+"-"+revision)
        entries=persist_members(stage,files,parent)
        root_pin=seal(target,entries,stage/"PLAN.json")
        need(sealed_values(root_pin)==member_values(files),"sealed member differs from serial proposal")
        print(json.dumps(root_pin,sort_keys=True),flush=True)


if __name__=="__main__":
    main()
