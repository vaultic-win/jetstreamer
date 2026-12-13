"""Prepare and then install only idle, release-bound E229 V5 verification handlers.

The producer alone arms the guarded terminal's OnSuccess. This operator does
not start any owner or admit verification. Strict overlap is a separate step.
"""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess


if not __debug__:
    raise RuntimeError("Assertions required")

OPERATOR_SOURCE=Path(__file__).resolve().parent
HERE=OPERATOR_SOURCE.with_name("epoch229_99001853_postincident_enrollment_v5")
REPLACEMENT_AUDIT=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/229-99001853-joint-controls-after227-dec13-v5b')
D=runpy.run_path(str(HERE/"prepare_runtime.py"))
A,V,C,I,S,P,U,TREE,SHA=(D[k] for k in ("A","V","C","I","S","P","U","TREE","SHA"))
X=runpy.run_path(str(OPERATOR_SOURCE/"placement.py"))
G=runpy.run_path(str(HERE/"materialize_gate.py"))
Q=G["Q"]
VERIFY=A["VERIFY"]
DISPATCH,COLLECT=A["DISPATCH"],A["COLLECT"]
HANDLERS=(DISPATCH,COLLECT)
RELEASE=S/"release.json"
POLICY=S/"control-source-policy.json"
INSTALL=S/"verification-installation.json"
PREPARED="foundation-epoch229-99001853-postincident-prepared-verification-v5"
INTENT="foundation-epoch229-99001853-postincident-install-intent-v5"
QUALIFIED=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/229-99001853-joint-controls-after227-dec13-v5/qualified-controls.json')
PEER227=HERE.with_name("epoch227_98265248_after256_owner_v1")
LEGACY227=HERE.with_name("epoch227_98265248_after256_peers_v1")
PEER231=HERE.with_name("epoch231_99958116_production_dec13")
STABLE=("verify-private.py","verification-release.json","dispatch-scope.json",
        "source_gate.py","source_cache.py",*V["PROJECTORS"],*HANDLERS)
assert len(STABLE)==len(set(STABLE))==10
assert X["QUALIFIED"]==QUALIFIED==Q["ENTRY"]/"qualified-controls.json" and V["ACTOR_SOURCE"]==Q["NAME229"]
assert V["DISPATCH"]==DISPATCH and V["COLLECTION"]==COLLECT and V["UNIT"]==A["VERIFIER"]
assert V["PRODUCER"]==A["UNIT"] and S==V["RUNTIME"] and VERIFY==V["STATE"]


def render(digest):
    C["exact"](digest)
    # Root runs these two administrative handlers. The verifier worker
    # separately gets its own reduced capabilities and read-only data view.
    protected=" ".join(str(VERIFY/n) for n in (*STABLE,"deployment-seal-receipt.json","SHA256SUMS"))
    common=f"""[Service]
Type=exec
AllowedCPUs=7
CPUAffinity=7
MemoryMax=1G
MemorySwapMax=0
TasksMax=64
RuntimeMaxSec=180
PrivateNetwork=yes
NoNewPrivileges=yes
UMask=0077
KillMode=control-group
Restart=no
ReadOnlyPaths={protected}
"""
    return {
        DISPATCH:(f'[Unit]\nDescription=Admit independent epoch 229 PoH after V5 terminal closure\nAfter={V["WATCHER"]}\n'+common+
                  f"ExecStart=/usr/bin/python3 -IB {VERIFY}/verify-private.py dispatch {digest}\n").encode(),
        COLLECT:("[Unit]\nDescription=Collect independent epoch 229 V5 PoH after verifier closure\n"+common+
                 f"ExecStart=/usr/bin/python3 -IB {VERIFY}/verify-private.py collect\n").encode(),
    }


def source_files(get):
    entries={"verify-private.py":HERE/"verify_private.py","source_gate.py":HERE/"source_gate.py",
             "source_cache.py":PEER231/"source_cache.py"}
    entries.update({key:(PEER227 if key=="account_controller.py" else LEGACY227)/key for key in V["PROJECTORS"]})
    files={n:get(path) for n,path in entries.items()}
    assert {n:SHA(files[n]) for n in V["PROJECTORS"]}==V["PROJECTORS"]
    assert str(entries["verify-private.py"].relative_to(TREE))==V["ACTOR_SOURCE"]
    return files


def material(revision,qualified,scope,gate_result,files,members,runtime_seal,reader,policy,selected_operator):
    """Turn validated control bindings into mutually pinned, acyclic release bytes."""
    exact=X["exact"]
    ref,encoded=A["reference"],A["encoded"]
    exact(qualified,QUALIFIED)
    private=gate_result["contract"]["private"]
    contract=gate_result["contract"]
    assert private==C["exact"](private,40) and C["exact"](revision,40)
    assert scope["contract"]==ref(REPLACEMENT_AUDIT/"contract.json",Q["encode"](contract))
    assert contract["profile229"]==A["PROFILE"]==members["profile.json"]
    assert contract["preflight229"]==A["PREFLIGHT"]==members["preflight.json"]
    assert contract["parent229"]==A["PARENT"]
    assert files["source_gate.py"]==G["render"](scope["contract"],contract)
    assert set(files)==set(STABLE)-{"verification-release.json","dispatch-scope.json",*HANDLERS}
    assert {n:SHA(files[n]) for n in V["PROJECTORS"]}==V["PROJECTORS"]
    assert scope["source_policy"]==contract["source_policy"]==ref(REPLACEMENT_AUDIT/"source-policy.json",policy)
    manifest=json.loads(policy)
    assert manifest["private"]==private and manifest["schema"]==Q["POLICY"]
    assert manifest["compiled_unique"]==Q["UNIQUE"] and len(manifest["published"])==Q["PUBLISHED"]
    builds=gate_result["builds"]
    actor=ref(VERIFY/"verify-private.py",files["verify-private.py"])
    for name in ("native","fleet"):
        assert builds[name]["source_hashes"][V["ACTOR_SOURCE"]]==actor["sha256"]
    assert V["ACTOR_SOURCE"] not in builds["collector"]["source_hashes"]
    images={k:builds[k]["artifact"] for k in ("native","collector","fleet")}
    assert gate_result["release"]["roster"]==images["native"]
    assert gate_result["release"]["build"]==scope["native"]
    assert all(builds[k]["source_revision"]==private for k in images)
    receipts=dict(roster=scope["native"],collector=scope["collector"],fleet=scope["fleet"])
    base=dict(boot_id=C["BOOT"],source_revision=private,operator_revision=revision,qualified_controls=qualified,
        native_release=scope["roster_release"],native_builds=receipts,source_policy=ref(POLICY,policy),
        roster=images["native"],fleet=images["fleet"],admission_issued=False,publication_authorized=False)
    section=dict(launcher=members["launch.py"],actor=members["actor.py"],profile=A["PROFILE"],
                 preflight=A["PREFLIGHT"],collector=images["collector"])
    released=dict(base,schema=A["RELEASE_SCHEMA"],runtime_seal=runtime_seal,contract=scope["contract"],
        compiler_controls=contract["compiler_controls"],retained229_99001853_v5=section,
        gate=ref(VERIFY/"source_gate.py",files["source_gate.py"]),source_cache=ref(VERIFY/"source_cache.py",files["source_cache.py"]),
        peer227=members["peer227.py"],peer231=members["peer231.py"])
    released["startup_operator"]=operator_authority(selected_operator,revision)
    payload=encoded(released)
    release=ref(RELEASE,payload)
    verification=dict(base,schema="foundation-epoch229-retained-99001853-verification-release-v5",producer_release=release,
                      actor=actor,collector=images["collector"])
    handback=encoded(verification)
    vref=ref(VERIFY/"verification-release.json",handback)
    dispatch=dict(schema="foundation-epoch229-99001853-private-verification-scope-v5",
        projectors=V["PROJECTORS"],actor=actor,actor_source=V["ACTOR_SOURCE"],actor_revision=revision,
        producer=A["UNIT"],reader=reader,guarded_replay_profile=A["PROFILE"],roster_release=vref,
        verification_roster=receipts["roster"],verifier_cpus=[0,1],handback_unit=DISPATCH,
        collection_unit=COLLECT,publication_authorized=False)
    body=encoded(dispatch)
    sref=ref(VERIFY/"dispatch-scope.json",body)
    static=dict(files,**{"verification-release.json":handback,"dispatch-scope.json":body},**render(sref["sha256"]))
    assert set(static)==set(STABLE)
    record=dict(schema=PREPARED,revision=revision,private=private,qualified=qualified,release=release,startup_operator=released["startup_operator"],
        runtime_seal=runtime_seal,actor=actor,source_policy=base["source_policy"],verification_release=vref,scope=sref,
        members={n:ref(VERIFY/n,raw) for n,raw in static.items()},admission_issued=False,publication_authorized=False)
    return static,{RELEASE:payload,POLICY:policy},record


def checked(revision,qualified):
    get=lambda path:D["source"](path,revision)
    D["checked_revision"](revision)
    for member in ("prepare_verification.py","render.py","binding.py","startup.py","strict_prefix.py","placement.py","scope.json"):
        get(OPERATOR_SOURCE/member)
    selected_operator=operator_proof()
    for member,reference in selected_operator["members"].items():
        assert SHA(get(OPERATOR_SOURCE/member))==reference["sha256"]
    assert C["BOOT"]==Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    for path in ("prepare_verification.py","prepare_runtime.py","materialize_gate.py","joint_qualification.py","preflight.py"):
        get(HERE/path)
    runtime=I["ref"](S/"deployment-seal-receipt.json")
    members=A["sealed_members"](S,runtime)
    assert members=={n:A["reference"](S/n,raw) for n,raw in D["runtime_members"](get).items()}
    assert P["profiles"]()==(I["read"](A["PROFILE"]),I["read"](A["PREFLIGHT"]))
    files=source_files(get)
    doc=I["read"](X["exact"](qualified,QUALIFIED))
    x=doc["scope_bindings"]
    assert doc["schema"]==Q["SCHEMA"]
    assert files["source_gate.py"]==G["render"](x["contract"],I["read"](x["contract"]))
    gate=runpy.run_path(str(HERE/"source_gate.py"))
    cache=runpy.run_path(str(PEER231/"source_cache.py"))
    tip=cache["tip"]()
    assert tip==D["git"]("rev-parse","origin/account-updates").decode().strip()
    read=I["read"]
    fast=cache["batched"](cache["corpus"](x,read,tip))
    proof=gate["qualified"](qualified,read,fast,tip)
    assert proof["proof"]["checked_tip"]==tip and proof["proof"]["private"]==doc["private"]
    assert proof["contract"]["restored"]==doc["restored"]
    X["compiler_drains"](I,x,proof["builds"],C["BOOT"])
    for role,build in proof["builds"].items():
        artifact=build["artifact"]
        assert I["ref"](artifact["path"])==artifact
        assert artifact==read(x[role])["artifact"] and build["tests_passed"]
    reader_build=read(dict(path=str(V["READER_BUILD"]),sha256=V["BUILD_SHA"]))
    reader=reader_build["artifacts"]["verify_archive"]
    assert I["ref"](reader["path"])==reader
    assert reader["sha256"]=="123872884e702f43e6f756842aa84e6fdb47547e53fb5f4d56697c877338242a"
    policy=Path(x["source_policy"]["path"]).read_bytes()
    static,nonsealed,record=material(revision,qualified,x,proof,files,members,runtime,reader,policy,selected_operator)
    assert cache["tip"]()==tip and doc==read(qualified)
    return static,nonsealed,record,tip


def absent():
    A["vacant"](C,I)
    I["absent_units"](list(HANDLERS))
    assert not os.path.lexists(INSTALL)
    for unit in HANDLERS:
        assert not os.path.lexists(U/unit)
        assert not os.path.lexists(U/(unit+".d"))
    for key in ("launch.json","completion.json","admission.json","verified-drain.json"):
        assert not os.path.lexists(VERIFY/key)


def prepare(stage,revision,digest):
    qualified=dict(path=str(QUALIFIED),sha256=C["exact"](digest))
    files,artifacts,record,tip=checked(revision,qualified)
    absent()
    assert all(not os.path.lexists(k) for k in artifacts)
    result=D["plan"](stage,VERIFY,files)
    prep=dict(record,plan=result["plan"],checked_tip=tip)
    return dict(prepared=I["save"](stage/"prepared.json",prep,0o400,0),**result,
                production_admitted=False,publication_authorized=False)


def prior_data(path,digest):
    assert path.is_absolute() and path.resolve(strict=True)==path
    ref=dict(path=str(path),sha256=C["exact"](digest))
    return ref,json.loads(A["exact_file"](path,ref,0o400))


def installed_material(files,record):
    seal=I["ref"](VERIFY/"deployment-seal-receipt.json")
    actual=A["sealed_members"](VERIFY,seal)
    assert actual==record["members"]=={k:A["reference"](VERIFY/k,v) for k,v in files.items()}
    assert {p.name for p in VERIFY.iterdir()}==set(STABLE)|{"deployment-seal-receipt.json","SHA256SUMS"}
    return seal


def sync_units():
    fd=os.open(U,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)


def install(stage,digest):
    prepared,doc=prior_data(stage/"prepared.json",digest)
    assert doc["schema"]==PREPARED and doc["qualified"]["path"]==str(QUALIFIED)
    files,artifacts,record,tip=checked(doc["revision"],doc["qualified"])
    assert doc==dict(record,plan=doc["plan"],checked_tip=doc["checked_tip"])
    D["git"]("merge-base","--is-ancestor",doc["checked_tip"],tip)
    plan=I["read"](X["exact"](doc["plan"],stage/"deployment-plan.json"))
    assert plan==dict(schema="jetstreamer-sealed-deployment-plan-v1",destination=str(VERIFY),
        members=[dict(name=n,source=str(stage/n),sha256=SHA(v),mode=0o444) for n,v in sorted(files.items())])
    seal=installed_material(files,record)
    for k,body in files.items():
        assert A["exact_file"](stage/k,A["reference"](stage/k,body),0o400)==body
    subprocess.run(["systemd-analyze","verify",*(str(VERIFY/unit) for unit in HANDLERS)],
        env=dict(os.environ,SYSTEMD_UNIT_PATH=f"{VERIFY}:/run/systemd/system:/usr/lib/systemd/system"),check=True,timeout=30)
    ops=A["common"]()
    with ops["cycle_lock"]():
        absent()
        assert all(not os.path.lexists(k) for k in artifacts)
        assert installed_material(files,record)==seal
        assert I["read"](prepared)==doc and I["ref"](S/"deployment-seal-receipt.json")==record["runtime_seal"]
        assert D["git"]("rev-parse","origin/account-updates").decode().strip()==tip
        intent=I["save"](stage/"install-intent.json",dict(schema=INTENT,prepared=prepared,seal=seal,
            units={name:record["members"][name] for name in HANDLERS},admission_issued=False,
            publication_authorized=False),0o400,0)
        for dest in (POLICY,RELEASE):
            expected=record["release" if dest==RELEASE else "source_policy"]
            assert I["save"](dest,artifacts[dest],0o400,0)==expected
        # The source-only collector check can now bind the exact release. No
        # replay or verifier is started here. No existing handler is displaced.
        actor=runpy.run_path(str(VERIFY/"verify-private.py"))
        verify=actor["verification_release"](preflight=True)
        assert verify["producer_release"]==record["release"]
        assert actor["verification_roster"](verify,record["actor"])==verify["roster"]
        comparison=actor["plan"](preflight=True)
        assert comparison["tip"]==tip and comparison["reader"]==I["read"](record["scope"])["reader"]
        assert comparison["compiled_paths"]>0
        absent()
        links={}
        for unit in HANDLERS:
            target=VERIFY/unit
            os.symlink(target,U/unit)
            info=(U/unit).lstat()
            assert stat.S_ISLNK(info.st_mode) and info.st_uid==info.st_gid==0 and info.st_nlink==1
            links[unit]=dict(inode=info.st_ino,device=info.st_dev,target=str(target))
        sync_units()
        I["run"]("systemctl","daemon-reload",timeout=45)
        units={unit:record["members"][unit] for unit in HANDLERS}
        managers={unit:A["installed_unit"](I,unit,record["scope"],units[unit]) for unit in HANDLERS}
        assert installed_material(files,record)==seal
        assert A["vacant"](C,I) is None
        assert D["git"]("rev-parse","origin/account-updates").decode().strip()==tip
        final=dict(schema="foundation-229-v5-private-verification-installation",unit_files=units,
            links=links,managers=managers,prepared=prepared,intent=intent,verification_seal=seal,actor=record["actor"],
            qualified_controls=doc["qualified"],release=record["release"],verification_release=record["verification_release"],
            scope=record["scope"],checked_tip=tip,source_check=comparison,strict_automatic=False,
            producer_installed=False,admission_issued=False,publication_authorized=False)
        result=I["save"](INSTALL,final,0o400,0)
        assert A["unit_installation"](I,result)==final
        return dict(release=record["release"],verification_installation=result,profile=A["PROFILE"],
                    verifier_started=False,producer_started=False,admission_issued=False,publication_authorized=False)


def main():
    assert os.geteuid()==0 and D["sys_flags"]()
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest="op",required=True)
    p=subs.add_parser("prepare")
    p.add_argument("--revision",required=True)
    p.add_argument("--qualified-sha",required=True)
    for cli in [p,subs.add_parser("install")]:
        cli.add_argument("--stage",type=Path,required=True)
        cli.add_argument("--operator-seal-sha",required=True)
        if cli is not p:cli.add_argument("--prepared-sha",required=True)
    args=parser.parse_args()
    global _OPERATOR_SEAL_SHA
    _OPERATOR_SEAL_SHA=args.operator_seal_sha
    if args.op=="prepare":result=prepare(args.stage,args.revision,args.qualified_sha)
    else:result=install(args.stage,args.prepared_sha)
    print(json.dumps(result,sort_keys=True))



_OPERATOR_SEAL_SHA=None
_OPERATOR_PATH=Path('/var/lib/jetstreamer/horizon229-99001853-operator-after227-dec13-v5b')

def operator_proof():
    assert _OPERATOR_SEAL_SHA is not None
    binding=runpy.run_path(str(_OPERATOR_PATH/'binding.py'))
    return binding['check'](_OPERATOR_SEAL_SHA,_OPERATOR_PATH/'startup.py')

def operator_authority(proof,revision):
    binding=runpy.run_path(str(_OPERATOR_PATH/'binding.py'))
    assert binding['check'](_OPERATOR_SEAL_SHA,_OPERATOR_PATH/'startup.py')==proof
    return binding['authority'](proof,revision)


if __name__=="__main__":main()
