"""Exercise the closed 172 return and the inherited issuers, including in a private native roster."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import closed172_compute as credit
import stage_closed172_compute as stage

REF = credit.pin(credit.R/"epoch169-from-73286733-20261129-v1/split-v1/POST_GUARD.json",
                 "06068791ca3261110ac9496ea56377fa6f76a8eb3474a44c87ef375796b86b1c")
P74 = stage.FAMILY/"issued-price-v74"
CANDIDATE75 = credit.pin("/home/sol/.jetstreamer-private/epoch170-73794079-retry-20261129.gIuJbMkD/price-p75-plan-plan.json",
                          "4cd181d54c410dcccdeece4db9d4bceef82fe4b97e52a3b97a8028724145e204")
OLD169 = "checkpoint169_73286733_price.py"
need = stage.need


def refused(cases, name, call):
    try:
        call()
    except (ValueError, KeyError, OSError) as exc:
        cases[name] = str(exc)
    else:
        raise ValueError("accepted " + name)


def issuers(directory, fixture):
    # Prices from the real held 169 fixture use its signed measurements throughout.
    q = fixture["whole_roster"]
    geo = runpy.run_path(str(directory/OLD169))["geometry"]
    iid = fixture["held_invocation"]
    normal = geo(q,"postguard",iid,fixture["current_free_home"],fixture["available_ram"])
    results = dict(native=normal["fits"],ram_margin=normal["ram_margin"],required_ram=normal["required_ram"],
                   home_margin=normal["home_margin"],required_home=normal["required_home"])
    for source in ("available_ram","current_free_home"):
        free = fixture["current_free_home"] if source == "available_ram" else 1
        ram = 1 if source == "available_ram" else fixture["available_ram"]
        risk = geo(q,"postguard",iid,free,ram)
        need(not risk["fits"], "169 issuer ignored "+source+" at the lower bound")
    return results


def offline(directory=P74):
    parent = stage.reference(P74/"deployment-seal-receipt.json")
    need(parent["sha256"] == stage.ANCHOR, "historical P74 fixture changed")
    saved = stage.read(REF)
    q = saved["whole_roster"]
    n = q["base_169"]["native"]
    raw = n["raw"]
    core = runpy.run_path(str(P74/"continuation_price.py"))["prior"]
    cases = {}
    original = issuers(directory,saved)
    need(original["native"] == saved["fits"] and original["required_ram"] == saved["required_ram"]
         and original["home_margin"] == saved["home_margin"], "169 original full-roster fixture no longer agrees")
    # Its retained assembly added zero RAM. The original stopped continuation's
    # decision was false at this sample. Keep every disk, CPU and owner term.
    need(raw["assembly168"]["incremental_ram"] == 0 and raw["guarded_hourly_remaining"] and raw["phase"] == "stopped",
         "different recorded continuation")
    before = deepcopy(raw)
    credit.settle(core,raw)
    returned = raw[credit.FIELD]
    need(raw["required_ram"] == before["required_ram"]-credit.RETURN and raw["ram_margin"] == before["ram_margin"]+credit.RETURN
         and {k:v for k,v in before.items() if k not in ("fits","ram_margin","required_ram")}
         == {k:v for k,v in raw.items() if k not in ("fits","ram_margin","required_ram",credit.FIELD)}, "different raw price")
    refused(cases,"duplicate continuation",lambda:credit.settle(core,raw))
    # Carry only the one fixed debit through the saved RAM terms consumed by
    # geometry. The separate native full-roster run calculates them from scratch.
    n["adjacent_169_effective_cap"]["previous_required_ram"] -= credit.RETURN
    for layer in (n,q):
        layer["required_ram"] -= credit.RETURN
        layer["ram_margin"] += credit.RETURN
    credit.expose(q)
    credit.confirm(q,core)
    updated = issuers(directory,saved)
    need(updated["required_ram"]+credit.RETURN == original["required_ram"]
         and updated["ram_margin"] == original["ram_margin"]+credit.RETURN
         and all(updated[k]==original[k] for k in ("home_margin","required_home","native")), "169 funding skew")
    refused(cases,"duplicate whole roster",lambda:credit.expose(q))
    def pin_error(field):
        sample = deepcopy(before); sample["joint"]["original_172_accounting"][field] = None; credit.settle(core,sample)
    for field in ("phase","invocation_id","committed","producer_ram","retained_home_cap","guard_ram","guard_quota_micros"):
        if field == "committed":
            sample = deepcopy(before); del sample["joint"]["original_172_accounting"]["committed"]
            refused(cases,"missing producer terminal",lambda:credit.settle(core,sample))
        else:
            refused(cases,"altered donor "+field,lambda f=field:pin_error(f))
    def changed_state(unit):
        def observe(name, fields):
            row = core.state(name,fields)
            if name == unit:
                row["Job"] = "forbidden-update.job"
            return row
        fake = SimpleNamespace(state=observe)
        credit.native(fake)
    for unit in (credit.PRODUCER,credit.GUARD+".timer",credit.GUARD+".service","horizon-172-original-private-verification-20261128-v1.service",
                 credit.OLD_PUBLISHER,"horizon-199200-phase-allocation-172.service"):
        refused(cases,"live "+unit,lambda u=unit:changed_state(u))
    def altered_files(reason):
        run = runpy.run_path
        def load(path,*a,**kw):
            p = run(path,*a,**kw)
            if Path(path).name=="prepare172.py":
                if reason == "wrong archive owner":
                    func = p["static_inputs"]
                    stamp = p["archive_stamp"]()
                    with patch.dict(func.__globals__,archive_stamp=lambda:dict(stamp,uid=65534)):
                        func()
                else:
                    p["document"] = lambda *_a,**_kw: (_ for _ in ()).throw(ValueError("changed blessed local/plugin receipt"))
            return p
        with patch.object(runpy,"run_path",load):
            credit.evidence()
    for label in ("wrong archive owner","tampered plugin receipt"):
        refused(cases,label,lambda l=label:altered_files(l))
    def bad_pub(key,value):
        copy = deepcopy(q); copy["publication167_allocation"][key] = value
        credit.confirm(copy,core)
    refused(cases,"claimed publisher RAM",lambda:bad_pub("memory_max",2*credit.G))
    refused(cases,"missing publisher CPUs",lambda:bad_pub("cpu_micros_per_second",500000))
    for phase in ("awaiting_verified_receipt","closed"):
        copy = deepcopy(q); pub = copy["publication167_allocation"]
        pub.update(owner=dict(phase=phase),charged=phase!="closed",additional_home=(0 if phase=="closed" else 16*credit.M))
        need(credit.confirm(copy,core)[credit.FIELD] == returned, "serial publication cannot turn over")
    def gate(ram, margin, high):
        sample=deepcopy(before)
        sample.update(available_ram=ram,ram_margin=ram-before["required_ram"],home_margin=margin)
        sample["terminal_tree_bounds"][1] = high
        condition = margin>=0 and high+sample["required_home"]-sample["guard_floor"] <= 384*credit.G
        sample["fits"] = condition and ram>=before["required_ram"]
        credit.settle(core,sample)
        return sample["fits"]
    minimum = before["required_ram"]-credit.RETURN
    need(gate(minimum,1,1) and not gate(minimum-1,1,1) and not gate(minimum,-1,1)
         and not gate(minimum,1,384*credit.G), "changed RAM, disk or tree predicate")
    open_readers = stage.read(credit.pin(credit.P/"PUBLICATION_STATIC_INPUTS.json",
                               "0493af54eb5d630cdae02f5154cfc029c03343fafbc69850dacb4e3f32d90b90"))
    return dict(held169_original=original,held169_settled=updated,source=REF,negative_controls=cases,
                boundary_checks=["RAM equality","one byte below RAM","negative HOME","over-cap tree"],
                publication_phases=["running","awaiting_verified_receipt","closed"],archive_stamp=open_readers["archive"]["stamp"],
                returned_ram=credit.RETURN,retained_home=288*credit.G)


def package_preview():
    parent = stage.reference(P74/"deployment-seal-receipt.json")
    p74 = stage.read_package(P74,parent["sha256"])
    should_derive = lambda files,p,target:stage.derive(files,p,target,"candidate")
    actual = should_derive(p74,parent,P74.with_name("issued-price-v75"))
    p75plan = stage.read(CANDIDATE75)
    files = {}
    for m in p75plan["members"]:
        path = Path(m["source"]); blob = path.read_bytes()
        need(stage.sha256(blob).hexdigest()==m["sha256"],"different staged 170 source "+m["name"])
        files[m["name"]] = blob,m["mode"]
    p75=Path(p75plan["destination"])
    prospective=credit.pin(p75/"deployment-seal-receipt.json","0"*64)
    result=should_derive(files,prospective,p75.with_name("issued-price-v76"))
    # Preserve every other source modulo the existing absolute self-path.
    for old,derived,dest in ((p74,actual,P74),(files,result,p75)):
        nxt=dest.with_name("issued-price-v"+str(int(dest.name.split("-v")[1])+1))
        exceptions={"SOURCE.json","capacity.py","continuation_price.py","SHA256SUMS"}
        need(all(derived[name] == (body.replace(bytes(dest),bytes(nxt)) if name.endswith(".py") else body,mode)
                 for name,(body,mode) in old.items() if name not in exceptions), "changed an inherited price or worker")
        for name in ("capacity.py","continuation_price.py"):
            compile(derived[name][0],name,"exec")
    refused_cases={}
    refused(refused_cases,"different P74 seal",lambda:should_derive(p74,dict(parent,sha256="f"*64),p75))
    refused(refused_cases,"repeat settlement",lambda:should_derive(result,prospective,p75.with_name("issued-price-v76")))
    return dict(source_parent=parent,unissued_170_plan=CANDIDATE75,old_members=len(p74),pending_parent_members=len(files),
                derived_members=len(result),refusals=refused_cases)


def native(work, parent, plan):
    need(not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt") and not any(
        word.startswith(("shared:","master:","propagate_from:")) for line in Path("/proc/self/mountinfo").read_text().splitlines()
        for word in line.split(" - ",1)[0].split()[6:]), "use unshare --mount --propagation private inside the booked fixture")
    target = Path(stage.read(plan)["destination"]); family=target.parent
    need(not os.path.lexists(target) and stage.current() == Path(parent["path"]).parent, "target or parent moved before qualification")
    get = lambda d:runpy.run_path(str(d/"capacity.py"))["whole_roster"]()
    original = get(Path(parent["path"]).parent)
    with tempfile.TemporaryDirectory(prefix="mount-",dir=work) as name:
        up,wd = Path(name)/"upper",Path(name)/"work"
        up.mkdir(); wd.mkdir()
        subprocess.run(["/usr/bin/mount","-t","overlay","overlay","-o",f"lowerdir={family},upperdir={up},workdir={wd}",str(family)],check=True)
        try:
            seal=stage.install(plan)
            complete=get(target)
            need(complete["package"] == seal and complete["writer"] == original["writer"] and complete["fleet"] == original["fleet"]
                 and complete[credit.FIELD]["returned_ram"] == credit.RETURN
                 and complete[credit.FIELD] == complete["base_169"]["native"]["raw"][credit.FIELD]
                 and complete["original_172_accounting"] == original["original_172_accounting"]
                 and complete["post_assembly_167_ram_return"]["publisher_slot"] == 8*credit.G,
                 "different native source, publication, or roster during qualification")
            def owners(w):
                return [(a["epoch"],a["unit"],a["invocation_id"]) for a in w["base_169"]["native"]["observed_actors"]]
            need(owners(original) == owners(complete),"different executing workers")
            sealed_checks=offline(target)
            # The same native 167/172 pooled allocator was invoked by both normal
            # whole-roster calls, including any pending/active predecessor.
            summary={k:complete[k] for k in ("fleet","writer","available_home","required_home","home_margin",
                                             "available_ram","required_ram","ram_margin","fits",credit.FIELD)}
            return dict(native_full_roster=True,returned_ram=credit.RETURN,normal_quote=summary,active_actors=owners(complete),
                        retained167=complete["publication167_allocation"],frozen_regressions=sealed_checks,private_seal=seal)
        finally:
            subprocess.run(["/usr/bin/umount",str(family)],check=True)


if __name__ == "__main__":
    print(json.dumps(dict(packages=package_preview(),accounting=offline()),sort_keys=True))
