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

RUNTIME=Path("/var/lib/jetstreamer/horizon266-115133733-recorder-disk-v1")
STATE=Path("/var/lib/jetstreamer/horizon266-115133733-recorder-private-verification-v1")
REPO="/home/ubuntu/workspace/jetstreamer"
SOURCE="scripts/horizon_foundation_delivery247_20261124/epoch266_115133733_recorder/verify_private.py"
DISPATCH="foundation-266-115133733-recorder-verification-dispatch-v1.service"
COLLECT="foundation-266-115133733-recorder-verification-collect-v1.service"

def render(scope_sha):
    if not re.fullmatch(r"[0-9a-f]{64}",scope_sha):
        raise ValueError("invalid verifier admission scope digest")
    common="""[Service]
Type=exec
AllowedCPUs=63
CPUAffinity=63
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
        DISPATCH: "[Unit]\nDescription=Admit independent private epoch 266 verification after its corrected terminal drains\n"+common+
                  f"ExecStart=/usr/bin/python3 -IB {RUNTIME}/control-assets/verify-private.py dispatch {scope_sha}\n",
        COLLECT: "[Unit]\nDescription=Collect the private epoch 266 independent PoH result after verifier drain\n"+common+
                 f"ExecStart=/usr/bin/python3 -IB {RUNTIME}/control-assets/verify-private.py collect\n",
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
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("release_sha");p.add_argument("actor_revision");p.add_argument("verification_roster_sha");a=p.parse_args()
    assert not os.geteuid() and re.fullmatch("[0-9a-f]{64}",a.release_sha) and re.fullmatch("[0-9a-f]{40}",a.actor_revision)
    tip=git("rev-parse","origin/account-updates").decode().strip();git("merge-base","--is-ancestor",a.actor_revision,tip)
    actor_data=git("show",f"{a.actor_revision}:{SOURCE}")
    assert git("show",f"{tip}:{SOURCE}")==actor_data
    if not STATE.exists(): STATE.mkdir(mode=0o700)
    info=STATE.lstat()
    assert STATE.resolve()==STATE and stat.S_ISDIR(info.st_mode) and info.st_uid==0 and not info.st_mode&0o022
    package=RUNTIME/"control-assets"
    actor=package/"verify-private.py"
    seal=json.loads((package/"deployment-seal-receipt.json").read_bytes())
    assert seal["schema"]=="jetstreamer-sealed-deployment-receipt-v1"
    assert seal["destination"]==str(package) and seal["publication_authorized"] is False
    assert any(row["name"]==actor.name and row["sha256"]==hashlib.sha256(actor_data).hexdigest() for row in seal["members"])
    assert actor.resolve() == actor and actor.read_bytes()==actor_data and actor.stat().st_uid==0 and stat.S_IMODE(actor.stat().st_mode)==0o444
    v=runpy.run_path(str(actor));h=v["helper"]()
    release_ref={"path":str(RUNTIME/f"dispatch-release-{a.release_sha}.json"),"sha256":a.release_sha}
    r=h["bound"](release_ref);assert r["schema"]=="foundation-epoch266-115133733-recorder-dispatch-release-v1"
    roster_ref={"path":str(v["VERIFICATION_ROSTER"]),"sha256":a.verification_roster_sha}
    v["verification_roster"](roster_ref)
    p=v["plan"]()
    receipt=h["publish"](STATE/"dispatch-scope.json",dict(schema="foundation-epoch266-115133733-private-verification-scope-v1",
        actor=h["reference"](actor),actor_source=SOURCE,actor_revision=a.actor_revision,producer=v["PRODUCER"],reader=p["reader"],
        guarded_replay_profile=h["reference"](RUNTIME/"profile.json"),roster_release=release_ref,verification_roster=roster_ref,verifier_cpus=[56,57],
        handback_unit=v["DISPATCH"],collection_unit=v["COLLECTION"],publication_authorized=False))
    rendered=render(receipt["sha256"])
    for name,body in rendered.items():create(STATE/name,body.encode(),0o444)
    subprocess.run(["systemd-analyze","verify",*(str(STATE/k) for k in rendered)],env=dict(os.environ,SYSTEMD_UNIT_PATH=f"{STATE}:/usr/lib/systemd/system"),check=True,timeout=30)
    print(json.dumps(dict(scope=receipt,unit_files=[h["reference"](STATE/k) for k in rendered],pending_watcher_property="OnSuccess="+v["DISPATCH"],units_installed=False)))
if __name__=="__main__":main()
