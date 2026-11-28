"""Seal the fourth interval's actual qualified inputs, operator, and read-only projection."""
import json
import os
from pathlib import Path
import stat
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "scripts/horizon_epoch170_checkpoint_suffix"))
import fourth143_operator as op
from closed_successor import persist
from following_prepare import git, need, read, reference, save, seal

BASE = op.BASE
THIRD = op.THIRD
PRIVATE = Path("/home/sol/.jetstreamer-private")
INPUT = PRIVATE / "epoch143-fourth-input-20261128-v1"
RUN = PRIVATE / BASE.name
ALIAS = Path("/run/horizon143-fourth-hourly-v1")
ACCEPTED = dict(path=str(INPUT / "FOURTH_VERIFIED_INPUTS.json"),
                sha256="331afe358e84779456a5bb459eb21195534c51fdd1fea7fa08f1ec422887195f")
PARENT = dict(path=str(BASE / "QUALIFIED_PARENT.json"),
              sha256="fd9165da7da4dbac5b95f90b8a70ca4266ea64fc545b70fb80a4b5ffdef2c5f6")
PRIOR = dict(path=str(THIRD / "contract-v2/LAUNCH_PROFILE.json"),
             sha256="3fa9a2627b30442c69cec0c7741bc4bc9a7b57a02dee33927eec2832418b0d0e")
IID = "41c5ecff798649b58ca2c8a2fdd9971e"
FINAL = 61_808_486


def repository():
    revision = git(REPO, "rev-parse", "HEAD").decode().strip()
    git(REPO, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    sources = [Path(__file__), Path(op.__file__)]
    for p in sources:
        need(git(REPO, "show", f"{revision}:{p.relative_to(REPO)}") == p.read_bytes(), "unpublished " + str(p))
    return revision, {str(p.relative_to(REPO)): reference(p)["sha256"] for p in sources}


def projected_contract(inputs, parent, tools, operator):
    prior = read(PRIOR)
    accepted = read(inputs["predecessor_acceptance"])
    custody = read(inputs["private_native_custody"])
    packet = read(inputs["turnover_plan"])
    declarations = packet["shared_genesis_and_worker"]
    snap = Path(inputs["local_file"]["path"])
    s = snap.lstat()
    output = BASE / "contract-v1"
    release = read(inputs["third_terminal"])
    need(inputs["span"] == [61_801_663, FINAL] and inputs["positions"] == 6824
         and accepted["producer_invocation_id"] == release["invocation_id"] == IID
         and accepted["terminal_slot"] == custody["slot"] == 61_801_662
         and accepted["terminal"] == inputs["third_terminal"] and accepted["reader_drained"]
         and all(row["ActiveState"] == "inactive" and not row["Job"] for row in release["drained"].values())
         and not accepted["resource_credit_bytes"] and not accepted["publication_authorized"]
         and parent["accepted_inputs"] == ACCEPTED and parent["replay_slots"] == inputs["span"]
         and packet["terminal_identity"]["generation"] == "1634786654834209"
         and custody["generation"] == 1634786655674283 and snap.resolve(strict=True) == snap
         and (s.st_ino,s.st_dev,s.st_size,s.st_nlink,s.st_uid,stat.S_IMODE(s.st_mode)) ==
         (inputs["local_file"]["inode"], inputs["local_file"]["device"], 2500844205, 1, 1001, 0o600)
         and custody["snapshot"] == dict(path=str(snap),sha256=inputs["local_file"]["sha256"]),
         "different fourth bootstrap, checkpoint, predecessor, or native build")
    need(prior["worker"] == declarations["worker"]["binding"] and prior["genesis"] == declarations["genesis"]["binding"]
         and parent["node"] == reference(BASE/"node-v1/jetstreamer-node"), "changed fourth runtime")
    for item in (prior["genesis"], prior["worker"], accepted["segment_manifest"]):
        need(reference(Path(item["path"])) == item, "changed retained input " + item["path"])
    env = {k: v.replace(prior["private_run"], str(RUN)) for k,v in prior["producer_env"].items()}
    node = parent["node"]
    gate = reference(BASE/"tools-v1/hold-143")
    guard = reference(BASE/"tools-v1/guard")
    prefix = dict(path=str(output/"prefix.json"),sha256=inputs["predecessor_acceptance"]["sha256"])
    projected_custody = dict(path=str(output/"custody.json"),sha256=inputs["private_native_custody"]["sha256"])
    genesis = dict(path=str(RUN/"ledger/genesis.tar.bz2"),sha256=prior["genesis"]["sha256"])
    bindings = {gate["path"]:str(ALIAS/"hold-143"), node["path"]:str(ALIAS/"jetstreamer-node"),
        prefix["path"]:str(ALIAS/"prefix.json"), projected_custody["path"]:str(ALIAS/"custody.json"),
        str(snap):str(snap), genesis["path"]:genesis["path"],
        accepted["archive"]["path"]:accepted["archive"]["path"], accepted["segment_manifest"]["path"]:accepted["segment_manifest"]["path"],
        prior["worker"]["path"]:prior["worker"]["path"]}
    names = ("producer_RAM_bytes","producer_RAM_high_bytes","guard_RAM_bytes","producer_cpu_quota_micros",
             "guard_cpu_quota_micros","guard_maximum_worker_vmas","guard_minimum_supported_floor_bytes",
             "guarded_HOME_bytes","separate_evidence_HOME_bytes","runtime_max_seconds")
    return dict({k:prior[k] for k in names}, schema="horizon-epoch143-fourth-hourly-launch-profile-v1",
        unit=packet["planned_worker_tree"]["unit"], guard_timer="horizon-guard-143-fourth-hourly-20261128-v1.timer",
        private_run=str(RUN),bootstrap_slot=61_801_662,start_slot=61_801_663,last_slot=FINAL,
        terminal_generation=packet["terminal_identity"]["generation"],terminal_accounts_hash="5qhGfL5MJfRH29J3S5qaKJQCtZ9gdTA3PouBy97gAWoM",
        predecessor_iid=IID,predecessor_terminal=inputs["third_terminal"],prefix_acceptance=prefix,
        prefix_acceptance_original=inputs["predecessor_acceptance"],prefix_manifest=accepted["segment_manifest"],
        qualified_parent=PARENT,source_packet=ACCEPTED,source_pair=inputs["source_pair"],read_only_bind_map=bindings,
        deployment_source=PRIOR,producer_env=env,guard_receipts=str(BASE/"guard-receipts"),
        gate=gate,guard=guard,tools_seal=tools,node=node,node_seal=parent["deployment"],worker=prior["worker"],
        genesis=genesis,genesis_source=prior["genesis"],snapshot_custody=projected_custody,
        canonical_bootstrap_custody=inputs["private_native_custody"],earlier_archive=accepted["archive"],
        prepared_output_file=packet["planned_worker_tree"]["output_archive"],operator=operator,
        geometry=reference(BASE/"tools-v1/fourth143-geometry"),archive_publication_authorized=False,
        replay_dispatch_authorized=False, resource_credit_bytes=0)


def install_run(contract):
    for d in [RUN, *(RUN/n for n in ("private","scratch","ledger"))]:
        if not d.exists():
            d.mkdir(mode=0o700)
            os.chown(d,1001,1003)
        st=d.lstat()
        need(d.resolve(strict=True)==d and stat.S_ISDIR(st.st_mode) and stat.S_IMODE(st.st_mode)==0o700 and
             (st.st_uid,st.st_gid,st.st_dev)==(1001,1003,PRIVATE.stat().st_dev),"foreign private tree "+str(d))
    genesis = Path(contract["genesis"]["path"])
    persist(genesis, Path(contract["genesis_source"]["path"]).read_bytes())
    gs = genesis.lstat()
    need(genesis.resolve(strict=True)==genesis and gs.st_uid==0 and gs.st_nlink==1 and
         stat.S_ISREG(gs.st_mode) and reference(genesis)==contract["genesis"], "foreign genesis")
    if stat.S_IMODE(gs.st_mode)==0o400:
        os.chmod(genesis,0o444)
    need(stat.S_IMODE(genesis.lstat().st_mode)==0o444,"genesis inaccessible")
    rec=BASE/"guard-receipts"
    rec.mkdir(mode=0o700,exist_ok=True)
    need(rec.resolve(strict=True)==rec and (rec.stat().st_uid,rec.stat().st_gid,stat.S_IMODE(rec.stat().st_mode))==(0,0,0o700),
         "unsafe fourth native guard directory")


def stage(verified):
    revision, sources=repository()
    stage=BASE/"fourth-static-staging-v1"
    stage.mkdir(mode=0o700,exist_ok=True)
    proof=read(verified)
    build=read(proof["result"])
    end=read(proof["terminal"])["end"]
    need(verified["path"]==str(Path(proof["result"]["path"]).parent/"VERIFIED.json") and
         end["ExecMainCode"]=="1" and end["ExecMainStatus"]=="0" and end["Result"]=="success"
         and end["InvocationID"]==build["iid"] and build["start"]==read(proof["terminal"])["start"]
         and build["booking"]==read(build["start"])["booking"] and not build["production_invocation"],"changed native tool proof")
    for name,kind in (("hold-143","hold-143"),("guard","guard"),("fourth143-geometry","fourth143-geometry")):
        need(reference(Path(build["outputs"][kind]["path"]))==build["outputs"][kind],"changed compiled "+name)
    files={n:(Path(build["outputs"][n]["path"]),0o555) for n in ("hold-143","guard","fourth143-geometry")}
    files["NATIVE_BUILD.json"]=(Path(proof["result"]["path"]),0o444)
    tools=seal(BASE/"tools-v1",files,stage/"TOOLS_PLAN.json")
    old=THIRD/"guard-retry-v2/operator-v1"
    old_seal=dict(path=str(old/"deployment-seal-receipt.json"),sha256=op.SEAL)
    old_hashes={m["name"]:m["sha256"] for m in read(old_seal)["members"]}
    files={}
    items=[]
    for name,digest in (("launch_third_hourly143.py",op.LAUNCH),("capture_third_hourly143.py",op.CAPTURE),("third143_guard.py",op.GUARD_READER)):
        need(old_hashes[name]==reference(old/name)["sha256"]==digest,"changed accepted operator member")
        items.append((old/name).read_text())
    for name,body in op.derive(*items,build["outputs"]["guard"]["sha256"]).items():
        path=stage/name
        persist(path,body.encode())
        files[name]=(path,0o444)
    provenance=save(stage/"SOURCE.json",dict(revision=revision,sources=sources,predecessor_operator=old_seal,checked_native=verified,
                                            qualified_parent=PARENT,source_inputs=ACCEPTED))
    files["SOURCE.json"]=(Path(provenance["path"]),0o444)
    operator=seal(BASE/"operator-v1",files,stage/"OPERATOR_PLAN.json")
    inputs=read(ACCEPTED)
    contract=projected_contract(inputs,read(PARENT),tools,operator)
    install_run(contract)
    raw=save(stage/"LAUNCH_PROFILE.json",contract)
    content={"LAUNCH_PROFILE.json":(Path(raw["path"]),0o444),"prefix.json":(Path(inputs["predecessor_acceptance"]["path"]),0o444),
             "custody.json":(Path(inputs["private_native_custody"]["path"]),0o444)}
    cseal=seal(BASE/"contract-v1",content,stage/"CONTRACT_PLAN.json")
    return save(BASE/"FOURTH_STATIC.json",dict(schema="horizon-143-fourth-hourly-static-v1",revision=revision,contract=reference(BASE/"contract-v1/LAUNCH_PROFILE.json"),
            contract_seal=cseal,tools=tools,operator=operator,native_build=verified,qualified_parent=PARENT,verified_inputs=ACCEPTED,
            population_updated=False,production_launched=False))


if __name__=="__main__":
    need(os.geteuid()==0 and __debug__ and len(sys.argv)==3,"supply the native-build receipt path and SHA-256")
    print(json.dumps(stage(dict(path=sys.argv[1],sha256=sys.argv[2]))))
