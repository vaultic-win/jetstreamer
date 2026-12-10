"""Prepare sealed handoff assets after the controller has declared the exact merged release."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess

RUNTIME=Path("/var/lib/jetstreamer/horizon264-114121424-standalone-disk-v1")
STATE=Path("/var/lib/jetstreamer/horizon264-114121424-standalone-private-verification-v1")
REPO="/home/ubuntu/workspace/jetstreamer"
SOURCE="scripts/horizon_foundation_delivery247_20261124/epoch264_114121424_standalone/verify_private.py"
DISPATCH="foundation-264-114121424-standalone-verification-dispatch-v1.service"
COLLECT="foundation-264-114121424-standalone-verification-collect-v1.service"

def render(scope_sha):
    if not re.fullmatch(r"[0-9a-f]{64}",scope_sha):
        raise ValueError("invalid verifier admission scope digest")
    common="""[Service]
Type=exec
AllowedCPUs=47
CPUAffinity=47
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
        DISPATCH: "[Unit]\nDescription=Admit independent private epoch 264 verification after its stock terminal drains\n"+common+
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

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("release_sha");p.add_argument("actor_revision");p.add_argument("--install", action="store_true");a=p.parse_args()
    assert not os.geteuid() and re.fullmatch("[0-9a-f]{64}",a.release_sha) and re.fullmatch("[0-9a-f]{40}",a.actor_revision)
    tip=git("rev-parse","origin/account-updates").decode().strip();git("merge-base","--is-ancestor",a.actor_revision,tip)
    actor_data=git("show",f"{a.actor_revision}:{SOURCE}")
    assert git("show",f"{tip}:{SOURCE}")==actor_data
    if not STATE.exists(): STATE.mkdir(mode=0o700)
    info=STATE.lstat()
    assert STATE.resolve()==STATE and stat.S_ISDIR(info.st_mode) and info.st_uid==0 and not info.st_mode&0o022
    actor=STATE/"verify-private.py";create(actor,actor_data,0o400)
    v=runpy.run_path(str(actor));h=v["helper"]()
    release_ref={"path":str(RUNTIME/f"dispatch-release-{a.release_sha}.json"),"sha256":a.release_sha}
    r=h["bound"](release_ref);assert r["schema"]=="foundation-epoch264-114121424-standalone-dispatch-release-v1"
    roster_ref=r["native_builds"]["roster"]
    v["verification_roster"](r,h["reference"](actor))
    p=v["plan"]()
    receipt=h["publish"](STATE/"dispatch-scope.json",dict(schema="foundation-epoch264-114121424-private-verification-scope-v1",
        actor=h["reference"](actor),actor_source=SOURCE,actor_revision=a.actor_revision,producer=v["PRODUCER"],reader=p["reader"],
        guarded_replay_profile=h["reference"](RUNTIME/"profile.json"),roster_release=release_ref,verification_roster=roster_ref,verifier_cpus=[42,43],
        handback_unit=v["DISPATCH"],collection_unit=v["COLLECTION"],publication_authorized=False))
    rendered=render(receipt["sha256"])
    for name,body in rendered.items():create(STATE/name,body.encode(),0o444)
    subprocess.run(["systemd-analyze","verify",*(str(STATE/k) for k in rendered)],env=dict(os.environ,SYSTEMD_UNIT_PATH=f"{STATE}:/usr/lib/systemd/system"),check=True,timeout=30)
    files = {name:h["reference"](STATE/name) for name in rendered}
    if not a.install:
        print(json.dumps(dict(scope=receipt, unit_files=files, units_installed=False)))
        return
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
        subprocess.run(["systemctl","daemon-reload"],check=True,timeout=60)
        for name in rendered:
            props=h["props"](name,"LoadState,FragmentPath,ExecStart,AllowedCPUs,MemoryMax,MemorySwapMax,ActiveState,Job")
            assert props["LoadState"]=="loaded" and Path(props["FragmentPath"]).resolve()==STATE/name
            assert str(actor) in props["ExecStart"] and props["AllowedCPUs"]=="47"
            assert props["MemoryMax"]==str(1<<30) and props["MemorySwapMax"]=="0"
            assert props["ActiveState"]=="inactive" and not props["Job"]
        assert receipt["sha256"] in h["props"](DISPATCH,"ExecStart")["ExecStart"]
        installed=h["publish"](STATE/"installation.json",dict(scope=receipt,actor=h["reference"](actor),units=files,
            source_revision=a.actor_revision,admission_issued=False,publication_authorized=False))
    print(json.dumps(dict(installation=installed,scope=receipt,units=files),sort_keys=True))
if __name__=="__main__":main()
