"""Check the fifth epoch 143 inputs and seal the private launch package after its parent build."""
import argparse
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(HERE), str(REPO/"scripts/horizon_epoch170_checkpoint_suffix")]
from closed_successor import persist
from following_prepare import git, need, read, reference, save, seal
from physical170_price import century_reserve
import fifth143_launch as op

OLD_PROFILE = dict(path=str(op.FOURTH/"contract-v1/LAUNCH_PROFILE.json"),
                   sha256="081ef7610ed15e788b09e3c0b1c274f0c3207668df48b4d69d9210f9d1b2f052")
TERMINAL_HASH = "8KBaz3kPazQ7DtjFp9ppYQBLoGCST42KaMquSQN9FSnT"


def sealed_member(seal_pin, name):
    manifest = read(seal_pin)
    directory = Path(seal_pin["path"]).parent
    candidates = [m for m in manifest["members"] if m["name"] == name]
    need(manifest["destination"] == str(directory) and len(candidates)==1, "unknown member "+name)
    p = directory/name
    s=p.lstat()
    need(p.resolve(strict=True)==p and stat.S_ISREG(s.st_mode) and s.st_uid==0 and s.st_nlink==1
         and not s.st_mode & 0o222 and s.st_size==candidates[0]["bytes"], "unsealed "+str(p))
    pin=reference(p)
    need(pin["sha256"]==candidates[0]["sha256"],"changed "+str(p))
    return pin


def inputs():
    info=read(op.ACCEPTED)
    custody=read(info["private_native_custody"])
    prior=read(info["predecessor_acceptance"])
    closed=read(info["fourth_terminal"])
    terminal=read(info["terminal_generation_metadata"])
    snap=Path(info["local_file"]["path"])
    disk=snap.lstat()
    need(info["span"]==[op.FIRST,op.LAST] and info["positions"]==op.LAST-op.FIRST+1
         and closed["cgroups_drained"] and prior["reader_drained"]
         and prior["producer_invocation_id"]==closed["producer_invocation_id"]==op.PREVIOUS
         and closed["native_exit"]["INVOCATION_ID"]==op.PREVIOUS and prior["terminal"]==info["fourth_terminal"]
         and prior["terminal_slot"]==closed["terminal_slot"]==custody["slot"]==op.FIRST-1
         and prior["output_slot_start"]==61_801_663 and prior["output_slot_count"]==6824
         and prior["independent_validation"]==info["independent_validation"]
         and not prior["publication_authorized"] and not prior["resource_credit_bytes"],"different fourth checkpoint")
    need(info["terminal_generation_identity_only"]==int(terminal["generation"])==1_634_786_434_962_169
         and terminal["name"].endswith(f"/snapshot-{op.LAST}-{TERMINAL_HASH}.tar.zst")
         and custody["generation"]==1_634_786_654_834_209 and custody["bytes"]==disk.st_size==2_453_854_177
         and (disk.st_dev,disk.st_ino,disk.st_mtime_ns,disk.st_nlink,disk.st_uid,stat.S_IMODE(disk.st_mode))==
             (info["local_file"]["device"],info["local_file"]["inode"],info["local_file"]["mtime_ns"],1,1001,0o600)
         and snap.resolve(strict=True)==snap and custody["snapshot"]==reference(snap)
         and custody["snapshot"]["sha256"]==info["local_file"]["sha256"],"different fifth bootstrap or target")
    for pin in (info["genesis"],info["worker"],prior["segment_manifest"]):
        need(reference(pin["path"])==pin,"changed retained input")
    old=read(OLD_PROFILE)
    need(old["worker"]==info["worker"] and old["genesis"]==info["genesis"],"changed historical worker or genesis")
    tools=read(op.GATE_PROOF)
    gate=tools["hold"]
    guard=sealed_member(op.PHYSICAL,"guard")
    guard_test=read(sealed_member(op.PHYSICAL,"QA.json"))
    need(gate==reference(gate["path"]) and gate["sha256"]==op.GATE_SHA and guard["sha256"]==op.GUARD_SHA
         and not tools["producer_started"] and tools["cases"]["exact-fifth"]["accepted"]
         and not guard_test["production"] and guard_test["results"]["range"]["status"]==0
         and guard_test["guard"]["sha256"]==guard["sha256"]
         and json.loads(guard_test["results"]["range"]["output"])["unit"]==op.UNIT,
         "unverified fifth hold gate or physical guard")
    previous={}
    for name in ("launch_fourth_hourly143.py","capture_fourth_hourly143.py","fourth143_guard.py"):
        pin=sealed_member(op.OLD_OPERATOR,name)
        previous[name]=Path(pin["path"]).read_text()
    return info,prior,old,gate,guard,op.members(previous)


def inventory():
    latest=max(op.RT.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),key=lambda p:p.stat().st_mtime_ns)
    fleet=read(reference(latest))
    need(fleet["owner"]=="/root" and fleet["all_active_status_reports_authenticated_readback"],"incomplete host fleet")
    return century_reserve(fleet)


def preflight(folder):
    info,prior,old,gate,guard,files=inputs()
    budget=inventory()
    plan=dict(schema="jetstreamer-horizon-standalone-guard-plan-v1",unit=op.UNIT,invocation_id="a"*32,
              filesystem="/home/sol",minimum_free_bytes=budget["minimum"],archive_inventory=budget["inventory"],
              worker_root=str(op.RUN),maximum_worker_vmas=3_500_000,maximum_root_physical_bytes=60<<30,
              receipt_directory=str(op.BASE/"guard-receipts"))
    results={}
    cases={"range":plan,"borrowed-floor":dict(plan,minimum_free_bytes=budget["minimum"]+1),
           "different-root":dict(plan,worker_root=str(op.FOURTH)),"wrong-range-inventory":dict(plan,
               archive_inventory=dict(plan["archive_inventory"],sha256="f"*64))}
    for key,case in cases.items():
        path=folder/(key+".json")
        pin=save(path,case)
        result=subprocess.run([guard["path"],str(path),"--plan-sha256",pin["sha256"],"--self-sha256",guard["sha256"],
                               "--validate-plan-only"],capture_output=True,text=True,timeout=20)
        need((result.returncode==0)==(key=="range"),"unexpected native "+key+" result "+result.stderr)
        if key=="range":
            evidence=json.loads(result.stdout)
            need(evidence["validated"] and not evidence["protective_guard_proven"] and evidence["unit"]==op.UNIT
                 and evidence["plan_sha256"]==pin["sha256"],"different guard validation")
        results[key]=dict(plan=pin,exit=result.returncode,output=(result.stdout or result.stderr).strip())
    return dict(accepted=op.ACCEPTED,gate=gate,guard=guard,guard_qualification=op.PHYSICAL,
                reserve=budget,operator_members=sorted(files),native=results,producer_started=False)


def verify_parent(pin, compiler_root, unit_prefix, expected_inputs, revision=None):
    receipt=read(pin)
    p=Path(pin["path"]); folder=p.parent
    need(folder.parent==compiler_root and folder.name.startswith("attempt-") and p.name=="NATIVE_EXIT.json",
         "unexpected parent-build destination")
    start=read(receipt["bound"]); booking=read(start["booking"])
    end=receipt["native"]; before=start["native"]
    artifact=receipt["artifact"]; out=folder/"output"
    need(booking["inputs"]==expected_inputs and (revision is None or booking["revision"]==revision)
         and booking["unit"]==unit_prefix+folder.name.removeprefix("attempt-")+".service",
         "parent compiler used different inputs or invocation")
    need(receipt["outcome"]=="qualified" and end["Result"]=="success" and end["ExecMainCode"]=="1" and end["ExecMainStatus"]=="0"
         and end["Id"]==booking["unit"] and end["InvocationID"]==before["InvocationID"]==(out/"INVOCATION_ID").read_text().strip()
         and booking["revision"]==(out/"REVISION").read_text().strip()
         and start["pidfd_bound"] and artifact==reference(out/"jetstreamer-node"),"missing qualified parent")
    subprocess.run(["sha256sum","--quiet","--check","SHA256SUMS"],cwd=out,check=True)
    return artifact


def qualified_parent(pin):
    info=read(op.ACCEPTED)
    expected=dict(bootstrap=info["source_restore"],predecessor=info["predecessor_acceptance"],worker=info["worker"])
    return verify_parent(pin,op.BASE/"parent-build-v1","horizon-143-fifth-parent-",expected)


def seal_package(ordinal, route, prepared, parent_pin, node, *, previous_profile, previous_terminal, terminal_hash, sources):
    info,prior,old,gate,guard,files=prepared
    folder=route.BASE/(ordinal+"-static-source-v1")
    folder.mkdir(mode=0o700,exist_ok=True)
    rev=git(REPO,"rev-parse","HEAD").decode().strip()
    git(REPO,"merge-base","--is-ancestor",rev,"origin/account-updates")
    for path in sources:
        need(git(REPO,"show",rev+":"+str(path.relative_to(REPO)))==path.read_bytes(),"unpublished "+path.name)
    programs={}
    for name,body in files.items():
        path=folder/name
        persist(path,body.encode())
        programs[name]=(path,0o444)
    provenance=save(folder/"SOURCE.json",dict(source=rev,input=route.ACCEPTED,gate_qualification=route.GATE_PROOF,
                                              guard=route.PHYSICAL,predecessor_operator=route.OLD_OPERATOR,qualified_parent=parent_pin))
    programs["SOURCE.json"]=(Path(provenance["path"]),0o444)
    operator=seal(route.BASE/"operator-v1",programs,folder/"OPERATOR_PLAN.json")
    tools=seal(route.BASE/"tools-v1",{"hold-143":(Path(gate["path"]),0o555)},folder/"TOOLS_PLAN.json")
    gate=sealed_member(tools,"hold-143")
    node_seal=seal(route.BASE/"node-v1",{"jetstreamer-node":(Path(node["path"]),0o555),
                                    "BUILD_EXIT.json":(Path(parent_pin["path"]),0o444)},folder/"NODE_PLAN.json")
    node=sealed_member(node_seal,"jetstreamer-node")
    cdir=route.BASE/"contract-v1"
    prefix=dict(info["predecessor_acceptance"],path=str(cdir/"prefix.json"))
    custody=dict(info["private_native_custody"],path=str(cdir/"custody.json"))
    genesis=dict(info["genesis"],path=str(route.RUN/"ledger/genesis.tar.bz2"))
    binds={pin["path"]:str(route.ALIAS/name) for pin,name in ((gate,"hold-143"),(node,"jetstreamer-node"),(prefix,"prefix.json"),(custody,"custody.json"))}
    for path in (info["local_file"]["path"],genesis["path"],prior["archive"]["path"],prior["segment_manifest"]["path"],info["worker"]["path"]):
        binds[path]=path
    inherited=("producer_RAM_bytes","producer_RAM_high_bytes","guard_RAM_bytes","producer_cpu_quota_micros",
               "guard_cpu_quota_micros","guard_maximum_worker_vmas","guarded_HOME_bytes","separate_evidence_HOME_bytes","runtime_max_seconds")
    contract=dict({k:old[k] for k in inherited},schema=f"horizon-epoch143-{ordinal}-hourly-launch-profile-v1",unit=route.UNIT,
                  guard_timer=route.GUARD+".timer",private_run=str(route.RUN),bootstrap_slot=route.FIRST-1,start_slot=route.FIRST,last_slot=route.LAST,
                  terminal_generation=str(info["terminal_generation_identity_only"]),terminal_accounts_hash=terminal_hash,
                  predecessor_iid=route.PREVIOUS,predecessor_terminal=previous_terminal,prefix_acceptance=prefix,
                  prefix_acceptance_original=info["predecessor_acceptance"],prefix_manifest=prior["segment_manifest"],
                  qualified_parent=parent_pin,source_packet=route.ACCEPTED,read_only_bind_map=binds,deployment_source=previous_profile,
                  producer_env={k:v.replace(old["private_run"],str(route.RUN)) for k,v in old["producer_env"].items()},
                  guard_receipts=str(route.BASE/"guard-receipts"),gate=gate,guard=guard,guard_seal=route.PHYSICAL,tools_seal=tools,
                  node=node,node_seal=node_seal,worker=info["worker"],genesis=genesis,genesis_source=info["genesis"],
                  snapshot_custody=custody,canonical_bootstrap_custody=info["private_native_custody"],earlier_archive=prior["archive"],
                  prepared_output_file=str(route.RUN/f"epoch-143-through-{route.LAST}.jet"),operator=operator,
                  archive_publication_authorized=False,replay_dispatch_authorized=False,resource_credit_bytes=0)
    for path in [route.RUN,*(route.RUN/n for n in ("private","scratch","ledger"))]:
        if not path.exists():
            path.mkdir(mode=0o700); os.chown(path,1001,1003)
        st=path.lstat()
        need(path.resolve(strict=True)==path and stat.S_ISDIR(st.st_mode) and stat.S_IMODE(st.st_mode)==0o700
             and (st.st_uid,st.st_gid,st.st_dev)==(1001,1003,route.RUN.parent.stat().st_dev),"foreign private tree")
    persist(Path(genesis["path"]),Path(info["genesis"]["path"]).read_bytes())
    gs=Path(genesis["path"]).lstat()
    need(gs.st_uid==0 and gs.st_nlink==1 and stat.S_ISREG(gs.st_mode) and reference(genesis["path"])==genesis,"foreign genesis")
    if stat.S_IMODE(gs.st_mode)==0o400:os.chmod(genesis["path"],0o444)
    guard_dir=route.BASE/"guard-receipts";guard_dir.mkdir(mode=0o700,exist_ok=True)
    need(guard_dir.resolve(strict=True)==guard_dir and guard_dir.lstat().st_uid==0
         and stat.S_IMODE(guard_dir.lstat().st_mode)==0o700,"foreign guard directory")
    profile=save(folder/"LAUNCH_PROFILE.json",contract)
    cseal=seal(cdir,{"LAUNCH_PROFILE.json":(Path(profile["path"]),0o444),"prefix.json":(Path(info["predecessor_acceptance"]["path"]),0o444),
                     "custody.json":(Path(info["private_native_custody"]["path"]),0o444)},folder/"CONTRACT_PLAN.json")
    return save(route.BASE/(ordinal.upper()+"_STATIC.json"),dict(source=rev,contract=sealed_member(cseal,"LAUNCH_PROFILE.json"),contract_seal=cseal,
                operator=operator,gate=tools,guard=route.PHYSICAL,qualified_parent=parent_pin,inputs=route.ACCEPTED,producer_started=False))


def stage(parent_pin):
    prepared=inputs()
    return seal_package("fifth",op,prepared,parent_pin,qualified_parent(parent_pin),previous_profile=OLD_PROFILE,
                        previous_terminal=prepared[0]["fourth_terminal"],terminal_hash=TERMINAL_HASH,
                        sources=(Path(__file__).resolve(),Path(op.__file__)))


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__); modes=ap.add_subparsers(dest="mode",required=True)
    qa=modes.add_parser("preflight");qa.add_argument("folder",type=Path)
    deploy=modes.add_parser("stage");deploy.add_argument("parent");deploy.add_argument("sha256")
    args=ap.parse_args();os.umask(0o077)
    if args.mode=="preflight":
        args.folder.mkdir(mode=0o700,exist_ok=True);result=preflight(args.folder)
    else:
        result=stage(dict(path=args.parent,sha256=args.sha256))
    print(json.dumps(result,sort_keys=True))
