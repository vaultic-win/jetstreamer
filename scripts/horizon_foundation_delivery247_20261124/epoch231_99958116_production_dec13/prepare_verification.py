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

RUNTIME=Path("/var/lib/jetstreamer/horizon231-99958116-retained-runtime-dec13-v2")
STATE=Path("/var/lib/jetstreamer/horizon231-99958116-retained-private-verification-dec13-v2")
REPO="/home/ubuntu/workspace/jetstreamer"
SOURCE="scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_enrollment_dec13/verify_private_after231_retained229_v5_dec13.py"
DISPATCH="foundation-231-99958116-retained-verification-dispatch-dec13-v2.service"
COLLECT="foundation-231-99958116-retained-verification-collect-dec13-v2.service"

PROJECTOR_PACKAGE="scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_after256_owner_v1/"
LEGACY_PROJECTORS="scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_after256_peers_v1/"

def render(scope_sha):
    if not re.fullmatch(r"[0-9a-f]{64}",scope_sha):
        raise ValueError("invalid verifier admission scope digest")
    common="""[Service]
Type=exec
AllowedCPUs=27
CPUAffinity=27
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
        DISPATCH: "[Unit]\nDescription=Admit independent private epoch 231 verification after its retained terminal drains\n"+common+
                  f"ExecStart=/usr/bin/python3 -IB {STATE}/verify-private.py dispatch {scope_sha}\n",
        COLLECT: "[Unit]\nDescription=Collect the private epoch 231 independent PoH result after verifier drain\n"+common+
                 f"ExecStart=/usr/bin/python3 -IB {STATE}/verify-private.py collect\n",
    }


def git(*args):
    return subprocess.check_output(["git","--no-replace-objects","-c","safe.directory="+REPO,"-C",REPO,*args],timeout=30)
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
    assert release["schema"]=="foundation-231-99958116-retained-dispatch-release-retry-v3"
    v["verification_roster"](release,actor_ref)
    plan=v["plan"](release=release)
    return dict(schema="foundation-epoch231-99958116-private-verification-scope-retry-v3",
        projectors=v["PROJECTORS"],actor=actor_ref,actor_source=SOURCE,actor_revision=revision,producer=v["PRODUCER"],reader=plan["reader"],
        guarded_replay_profile=h["reference"](RUNTIME/"profile.json"),roster_release=release_ref,
        verification_roster=release["native_builds"]["roster"],verifier_cpus=[16,17,18,19],
        handback_unit=v["DISPATCH"],collection_unit=v["COLLECTION"],admin_cpu=27,
        timeout_seconds=7200,memory_bytes=16<<30,evidence_bytes=128<<20,
        full_positions=38742,strict_positions=30675,raw_write_range=[118278697028,118376056735],
        checkpoint_slots=[99919374,99926737,99934488,99941839,99950049,99958116],publication_authorized=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("release_sha");p.add_argument("actor_revision")
    modes=p.add_mutually_exclusive_group(required=True)
    modes.add_argument("--stage",type=Path,help="Write inert source files and a Rust deployment plan only")
    modes.add_argument("--install", action="store_true",help="Install the already Rust-sealed package")
    a=p.parse_args()
    assert __debug__ and not os.geteuid() and re.fullmatch("[0-9a-f]{64}",a.release_sha) and re.fullmatch("[0-9a-f]{40}",a.actor_revision)
    tip=git("rev-parse","origin/account-updates").decode().strip();git("merge-base","--is-ancestor",a.actor_revision,tip)
    actor_data=git("show",f"{a.actor_revision}:{SOURCE}")
    assert git("show",f"{tip}:{SOURCE}")==actor_data
    assert hashlib.sha256(actor_data).hexdigest()=="b7ca9242a905ff35eca29fef578f159f8c5e20e9a4d20a7f9b411df04f6a78ac"
    actor=STATE/"verify-private.py"
    actor_ref={"path":str(actor),"sha256":hashlib.sha256(actor_data).hexdigest()}
    if a.stage:
        stage=a.stage
        assert stage.is_absolute() and stage.resolve()==stage and not stage.exists()
        stage.mkdir(mode=0o700)
        create(stage/"verify-private.py",actor_data,0o400)
        v=runpy.run_path(str(stage/"verify-private.py"))
    else:
        info=STATE.lstat()
        assert STATE.resolve()==STATE and stat.S_ISDIR(info.st_mode) and info.st_uid==0 and not info.st_mode&0o022
        seal=STATE/"deployment-seal-receipt.json"
        assert seal.is_file() and seal.stat().st_uid==0 and not seal.stat().st_mode&0o222
        assert actor.read_bytes()==actor_data and actor.stat().st_uid==0 and stat.S_IMODE(actor.stat().st_mode)==0o400
        v=runpy.run_path(str(actor))
    assert v["PRODUCER"]=="horizon-qualify-checkpoint-continuation-231-99958116-retained-dec13-v2.service"
    assert v["STATE"]==STATE and v["RUNTIME"]==RUNTIME
    assert set(v["PROJECTORS"])=={"account_controller.py","account_controller_previous.py","account_controller_v1.py"}
    for name,digest in v["PROJECTORS"].items():
        source=(PROJECTOR_PACKAGE if name=="account_controller.py" else LEGACY_PROJECTORS)+name
        data=git("show",a.actor_revision+":"+source)
        assert git("show",tip+":"+source)==data and hashlib.sha256(data).hexdigest()==digest
        if a.stage:
            create(stage/name,data,0o444)
        else:
            path=STATE/name
            assert path.resolve(strict=True)==path and path.read_bytes()==data
            st=path.lstat()
            assert stat.S_ISREG(st.st_mode) and st.st_uid==st.st_gid==0 and st.st_nlink==1 and st.st_mode&0o7777==0o444
    h=v["helper"]()
    scope=prepare_scope(v,h,a.release_sha,a.actor_revision,actor_ref)
    scope_data=encoded(scope)
    receipt={"path":str(STATE/"dispatch-scope.json"),"sha256":hashlib.sha256(scope_data).hexdigest()}
    rendered=render(receipt["sha256"])
    if a.stage:
        create(stage/"dispatch-scope.json",scope_data,0o400)
        for name,body in rendered.items():create(stage/name,body.encode(),0o444)
        rows=[("verify-private.py",0o400),("dispatch-scope.json",0o400)]+[(name,0o444) for name in (*rendered,*v["PROJECTORS"])]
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
        loaded=[h["props"](name,"LoadState,FragmentPath,ExecStart,AllowedCPUs") for name in rendered]
        if any(row["LoadState"]!="loaded" or Path(row["FragmentPath"]).resolve()!=STATE/name or row["AllowedCPUs"]!="27" or str(actor) not in row["ExecStart"] or (name==DISPATCH and receipt["sha256"] not in row["ExecStart"]) for name,row in zip(rendered,loaded)):
            subprocess.run(["systemctl","daemon-reload"],check=True,timeout=60)
        for name in rendered:
            props=h["props"](name,"LoadState,FragmentPath,ExecStart,AllowedCPUs,MemoryMax,MemorySwapMax,ActiveState,Job")
            assert props["LoadState"]=="loaded" and Path(props["FragmentPath"]).resolve()==STATE/name
            assert h["props"](name,"DropInPaths,MainPID,ControlPID")==dict(DropInPaths="",MainPID="0",ControlPID="0")
            assert str(actor) in props["ExecStart"] and props["AllowedCPUs"]=="27"
            assert props["MemoryMax"]==str(1<<30) and props["MemorySwapMax"]=="0"
            assert props["ActiveState"]=="inactive" and not props["Job"]
        assert receipt["sha256"] in h["props"](DISPATCH,"ExecStart")["ExecStart"]
        installed=h["publish"](STATE/"installation.json",dict(scope=receipt,actor=h["reference"](actor),units=files,
            source_revision=a.actor_revision,admission_issued=False,publication_authorized=False))
    print(json.dumps(dict(installation=installed,scope=receipt,units=files),sort_keys=True))
if __name__=="__main__":main()
