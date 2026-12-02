"""Qualify the epoch 170 retry packages in a private mount namespace, then issue the tested members."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import retry73868047_issuer as issuer
import retry73868047_price as price
import retry73868047_receiver as receiver
import retry73868047_writer as writer
from following_prepare import git, need, read, reference, save, seal
from qualify_adjacent_hourly170 import overlay
from stage_adjacent_hourly170 import LOCK, PRICES, WRITERS, frozen, persist_members, recent
from stage_next_hourly170_cadence import read_package

CONTROL = receiver.CONTROL
PRICE = dict(path=str(PRICES/"issued-price-v165/deployment-seal-receipt.json"),
             sha256="ccb1b1c619653ef7107148b7676e38f37dd7b1c887705e279ef004d7dfe8f422")
DESTINATIONS = {"receiver":receiver.DESTINATION, "price":PRICES/"issued-price-v166",
                "writer":writer.DESTINATION, "operator":CONTROL/"operator-v1"}
TRACKED = ("register_retry73868047.py", "retry73868047_contract.py", "retry73868047_receiver.py",
           "retry73868047_transition.py", "retry73868047_writer.py", "retry73868047_price.py",
           "retry73868047_issuer.py", "retry73794079_status.py", "fixture_retry73868047.py",
           "retry73868047_price_fixture.py", "test_retry73868047_writer.py", "fixture_writer_cutover.py")


def package(pin):
    return read_package(Path(pin["path"]).parent,pin["sha256"])


def declared_revision(require_published):
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    if require_published:
        git(repo,"merge-base","--is-ancestor",revision,"origin/account-updates")
    for name in TRACKED:
        path=HERE/name
        need(git(repo,"show",revision+":"+str(path.relative_to(repo))) == path.read_bytes(),
             "uncommitted retry registration source "+name)
    return revision


def check_parents():
    version, owner = recent(WRITERS,r"FAILED166_CADENCE_V([1-9][0-9]*)_ACTIVE.json",False)
    price_version, provider = recent(PRICES,r"issued-price-v([1-9][0-9]*)",True)
    need(version==177 and reference(owner)==writer.OWNER
         and frozen(Path(PRICE["path"]))==PRICE and price_version in (165,166),
         "price or writer advanced beyond qualified parents")
    if price_version==166:
        source=read(frozen(provider/"SOURCE.json"))
        need(source["prior_shared_price"] == PRICE and source[price.READY] == receiver.SCOPE
             and source[receiver.PREFIX+"_retry_receiver"] == published("receiver"),
             "P166 was issued for a different registration")


def published(part):
    return frozen(DESTINATIONS[part]/"deployment-seal-receipt.json")


def files(part,revision):
    if part=="receiver":
        return receiver.members(), None
    observer=published("receiver")
    need(package(observer) == receiver.members(), "receiver is not the qualified source")
    if part=="price":
        return price.derive(package(PRICE),PRICE,revision,observer), Path(PRICE["path"]).parent
    if part=="writer":
        inherited=package(writer.PACKAGE)
        dest,updates=writer.derive(inherited,writer.OWNER,writer.PACKAGE,read(writer.OWNER),receiver.members())
        need(dest==DESTINATIONS[part], "different writer destination")
        output={name:row for name,row in inherited.items() if name!="SHA256SUMS"}
        for name,body in updates.items():
            output[name]=body,inherited.get(name,(None,0o444))[1]
        source=dict(source_revision=revision,previous=writer.PACKAGE,owner=writer.OWNER,receiver=observer,
                    interface=receiver.SCOPE,prior_drain=receiver.DRAIN,updated=sorted(updates))
        output["SOURCE.json"]=(json.dumps(source,indent=2)+"\n").encode(),0o444
        return output,writer.PARENT
    provider=published("price")
    return issuer.derive(package(issuer.ORIGINAL_OPERATOR),provider,writer.OWNER,observer,revision), receiver.ROOT/"operator-v1"


def signature(entries, part):
    # Native seals contain creation times. Only their exact digest references can vary across issuance.
    dynamic=[]
    if part!="receiver":
        dynamic.append((published("receiver")["sha256"].encode(), b"<retry-receiver-seal>"))
    if part=="operator":
        dynamic.append((published("price")["sha256"].encode(), b"<retry-price-seal>"))
    manifest=[]
    for name,(body,mode) in sorted(entries.items()):
        for digest,replacement in dynamic:
            body=body.replace(digest,replacement)
        manifest.append([name,mode,hashlib.sha256(body).hexdigest()])
    return hashlib.sha256(json.dumps(manifest,separators=(",",":")).encode()).hexdigest()


def stage(part,revision,expected=None):
    check_parents()
    entries,inherited=files(part,revision)
    checksum=signature(entries,part)
    need(expected is None or expected==checksum,"candidate differs from the isolated qualification")
    staging=CONTROL/("registration-"+part+"-v1")
    members=persist_members(staging,entries,inherited)
    result=seal(DESTINATIONS[part],members,staging/"PLAN.json")
    return result,checksum


def focused(path, *args, input_document=None):
    result=subprocess.run([sys.executable,"-IB",str(path),*map(str,args)],text=True,check=True,stdout=subprocess.PIPE,
                          input=json.dumps(input_document) if input_document is not None else None)
    return json.loads(result.stdout)


def qualify(revision):
    need(not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt"),"qualification requires a private mount namespace")
    subprocess.run(["mount","--make-rprivate","/"],check=True)
    check_parents()
    need(not any(path.exists() for path in DESTINATIONS.values()),"candidate path already issued")
    subprocess.run(["mount","-t","tmpfs","-o","size=160m,noswap,mode=1777","tmpfs","/tmp"],check=True)
    for path in (CONTROL, PRICES, WRITERS):
        overlay(Path("/tmp"),path)
        need(subprocess.check_output(["findmnt","-n","-o","FSTYPE","-T",str(path)],text=True).strip()=="overlay",
             "missing private candidate overlay")
    checks={}
    for part in DESTINATIONS:
        _,checks[part]=stage(part,revision)
    head=reference(max(receiver.ROOT.parent.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
                    key=lambda path:path.stat().st_mtime_ns))
    observed=focused(HERE/"fixture_retry73868047.py","--fleet",head["path"])
    operator=runpy.run_path(str(DESTINATIONS["operator"]/"bounded_successor.py"))
    scope,pin=operator["static"]()
    need(pin==receiver.SCOPE and operator["compare"]()==scope["retained_comparison"],
         "retry operator lost the qualified namespace or original retained checkpoint")
    quote=operator["q"].price("start",preliminary=True)
    need(quote["writer"]==writer.OWNER and quote["provider"]==published("price") and quote["fleet"]==head
         and quote["scope"]==receiver.SCOPE and quote["retained170_booking"]==read(receiver.DRAIN)["owner"]
         and quote["prior_drain"]==receiver.DRAIN and quote["fits"] and not quote["writer_ready"]
         and quote["preliminary"] and quote["resource_credit_bytes"]==0,"incorrect before-cutover retry fit")
    held=focused(HERE/"retry73868047_price_fixture.py")
    need(held["held_full_cap_bytes"] == 8 << 30 and not held["native_operations"],"unqualified held gate")
    subprocess.run([sys.executable,"-IB",str(HERE/"test_retry73868047_writer.py")],check=True)
    handoff=focused(writer.DESTINATION/"status_cycle.py","--check-v178-handoff",head["path"],head["sha256"])
    need(handoff["old_owner"]==writer.OWNER and handoff["package"]==published("writer")
         and handoff[price.READY]==receiver.SCOPE and handoff[receiver.PREFIX+"_retry_drain"]==receiver.DRAIN
         and handoff["terminal_private_invocations"][price.UNIT]==receiver.IID
         and price.UNIT not in handoff["protected_private_assignments"],"different V178 handoff")
    plan=save(Path("/tmp/PROPOSED.json"),handoff)
    cutover=focused(HERE/"fixture_writer_cutover.py","exercise","/tmp",input_document=dict(
        proposal=plan,pre=read(writer.OWNER)["new"],old_dir=str(writer.PARENT),new_dir=str(writer.DESTINATION),
        operation_lock=str(LOCK),head=head,cutover_timeout=150))
    need(cutover["exact_cli_exit"]==0 and cutover["fixture_lock_transferred"] and not cutover["production_lock_transferred"],
         "isolated writer handoff refused")
    return dict(schema="horizon-170-73868047-retry-registration-v1",revision=revision,scope=pin,drain=receiver.DRAIN,
                price_parent=PRICE,writer_parent=writer.OWNER,manifests=checks,observer=observed,fleet=head,
                original_invocation=receiver.IID,writer_handoff=True,isolated_start_fit=True,held_full_cap=held["held_full_cap_bytes"],
                cutover=dict(cli_exit=cutover["exact_cli_exit"],private_lock_transferred=cutover["fixture_lock_transferred"]),
                ram_margin=quote["ram_margin"],home_margin=quote["home_margin"],released=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_subparsers(dest="action",required=True)
    modes.add_parser("qualify")
    issue=modes.add_parser("issue")
    issue.add_argument("part",choices=tuple(DESTINATIONS))
    issue.add_argument("qualification",type=Path)
    issue.add_argument("qualification_sha")
    args=parser.parse_args()
    os.umask(0o077)
    need(os.geteuid()==0 and __debug__, "use the private evidence owner")
    revision=declared_revision(args.action=="issue")
    if args.action=="qualify":
        result=qualify(revision)
    else:
        qa=read(dict(path=str(args.qualification),sha256=args.qualification_sha))
        need(qa["schema"]=="horizon-170-73868047-retry-registration-v1" and qa["revision"]==revision
             and qa["price_parent"]==PRICE and qa["writer_parent"]==writer.OWNER
             and qa["scope"]==receiver.SCOPE and qa["drain"]==receiver.DRAIN and qa["isolated_start_fit"]
             and qa["writer_handoff"] and qa["observer"]["retained_terminal"] and not qa["released"]
             and qa["held_full_cap"]==8<<30 and qa["cutover"]==dict(cli_exit=0,private_lock_transferred=True),
             "use the matching isolated retry qualification")
        with LOCK.open("rb") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            result,_=stage(args.part,revision,qa["manifests"][args.part])
    print(json.dumps(result,sort_keys=True),flush=True)


if __name__=="__main__":
    main()
