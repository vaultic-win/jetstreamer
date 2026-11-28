"""Exercise the adjacent 170 package and sole-writer handoff in an isolated mount namespace."""
import argparse
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import stage_adjacent_hourly170 as deploy
from following_prepare import need, read, reference, save


def overlay(scratch, family):
    lower, upper, work = (scratch / (family.name + "-" + x) for x in ("lower","upper","work"))
    for p in (lower,upper,work):
        p.mkdir(mode=0o700)
    def mount(*args):
        subprocess.run(["/usr/bin/mount",*map(str,args)],check=True,stdout=subprocess.DEVNULL)
    mount("--bind",family,lower)
    mount("-t","overlay","overlay","-o",f"lowerdir={lower},upperdir={upper},workdir={work}",family)
    for original in lower.iterdir():
        mount("--bind",original,family/original.name)
        need(original.samefile(family/original.name),"changed existing deployment inode "+str(original))


def signature(pin):
    package=read(pin)
    return {r["name"]: dict(sha256=r["sha256"], mode=r["mode"]) for r in package["members"]}


def qualify(scope_sha, price_sha, owner_sha, result_path):
    need(not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt"),"qualification requires private mounts")
    stage=Path("/tmp")
    fs=os.statvfs(stage)
    options=subprocess.check_output(["findmnt","-n","-o","FSTYPE,OPTIONS","-T",stage],text=True).split()
    need(options[0]=="tmpfs" and "noswap" in options[1].split(",") and fs.f_frsize*fs.f_blocks<=96<<20,
         "qualification needs a bounded noswap scratch")
    scope,old,prior,n,writer,wref,active,package=deploy.current(scope_sha)
    need(prior["sha256"]==price_sha and wref["sha256"]==owner_sha,"different starting writer or price")
    for family in (deploy.PRICES,deploy.WRITERS,deploy.route.ROOT):
        overlay(stage,family)
    scope,pdir,pseal,n,wdir,owner,active,package=deploy.current(scope_sha)
    receipt=deploy.stage("price",scope_sha,price_sha,owner_sha)
    new=Path(receipt["path"]).parent
    roster=runpy.run_path(str(new/"capacity.py"))["whole_roster"]()
    core=runpy.run_path(str(new/"continuation_price.py"))["prior"]
    adapter=runpy.run_path(str(new/"adjacent_hourly170_roster.py"))
    callback=adapter["receiver"](core)
    interface=callback.interface()
    need(callback.INTERFACE==scope and callback.UNIT==deploy.route.UNIT
         and callback.gap.GUARD_ROOT==interface["run"] and callback.gap.ALIAS==deploy.route.ALIAS
         and callback.contract.checked(interface["predecessor"])["closed_comparison"]==callback.contract.checkpoint(interface)
         and callback.contract.stopped_owner(core.bound(roster["fleet"]))["native_terminal"]["INVOCATION_ID"]==deploy.route.IID,
         "deployed private receiver does not bind the actual namespace and preceding signed terminal")
    prior_row=roster["next_hourly170_accounting"]
    current=roster["adjacent_hourly170_accounting"]
    need(roster["package"]==receipt and roster["writer"]==owner and not roster["resource_credit_bytes"]
         and current["scope"]==scope and current["actor"] is current["intent"] is None
         and current["additional_home"]==current["additional_ram"]==current["resident_credit"]==0
         and prior_row["actor"]["invocation"]==deploy.route.IID and prior_row["actor"]["phase"]=="terminal"
         and prior_row["actor"]["interface"]==deploy.route.SCOPE and prior_row["resident_credit"]==0
         and roster["fourth_162_accounting"]["phase"]=="terminal" and roster["private_verification167"]
         and roster["successor_169_accounting"]["charged"] and "publication168_allocation" in roster
         and "third_hourly_143_accounting" in roster,"lost incumbent, predecessor or new idle reservation")
    writer_pin=deploy.stage("writer",scope_sha,receipt["sha256"],owner_sha)
    op=deploy.stage("operator",scope_sha,receipt["sha256"],owner_sha)
    program=Path(writer_pin["path"]).with_name("status_cycle.py")
    fleet=roster["fleet"]
    handoff=json.loads(subprocess.check_output([sys.executable,"-IB",str(program),f"--check-v{n+1}-handoff",
                                                fleet["path"],fleet["sha256"]],text=True,timeout=120))
    need(handoff["old_owner"]==owner and handoff["package"]==writer_pin and handoff["fleet"]==fleet
         and handoff["next_hourly170_interface"]==deploy.route.SCOPE and handoff["adjacent_hourly170_interface"]==scope
         and handoff["terminal_private_invocations"][deploy.route.prior.UNIT]==deploy.route.IID
         and deploy.route.UNIT not in handoff["protected_private_assignments"],"unbound native writer handoff")
    cli=runpy.run_path(str(Path(op["path"]).with_name("bounded_successor.py")))
    actual_scope, bound=cli["static"]()
    need(bound==scope and cli["compare"]()==actual_scope["retained_comparison"],"guarded native entry lost the source")
    issuer=cli["q"]
    quote=issuer.price("start",preliminary=True)
    need(quote["scope"]==scope and quote["provider"]==receipt and quote["writer"]==owner
         and quote["guard_cap"]==(8<<30)-(64<<20) and quote["producer_memory_max"]==56<<30
         and quote["guard_memory_max"]==1<<30 and quote["additional_input_bytes"]==0 and not quote["resource_credit_bytes"],
         "private guarded quote differs from the sealed declaration")
    from next_hourly170_price import adjacent_runways
    underwater=dict(roster,available_home=quote["guard_floor"]-1,home_margin=-1,fits=False)
    previous=read(prior_row["actor"]["guard_plan"])
    negative=adjacent_runways(underwater,quote,previous,quote["drawdown_allowance"])
    need(not negative["fits"] and negative["home_margin"]<0, "underfunded guarded turnover accepted")
    failure=None
    try:
        issuer.writer()
    except (ValueError, FileNotFoundError, KeyError) as rejected:
        failure=str(rejected)
    need(failure is not None,"unregistered live writer could enroll the held gate")
    checks=dict(price=signature(receipt), writer=signature(writer_pin), operator=signature(op))
    return save(result_path, dict(scope=scope, previous_price=prior, previous_writer=wref, revision=deploy.source_revision(),
        members=checks, fleet=fleet, new_scope=bound, handoff=dict(registered=handoff["adjacent_hourly170_interface"],
        assignments=handoff["protected_private_assignments"],terminals=handoff["terminal_private_invocations"]),
        ordinary_roster=dict(predecessor=prior_row,new_owner=current,epoch162=roster["fourth_162_accounting"]["phase"],
            epoch167=roster["private_verification167"]["phase"],epoch168=roster["publication168_allocation"]["owner"]["phase"],
            epoch169=roster["successor_169_accounting"]["phase"],epoch143=roster["third_hourly_143_accounting"]["phase"]),
        candidate={k:quote[k] for k in ("required_home","home_margin","ram_margin","fits","guard_floor","guard_cap",
                                         "protected_peer_output","protected_143_remaining")},
        negative_disk=negative["home_margin"], premature_enrollment=failure, worker_started=False, writer_activated=False))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("interface_sha256")
    parser.add_argument("price_sha256")
    parser.add_argument("owner_sha256")
    parser.add_argument("receipt",type=Path)
    args=parser.parse_args()
    os.umask(0o077)
    print(json.dumps(qualify(args.interface_sha256,args.price_sha256,args.owner_sha256,args.receipt)),flush=True)
