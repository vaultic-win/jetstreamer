"""Prepare the complete V43 receiver/scan roster and exercise it in a private mount namespace."""
import argparse
import ast
import copy
import fcntl
import json
import os
from pathlib import Path
from types import SimpleNamespace
import runpy
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from derive_v38 import PRICES,f,read_package
from derive_v39 import change
from qualify_v39 import isolate,LOCK
import scan167_price as scan

OLD=PRICES/"issued-price-v42"
NEW=PRICES/"issued-price-v43"
OLDPLAN=scan.STATE/"V42_RETURNED_167_RAM_PLAN.json"
V41="00476c63988d0e01b524f47b3e83cabb4680da944d817d0741a76caa545c304e"

def seal(plan):
    ref=f.reference(plan)
    f.need(f.reference(f.SEALER)["sha256"]==f.SEALER_SHA,"different roster sealer")
    row=json.loads(subprocess.check_output([str(f.SEALER),str(plan),"--plan-sha256",ref["sha256"],"--self-sha256",f.SEALER_SHA],text=True))
    f.need(row["outcome"]=="created","conflicting registered roster")
    return f.reference(Path(row["destination"])/"deployment-seal-receipt.json")

def sources(stage,prior,revision):
    f.need(prior==f.reference(OLD/"deployment-seal-receipt.json"),"V42 registration changed")
    files=read_package(OLD,prior["sha256"])
    info=json.loads(files["SOURCE.json"][0])
    f.need(info["prior_shared_price"]["sha256"]==V41 and info["returned_unassigned_167_ram"]==scan.RETURN and info["physical_ram_credit"]==0,"wrong parent capacity registration")
    for name,(blob,mode) in list(files.items()):
        if name.endswith(".py"):files[name]=blob.replace(bytes(OLD),bytes(NEW)),mode
    cap=files["capacity.py"][0].decode()
    before='    handback["ratify_base"](base,core)'
    cap=change(cap,before,before+'\n    scan167 = runpy.run_path(str(STOPPED.parent/"scan167_price.py"))\n    scan167["early"](base)')
    end="    return handback['reconcile'](nxt['final_runway'](json.loads(proc.stdout)),core)"
    cap=change(cap,end,"    returned = handback['reconcile'](nxt['final_runway'](json.loads(proc.stdout)),core)\n    return scan167['allocate'](returned,scan167['claimant'](returned['package']))")
    cap=change(cap,"'closed143_original.py','released167_ram.py'}","'closed143_original.py','released167_ram.py','scan167_price.py'}")
    audits=files["verification157.py"][0].decode()
    audits=change(audits,"    reclamation = None\n    scan = None",'''    peer = runpy.run_path(str(Path(__file__).with_name("scan167_price.py")))
    controls = peer["controls"](core,limits,check_file)
    private167 = None
    reclamation = None
    scan = None''')
    audits=change(audits,'        elif rotation["AUX"].fullmatch(name):','''        elif peer["SCAN"].fullmatch(name):
            core.need(private167 is None, "more than one private 167 reader")
            private167 = peer["reader"](core,name,limits,check_file)
        elif rotation["AUX"].fullmatch(name):''')
    audits=change(audits,"    return dict(active=sorted(active), pending=sorted(pending), scanner=scan,",
                  '''    core.need(private167 is None or (scan is None and reclamation is None and not (active|pending)),
              "competing private or reserved audit reader")
    core.need(controls == peer["controls"](core,limits,check_file),"167 receiver changed during native census")
    return dict(private167=private167,controls167=controls,active=sorted(active), pending=sorted(pending), scanner=scan,''')
    # V42 compares the donor refund against the old base. Bind that exact
    # pre-control number and its single V43 charge before keeping the check.
    returned=files["released167_ram.py"][0].decode()
    old='and whole["base_169"]["ram_margin"] == grant["previous_ram_margin"] + RETURN'
    updated='''and whole["base_169"]["private_verification167"]["previous_ram_margin"] == grant["previous_ram_margin"] + RETURN
         and whole["base_169"]["ram_margin"] == grant["previous_ram_margin"] + RETURN - whole["base_169"]["private_verification167"]["controller_ram"]'''
    files["released167_ram.py"]=change(returned,old,updated).encode(),0o444
    files["capacity.py"]=cap.encode(),0o444
    files["verification157.py"]=audits.encode(),0o444
    files["scan167_price.py"]=(HERE/"scan167_price.py").read_bytes(),0o444
    info.update(revision=revision,prior_shared_price=prior,private_scan_167=scan.QUAL,private_scan_167_turnover=scan.BOOK,
                private_scan_167_receiver_ram=scan.CONTROL,new_167_scan_physical_credit=0)
    files["SOURCE.json"]=(json.dumps(info,indent=2)+"\n").encode(),0o444
    stage.mkdir(mode=0o700)
    rows=[]
    for name,(blob,mode) in files.items():
        if name.endswith(".py"):ast.parse(blob.decode(),filename=name)
        path=stage/name;path.write_bytes(blob);path.chmod(0o400)
        rows.append(dict(name=name,source=str(path),mode=mode,sha256=f.reference(path)["sha256"]))
    return dict(schema="jetstreamer-sealed-deployment-plan-v1",destination=str(NEW),members=rows)

def suite(live):
    overlay=live[scan.FIELD]
    f.need(live["package"]["path"]==str(NEW/"deployment-seal-receipt.json") and
           scan.FIELD in live["base_169"] and live["returned_unassigned_167_ram"]["returned_bytes"]==scan.RETURN
           and overlay["source_booking"]==scan.BOOK and overlay["scope"]==scan.SCOPE and not overlay["for_exact_admitter"]
           and live["publication168_allocation"]["memory_max"]==8<<30,"wrong complete portfolio")
    original=copy.deepcopy(live)
    shares=original["closed_167_suballocations"]
    previous=original.pop(scan.FIELD)
    shares.pop("private_scan167")
    shares["unassigned"]=dict(previous["before_debit"])
    q=copy.deepcopy(original)
    a=q["epoch167_private_assembly"]
    # Match the complete pre-/post-drain conservation equation with the same
    # original 8 GiB/one-core booking, including a potentially completed parent.
    if a["phase"]=="booked":
        a["phase"]="closed";a["terminal"]=dict(path=str(scan.STATE/"PRIVATE_TERMINAL.json"),sha256="f"*64)
        q["returned_unassigned_167_ram"]["assembly_ram"]=0
        q["closed_167_suballocations"]["unassigned"]["ram_bytes"]+=8<<30
        q["closed_167_suballocations"]["unassigned"]["cpu_micros_per_second"]+=scan.SCAN_CPU
    raw=q["closed_167_suballocations"]["unassigned"]
    audits=q["base_169"]["accounting"]["verification168_listener"]["audits"]
    audits["private167"]=None
    audits["controls167"]["accepted"]=None
    standard=scan.allocate(copy.deepcopy(q),False)
    owned=scan.allocate(copy.deepcopy(q),True)
    net=standard["closed_167_suballocations"]["unassigned"]
    f.need(net==owned[scan.FIELD]["unassigned_to_other_owners"] and net["ram_bytes"]+scan.SCAN_RAM==raw["ram_bytes"]
           and net["cpu_micros_per_second"]+scan.SCAN_CPU==raw["cpu_micros_per_second"]
           and owned["closed_167_suballocations"]["unassigned"]["ram_bytes"]==raw["ram_bytes"]
           and net["home_bytes"]+scan.EVIDENCE==raw["home_bytes"],"future/issuer lease arithmetic")
    audits["private167"]={"native":{"InvocationID":"fixture"}}
    active=scan.allocate(copy.deepcopy(q),False)
    f.need(active[scan.FIELD]["phase"]=="active" and active["closed_167_suballocations"]["unassigned"]==net,"scan charged twice at entry")
    def rejected(label,fn):
        try:fn()
        except ValueError:return label
        raise ValueError("fixture accepted "+label)
    refusal=[rejected("active scan cannot issue a second time",lambda:scan.allocate(copy.deepcopy(q),True)),
             rejected("no duplicate accounting",lambda:scan.allocate(copy.deepcopy(standard),False))]
    bad=copy.deepcopy(q);bad["closed_167_suballocations"]["native_drain"]["sha256"]="1"*64
    refusal.append(rejected("foreign turnover",lambda:scan.allocate(bad,False)))
    bad=copy.deepcopy(q);bad["closed_167_suballocations"]["unassigned"]["cpu_micros_per_second"]=0
    refusal.append(rejected("unfunded scanner",lambda:scan.allocate(bad,False)))
    audits["private167"]=None;audits["controls167"]["accepted"]={"fixture":True}
    done=scan.allocate(copy.deepcopy(q),False)
    f.need(done[scan.FIELD]["phase"]=="closed" and done["closed_167_suballocations"]["unassigned"]["ram_bytes"]==raw["ram_bytes"],"closed scan did not release its share")
    return dict(receiver_ram=scan.CONTROL,scan_ram=scan.SCAN_RAM,protected_scan_cpu=scan.SCAN_CPU,
                source=scan.BOOK,canonical_writes=False,live_phase=overlay["phase"],refusals=refusal,
                phase_checks=["queued-or-observed","reserved","claim","active","closed"])

def frozen(seal_ref):
    """Exercise the real pre-exit evidence and the later real close; this quote never admits work."""
    anchor=Path("/home/sol/.jetstreamer-private/epoch167-independent-verification-20261128.al49PweG/native-qa-1795877609641680225/FIT.json")
    fact=f.reference(anchor)
    f.need(fact["sha256"]=="c5c7a19edca4687330acccda922a14bca57dccf76e805ecffb376309a3a7ba00","different pre-exit portfolio")
    original=f.read(fact)["whole_roster"]
    private=f.read(f.reference(scan.STATE/"PRIVATE_TERMINAL.json"))
    f.need(private["booking"]==scan.BOOK and private["success"] and private["native_terminal"]["INVOCATION_ID"]=="ef910ddc2a6545bf9691d23389ad0bfa","different actual assembler close")
    handback=runpy.run_path(str(NEW/"released167_ram.py"))
    peer=runpy.run_path(str(NEW/"scan167_price.py"))
    core=runpy.run_path(str(NEW/"continuation_price.py"))["prior"]
    audit=runpy.run_path(str(NEW/"verification157.py"))
    controls=peer["controls"](core,audit["limits"],audit["check_file"])
    dispatch=core.read(scan.STATE/"DISPATCH_RESULT.json")[0]
    substitute=SimpleNamespace(**vars(core))
    ordinary=core.state
    def historical(unit,fields):
        if unit==dispatch["unit"]["Id"]:
            return {key:dispatch["unit"][key] for key in fields.split(",")}
        return ordinary(unit,fields)
    substitute.state=historical
    answer={}
    for state in ("booked","closed"):
        q=copy.deepcopy(original)
        q["package"]=seal_ref
        base=q["base_169"]
        debits=base["accounting"]["verification168_listener"]["audits"]
        debits.update(private167=None,controls167=controls)
        handback["ratify_base"](base,core)
        peer["early"](base)
        q["required_ram"]+=controls["ram"]-scan.RETURN
        q["ram_margin"]=q["available_ram"]-q["required_ram"]
        q["fits"]=min(q["ram_margin"],q["home_margin"])>=0
        if state=="closed":
            asm=q["epoch167_private_assembly"]
            f.need(asm["phase"]=="booked" and asm["booking"]==scan.BOOK,"wrong original assembler")
            asm.update(phase="closed",terminal=f.reference(scan.STATE/"PRIVATE_TERMINAL.json"))
            raw=q["closed_167_suballocations"]["unassigned"]
            raw["ram_bytes"]+=8<<30
            raw["cpu_micros_per_second"]+=scan.SCAN_CPU
        final=peer["allocate"](handback["reconcile"](q,substitute if state=="booked" else core),False)
        answer[state]=dict(phase=final[scan.FIELD]["phase"],checks=suite(final),control_ram=final[scan.FIELD]["receiver_ram"])
    return dict(predecessor_native_quote=fact,predecessor_dispatch=f.reference(scan.STATE/"DISPATCH_RESULT.json"),later_native_close=f.reference(scan.STATE/"PRIVATE_TERMINAL.json"),
                cases=answer,fixture_only=True,live_admission=False)

def revision():
    repo=HERE.parents[2];rev=f.git(repo,"rev-parse","HEAD").decode().strip()
    f.git(repo,"merge-base","--is-ancestor",rev,"refs/remotes/origin/account-updates")
    for name in ("derive_v43.py","scan167_price.py"):
        p=HERE/name
        f.need(f.git(repo,"show",rev+":"+str(p.relative_to(repo)))==p.read_bytes(),"unpublished V43 source")
    return rev

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=("frozen","preview","prepare","fixture","issue"))
    parser.add_argument("stage",type=Path)
    parser.add_argument("--prior")
    args=parser.parse_args();os.umask(0o077)
    stage=args.stage;stage.mkdir(mode=0o700,parents=True,exist_ok=True)
    rev=revision()
    if args.mode in ("frozen","preview","fixture"):
        overlay=Path(tempfile.mkdtemp(dir=stage,prefix="v43-ns-"));isolate(overlay)
    with LOCK.open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if args.mode in ("frozen","preview") and not OLD.exists():seal(OLDPLAN)
        prior=f.reference(OLD/"deployment-seal-receipt.json")
        existing=args.mode=="issue" and NEW.is_dir()
        newest=max(int(p.name.removeprefix("issued-price-v")) for p in PRICES.glob("issued-price-v*") if p.name.removeprefix("issued-price-v").isdigit() and (p/"deployment-seal-receipt.json").is_file())
        f.need((args.mode in ("frozen","preview") or args.prior==prior["sha256"]) and
               ((not NEW.exists() and newest==42) or (existing and newest==43)),"different live V42 or V43")
        plan=stage/"PLAN.json"
        if args.mode in ("frozen","preview","prepare"):
            f.save(plan,sources(stage/"members",prior,rev))
        content=f.read(f.reference(plan))
        f.need(content["destination"]==str(NEW),"different destination")
        info=next(row for row in content["members"] if row["name"]=="SOURCE.json")
        source=f.read(dict(path=info["source"],sha256=info["sha256"]))
        f.need(source["prior_shared_price"]==prior and rev==source["revision"],"different predecessor, source or plan")
        pre=f.reference(plan)
        if args.mode=="prepare":
            print(json.dumps(dict(plan=pre,prior=prior,revision=rev)));return
        if args.mode=="issue":
            fixture=f.read(f.reference(stage/"FIXTURE.json"))
            f.need(fixture["plan"]==pre and fixture["prior"]==prior and len(fixture["checks"]["refusals"])==4,"different actual-42 fixture")
        if existing:
            live=f.reference(NEW/"deployment-seal-receipt.json")
            installed=f.read(live)
            f.need(installed["destination"]==str(NEW) and installed["plan_sha256"]==pre["sha256"],
                   "different installed V43 plan")
        else:
            live=seal(plan)
        if args.mode=="frozen":
            result=f.save(stage/"FROZEN.json",dict(plan=pre,prior=prior,seal=live,revision=rev,evidence=frozen(live)))
            print(json.dumps(dict(receipt=result,scope="fixture only")));return
        capacity=runpy.run_path(str(NEW/"capacity.py"))
        quoted=capacity["whole_roster"]();checks=suite(quoted)
        result=f.save(stage/(args.mode.upper()+".json"),dict(quote=quoted,checks=checks,plan=pre,prior=prior,seal=live,revision=rev))
        print(json.dumps(dict(receipt=result,seal=live,prior=prior,phase=checks["live_phase"],fits=quoted["fits"],ram_margin=quoted["ram_margin"],home_margin=quoted["home_margin"])))

if __name__=="__main__":main()
