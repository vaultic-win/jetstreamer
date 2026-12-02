"""Rehearse and deploy the signed-tail Anza enrollment against exact parent packages."""

import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from following_prepare import git, need, read, save, seal
from qualify_adjacent_hourly170 import overlay
from stage_adjacent_hourly170 import LOCK, PRICES, WRITERS, frozen, persist_members, recent
import signed_tail170_account as tail
import signed_tail170_enrollment as enrollment
from signed_tail170_launch import active_receipt

TRACKED = (Path(__file__).name, "signed_tail170_enrollment.py",
           *dict.fromkeys((*enrollment.PRICE_MEMBERS,*enrollment.WRITER_MEMBERS)))
SCHEMA = "horizon-170-signed-tail-enrollment-rehearsal-v1"


def revision(published):
    repo = HERE.parents[1]
    rev = git(repo, "rev-parse", "HEAD").decode().strip()
    if published:
        git(repo, "merge-base", "--is-ancestor", rev, "origin/account-updates")
        git(repo, "merge-base", "--is-ancestor", "364964880", rev)
    need(all(git(repo,"show",f"{rev}:{(HERE/name).relative_to(repo)}") == (HERE/name).read_bytes()
             for name in TRACKED), "uncommitted or unpublished signed-tail operator")
    return rev


def incumbents(price_parent, owner_pin, version, payment_issued=False):
    pversion, pdir = recent(PRICES, r"issued-price-v([1-9][0-9]*)", True)
    actual_version, actual = recent(WRITERS, r"FAILED166_CADENCE_V([1-9][0-9]*)_ACTIVE.json", False)
    need(version == actual_version and active_receipt(actual) == owner_pin, "writer parent changed")
    if not payment_issued:
        need(frozen(pdir/"deployment-seal-receipt.json") == price_parent, "price parent changed")
    else:
        original = Path(price_parent["path"]).parent
        expected = int(original.name.removeprefix("issued-price-v")) + 1
        need(pversion == expected and read(frozen(pdir/"SOURCE.json"))["prior_shared_price"] == price_parent
             and read(frozen(pdir/"SOURCE.json"))["signed_tail170_interface"] == tail.INTERFACE,
             "another price registration won the next generation")


def members(files):
    return {k:[sha256(data).hexdigest(),mode] for k,(data,mode) in files.items()}


def derive(part, parents, price_parent, owner, version, source):
    prices,writers,active,ready,pdir,wdir = parents
    if part == "price":
        return enrollment.derive_price(prices,price_parent,pdir,source),pdir,price_parent
    return enrollment.derive_writer(writers,owner,active,ready,version,wdir,source),wdir,ready["package"]


def stage(root, files, target, parent):
    mount_root = root / ("source-" + target.name)
    entries = persist_members(mount_root, files, Path(parent["path"]).parent)
    return seal(target, entries, root / (mount_root.name + ".json"))


def focused(program, *args, data=None, timeout=150):
    result = subprocess.run((sys.executable,"-IB",str(program),*map(str,args)),
                            input=json.dumps(data) if data is not None else None,
                            capture_output=True,text=True,timeout=timeout)
    need(result.returncode == 0, f"{program.name} refused: {result.stderr.strip()}")
    return json.loads(result.stdout)


def qualify(price_parent, owner, version, source):
    for kind in ("mnt","net"):
        need(not os.path.samefile(f"/proc/self/ns/{kind}",f"/proc/1/ns/{kind}"),
             "use private mount and network namespaces")
    incumbents(price_parent,owner,version)
    parents=enrollment.parents(price_parent,owner,version)
    active=parents[2]
    subprocess.run(("/usr/bin/mount","--make-rprivate","/"),check=True)
    subprocess.run(("/usr/bin/mount","-t","tmpfs","-o","size=128M,noswap,mode=0700","tmpfs","/tmp"),check=True)
    scratch=Path("/tmp")
    for directory in (PRICES,WRITERS):
        overlay(scratch,directory)
    receipts, fingerprints={},{}
    for part in ("price","writer"):
        files,target,parent=derive(part,parents,price_parent,owner,version,source)
        receipts[part]=stage(scratch,files,target,parent)
        fingerprints[part]=members(files)
    pdir,wdir=parents[-2:]
    head=active_receipt(max(tail.RT.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),key=lambda p:p.stat().st_mtime_ns))
    fleet=read(head)
    price=focused(pdir/"signed_tail170_launch.py","quote","--rehearsal")
    need(price["fleet"] == head and price["writer"] == owner and price["provider"] == receipts["price"]
         and price["phase"] == "start" and min(price["home_margin"],price["ram_margin"]) >= 0,
         "isolated signed-tail quote lacks physical fit")
    planned=focused(wdir/"status_cycle.py",f"--check-v{version+1}-handoff",head["path"],head["sha256"])
    need(planned["old_owner"] == owner and planned["package"] == receipts["writer"]
         and planned["signed_tail170_interface"] == tail.INTERFACE and planned["signed_tail170_drain"] == tail.DRAIN
         and planned["terminal_private_invocations"][tail.OLD_UNIT] == tail.OLD_IID
         and tail.UNIT not in planned["protected_private_assignments"], "different signed-tail cutover")
    for row in fleet["actual_active_private_diagnostics"]:
        actor=planned["protected_private_assignments"].get(row["unit"]["Id"])
        need(actor and actor["iid"] == row["unit"]["InvocationID"], "cutover omitted an existing producer")
    proposal=save(scratch/"HANDOFF.json",planned)
    data=dict(proposal=proposal,pre=active["new"],old_dir=str(Path(active["new"]["program"]).parent),
              new_dir=str(wdir),operation_lock=str(LOCK),head=head,cutover_timeout=150)
    cutover=focused(HERE/"fixture_writer_cutover.py","exercise",str(scratch),data=data,timeout=190)
    need(cutover["exact_cli_exit"] == 0 and cutover["fixture_lock_transferred"]
         and not cutover["production_lock_transferred"], "isolated writer handoff failed")
    return dict(schema=SCHEMA, revision=source, price_parent=price_parent, writer_parent=owner,
                writer_version=version, interface=tail.INTERFACE, predecessor=tail.DRAIN,
                members=fingerprints, fleet=head, price=price, handoff=planned, cutover=cutover,
                production_started=False)


def issue(part, price_parent, owner, version, source, proof_pin):
    proof=read(proof_pin)
    need(proof["schema"] == SCHEMA and proof["revision"] == source and proof["price_parent"] == price_parent
         and proof["writer_parent"] == owner and proof["writer_version"] == version
         and proof["interface"] == tail.INTERFACE and proof["predecessor"] == tail.DRAIN
         and not proof["production_started"] and proof["cutover"]["fixture_lock_transferred"],
         "signed-tail deployment requires the exact passing rehearsal")
    with LOCK.open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        incumbents(price_parent,owner,version,payment_issued=part=="writer")
        parents=enrollment.parents(price_parent,owner,version)
        files,target,parent=derive(part,parents,price_parent,owner,version,source)
        need(proof["members"][part] == members(files), "candidate differs from isolated rehearsal")
        return stage(tail.BASE,files,target,parent)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("qualify","issue"))
    parser.add_argument("price_parent",type=Path)
    parser.add_argument("writer_parent",type=Path)
    parser.add_argument("writer_version",type=int)
    parser.add_argument("--part",choices=("price","writer"))
    parser.add_argument("--proof",type=Path)
    parser.add_argument("--proof-sha256")
    args=parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the checkpoint evidence owner")
    os.umask(0o077)
    source=revision(args.action=="issue")
    p,w,version=frozen(args.price_parent),active_receipt(args.writer_parent),args.writer_version
    if args.action=="qualify":
        result=qualify(p,w,version,source)
    else:
        need(args.part and args.proof and args.proof_sha256,"supply a part and exact rehearsal receipt")
        ref=frozen(args.proof)
        need(ref["sha256"]==args.proof_sha256,"different rehearsal receipt digest")
        result=issue(args.part,p,w,version,source,ref)
    print(json.dumps(result,sort_keys=True),flush=True)


if __name__=="__main__":
    main()
