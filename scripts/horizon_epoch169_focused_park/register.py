"""Extend the current sealed price's existing serial holding reader, preserving every other owner."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix"),
                str(HERE.parent / "horizon_epoch143_bounded_entry_20261126_v1/writer")]
from following_prepare import need, read, reference, save, seal
from stage_adjacent_hourly170 import persist_members
from derive143_bootstrap_retry import read_package
from qualify_adjacent_hourly170 import overlay
from prepare import LOCK, REVIEW, RT, SAVED, TOOLS, pid1, revision, unit_binding

FAMILY = RT / "epoch162-first-hourly-completion-20261127-v2"
IMAGE = TOOLS / "park169"


def change_once(blob, old, new):
    need(blob.count(old) == 1, "different inherited price integration point")
    return blob.replace(old, new, 1)


def integrate(files, held):
    """Apply once to a pending, unissued price or to the next standalone price."""
    descriptor = read(held)
    images = [r for r in descriptor["members"] if r["name"] == IMAGE.name]
    need(held["path"] == str(TOOLS/"deployment-seal-receipt.json") and descriptor["destination"] == str(TOOLS)
         and len(images) == 1 and images[0]["sha256"] == reference(IMAGE)["sha256"],
         "different sealed park169 controller")
    return integrate_bound(files, held, images[0]["sha256"])


def integrate_bound(files, held, sha):
    need(re.fullmatch(r"[0-9a-f]{64}", sha) and re.fullmatch(r"[0-9a-f]{64}", held["sha256"])
         and held["path"] == str(TOOLS/"deployment-seal-receipt.json"), "different controller binding")
    key = "following_peers.py"
    source, mode = files[key]
    marker = b"    if any(name.startswith(('horizon-closed157-retire-lanej-', 'horizon-closed157-restore-lanej-')) for name in units):"
    need(b"focused169_park_holder" not in source, "focused 169 park already registered")
    branch = b"""    if any(name.startswith('horizon-closed169-park-focused-') for name in units):
        return focused169_park_holder(core, units)
"""
    source = change_once(source, marker, branch+marker)
    source += f'''

def focused169_park_holder(core, units):
    import json
    core.need(len(units)==1, "concurrent serial holding owners")
    name=next(iter(units))
    core.need(re.fullmatch(r"horizon-closed169-park-focused-[0-9]{{19}}\\.service",name), "unknown focused holding unit")
    pin={held!r}
    package=core.bound(pin)
    image=Path({str(IMAGE)!r})
    member,=[r for r in package["members"] if r["name"]==image.name]
    st=image.lstat()
    core.need(package["destination"]==str(image.parent) and image.resolve(strict=True)==image and stat.S_ISREG(st.st_mode)
              and st.st_uid==st.st_gid==0 and st.st_nlink==1 and not st.st_mode&0o222 and st.st_size==member["bytes"]
              and member["sha256"]=={sha!r} and sha256(image.read_bytes()).hexdigest()==member["sha256"],
              "changed focused 169 serial holding controller")
    return json.loads(core.cmd(str(image), "holder", name))
'''.encode()
    files[key] = source, mode
    source, mode = files["capacity.py"]
    marker = b"    return json.loads(debit.stdout)"
    replacement = f'''    whole = json.loads(debit.stdout)
    if "focused169_park" in whole:
        raise ValueError("duplicate focused 169 evidence allowance")
    amount = 8 << 20
    current = whole["base_169"]["accounting"]["holding"]
    before = max(whole["required_home"], whole["guard_floor"], whole["available_home"] - whole["home_margin"],
                 *(n for k,n in whole.items() if k.endswith("_joint_guard_requirement")))
    whole["required_home"] = before + amount
    whole["home_margin"] = min(whole["home_margin"] - amount, whole["available_home"] - whole["required_home"])
    whole["fits"] = whole["fits"] and whole["home_margin"] >= 0
    whole["focused169_park"] = dict(operator={held!r}, evidence_bytes=amount,
        base_required_home=before, serial_owner=current if current and current.get("focused169") else None,
        serial=whole["base_169"]["accounting"]["serial"]["same_slot"], local_reclaim_bytes=0)
    return whole'''.encode()
    files["capacity.py"] = change_once(source, marker, replacement), mode
    return files


def updated(version, previous, held, revision):
    old = FAMILY / f"issued-price-v{version}"
    new = FAMILY / f"issued-price-v{version+1}"
    files = read_package(old, previous)
    counts = {name:body.count(bytes(old)) for name,(body,_) in files.items() if name.endswith(".py") and bytes(old) in body}
    need(counts == {"capacity.py":1, "successor_price.py":3, "continuation_price.py":1}, "parent price moved its self bindings")
    for name in counts:
        blob,mode = files[name]
        files[name] = blob.replace(bytes(old),bytes(new)), mode
    integrate(files,held)
    source = json.loads(files["SOURCE.json"][0])
    source.update(revision=revision, prior_shared_price={"path":str(old/"deployment-seal-receipt.json"),"sha256":previous},
                  focused169_park_controller=held)
    files["SOURCE.json"] = (json.dumps(source, indent=2)+"\n").encode(), 0o444
    return new,files


def manifest(files):
    artifacts={n:{"sha256":hashlib.sha256(v).hexdigest(),"mode":format(m,"o")} for n,(v,m) in sorted(files.items())}
    return hashlib.sha256(json.dumps(artifacts,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def latest():
    return max(int(p.parent.name.removeprefix("issued-price-v")) for p in FAMILY.glob("issued-price-v*/deployment-seal-receipt.json"))


def holder_checks(mod, held):
    name="horizon-closed169-park-focused-9999999999999999999.service"
    sample=dict(phase="park",focused169=True,resource_credit_bytes=0)
    def observed(*args):
        need(args==(str(IMAGE),"holder",name),"wrong native holding callback")
        return json.dumps(sample)
    def invoke(names, binding=read):
        core=SimpleNamespace(need=need,bound=binding,cmd=observed)
        return mod["holding"](core,SimpleNamespace(active_units=lambda *_:names),lambda:"inherited")
    def rejects(names, binding=read):
        try: invoke(names,binding)
        except ValueError: return True
        return False
    def wrong(p):
        row=read(p)
        need(p==held,"different operator pin")
        return dict(row,destination="/foreign")
    checks=dict(focused_native_callback=invoke([name])==sample, legacy_delegated=invoke([])=="inherited",
                two_holders_refused=rejects([name,"horizon-closed186-other.service"]),
                malformed_name_refused=rejects([name.replace("99999","abcde",1)]), changed_tool_refused=rejects([name],wrong))
    native=subprocess.run([str(IMAGE),"holder",name],capture_output=True,text=True,timeout=30)
    checks["unbooked_real_unit_refused"]=native.returncode!=0 and "another serial holding process" in native.stderr
    need(all(checks.values()),"incorrect inherited or focused serial owner qualification")
    return checks


def fixture(args, rev, held, dest, files, signature):
    actor=unit_binding("tool-fixture")
    need(not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt"),"fixture requires a private mount namespace")
    propagation=subprocess.check_output(["/usr/bin/findmnt","-n","-o","PROPAGATION","-T",str(FAMILY)],text=True).strip()
    need(propagation=="private","use unshare --mount --propagation private inside the booked fixture unit")
    parent=FAMILY/f"issued-price-v{args.parent}"
    need(latest()==args.parent and not dest.exists(),"fixture parent superseded")
    baseline=runpy.run_path(str(parent/"capacity.py"))["complete_roster"](False,active143_for_retry=True)
    need(baseline["package"]==dict(path=str(parent/"deployment-seal-receipt.json"),sha256=args.parent_sha)
         and "focused169_park" not in baseline and baseline["eighth_162_accounting"]["writer_enrolled"],
         "different complete input roster")
    subprocess.run(["/usr/bin/mount","-t","tmpfs","-o","size=48M,noswap,mode=0700","tmpfs","/tmp"],check=True)
    scratch=Path("/tmp")
    overlay(scratch,FAMILY)
    stage=scratch/"serial-source"
    candidate=seal(dest,persist_members(stage,files,parent),scratch/"serial-plan.json")
    enrolled=runpy.run_path(str(dest/"capacity.py"))["complete_roster"](False,active143_for_retry=True)
    callback=holder_checks(runpy.run_path(str(dest/"following_peers.py")),held)
    native=json.loads(subprocess.check_output([str(IMAGE),"check-saved", SAVED["path"], SAVED["sha256"]],timeout=160))
    owners=lambda row: sorted((x["epoch"],x["unit"],x["invocation_id"]) for x in row["base_169"]["observed_actors"])
    need(enrolled["package"]==candidate and enrolled["fleet"]==baseline["fleet"] and enrolled["writer"]==baseline["writer"]
         and owners(enrolled)==owners(baseline) and enrolled["resource_credit_bytes"]==0
         and installed(held,enrolled) and manifest(read_package(dest,candidate["sha256"]))==signature
         and native["baseline"]==SAVED and native["result"]["fits"] and len(native["checks"])>=8,
         "changed actors, writer, serial booking, or qualified package")
    receipt=dict(schema="horizon-169-focused-park-price-fixture-v1", revision=rev, owner=actor, prior=baseline["package"],
                 operator=held, destination=str(dest), members_sha256=signature, terms=enrolled["focused169_park"],
                 writer=enrolled["writer"], fleet=enrolled["fleet"], active=owners(enrolled), serial_checks=callback,
                 native_checks=native["checks"], remote_requests=0, producer_started=False, design_scope="private-mount")
    return save(REVIEW/("PRICE_FIXTURE_"+actor["invocation"]+".json"),receipt)


def installed(held,row):
    a=row["focused169_park"]
    return (a["operator"]==held and a["serial"]==row["base_169"]["accounting"]["serial"]["same_slot"]
            and a["evidence_bytes"]==8<<20 and row["required_home"]==a["base_required_home"]+a["evidence_bytes"]
            and row["home_margin"]<=row["available_home"]-row["required_home"] and a["local_reclaim_bytes"]==0)


def issue(args,rev,held,dest,files,signature):
    proof=dict(zip(("path","sha256"),args.qualification,strict=True))
    m=Path(proof["path"]).lstat()
    passed=read(proof)
    need(m.st_uid==m.st_gid==0 and m.st_nlink==1 and not m.st_mode&0o222
         and proof["path"]==str(REVIEW/("PRICE_FIXTURE_"+passed["owner"]["invocation"]+".json"))
         and passed["schema"]=="horizon-169-focused-park-price-fixture-v1" and passed["revision"]==rev
         and passed["operator"]==held and passed["prior"]==dict(path=str(dest.with_name(f"issued-price-v{args.parent}")/"deployment-seal-receipt.json"),sha256=args.parent_sha)
         and passed["destination"]==str(dest) and passed["members_sha256"]==signature
         and len(passed["serial_checks"])==6 and all(passed["serial_checks"].values())
         and "foreign_slot" in passed["native_checks"] and passed["remote_requests"]==0 and passed["producer_started"] is False,
         "supply the clean, matching isolated qualification")
    exit_record=pid1(passed["owner"])
    material=REVIEW/f"serial-price-{dest.name}-{signature[:16]}"
    with LOCK.open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if dest.exists():
            prior=reference(dest/"deployment-seal-receipt.json")
            need(manifest(read_package(dest,prior["sha256"]))==signature,"another price received this version")
            return prior
        need(latest()==args.parent,"another price already succeeded the qualified parent")
        output=seal(dest,persist_members(material,files,FAMILY/f"issued-price-v{args.parent}"),material.with_suffix(".plan.json"))
        save(material/"ISSUED.json",dict(qualification=proof,pid1=exit_record,package=output))
        return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["derive","fixture","issue"])
    parser.add_argument("parent", type=int)
    parser.add_argument("parent_sha")
    parser.add_argument("tools_sha")
    parser.add_argument("--qualification",nargs=2,metavar=("PATH","SHA256"))
    args=parser.parse_args()
    need(os.geteuid()==0 and __debug__ and (args.action=="issue")==bool(args.qualification),
         "use the native controller and supply --qualification only for issue")
    os.umask(0o077)
    rev=revision()
    held=dict(path=str(TOOLS/"deployment-seal-receipt.json"),sha256=args.tools_sha)
    dest,files=updated(args.parent,args.parent_sha,held,rev)
    signature=manifest(files)
    if args.action=="derive":
        out=dict(destination=str(dest),members_sha256=signature,members=len(files))
    elif args.action=="fixture":
        out=fixture(args,rev,held,dest,files,signature)
    else:
        out=issue(args,rev,held,dest,files,signature)
    print(json.dumps(out),flush=True)


if __name__=="__main__":
    main()
