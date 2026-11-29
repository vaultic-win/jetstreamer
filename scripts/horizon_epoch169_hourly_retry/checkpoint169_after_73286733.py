"""Prepare the 169 checkpoint after slot 73,286,733 from genuine input and native test receipts."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checkpoint169_after_73279774 as prior
import input169_after_73286733 as intake

common, preceding = prior.common, prior.preceding
need, bind, ref, one = common.need, common.bind, common.reference, common.one
STAGE = intake.INPUT
BASE = intake.STATE
PREVIOUS = prior.BASE
PREP = BASE / "VERIFIED_NEXT_INPUTS_AND_NATIVE_ROUTE.json"
PAIR = common.pinned(STAGE/"CHECKPOINT_PAIR.json", intake.PAIR)
CUSTODY = common.pinned(STAGE/"PREDECESSOR_CUSTODY.json", intake.CUSTODY)
INPUT_SEAL = common.pinned(intake.PACKAGE/"deployment-seal-receipt.json",
                           "928302f392d525b952d3faf7e7f9645933d9f5da0b44faaa855710f5828f335b")
NATIVE_BASE = "bcd52aadd92f23d113cdcb318316c270d6d6e140"
FIELD = "current_private169_from_73286733"
KEY = "checkpoint169_73286733"
ACCOUNT = "checkpoint_169_73286733"
FIRST, LAST = 73_286_734, 73_293_577


def predecessor():
    pair, custody = bind(PAIR), bind(CUSTODY)
    pins = pair["running_predecessor"]
    info = bind(pins["interface"])
    held, grant, lease = (bind(pins[k]) for k in ("held", "grant", "lease"))
    end = bind(custody["terminal"])
    need(info["scope"] == custody["scope"] == pins["scope"] and info["unit"] == prior.Route.unit
         and (pair["first"], pair["last"], pair["positions"]) == (FIRST, LAST, 6844)
         and pins["invocation"] == held["producer_invocation_id"] == grant["iid"] == intake.IID
         and grant["held"] == end["held"] == pins["held"] == custody["held"]
         and end["grant"] == pins["grant"] == custody["grant"] and bind(held["intent"])["lease"] == pins["lease"]
         and grant["profile"] == lease["profile"] and bind(pins["first_protected_transactions"])["actor"]["invocation"] == intake.IID
         and bind(pair["predecessor_stream"])["witness"] == info["terminal"]["witness"] == pair["prior_native_bank"]
         and custody["next_bootstrap_witness"] == pair["prior_native_bank"], "different predecessor or bootstrap Bank")
    before = bind(pins["index_qualification"])
    actual = held["held_indexes"]
    need(before["interface"] == pins["interface"] and actual["invocation"] == intake.IID
         and (actual["uid"], actual["gid"]) == (1001, 1003) and len(actual["indexes"]) == 3
         and {tuple(i["identity"]) for i in actual["indexes"]} == {tuple(i["identity"]) for i in before["actual"]["indexes"]},
         "different held original indexes")
    return pair, pins, info


def native_inputs(completed):
    summary = bind(completed)
    path = Path(completed["path"])
    need(path.name == "COMPLETED.json" and path.parent.parent == BASE
         and re.fullmatch(r"native-build-v[1-9][0-9]*", path.parent.name), "foreign native build receipt")
    job = bind(summary["build"])
    ticket = bind(summary["booking"])
    native_dir = Path(ticket["operator"]["path"]).parent
    need(native_dir.parent == BASE and re.fullmatch(r"native-build-operator-v[1-9][0-9]*", native_dir.name)
         and Path(summary["build"]["path"]).parent == path.parent/"out"/job["invocation"], "foreign native build or operator")
    api = runpy.run_path(str(intake.PACKAGE/"stage.py"))
    need(api["package"](native_dir) == ticket["operator"] == job["operator"] and api["package"](intake.PACKAGE) == INPUT_SEAL,
         "native and input operators changed")
    native = runpy.run_path(str(native_dir/"native.py"))
    need(native["confirm"](summary["booking"]) == completed and job["booking"] == summary["booking"]
         and job["input_completions"] == ticket["input_completions"] and summary["pid1"]["INVOCATION_ID"] == job["invocation"],
         "native build does not bind its booked invocations")
    settings = bind(summary["settings"])
    need(job["plan"] == summary["settings"] and settings["source_revision"] == job["source_revision"]
         and settings["checkpoint_pair"] == PAIR and settings["input_operator"] == INPUT_SEAL
         and job["compiled_inputs"] == settings["next_native_build"]["source_hashes"]
         and set(job["outputs"]) == {"hold", "guard"} and set(job["tests"]) == {"next-gate-tests.log", "next-guard-tests.log"}
         and all(b"0 failed" in Path(p["path"]).read_bytes() for p in job["tests"].values()), "unqualified native build")
    repo = HERE.parents[1]
    subprocess.run(["git","-c","safe.directory="+str(repo),"-C",str(repo),"merge-base","--is-ancestor",
                    NATIVE_BASE,job["source_revision"]], check=True)
    return api, job, summary


def static(completed, api, job, summary, save):
    folder = BASE/"static-proof-v1"
    folder.mkdir(mode=0o700, exist_ok=True)
    need(folder.resolve(strict=True) == folder and folder.stat().st_uid == 0 and not folder.stat().st_mode & 0o077,
         "different native proof workspace")
    source = save(folder/"SOURCE.json", dict(source_commit=job["source_revision"], tested_files=job["compiled_inputs"],
                  build_evidence=summary["build"], build_completion=completed, budget=summary["booking"],
                  terminal=summary["pid1"], source_tests=job["tests"]), 0o400)
    files = {n:(Path(p["path"]),0o555) for n,p in job["outputs"].items()}
    files["SOURCE.json"] = Path(source["path"]),0o444
    seal = intake.seal(BASE/"static-v1",files,folder/"SEAL_PLAN.json")
    hold,guard = (ref(BASE/"static-v1"/n) for n in ("hold","guard"))
    need((hold["sha256"],guard["sha256"]) == tuple(job["outputs"][n]["sha256"] for n in ("hold","guard")),
         "native build and sealed files differ")
    floor, cap = 9_605_558_988_436, (4<<30)+(64<<20)
    plan = dict(schema="jetstreamer-horizon-standalone-guard-plan-v1",unit=Route.unit,worker_root=str(Route.run),
                receipt_directory=str(BASE/"guard-receipts"),filesystem="/home/sol",invocation_id="1"*32,
                maximum_worker_vmas=3500000,minimum_free_bytes=floor,maximum_root_physical_bytes=cap)
    cases = []
    for name, delta in [("exact",{}),("foreign-unit",{"unit":Route.unit.replace("v1","v9")}),
                        ("previous-unit",{"unit":Route.previous_unit}),("other-root",{"worker_root":str(Route.run)+"-other"}),
                        ("oversize",{"maximum_root_physical_bytes":cap+1}),("low-floor",{"minimum_free_bytes":floor-1})]:
        pin = save(folder/(name+".json"),dict(plan,**delta),0o400)
        response = subprocess.run([guard["path"],pin["path"],"--plan-sha256",pin["sha256"],"--self-sha256",guard["sha256"],
                                   "--validate-plan-only"],capture_output=True,text=True)
        if name == "exact":
            need(response.returncode == 0 and json.loads(response.stdout)["validated"]
                 and json.loads(response.stdout)["resource_samples_taken"] == 0, "exact guard contract failed")
        else:
            need(response.returncode == 1 and response.stderr.strip(), "accepted different guard scope "+name)
        cases.append(dict(name=name,plan=pin,exit=response.returncode,stdout=response.stdout,stderr=response.stderr))
    return seal,save(folder/"NATIVE_GUARD_VALIDATED.json",dict(guard=guard,hold=hold,seal=seal,cases=cases,production_started=False),0o400)


class Route(preceding.Successor):
    first,last = FIRST,LAST
    previous_first = prior.Route.first
    previous_root, previous_pkg = PREVIOUS, prior.Route.pkg
    previous_iid = intake.IID
    previous_unit, previous_alias, previous_run = prior.Route.unit, prior.Route.alias, prior.Route.run
    base,run,pkg = BASE,common.prior.PRIVATE/BASE.name,BASE/"operator-48-v1"
    unit = "horizon-qualify-169-from-73286733-20261129-v1.service"
    alias = "/run/horizon-169-from-73286733-v1"
    field = FIELD
    generations = (1634787433323987,1634787437083270)
    sizes = (2_110_865_222,2_112_627_774)
    sources = [Path(__file__).resolve(), Path(prior.__file__).resolve(), Path(preceding.__file__).resolve(),Path(intake.__file__).resolve()]

    def __init__(self, preparation_sha, terminal_sha=None):
        self.preparation = common.pinned(PREP,preparation_sha)
        info = bind(self.preparation)
        self.native = info["native_source"]
        super().__init__(terminal_sha)
        _,pins,_ = predecessor()
        need(info["source_pair"] == PAIR and info["predecessor_custody"] == CUSTODY and self.interface == pins["interface"]
             and (self.held,self.grant,self.lease) == tuple(pins[k] for k in ("held","grant","lease")), "unrelated 169 preparation")

    @staticmethod
    def streamed(witness, index, slot):
        origin = (Route.previous_first-1,Route.first-1)[index]
        return (witness["schema"] == f"horizon-169-from-{origin}-independent-v156-bank-v1" and witness["bank"]["slot"] == slot
                and witness["version"] == "1.2.0" and witness["payload_stored"] is False)

    def members(self, scope_sha):
        info=bind(self.interface)
        old_pkg = bind(info["provider"])
        files = {}
        for row in old_pkg["members"]:
            name = row["name"]
            if not name.endswith(".py"):
                continue
            source = self.previous_pkg/name
            need(source.parent == self.previous_pkg and ref(source)["sha256"]==row["sha256"], "changed sealed "+name)
            content=source.read_text().replace(self.previous_root.name.removeprefix("epoch"),self.base.name.removeprefix("epoch"))
            content=content.replace(self.previous_alias,self.alias)
            if name=="layout.py":
                for before,after in [(info["scope"]["sha256"],scope_sha),(info["guard"]["sha256"],self.guard["sha256"]),
                                     (info["previous_lease"]["path"],self.lease["path"]),(info["previous_lease"]["sha256"],self.lease["sha256"])]:
                    content=one(content,before,after)
            elif name=="launch.py":
                content=content.replace(prior.KEY,KEY).replace(prior.KEY.upper(),KEY.upper()).replace(prior.ACCOUNT,ACCOUNT)
                content=one(content,"checkpoint-73279774-fleet-price","checkpoint-73286733-fleet-price")
            elif name=="status169.py":
                content=one(content,'FIELD = "'+prior.FIELD+'"','FIELD = "'+FIELD+'"')
                content=one(content,prior.KEY+"_provider.json",KEY+"_provider.json")
                content=one(content,'predecessor = fleet.get("current_private169_from_73272879_postguard")',
                            'predecessor = fleet.get("'+prior.FIELD+'")')
                content=one(content,'completed_scope = l.bound(model["previous_scope"])',
                            'completed_scope = l.bound(l.bound(model["previous_scope"])["previous_scope"])')
                content=one(content,prior.Route.previous_iid,self.previous_iid)
            elif name=="terminal_bank.py":
                content=one(content,self.banks[0]["path"],self.banks[1]["path"])
                content=one(content,self.banks[0]["sha256"],self.banks[1]["sha256"])
                content=one(content,f"TARGET = {self.first-1}",f"TARGET = {self.last}")
            elif name=="close.py":
                content=content.replace("from-73279774-readback","from-73286733-readback")
                content=one(content,"(73279775,6959)","(73286734,6844)")
                content=one(content,'manifest["bootstrap"]["slot"] == 73279774','manifest["bootstrap"]["slot"] == 73286733')
                content=one(content,'manifest["terminal"]["slot"] == 73286733','manifest["terminal"]["slot"] == 73293577')
                content=one(content,"checkpoint slot=73286733 ","checkpoint slot=73293577 ")
            compile(content,name,"exec")
            files[name]=content.encode()
        need(set(files)=={"layout.py","launch.py","status169.py","terminal_bank.py","close.py","held169_outcome.py"} and
             ref(self.previous_pkg/"held169_outcome.py")==bind(bind(PAIR)["running_predecessor"]["index_qualification"])["helper"],
             "different held original-index checker")
        return files


def record(completed):
    pair,pins,_ = predecessor()
    api,job,summary = native_inputs(completed)
    save=runpy.run_path(str(Route.previous_pkg/"layout.py"))["save"]
    need(BASE.stat().st_uid==0 and not BASE.stat().st_mode & 0o077, "untrusted 169 output root")
    seal,validation=static(completed,api,job,summary,save)
    _,custody,witness,_=api["inputs"]()
    phases,receipts={},{}
    for name in ("fixture","terminal","bootstrap"):
        pin=ref(STAGE/(name.upper()+"_READ_COMPLETE.json"))
        phase=bind(pin)
        need(api["confirm"](name,phase["intent"],pair,witness)==pin and job["input_completions"][name]==pin
             and bind(phase["intent"])["operator"]==INPUT_SEAL, "different input receipt "+name)
        phases[name],receipts[name]=pin,phase["receipt"]
    end=bind(phases["terminal"])
    witness=bind(receipts["terminal"])
    stream=save(BASE/"STREAMED_TERMINAL_BANK.json",dict(booking=end["booking"],input_completion=phases["terminal"],
                witness=receipts["terminal"],source=witness["source"],raw_archive_readback=witness["raw_archive_readback"],
                pid1=end["pid1"],exit=0),0o400)
    return save(PREP,dict(schema="horizon-169-checkpoint-73286733-preparation-v1",source_pair=PAIR,predecessor_custody=CUSTODY,
                first=FIRST,last=LAST,positions=LAST-FIRST+1,snapshot_generations=list(Route.generations),
                bootstrap=receipts["bootstrap"],bootstrap_bank=pair["prior_native_bank"],terminal_bank=receipts["terminal"],
                terminal_read=stream,predecessor_stream=pair["predecessor_stream"],predecessor_invocation=intake.IID,
                predecessor_interface=pins["interface"],predecessor_held=pins["held"],predecessor_grant=pins["grant"],
                predecessor_lease=pins["lease"],predecessor_indexes=pins["index_qualification"],profile=bind(pins["lease"])["profile"],
                native_source=job["source_revision"],native=seal,guard_validation=validation,native_build=completed,
                input_operator=INPUT_SEAL,input_phases=phases,checkpoint_names=save(BASE/"checkpoints.txt",(STAGE/"checkpoints.txt").read_bytes()),
                production_admitted=False),0o400)


def prepare(completed, revision):
    common.published(revision,Route.sources)
    prep=record(completed)
    route=Route(prep["sha256"],bind(CUSTODY)["terminal"]["sha256"])
    check=preceding.check(route)
    interface=common.prepare(revision,route)
    return dict(preparation=prep,interface=interface,check=check)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("completion");parser.add_argument("sha256");parser.add_argument("revision")
    args=parser.parse_args()
    print(json.dumps(prepare(common.pinned(Path(args.completion),args.sha256),args.revision),sort_keys=True))
