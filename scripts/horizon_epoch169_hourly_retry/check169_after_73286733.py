"""Derive P73/V105 twice and test both against one signed P72/V104 fleet and price."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import adopt167_169 as publisher
import checkpoint169_turnover as deploy
import following169_retry_fixture as qualification
import price169_after_73286733 as prices
import writer169_after_73286733 as writers
from check169_after_73279774 import fingerprint, functions
from checkpoint169_registration import frozen, json_bytes, need, read, shared
from derive143_bootstrap_retry import read_package
from qualify_checkpoint169 import refused
from registered169_after_73286733 import ACCOUNT, EIGHTH162, KEY, OLD_ACCOUNT, OLD_KEY, ROUTE, Contract


def module(files, file, directory):
    source = files[file][0]
    scope = {"__file__":str(directory/file)}
    exec(compile(source,scope["__file__"],"exec"),scope)
    return scope


def publisher_cases(fleet, allocation):
    native = allocation["owner"]
    closure = read(native["closure"]) if native["phase"] == "closed" else None
    sample = dict(actor=closure["actor"] if closure else native["actor"], invocation=publisher.IID, phase=native["phase"],
                  terminal=closure["event"] if closure else native.get("event"))
    identity = publisher.from_sample(fleet,sample,read,need)
    observed = publisher.accounting(allocation,identity,read,need)
    wrong_actor = dict(sample,actor=publisher.ATTEMPT)
    checks = dict(foreign_actor=refused(lambda:publisher.from_sample(fleet,wrong_actor,read,need),"different epoch 167 publisher"),
                  missing_charge=refused(lambda:publisher.accounting(dict(allocation,additional_home=1),identity,read,need),
                                         "incorrect epoch 167 publication charge"))
    # Keep the real native actor and immutable attempt in both prospective endpoint shapes.
    terminal = dict(boot=publisher.BOOT,invocation=publisher.IID,id=publisher.GOOD,time="1",cursor="fixture")
    closed = dict(actor=publisher.ACTOR,attempt=publisher.ATTEMPT,event=terminal,verified_native_ready_pair=True)
    ref = dict(path=publisher.ADMISSION+"CLOSED.json",sha256=sha256(json_bytes(closed)).hexdigest())
    checked = lambda pin: closed if pin == ref else read(pin)
    paid = dict(allocation,charged=True,additional_home=16<<20,owner=dict(phase="running",actor=publisher.ACTOR,
                attempt=publisher.ATTEMPT,native=read(publisher.ACTOR)["native"]))
    drained = dict(allocation,charged=False,additional_home=0,owner=dict(phase="closed",credit=0,closure=ref))
    phases = [publisher.accounting(row,identity,checked,need) for row in (paid,drained)]
    wrong = dict(paid,owner=dict(paid["owner"],native=dict(paid["owner"]["native"],MainPID="0")))
    checks["wrong_live_pid"]=refused(lambda:publisher.accounting(wrong,identity,checked,need),"different live epoch 167 publisher")
    checks["unverified_closure"]=refused(lambda:publisher.accounting(drained,identity,lambda pin:dict(closed,verified_native_ready_pair=False),need),
                                          "different epoch 167 publication closure")
    need(all(checks.values()) and [row["charged"] for row in phases] == [True, False], "incomplete publisher cases")
    return dict(observed=observed, synthetic_phases=phases, refused=checks)


def price_cases(price, directory, contract, base, fleet, *, account=ACCOUNT, prior_account=OLD_ACCOUNT, key=KEY, route=ROUTE, observed_fleet=None):
    peer = module(price,key+"_peer.py",directory)
    reader = dict(bound=read,idle=lambda unit:None)
    custody = peer["custody"](reader,fleet)
    need(custody["terminal"] == contract.previous and custody["previous_invocation"] == route.previous_iid
         and custody["archive_sha256"] == contract.end["archive"]["sha256"] and peer["prior_fleet"](reader,fleet) == fleet,
         "169 predecessor or price projection changed")
    proposed = deepcopy(base)
    native = proposed["base_169"]["native"]
    sample = dict(phase="precharged",owner=None,previous=custody,enrollment=None,enrolled=False,floor=0,resident=0,remaining=4<<30)
    # The original 172 finalizer discount is applied after the two-sample 169 observation.
    finalizer_paid = native["original172_parent_residency"]["realized_bytes"]
    native["required_ram"] += finalizer_paid
    native["ram_margin"] -= finalizer_paid
    peer["apply"](native,sample,sample)
    native["required_ram"] -= finalizer_paid
    native["ram_margin"] += finalizer_paid
    peer["checked_reserve"](proposed,True)
    lane = proposed[account+"_accounting"]
    need(lane["additional_home"] == (4<<30)+(64<<20) and proposed["required_home"] == base["required_home"]+lane["additional_home"]
         and lane["additional_ram"] == lane["additional_cpu"] == lane["resident_bytes"] == 0
         and proposed[prior_account+"_accounting"] == base[prior_account+"_accounting"]
         and proposed["publication167_allocation"] == base["publication167_allocation"], "changed protected accounting")
    # Reuse the signed sibling runways and apply only the new lane to the policy test.
    # The production fixture derives all physical floors independently under its own native booking.
    runway = proposed["fifth162_simultaneous_runways"]
    need(runway["epoch169"] == 0, "occupied incumbent 169 runway")
    runway["epoch169"] = lane["remaining_output"]
    runway["total"] += runway["epoch169"]
    proposed[key+"_joint_guard_requirement"] = runway["minimum_floor"]+runway["total"]
    quote, checks = qualification.cases(proposed,peer,module(price,key+"_price.py",directory),
                                        module(price,"fifth162_runways.py",directory),base["fleet"],contract,observed_fleet=observed_fleet)
    return dict(predecessor=custody, additional_home=lane["additional_home"],checks=checks,
                simulated_quote={key:quote[key] for key in ("fits","home_margin","ram_margin")})


def writer_cases(writer, contract, fleet, *, key=KEY, route_type=ROUTE, transition_name="transition_v105"):
    prior = SimpleNamespace(FIELD=contract.old["field"], UNIT=route_type.previous_unit)
    live = SimpleNamespace(active=lambda row:bool(row and row["phase"] != "terminal"), current=lambda f:f.get(route_type.field))
    refs = SimpleNamespace(PREVIOUS=contract.previous,PREVIOUS_HELD=contract.info["previous_held"],PREVIOUS_GRANT=contract.info["previous_grant"])
    held = dict(producer_unit=route_type.unit,producer_invocation_id="1"*32)
    tag = dict(path=str(route_type.base/"split-v1/HELD_OWNER.json"),sha256=sha256(json_bytes(held)).hexdigest())
    def checked(pin):
        return held if pin == tag else read(pin)
    route = functions(writer,key+"_route",("legacy_fleet","ours","previous"),live=live,refs=refs,prior=prior,
                      checked=checked,need=need,FIELD=route_type.field,UNIT=route_type.unit,OLD_IID=route_type.previous_iid)
    route.UNIT,route.OLD_IID,route.live=route_type.unit,route_type.previous_iid,live
    actual = route.previous(fleet)
    active = fleet["actual_active_private_diagnostics"]
    protected = {}
    for row in active:
        actor_pin = row.get("held_owner") or row["actor_ref"]
        unit = row["unit"]
        actor = checked(actor_pin)
        if row["epoch"] == 147:
            owner = actor["actor"]
            need(row["actor"] == dict(owner, producer_pid=owner["pid"])
                 and owner["unit"] == unit["Id"]
                 and owner["invocation"] == row["producer_invocation_id"] == unit["InvocationID"]
                 and str(owner["pid"]) == unit["MainPID"]
                 and actor["observer_config"] == row["observer_config"]
                 and actor["guard_plan"] == row["guard_plan"], "different epoch 147 saved owner")
        else:
            need(actor == row["actor"] and actor["producer_invocation_id"] == unit["InvocationID"],
                 "different sibling actor or invocation in saved fleet")
        protected[unit["Id"]] = dict(unit=unit["Id"], iid=unit["InvocationID"], pid=unit["MainPID"], intent=actor_pin)
    def previous(view):
        need(view==fleet, "169 projection changed signed siblings or canonical producers")
        return protected.copy(),{route_type.previous_unit:route_type.previous_iid}
    transition = functions(writer,transition_name,("native_assignments",),route=route,prior=SimpleNamespace(native_assignments=previous),
                           prior_assignments=previous, checked=checked, need=need)
    parked,closed = transition.native_assignments(fleet)
    row = dict(epoch=169,phase="worker",unit=dict(Id=route_type.unit,InvocationID=held["producer_invocation_id"],MainPID="123"),
               producer_invocation_id=held["producer_invocation_id"],held_owner=tag,actor=held,guard=True,release=True,
               canonical_replay_claimed=False,archive_publication_authorized=False,resource_credit_bytes=0)
    with_worker = dict(fleet,**{route_type.field:row},actual_active_private_diagnostics=active+[row])
    running,still_closed = transition.native_assignments(with_worker)
    need(parked==protected and closed==still_closed and closed[route_type.previous_unit]==actual["producer_invocation_id"]
         and running==protected|{route_type.unit:dict(unit=route_type.unit,iid=row["producer_invocation_id"],pid="123",intent=tag)}
         and route.legacy_fleet(route.legacy_fleet(with_worker)) == fleet,"changed native 169 turnover or protected assignments")
    bad = dict(row,guard=None)
    without_guard = dict(fleet,**{route_type.field:bad},actual_active_private_diagnostics=active+[bad])
    return dict(private_siblings=sorted(protected),canonical=[r["unit"]["Id"] for r in fleet["actual_executing_replays"]],
                terminal_invocation=actual["producer_invocation_id"],unguarded=refused(lambda:transition.native_assignments(without_guard),
                                                                                     "crossing its release"))


def derive(revision, roster_pin):
    pv,pdir,parent,wv,owner,active,ready=shared.current()
    contract = Contract()
    base = read(roster_pin)
    need(base["package"]==parent and base["writer"]==owner and (pv,wv)==(72,104), "different roster or current parent")
    fleet = read(base["fleet"])
    ledger=read(frozen(pdir/"SOURCE.json"))
    contract.parents(ledger,ready)
    pfiles=read_package(pdir,parent["sha256"])
    ptarget, price=prices.derive(pfiles,parent,revision,contract)
    wdir=Path(ready["package"]["path"]).parent
    wfiles=read_package(wdir,ready["package"]["sha256"])
    wtarget,added=writers.build(wfiles,owner,ready["package"],active,wv,contract)
    writer={k:v for k,v in wfiles.items() if k not in ("SOURCE.json","SHA256SUMS")}
    writer.update({n:(b,wfiles.get(n,(None,0o444))[1]) for n,b in added.items()})
    writer["SOURCE.json"]=json_bytes(dict(source_commit=revision,preceding_writer=owner,preceding_package=ready["package"],
        interface=contract.interface,previous=contract.previous,changed=sorted(added))),0o444
    need(ptarget.name=="issued-price-v73" and wtarget.name=="tools-cold168-retry5-failed166-v105-entry146"
         and contract.info["reader"]["sha256"]==sha256(writer[KEY+"_status.py"][0]).hexdigest(),
         "different source destinations or reader")
    for name in ("eighth162_peer.py","eighth162_price.py","seventh162_peer.py","seventh162_price.py","fourth143_guard.py",
                 "checkpoint169_third_geometry.py","held_guard_floors.py",OLD_KEY+"_peer.py",OLD_KEY+"_price.py"):
        need(price[name][0]==pfiles[name][0].replace(bytes(pdir),bytes(ptarget)), "changed retained price module "+name)
    for name in ("publication167.py","publication167_bindings.py","eighth162_route.py","seventh162_route.py","transition_v104.py",
                 "transition_v103.py","cutover104.py","fourth_hourly143.py"):
        need(writer[name]==wfiles[name], "changed retained writer module "+name)
    tail = b"    publication = Path("
    need(price["capacity.py"][0].split(tail)[1]==pfiles["capacity.py"][0].split(tail)[1], "changed native publisher accounting")
    shared_source = json.loads(price["SOURCE.json"][0])
    need(shared_source[KEY+"_interface"]==contract.interface and shared_source[KEY+"_held_index_access"]==contract.additional["held_index_access"]
         and shared_source["publication167"]==ledger["publication167"] and all(shared_source[k]==ready[k] for k in EIGHTH162),
         "changed projected contracts")
    return dict(revision=revision, price_parent=parent, writer_parent=owner, writer_parent_package=ready["package"], fleet=base["fleet"],
                actual_roster=roster_pin, interface=contract.interface,indexes=contract.additional["held_index_access"],
                price=dict(path=str(ptarget),**fingerprint(price)), writer=dict(path=str(wtarget),**fingerprint(writer)),
                price_cases=price_cases(price,pdir,contract,base,fleet),writer_cases=writer_cases(writer,contract,fleet),
                publisher=publisher_cases(fleet,base["publication167_allocation"]))


def run(revision, roster):
    result=derive(revision,roster)
    need(result==derive(revision,roster),"nonrepeatable 169 controller derivation")
    return dict(result,derivations=2,private_mount_qualification=False,shared_packages_issued=False,producer_started=False)


if __name__=="__main__":
    if len(sys.argv)!=3:
        raise SystemExit("supply the full P72/V104 roster path and SHA-256")
    revision=deploy.revision(following=True,postguard=True,after_73279774=True,after_73286733=True)
    print(json.dumps(run(revision,dict(path=sys.argv[1],sha256=sys.argv[2])),sort_keys=True))
