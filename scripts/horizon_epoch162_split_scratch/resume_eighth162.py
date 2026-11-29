"""Rebind only the already enrolled eighth epoch 162 operator's stale package name."""
import argparse
from contextlib import nullcontext
import fcntl
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import runpy
import stat
from types import SimpleNamespace

BASE = Path("/var/lib/jetstreamer/horizon_runtime_data/epoch162-eighth-replay-20261129-v1")
PKG = BASE/"operator-54-v2"
STALE = BASE/"operator-54-v1"
RESUME = BASE/"prestart-resume-v1"
SEAL = PKG/"deployment-seal-receipt.json"
PKG_SHA = "1380b580480c4052188d54e2b9fd620cbbd37e38b1548d8e29125ee3d474d941"
ENROLLMENT = BASE/"SPLIT162_ENROLLMENT.json"
ENROLLMENT_SHA = "58a39c7f470051c4477e0add71b1c86a75fd4cb9106703cd9de78d8af709a5e7"
INTERFACE = dict(path=str(BASE/"INTERFACE_54.json"),
                 sha256="c26a10db8c91a921c02182bb36ba5b58675d1aad459d21284f82229117fa3897")
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")


def need(ok,message):
    if not ok:
        raise ValueError(message)


def reference(path,*,writable=False):
    meta=path.lstat()
    need(path.resolve(strict=True)==path and stat.S_ISREG(meta.st_mode) and meta.st_uid==0 and meta.st_nlink==1
         and not meta.st_mode & (0o022 if writable else 0o222),"unsealed member "+str(path))
    with path.open("rb") as file:
        opened=os.fstat(file.fileno())
        dig=file_digest(file,"sha256").hexdigest()
        end=os.fstat(file.fileno())
    def identity(item):
        return item.st_dev,item.st_ino,item.st_size,item.st_ctime_ns,item.st_mtime_ns
    need(identity(meta)==identity(opened)==identity(end)==identity(path.lstat()),"member moved "+str(path))
    return dict(path=str(path),sha256=dig)


def read(ref,*,writable=False):
    path=Path(ref["path"])
    need(reference(path,writable=writable)==ref,"changed binding "+str(path))
    raw=path.read_bytes()
    # Keep parsing tied to the same opened bytes, even for root-owned receipts.
    need(sha256(raw).hexdigest()==ref["sha256"],"changed evidence "+str(path))
    return json.loads(raw)


def sealed(directory,ref):
    seal=read(ref)
    need(seal["destination"]==str(directory) and not seal["replay_launch_authorized"]
         and not seal["publication_authorized"] and not seal["r2_mutations"],"changed or foreign deployment")
    members={row["name"]:row for row in seal["members"]}
    need(len(members)==len(seal["members"]) and members,"foreign deployment members")
    for name,row in members.items():
        part=directory/name
        need(part.parent==directory and reference(part)["sha256"]==row["sha256"]
             and part.stat().st_size==row["bytes"],"different sealed member "+name)
    return members


def loaded():
    operator=dict(path=str(SEAL),sha256=PKG_SHA)
    members=sealed(PKG,operator)
    need(set(members)=={"ORIGIN.json","layout.py","launch.py","close.py","status162.py","terminal_bank.py",
                       "held162_outcome.py","fifth162_gate_census.py"},"different known operator")
    info=read(INTERFACE)
    signed=read(dict(path=str(ENROLLMENT),sha256=ENROLLMENT_SHA))
    need(info["provider"]==signed["operator"]==operator and signed["interface"]==INTERFACE
         and signed["seventh_terminal"]==info["previous"] and signed["guard_validation"]==info["guard_validation"]
         and signed["kernel_qualification"]==info["kernel_qualification"]
         and signed["bootstrap"]==info["bootstrap"]["verified_local_custody"],
         "existing enrollment does not bind the exact interface and native scope")
    original=runpy.run_path(str(PKG/"launch.py"))
    globals_=original["enrollment"].__globals__
    layout=globals_["l"]
    need(globals_["HERE"]==PKG and layout.PKG==STALE and globals_["SEAL"]==STALE/SEAL.name
         and globals_["ENROLL"]==ENROLLMENT and original["status"].PKG==PKG
         and layout.BASE==BASE and info["unit"]==layout.UNIT,
         "the known stale package location is absent")
    scope, original_reference=layout.pinned(layout.HANDOFF,layout.HANDOFF_SHA)
    need(original_reference==info["scope"] and scope["unit"]==layout.UNIT and scope["first_slot"]==70_032_961
         and scope["last_slot"]==70_040_023,"different eighth replay scope")

    def load_member(path,*args,**kwargs):
        imported=runpy.run_path(path,*args,**kwargs)
        if Path(path)==PKG/"close.py":
            need(reference(PKG/"close.py")["sha256"]==members["close.py"]["sha256"],"changed closure source")
            closure=imported["close"].__globals__["l"]
            need(closure.PKG==STALE and closure.BASE==BASE,"foreign closure layout")
            closure.PKG=PKG
        return imported

    # The launcher still reads each signed member, observes the actual V105
    # PID and lock, and checks all quotes, guards and inputs itself.
    layout.PKG=PKG
    globals_["SEAL"]=SEAL
    globals_["runpy"]=SimpleNamespace(run_path=load_member)
    spec, receipt=original["enrollment"]()
    need(spec==signed and receipt==dict(path=str(ENROLLMENT),sha256=ENROLLMENT_SHA),"stale enrollment changed")
    old=read(spec["writer_active"],writable=True)
    ready=read(old["ready"])
    need(ready["eighth162_interface"]==INTERFACE and ready["eighth162_provider"]==operator
         and ready["eighth162_indexes"]==spec["held_indexes"],"writer did not preserve the native eighth interface")
    return original,layout,spec,receipt


def startup_state(original,layout,signed,receipt):
    if layout.DATA.exists():
        actor, actor_ref=layout.pinned(layout.DATA/"HELD_OWNER.json")
        iid=actor["producer_invocation_id"]
        grant_path=layout.DATA/"GRANT.json"
        if grant_path.exists():
            grant, ref=layout.pinned(grant_path)
            need(grant["held"]==actor_ref and grant["iid"]==iid and grant["writer"]==receipt
                 and grant["profile"]==original["PROFILE"] and layout.bound(grant["postguard"])["fits"]
                 and layout.ALLOW.read_bytes()==iid.encode(),"different or interrupted native release")
            manager=layout.manager(layout.UNIT)
            if manager["ActiveState"]=="active":
                original["status"].owner(original["PROFILE"],manager,actor,layout)
                _, sample, _=original["status"].last_guard(layout,actor)
                observed=dict(guard=sample)
            else:
                observed=dict(native_terminal=original["status"].native_end(layout,actor))
            return dict(phase="released",unit=layout.UNIT,invocation_id=iid,grant=ref,**observed)
        closure_path=layout.DATA/"UNRELEASED_GUARD_CLOSURE.json"
        if closure_path.exists():
            closure, ref=layout.pinned(closure_path)
            need(closure["held"]==actor_ref and closure["invocation"]==iid and closure["enrollment"]==receipt
                 and closure["no_grant"] and not os.path.lexists(layout.ALLOW),"different native no-permit closure")
            return dict(phase="closed-before-release",unit=layout.UNIT,invocation_id=iid,closure=ref)
        raise ValueError("the eighth launch already reached a held invocation; reconcile its recorded actor")
    need(not any(os.path.lexists(p) for p in (layout.DATA,layout.RUN,layout.GUARDS,layout.ALLOW.parent))
         and not layout.CGROUP.exists(),"a native eighth working path already exists")
    for unit in (layout.UNIT,layout.TIMER,layout.TIMER.replace(".timer",".service")):
        row=layout.manager(unit)
        need(row["ActiveState"]=="inactive" and row["LoadState"]=="not-found" and not row["InvocationID"] and not row["Job"]
             and not row.get("ControlGroup") and row.get("MainPID","0")==row.get("ControlPID","0")=="0",
             "eighth startup is no longer prestart-only")
    provider=runpy.run_path(signed["capacity"]["path"])
    need(provider["latest_provider"]()==Path(signed["whole_roster"]["path"]).parent,
         "existing prestart enrollment belongs to a superseded shared price")
    # The exact launch source uses these values when it creates the native
    # unit. Deriving and validating the command here creates no data or mounts.
    inputs=layout.sources()
    mount_args=layout.producer_argv(36,layout.scope(),inputs)
    need(mount_args[mount_args.index("--")+1:]==layout.scope()["profile"]["main_argv"] and len(inputs)>=3,
         "unexpected native command or projection")
    return dict(phase="prestart-only",unit=layout.UNIT,enrollment=receipt,
                native_operator=signed["operator"],profile=original["PROFILE"],projections=len(inputs))


def check_own_seal():
    path=Path(__file__).resolve()
    need(path.parent==RESUME and path.name=="resume_eighth162.py","install the separately sealed resume adapter")
    proof=reference(RESUME/"deployment-seal-receipt.json")
    members=sealed(RESUME,proof)
    need(set(members)=={path.name,"ORIGIN.json"},"unexpected resume adapter deployment")
    origin=read(reference(RESUME/"ORIGIN.json"))
    need(origin["interface"]==INTERFACE and origin["operator"]==dict(path=str(SEAL),sha256=PKG_SHA)
         and origin["enrollment"]==dict(path=str(ENROLLMENT),sha256=ENROLLMENT_SHA)
         and origin["program"]==reference(path),"different sealed resume provenance")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=("check","price","launch","close"))
    args=parser.parse_args()
    need(os.geteuid()==0 and __debug__,"run the enrolled native correction as controller")
    if args.stage in ("launch","close"):
        check_own_seal()
    with (nullcontext() if args.stage=="check" else LOCK.open("rb")) as lock:
        if lock:
            fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        source,layout,signed,receipt=loaded()
        state=startup_state(source,layout,signed,receipt)
        if args.stage=="price" and state["phase"]=="prestart-only":
            q=source["price"]("prestart",None)
            state.update(fits=q["fits"],fleet=q["fleet"],home_margin=q["home_margin"],ram_margin=q["ram_margin"],
                         guard_floor=q["guard_floor"],peer169=q["peers"]["169"])
        if args.stage=="launch" and state["phase"]=="prestart-only":
            state=source["launch"]()
        if args.stage=="close":
            need(state["phase"] in ("released","closed-before-release"),"no native invocation to close")
            module=source["launch"].__globals__["runpy"].run_path(str(PKG/"close.py"))
            state=module["close"]()
    print(json.dumps(state,sort_keys=True,indent=2))


if __name__=="__main__":
    os.umask(0o077)
    main()
