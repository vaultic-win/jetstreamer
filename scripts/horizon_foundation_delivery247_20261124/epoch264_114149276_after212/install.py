"""Replace only the unused E264 dispatcher link and verify the exact installed bytes."""
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import sys

STATE=Path("/var/lib/jetstreamer/horizon264-114149276-retained-after212-dispatch-v1")
SEALER_SHA="2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"
SOURCE="scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_after212/"


def inactive(h,d,v):
    assert not os.path.lexists(v["ROOT"]) and not (d["RUNTIME"]/"admission.json").exists()
    assert not (d["RUNTIME"]/"cadence-registration.json").exists()
    units=(v["PRODUCER"],v["WATCHER"],v["GUARD"]+".service",d["DISPATCH"],d["UNIT"],d["COLLECTION"])
    for name in units:
        props=h["props"](name,"ActiveState,MainPID,ControlPID,ControlGroup,Job")
        assert props["ActiveState"] in ("inactive","failed") and [props[k] for k in ("MainPID","ControlPID","ControlGroup","Job")] == ["0","0","",""]
        assert not (Path("/sys/fs/cgroup/system.slice")/name).exists()
    timer=h["props"](v["GUARD"]+".timer","ActiveState,Job")
    assert timer == dict(ActiveState="inactive",Job="")


def link_identity(path):
    before=path.lstat();target=os.readlink(path)
    assert stat.S_ISLNK(before.st_mode) and stat.S_IMODE(before.st_mode)==0o777
    assert (before.st_uid,before.st_gid,before.st_nlink)==(0,0,1)
    assert str(path.resolve(strict=True))==target
    assert os.path.samestat(before,path.lstat())
    return dict(device=before.st_dev,inode=before.st_ino,target=target)


def validate_seal(h,d,scope_ref,seal_ref):
    sealed=h["bound"](seal_ref)
    assert sealed["schema"]=="jetstreamer-sealed-deployment-receipt-v1"
    assert sealed["destination"]==str(STATE) and sealed["sealer_sha256"]==SEALER_SHA
    assert all(sealed[k] is False for k in ("publication_authorized","replay_launch_authorized","r2_mutations","remote_mutations"))
    names={"verify-private.py","dispatch-scope.json","install.py",d["DISPATCH"]}
    assert {m["name"] for m in sealed["members"]}==names
    assert len(sealed["members"])==len(names)
    for m in sealed["members"]:d["checked"](STATE/m["name"],m["sha256"])
    assert h["reference"](STATE/"dispatch-scope.json")==scope_ref


def main():
    assert __debug__ and os.geteuid()==0 and len(sys.argv)==2 and re.fullmatch("[a-f0-9]{64}",sys.argv[1])
    assert Path(__file__).resolve()==STATE/"install.py"
    body=(STATE/"dispatch-scope.json").read_bytes()
    assert hashlib.sha256(body).hexdigest()==sys.argv[1]
    declared=json.loads(body)
    actor=STATE/"verify-private.py";meta=actor.lstat()
    assert actor.resolve(strict=True)==actor and stat.S_ISREG(meta.st_mode)
    assert meta.st_uid==0 and meta.st_nlink==1 and not meta.st_mode&0o222
    assert declared["actor"]==dict(path=str(actor),sha256=hashlib.sha256(actor.read_bytes()).hexdigest())
    d=runpy.run_path(str(actor));v=d["original"]();h=v["helper"]()
    scope_ref=d["ref"](STATE/"dispatch-scope.json",sys.argv[1]);scope=h["bound"](scope_ref)
    assert scope==declared
    old=d["preserved"](h);d["validate_scope"](scope,old);d["qualify_controls"](v,h,scope)
    assert scope["actor"]==h["reference"](STATE/"verify-private.py")
    tip=v["git"]("rev-parse","origin/account-updates").decode().strip()
    assert v["git"]("show",tip+":"+SOURCE+"install.py")==Path(__file__).read_bytes()
    seal_ref=h["reference"](STATE/"deployment-seal-receipt.json")
    validate_seal(h,d,scope_ref,seal_ref)
    for name in ("installation.json","verified-installation.json"):
        assert not (STATE/name).exists()
    link=Path("/run/systemd/system")/d["DISPATCH"]
    collection_link=link.with_name(d["COLLECTION"])
    held=link.with_name("."+d["DISPATCH"]+".before-after212-"+d["OLD"][d["DISPATCH"]])
    temporary=link.with_name("."+d["DISPATCH"]+".after212-new-link")
    assert not os.path.lexists(held) and not os.path.lexists(temporary)
    with h["cycle_lock"]():
        inactive(h,d,v)
        before=link_identity(link);collection=link_identity(collection_link)
        assert before["target"]==str(d["STATE"]/d["DISPATCH"])
        assert collection["target"]==str(d["STATE"]/d["COLLECTION"])
        for unit in (d["DISPATCH"],d["COLLECTION"]):
            props=h["props"](unit,"LoadState,FragmentPath,DropInPaths,ExecStart")
            assert props["LoadState"]=="loaded" and not props["DropInPaths"]
            d["checked_unit_link"](unit,d["STATE"],props["FragmentPath"],d["OLD"][unit])
            op="collect" if unit==d["COLLECTION"] else "dispatch "+d["OLD"]["dispatch-scope.json"]
            assert props["ExecStart"].count("argv[]=")==1
            assert props["ExecStart"].startswith(f"{{ path=/usr/bin/python3 ; argv[]=/usr/bin/python3 -IB {d['STATE']/'verify-private.py'} {op} ;")
        inactive(h,d,v);assert link_identity(link)==before
        os.rename(link,held)
        assert link_identity(held)==before
        os.symlink(STATE/d["DISPATCH"],temporary)
        os.rename(temporary,link)
        replacement=link_identity(link)
        directory=os.open(link.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(directory)
        finally:os.close(directory)
        installation=h["publish"](STATE/"installation.json",dict(schema="foundation-epoch264-after212-dispatch-installation-v1",
            actor=scope["actor"],scope=scope_ref,worker_scope=scope["worker_scope"],prior_installation=scope["prior_installation"],
            units={d["DISPATCH"]:h["reference"](STATE/d["DISPATCH"]),d["COLLECTION"]:d["ref"](d["STATE"]/d["COLLECTION"],d["OLD"][d["COLLECTION"]])},
            seal=seal_ref,previous_link=before,replacement_link=replacement,collection_link=collection,retained_link=str(held),
            publication_authorized=False,admission_issued=False,unit_started_by_operator=False))
        h["run"]("systemctl","daemon-reload",timeout=30)
        inactive(h,d,v);d["preserved"](h);d["installed"](v,h,scope_ref)
        assert link_identity(held)==before and link_identity(link)==replacement and link_identity(collection_link)==collection
        managers={name:h["props"](name,"LoadState,ActiveState,MainPID,ControlPID,ControlGroup,Job,FragmentPath,ExecStart,DropInPaths") for name in (d["DISPATCH"],d["COLLECTION"])}
        result=h["publish"](STATE/"verified-installation.json",dict(schema="foundation-epoch264-after212-dispatch-verified-installation-v1",
            installation=installation,scope=scope_ref,seal=seal_ref,installed_tip=tip,managers=managers,
            switched=True,original_files_unchanged=True,original_link_retained=True,publication_authorized=False,admission_issued=False,unit_started_by_operator=False))
        print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
