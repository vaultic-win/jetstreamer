"""Prepare sealed handoff assets after the controller has declared the exact merged release."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess

RUNTIME=Path("/var/lib/jetstreamer/horizon264-114156709-retained-disk-v1")
STATE=Path("/var/lib/jetstreamer/horizon264-114156709-retained-private-verification-v1")
REPO="/home/ubuntu/workspace/jetstreamer"
SOURCE="scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/verify_private.py"
DISPATCH="foundation-264-114156709-retained-verification-dispatch-v1.service"
COLLECT="foundation-264-114156709-retained-verification-collect-v1.service"

GATE=Path("/var/lib/jetstreamer/horizon264-114156709-membership-incident-recovery-dec13-v2/source_gate.py")
GATE_SHA="6c452b91145e51d1b12bf001a9d5df9638ff26d53521f3be4d1208befbd4ada6"
ACTOR_SOURCE_ALIAS=SOURCE[:-3]+"_membership_v4.py"
GATE_SOURCE="scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_membership_v2/source_gate.py"
ACTOR_SHA="4e1baa7c910abebea31a758caa90d1d82ce62089edc88218aceeb254fcabe2dd"

def render(scope_sha):
    if not re.fullmatch(r"[0-9a-f]{64}",scope_sha):
        raise ValueError("invalid verifier admission scope digest")
    common="""[Service]
Type=exec
AllowedCPUs=35
CPUAffinity=35
MemoryMax=1G
MemorySwapMax=0
TasksMax=64
RuntimeMaxSec=180
PrivateNetwork=yes
NoNewPrivileges=yes
UMask=0077
KillMode=control-group
Restart=no
"""
    return {
        DISPATCH: "[Unit]\nDescription=Admit independent private epoch 264 verification after its retained terminal drains\n"+common+
                  f"ExecStart=/usr/bin/python3 -IB {STATE}/verify-private.py dispatch {scope_sha}\n",
        COLLECT: "[Unit]\nDescription=Collect the private epoch 264 independent PoH result after verifier drain\n"+common+
                 f"ExecStart=/usr/bin/python3 -IB {STATE}/verify-private.py collect\n",
    }


def git(*args):
    return subprocess.check_output(["git","-c","safe.directory="+REPO,"-C",REPO,*args],timeout=30)
def create(path,data,mode):
    if not path.exists():
        with path.open("xb") as f:
            os.fchmod(f.fileno(),mode);f.write(data);f.flush();os.fsync(f.fileno())
    st=path.lstat()
    assert path.resolve()==path and st.st_uid==0 and stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==mode and path.read_bytes()==data

def encoded(body):
    return (json.dumps(body, sort_keys=True, indent=2)+"\n").encode()

def prepare_scope(v, h, release_sha, revision, actor_ref):
    release_ref={"path":str(RUNTIME/f"dispatch-release-{release_sha}.json"),"sha256":release_sha}
    release=h["bound"](release_ref)
    assert release["schema"]=="foundation-epoch264-114156709-retained-dispatch-release-v1"
    v["verification_roster"](release,actor_ref)
    plan=v["plan"](release=release)
    return dict(schema="foundation-epoch264-114156709-private-verification-scope-v1",
        actor=actor_ref,actor_source=ACTOR_SOURCE_ALIAS,actor_revision=revision,producer=v["PRODUCER"],reader=plan["reader"],
        guarded_replay_profile=h["reference"](RUNTIME/"profile.json"),roster_release=release_ref,
        verification_roster=release["native_builds"]["roster"],verifier_cpus=[28,29],
        handback_unit=v["DISPATCH"],collection_unit=v["COLLECTION"],phases={"full_poh":{"positions":28173,"blocks":26800,"skips":1373},"strict_overlap":{"positions":20740,"blocks":19700,"skips":1040}},memory_bytes=16<<30,runtime_seconds=11100,publication_authorized=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("release_sha");p.add_argument("actor_revision")
    modes=p.add_mutually_exclusive_group(required=True)
    modes.add_argument("--stage",type=Path,help="Write inert source files and a Rust deployment plan only")
    modes.add_argument("--install", action="store_true",help="Install the already Rust-sealed package")
    a=p.parse_args()
    assert not os.geteuid() and re.fullmatch("[0-9a-f]{64}",a.release_sha) and re.fullmatch("[0-9a-f]{40}",a.actor_revision)
    tip=git("rev-parse","origin/account-updates").decode().strip();git("merge-base","--is-ancestor",a.actor_revision,tip)
    actor_data=git("show",f"{a.actor_revision}:{ACTOR_SOURCE_ALIAS}")
    assert git("show",f"{tip}:{ACTOR_SOURCE_ALIAS}")==actor_data
    assert hashlib.sha256(actor_data).hexdigest()==ACTOR_SHA
    gate_data=GATE.read_bytes()
    assert hashlib.sha256(gate_data).hexdigest()==GATE_SHA
    assert git("show",f"{a.actor_revision}:{GATE_SOURCE}")==git("show",f"{tip}:{GATE_SOURCE}")==gate_data
    actor=STATE/"verify-private.py"
    actor_ref={"path":str(actor),"sha256":hashlib.sha256(actor_data).hexdigest()}
    if a.stage:
        stage=a.stage
        assert stage.is_absolute() and stage.resolve()==stage and not stage.exists()
        stage.mkdir(mode=0o700)
        create(stage/"verify-private.py",actor_data,0o400)
        create(stage/"source_gate.py",gate_data,0o400)
        v=runpy.run_path(str(stage/"verify-private.py"))
    else:
        info=STATE.lstat()
        assert STATE.resolve()==STATE and stat.S_ISDIR(info.st_mode) and info.st_uid==0 and not info.st_mode&0o022
        seal=STATE/"deployment-seal-receipt.json"
        assert seal.is_file() and seal.stat().st_uid==0 and not seal.stat().st_mode&0o222
        assert actor.read_bytes()==actor_data and actor.stat().st_uid==0 and stat.S_IMODE(actor.stat().st_mode)==0o400
        assert (STATE/"source_gate.py").read_bytes()==gate_data and (STATE/"source_gate.py").stat().st_uid==0 and stat.S_IMODE((STATE/"source_gate.py").stat().st_mode)==0o400
        v=runpy.run_path(str(actor))
    h=v["helper"]()
    scope=prepare_scope(v,h,a.release_sha,a.actor_revision,actor_ref)
    scope_data=encoded(scope)
    receipt={"path":str(STATE/"dispatch-scope.json"),"sha256":hashlib.sha256(scope_data).hexdigest()}
    rendered=render(receipt["sha256"])
    if a.stage:
        create(stage/"dispatch-scope.json",scope_data,0o400)
        for name,body in rendered.items():create(stage/name,body.encode(),0o444)
        rows=[("verify-private.py",0o400),("source_gate.py",0o400),("dispatch-scope.json",0o400)]+[(name,0o444) for name in rendered]
        deployment=dict(schema="jetstreamer-sealed-deployment-plan-v1",destination=str(STATE),members=[dict(name=name,source=str(stage/name),sha256=hashlib.sha256((stage/name).read_bytes()).hexdigest(),mode=mode) for name,mode in rows])
        create(stage/"deployment-plan.json",encoded(deployment),0o400)
        subprocess.run(["systemd-analyze","verify",*(str(stage/k) for k in rendered)],env=dict(os.environ,SYSTEMD_UNIT_PATH=f"{stage}:/usr/lib/systemd/system"),check=True,timeout=30)
        print(json.dumps(dict(scope=receipt,plan=h["reference"](stage/"deployment-plan.json"),units_installed=False,canonical_state_created=False)))
        return
    # Installation consumes the exact Rust-sealed bytes; it never manufactures a package.
    assert (STATE/"dispatch-scope.json").read_bytes()==scope_data
    assert h["reference"](STATE/"dispatch-scope.json")==receipt
    for name,body in rendered.items():
        target=STATE/name
        assert target.read_bytes()==body.encode() and target.stat().st_uid==0 and stat.S_IMODE(target.stat().st_mode)==0o444
    files = {name:h["reference"](STATE/name) for name in rendered}
    system = Path("/run/systemd/system")
    with h["cycle_lock"]():
        assert not (RUNTIME/"cadence-registration.json").exists() and not (STATE/"admission.json").exists()
        assert h["props"](v["PRODUCER"],"ActiveState,Job,MainPID") == {"ActiveState":"inactive","Job":"","MainPID":"0"}
        for name in rendered:
            props=h["props"](name,"ActiveState,Job,FragmentPath")
            assert props["ActiveState"]=="inactive" and not props["Job"]
            if props["FragmentPath"]:
                assert Path(props["FragmentPath"]).resolve()==STATE/name
            target=system/name
            if not target.is_symlink():
                target.symlink_to(STATE/name)
            assert target.resolve()==STATE/name
        # Newly linked units normally load on demand. Reload only if PID 1 retained
        # a prior not-found/foreign fragment cache, while all new units remain idle.
        loaded=[h["props"](name,"LoadState,FragmentPath") for name in rendered]
        if any(row["LoadState"]!="loaded" or row["FragmentPath"]!=str(STATE/name) for name,row in zip(rendered,loaded)):
            subprocess.run(["systemctl","daemon-reload"],check=True,timeout=60)
        for name in rendered:
            props=h["props"](name,"LoadState,FragmentPath,ExecStart,AllowedCPUs,MemoryMax,MemorySwapMax,ActiveState,Job")
            assert props["LoadState"]=="loaded" and Path(props["FragmentPath"]).resolve()==STATE/name
            assert str(actor) in props["ExecStart"] and props["AllowedCPUs"]=="35"
            assert props["MemoryMax"]==str(1<<30) and props["MemorySwapMax"]=="0"
            assert props["ActiveState"]=="inactive" and not props["Job"]
        assert receipt["sha256"] in h["props"](DISPATCH,"ExecStart")["ExecStart"]
        installed=h["publish"](STATE/"installation.json",dict(scope=receipt,actor=h["reference"](actor),units=files,
            source_revision=a.actor_revision,admission_issued=False,publication_authorized=False))
    print(json.dumps(dict(installation=installed,scope=receipt,units=files),sort_keys=True))
if __name__=="__main__":main()
