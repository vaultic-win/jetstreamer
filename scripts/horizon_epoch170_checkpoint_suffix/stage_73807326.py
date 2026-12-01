"""Qualify and issue the 170 checkpoint on the actual shared writer and resource price."""
import argparse
import copy
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import stage_adjacent_hourly170 as shared
from following_prepare import need, read, reference, save
from qualify_adjacent_hourly170 import overlay, signature
from qualify_73787145 import child, refuse, cutover_check

def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap-slot", type=int, choices=(73807326, 73814094, 73820715, 73827564, 73834369, 73841166, 73847915, 73854775, 73861391, 73868047), default=73807326)
    parser.add_argument("mode", choices=("fixture","operator-test","price","writer","operator"))
    parser.add_argument("values", nargs="*")
    return parser.parse_args()


args = arguments() if __name__ == "__main__" else None
bootstrap = args.bootstrap_slot if args else 73807326
if bootstrap == 73868047:
    import receiver_73868047 as observer
    import writer_73868047 as writer
    import operator_73868047 as operator
    import funding_73868047 as funding
    import price_73868047 as price
elif bootstrap == 73861391:
    import receiver_73861391 as observer
    import writer_73861391 as writer
    import operator_73861391 as operator
    import funding_73861391 as funding
    import price_73861391 as price
elif bootstrap == 73854775:
    import receiver_73854775 as observer
    import writer_73854775 as writer
    import operator_73854775 as operator
    import funding_73854775 as funding
    import price_73854775 as price
elif bootstrap == 73847915:
    import receiver_73847915 as observer
    import writer_73847915 as writer
    import operator_73847915 as operator
    import funding_73847915 as funding
    import price_73847915 as price
elif bootstrap == 73841166:
    import receiver_73841166 as observer
    import writer_73841166 as writer
    import operator_73841166 as operator
    import funding_73841166 as funding
    import price_73841166 as price
elif bootstrap == 73834369:
    import receiver_73834369 as observer
    import writer_73834369 as writer
    import operator_73834369 as operator
    import funding_73834369 as funding
    import price_73834369 as price
elif bootstrap == 73827564:
    import receiver_73827564 as observer
    import writer_73827564 as writer
    import operator_73827564 as operator
    import funding_73827564 as funding
    import price_73827564 as price
elif bootstrap == 73820715:
    import receiver_73820715 as observer
    import writer_73820715 as writer
    import operator_73820715 as operator
    import funding_73820715 as funding
    import price_73820715 as price
elif bootstrap == 73814094:
    import receiver_73814094 as observer
    import writer_73814094 as writer
    import operator_73814094 as operator
    import funding_73814094 as funding
    import price_73814094 as price
else:
    import receiver_73807326 as observer
    import writer_73807326 as writer
    import operator_73807326 as operator
    import funding_73807326 as funding
    import price_73807326 as price

route = observer.route
need(bootstrap not in (73820715, 73827564, 73834369, 73841166, 73847915, 73854775, 73861391, 73868047) or funding.IID == route.IID, "different predecessor 170 funding invocation")
SCOPE, PACKAGE = price.certificates()
sources = ("stage_73807326.py","funding_73807326.py","price_73807326.py","writer_73807326.py","operator_73807326.py",
           "funding_73800728.py","receiver_73807326.py","hourly170_from_73807326.py","prepare_73807326_bootstrap.py",
           "receiver_73800728.py","hourly170_from_73800728.py","qualify_73800728.py","qualify_73787145.py",
           "fixture_writer_cutover.py","fixture_73794079.py","qualify_adjacent_hourly170.py")
if bootstrap in (73814094, 73820715, 73827564, 73834369, 73841166, 73847915, 73854775, 73861391, 73868047):
    from guard_fixture_73814094 import exercise as guard_fixture
    sources += ("receiver_73814094.py","writer_73814094.py","operator_73814094.py","funding_73814094.py",
                "price_73814094.py","guard_fixture_73814094.py","eighth170_sibling143.py","hourly170_from_73814094.py",
                "prepare_73814094_bootstrap.py","hourly_73807326_reader_build.py")
if bootstrap in (73820715, 73827564, 73834369, 73841166, 73847915, 73854775, 73861391, 73868047):
    sources += ("receiver_73820715.py", "writer_73820715.py", "operator_73820715.py",
                "funding_73820715.py", "price_73820715.py", "hourly170_from_73820715.py",
                "prepare_73820715_bootstrap.py", "hourly_73814094_reader_build.py")
if bootstrap in (73827564, 73834369, 73841166, 73847915, 73854775, 73861391, 73868047):
    sources += ("receiver_73827564.py", "writer_73827564.py", "operator_73827564.py",
                "funding_73827564.py", "price_73827564.py", "hourly170_from_73827564.py",
                "prepare_73827564_bootstrap.py", "hourly_73820715_reader_build.py")
if bootstrap in (73834369, 73841166, 73847915, 73854775, 73861391, 73868047):
    sources += ("receiver_73834369.py", "writer_73834369.py", "operator_73834369.py",
                "funding_73834369.py", "price_73834369.py", "hourly170_from_73834369.py",
                "prepare_73834369_bootstrap.py", "hourly_73827564_reader_build.py")
if bootstrap in (73841166, 73847915, 73854775, 73861391, 73868047):
    sources += ("receiver_73841166.py", "writer_73841166.py", "operator_73841166.py",
                "funding_73841166.py", "price_73841166.py", "hourly170_from_73841166.py",
                "prepare_73841166_bootstrap.py", "hourly_73834369_reader_build.py", "installed_physical.py")
if bootstrap in (73847915, 73854775, 73861391, 73868047):
    sources += ("receiver_73847915.py", "writer_73847915.py", "operator_73847915.py",
                "funding_73847915.py", "price_73847915.py", "hourly170_from_73847915.py",
                "prepare_73847915_bootstrap.py", "hourly_73841166_reader_build.py")
if bootstrap in (73854775, 73861391, 73868047):
    sources += ("receiver_73854775.py", "writer_73854775.py", "operator_73854775.py",
                "funding_73854775.py", "price_73854775.py", "hourly170_from_73854775.py",
                "prepare_73854775_bootstrap.py", "hourly_73847915_reader_build.py")
if bootstrap in (73861391, 73868047):
    sources += ("receiver_73861391.py", "writer_73861391.py", "operator_73861391.py",
                "funding_73861391.py", "price_73861391.py", "hourly170_from_73861391.py",
                "prepare_73861391_bootstrap.py", "hourly_73854775_reader_build.py")
if bootstrap == 73868047:
    sources += ("receiver_73868047.py", "writer_73868047.py", "operator_73868047.py",
                "funding_73868047.py", "price_73868047.py", "hourly170_from_73868047.py",
                "prepare_73868047_bootstrap.py", "hourly_73861391_reader_build.py")
schema = f"horizon-{bootstrap}-joint-qualification-v1"



class Prices:
    @staticmethod
    def derive(files, parent, revision, scope, receiver):
        need(scope == SCOPE and receiver == PACKAGE, "unqualified receiver package")
        return price.derive(files,parent,revision,SCOPE,PACKAGE,read(SCOPE)["predecessor"])[1]


components = (route,observer,Prices,writer,operator)


def state():
    return shared.current(SCOPE["sha256"],route)


def issue(mode, previous_price, previous_writer, qualification=None):
    if qualification:
        proof = read(qualification)
        if bootstrap in (73814094, 73820715, 73827564, 73834369, 73841166, 73847915, 73854775, 73861391, 73868047):
            need(proof["guard_floor_fixture"] is True, "missing 170 guard-floor qualification")
        need(proof["schema"] == schema and proof["scope"] == SCOPE
             and proof["receiver"] == PACKAGE and proof["previous_writer"]["sha256"] == previous_writer
             and proof["cutover"]["exact_cli_exit"] == 0 and proof["cutover"]["fixture_lock_transferred"]
             and not proof["cutover"]["production_lock_transferred"] and proof["projection"]["worker_projected"]
             and len(proof["projection"]["foreign_refusals"]) == 11 and proof["held_registration"]
             and proof["negative_ram"] < 0 and proof["genuine_physical_funding"] and not proof["producer_mutations"],
             "incomplete isolated receiver, price or cadence test")
    else:
        need(not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt") and all(
             subprocess.check_output(["findmnt","-n","-o","FSTYPE","-T",str(p)],text=True).strip() == "overlay"
             for p in (shared.WRITERS,shared.PRICES,route.ROOT)), "use tested issuance or the isolated fixture")
    return shared.stage(mode,SCOPE["sha256"],previous_price,previous_writer,qualification,registration=sys.modules[__name__])


def operator_test(path):
    api = runpy.run_path(str(path/"bounded_successor.py"))
    q = api["q"]
    layout, pin = api["static"]()
    need(api["compare"]() == layout["retained_comparison"] and pin == SCOPE, "foreign closed checkpoint")
    quote = q.price("start",preliminary=True)
    need(quote["scope"] == SCOPE and quote["actor"] is None and not quote["writer_ready"]
         and quote["fits"] and api["funded_guard"](quote,quote["guard_floor"],quote["guard_cap"]),
         "unfunded or premature start")
    # Use the actual matched price and native receiver for both funding boundaries.
    prior, bound_scope = q.scope()
    whole = runpy.run_path(str(q.PROVIDER/"capacity.py"))["complete_roster"](False,active143_for_retry=True)
    original = funding.evaluate(whole,bound_scope,prior,quote["physical_disk"],"start")
    low = dict(quote["physical_disk"],available=quote["required_home"]-1,margin=-1)
    negative = funding.evaluate(whole,bound_scope,prior,low,"start")
    mem = dict(whole,required_ram=whole["available_ram"]+1,ram_margin=-1,fits=False)
    negative_ram = funding.evaluate(mem,bound_scope,prior,quote["physical_disk"],"start")
    early = refuse(q.writer)
    need(original["fits"] and not negative["fits"] and not negative_ram["fits"], "underfunded boundary passed")
    # Materialize a held row on the private overlay and prove the actual roster folds it into one booking.
    fleet = copy.deepcopy(whole)
    actor_path = Path(prior["actor_path"])
    need(subprocess.check_output(["findmnt","-n","-o","FSTYPE","-T",str(actor_path.parent)],text=True).strip()=="overlay",
         "fixture actor is outside the private seal")
    iid="9eacedd4000000000000000000000001"
    actor=save(actor_path,dict(unit=route.UNIT,interface=pin,producer_invocation_id=iid))
    price_pin=save(route.ROOT/"FIXTURE_START_FIT.json",quote)
    intent=save(route.ROOT/"SUCCESSOR_START_INTENT.json",dict(interface=pin,price=price_pin,producer_unit=route.UNIT,
               closed_comparison=prior["retained_comparison"],archive_publication_authorized=False))
    native=fleet["base_169"]["native"]
    native[observer.PREFIX]=dict(phase="held",interface=pin,actor=actor,release=None,invocation=iid)
    native["observed_actors"].append(dict(epoch=170,unit=route.UNIT,invocation_id=iid))
    derived=runpy.run_path(str(q.PROVIDER/price.ROSTER))["register"](q.prior,fleet)
    held=funding.evaluate(derived,bound_scope,prior,quote["physical_disk"],"held")
    module=runpy.run_path(str(q.PROVIDER/price.ROSTER))["receiver"](q.prior)
    need(derived[funding.CURRENT]["intent"] == intent and held["retained170_booking"] == actor
         and held["fits"] and module.gap.physical_funding(held,held["selected_guard_floor"])
         and not module.gap.physical_funding(held,held["selected_guard_floor"]+1), "unqualified postguard funding")
    guard_evidence = {}
    if bootstrap in (73814094, 73820715, 73827564, 73834369, 73841166, 73847915, 73854775, 73861391, 73868047):
        ordinal = {73814094: "eighth", 73820715: "ninth", 73827564: "tenth", 73834369: "eleventh", 73841166: "twelfth", 73847915: "thirteenth", 73854775: "fourteenth", 73861391: "fifteenth", 73868047: "sixteenth"}[bootstrap]
        guard_evidence["guard_floor_fixture"] = guard_fixture(q.PROVIDER, whole, receiver=observer, ordinal=ordinal)
    return dict(**guard_evidence,genuine_physical_funding=True,held_registration=True,negative_disk=negative["home_margin"],
                negative_ram=negative_ram["ram_margin"],premature_enrollment=early,
                available=quote["available_home"],required=quote["required_home"],
                ram_margin=quote["ram_margin"],sibling_guards=quote["physical_disk"]["active"])


def fixture():
    memory_limit = (640 if bootstrap in (73820715, 73827564, 73834369, 73841166, 73847915, 73854775, 73861391, 73868047) else 384) << 20
    group=Path("/sys/fs/cgroup")/Path("/proc/self/cgroup").read_text().strip().split(":",2)[2].lstrip("/")
    need(not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt") and group.name.startswith(f"horizon-170-from{bootstrap}-fixture-")
         and (group/"memory.max").read_text().strip()==str(memory_limit) and (group/"memory.swap.max").read_text().strip()=="0"
         and (group/"cpu.max").read_text().strip()=="100000 100000", "different private fixture limits")
    subprocess.run(["/usr/bin/mount", "--make-rprivate", "/"], check=True)
    scratch=Path("/tmp")
    need("noswap" in subprocess.check_output(["findmnt","-n","-o","OPTIONS","-T",str(scratch)],text=True).strip().split(",")
         and os.statvfs(scratch).f_blocks*os.statvfs(scratch).f_frsize <= 96<<20,"unbounded registration scratch")
    _, pdir, previous, ver, old, owner, active, original=state()
    baseline=runpy.run_path(str(pdir/"capacity.py"))["complete_roster"](False,active143_for_retry=True)
    room=funding.physical(baseline,pdir,candidate=8<<20)
    need(baseline["writer"]==owner and baseline["package"]==previous and room["margin"]>=0
         and baseline["ram_margin"]>=memory_limit and baseline[funding.OLD]["actor"]["phase"]=="terminal"
         and baseline[funding.OLD]["actor"]["invocation"]==route.IID, "metadata fixture funding changed")
    for family in (shared.PRICES,shared.WRITERS,route.ROOT):
        overlay(scratch,family)
    current=issue("price",previous["sha256"],owner["sha256"])
    proposed=issue("writer",current["sha256"],owner["sha256"])
    launcher=issue("operator",current["sha256"],owner["sha256"])
    wd=Path(proposed["path"]).parent
    head=baseline["fleet"]
    data=child(wd/"status_cycle.py",f"--check-v{ver+1}-handoff",head["path"],head["sha256"])
    prior_ready = read(active["ready"])
    need(data["package"]==proposed and data["old_owner"]==owner and data[observer.READY]==SCOPE
         and data[observer.OLD_READY]==route.SCOPE and data["terminal_private_invocations"][route.prior.UNIT]==route.IID
         and route.UNIT not in data["protected_private_assignments"] and data["protected_167_publisher"] is not None
         and all(data.get(k)==v for k,v in prior_ready.items() if k.endswith("_interface"))
         and data["thirteenth162_interface"]==prior_ready["thirteenth162_interface"],"foreign cadence lineage")
    if bootstrap in (73820715, 73827564, 73834369, 73841166, 73847915, 73854775, 73861391, 73868047):
        live, = (row["epoch167_publication"] for row in read(head)["epochs"] if row["epoch"] == 167)
        protected = data["protected_167_publisher"]
        invocation = live["publisher"]["invocation_id"] if live["stage"] == "ready" else live["invocation"]
        need(all(data.get(k)==v for k,v in prior_ready.items() if k.endswith("_hourly143_contract"))
             and protected["invocation"] == invocation,
             "changed registered epoch 143 contract or epoch 167 publisher")
    # Exercise the full new command in a separate interpreter to isolate historical module imports.
    import fixture_writer_cutover
    values=dict(proposal=save(scratch/"HANDOFF.json",data),pre=active["new"],old_dir=str(old),new_dir=str(wd),
                operation_lock=str(shared.LOCK),head=head)
    if bootstrap in (73854775, 73861391, 73868047):
        values["cutover_timeout"] = 120
    cut=json.loads(subprocess.check_output([sys.executable,"-IB",str(fixture_writer_cutover.THIS),"exercise",str(scratch)],
                   input=json.dumps(values),text=True,timeout=180))
    projection=child(HERE/"fixture_73794079.py",wd,head["path"],head["sha256"],observer.PREFIX+"_status")
    result=child(__file__,"--bootstrap-slot",bootstrap,"operator-test",str(Path(launcher["path"]).parent))
    pin=save(route.PREPARATION/f"REGISTRATION_{time.time_ns()}.json",dict(schema=schema,
             previous_price=previous,previous_writer=owner,previous_package=original,revision=shared.source_revision(sources),
             receiver=PACKAGE,scope=SCOPE,members=dict(price=signature(current),writer=signature(proposed),operator=signature(launcher)),
             cutover=cut,projection=projection,handoff=dict(registered=SCOPE,protected=data["protected_private_assignments"],
             terminal=data["terminal_private_invocations"]),fleet=head,worker_started=False,writer_activated=False,
             producer_mutations=False,**result))
    return pin


if __name__=="__main__":
    need(os.geteuid()==0 and __debug__,"run through the private evidence owner")
    os.umask(0o077)
    if args.mode=="operator-test":
        print(json.dumps(operator_test(Path(args.values[0]))))
    else:
        with shared.LOCK.open("rb") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            if args.mode=="fixture":
                result=fixture()
            else:
                need(len(args.values)==4,"give the priced parents and qualified proof")
                p,w,location,digest=args.values
                result=issue(args.mode,p,w,dict(path=location,sha256=digest))
            print(json.dumps(result),flush=True)
