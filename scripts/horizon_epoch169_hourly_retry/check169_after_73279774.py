"""Derive P70/V101 twice from their sealed parents and exercise their sibling projections in memory."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checkpoint169_turnover as deployment
import price169_after_73279774 as prices
import writer169_after_73279774 as writers
from checkpoint169_registration import frozen, json_bytes, need, read, shared
from derive143_bootstrap_retry import read_package
from qualify_checkpoint169 import refused
from registered169_after_73279774 import ACCOUNT, KEY, OLD_KEY, ROUTE, SEVENTH162, Contract


def fingerprint(file_map):
    manifest = deployment.member_values(file_map)
    for name,(raw,mode) in file_map.items():
        if name.endswith(".py"):
            compile(raw, name, "exec")
    return dict(members=len(manifest), manifest_sha256=sha256(json_bytes(manifest)).hexdigest())


def functions(files, module, names, **bindings):
    body = [node for node in ast.parse(files[module+".py"][0]).body
            if isinstance(node, ast.FunctionDef) and node.name in names]
    need({n.name for n in body} == set(names), "missing fixture entry in "+module)
    exec(compile(ast.Module(body=body, type_ignores=[]), module+".py", "exec"), bindings)
    return SimpleNamespace(**{n:bindings[n] for n in names})


def seventh162_cases(contract, price, writer, fleet, ready):
    """Use real projection/assignment logic with in-memory replacements for process and file observations."""
    terminal = ready["seventh162_predecessor"]
    seventh, sixth = (read(ready[name+"_interface"]) for name in ("seventh162", "sixth162"))
    six = fleet[sixth["field"]]
    rows = fleet["actual_active_private_diagnostics"]
    others = [row for row in rows if row["epoch"] != 162]
    canonical = fleet["actual_executing_replays"]
    baseline = dict({k:v for k,v in fleet.items() if k != seventh["field"]}, actual_active_private_diagnostics=others)
    previous169 = fleet[contract.old["field"]]
    identities = {}

    def worker(info, epoch, iid):
        unit = info["unit"]
        actor = dict(producer_unit=unit, producer_invocation_id=iid)
        held = dict(path=str(Path(info["scope"]["path"]).parent/"split-v1/HELD_OWNER.json"),
                    sha256=sha256(json_bytes(actor)).hexdigest())
        identities[held["path"]] = (actor, held)
        return dict(epoch=epoch, phase="worker", producer_invocation_id=iid, held_owner=held, actor=actor,
                    unit=dict(Id=unit, InvocationID=iid, MainPID=str(1000+epoch)), release=True, guard=True,
                    resource_credit_bytes=0, canonical_replay_claimed=False, archive_publication_authorized=False)

    def bound(pin):
        fixture = identities.get(pin["path"])
        return fixture[0] if fixture and fixture[1] == pin else read(pin)

    def observer(field):
        return SimpleNamespace(FIELD=field, active=lambda row: bool(row and row["phase"] != "terminal"),
                               current=lambda view:view.get(field), api=lambda:None,
                               native_end=lambda api, actor:dict(fixture_iid=actor["producer_invocation_id"]))

    sixth_reader = observer(sixth["field"])
    before_seven = SimpleNamespace(UNIT=sixth["unit"], fifth=sixth_reader, current=sixth_reader.current,
                                   receiver=lambda row:sixth_reader if row["unit"]["Id"] == sixth["unit"] else None)
    seventh_reader = observer(seventh["field"])
    route162 = functions(writer, "seventh162_route", ("earlier_fleet", "receiver", "completed_sixth"),
                         prior=before_seven, fifth=seventh_reader, checked=bound, need=need, UNIT=seventh["unit"],
                         IID=six["producer_invocation_id"], TERMINAL=terminal)
    route162.fifth, route162.UNIT, route162.IID = seventh_reader, seventh["unit"], six["producer_invocation_id"]
    # The historical transition owns the signed private siblings. Canonical 146 follows its own roster.
    active = {r["unit"]["Id"]:dict(unit=r["unit"]["Id"], iid=r["unit"]["InvocationID"],
                                  pid=r["unit"]["MainPID"], intent=r["held_owner"]) for r in others}
    closed = {sixth["unit"]:six["producer_invocation_id"], ROUTE.previous_unit:previous169["producer_invocation_id"]}
    def older_assignments(view):
        need(view["actual_active_private_diagnostics"] == others and view["actual_executing_replays"] == canonical
             and view["current_full146"] == fleet["current_full146"], "169 or 162 projection changed an older owner")
        return active.copy(), closed.copy()

    previous = functions(writer, "transition_v100", ("native_assignments",), route=route162, checked=bound,
                         need=need, prior=SimpleNamespace(native_assignments=older_assignments))
    current_reader = observer(ROUTE.field)
    refs = SimpleNamespace(PREVIOUS=contract.previous, PREVIOUS_GRANT=contract.info["previous_grant"],
                           PREVIOUS_HELD=contract.info["previous_held"])
    route169 = functions(writer, KEY+"_route", ("legacy_fleet", "ours", "previous"), FIELD=ROUTE.field, UNIT=ROUTE.unit,
                         checked=bound, need=need, live=current_reader, refs=refs, OLD_IID=ROUTE.previous_iid,
                         prior=SimpleNamespace(FIELD=contract.old["field"], UNIT=ROUTE.previous_unit))
    route169.UNIT, route169.OLD_IID, route169.live = ROUTE.unit, ROUTE.previous_iid, current_reader
    candidate = functions(writer, "transition_v101", ("native_assignments",), prior=previous,
                          route=route169, checked=bound, need=need)
    projected = functions(price, "seventh162_peer", ("prior_fleet",), FIELD=seventh["field"], UNIT=seventh["unit"],
                          ROOT=Path(seventh["scope"]["path"]).parent, need=need)
    peer = dict(read=lambda path:identities[str(path)])
    new162 = worker(seventh, 162, "6"*32)
    new169 = worker(contract.info, 169, "9"*32)
    observed = {}
    for phase in ("worker", "terminal"):
        row = new162 if phase == "worker" else dict(new162, phase=phase, terminal=seventh_reader.native_end(None,new162["actor"]))
        live162 = [row] if phase == "worker" else []
        view = dict(baseline, **{seventh["field"]:row, ROUTE.field:new169},
                    actual_active_private_diagnostics=others + live162 + [new169])
        delegated = route169.legacy_fleet(view)
        need(delegated["actual_active_private_diagnostics"] == others+live162 and delegated[seventh["field"]] == row and
             projected.prior_fleet(peer, delegated) == route162.earlier_fleet(delegated), "lost 162 during 169 projection")
        live, finished = candidate.native_assignments(view)
        expected = active.copy()
        for current in [new169]+live162:
            unit = current["unit"]
            expected[unit["Id"]] = dict(unit=unit["Id"], iid=unit["InvocationID"], pid=unit["MainPID"], intent=current["held_owner"])
        expected_closed = closed if live162 else closed | {seventh["unit"]:row["producer_invocation_id"]}
        need(live == expected and finished == expected_closed and not live.keys() & finished.keys(),
             "changed protected or terminal assignments during 169 turnover")
        observed[phase] = "protected" if live162 else "terminal"
    wrong = dict(new162, producer_invocation_id="f"*32)
    bad = dict(baseline, **{seventh["field"]:wrong}, actual_active_private_diagnostics=others+[wrong])
    observed["price_wrong_invocation"] = refused(lambda:projected.prior_fleet(peer,bad), "different fifth held owner")
    observed["writer_wrong_invocation"] = refused(lambda:candidate.native_assignments(bad), "seventh interval disagrees")
    unguarded = dict(new162, guard=None)
    bad = dict(baseline, **{seventh["field"]:unguarded}, actual_active_private_diagnostics=others+[unguarded])
    observed["writer_missing_guard"] = refused(lambda:candidate.native_assignments(bad), "has not crossed its guard")
    return dict(fixture=observed, signed_private_siblings=sorted(active), signed_canonical_units=[r["unit"]["Id"] for r in canonical])


def checks(contract, price, writer, fleet_ref, ready):
    fleet = read(fleet_ref)
    peer = {"__file__": str(Path("/retained-candidate")/(KEY+"_peer.py"))}
    exec(compile(price[KEY+"_peer.py"][0], peer["__file__"], "exec"), peer)
    reader = dict(bound=read, idle=lambda unit: None)
    retained = peer["custody"](reader, fleet)
    need(retained["terminal"]==contract.previous and retained["grant"]==contract.info["previous_grant"] and
         retained["held"]==contract.info["previous_held"] and retained["lease"]==contract.info["previous_lease"] and
         retained["archive_sha256"]==contract.end["archive"]["sha256"], "candidate price lost the genuine checkpoint")
    wrong = dict(fleet)
    field = contract.old["field"]
    wrong[field] = dict(fleet[field],producer_invocation_id="9"*32)
    bad_iid = refused(lambda:peer["custody"](reader,wrong), "retained 169 inode")
    def bad_grant(pin):
        return dict(read(pin),grant=None) if pin==contract.previous else read(pin)
    without_grant = refused(lambda:peer["custody"](dict(reader,bound=bad_grant),fleet), "retained 169 inode")
    route = functions(writer, KEY+"_route", ("previous",), checked=read, need=need, OLD_IID=ROUTE.previous_iid,
                      refs=SimpleNamespace(PREVIOUS=contract.previous,PREVIOUS_HELD=retained["held"],PREVIOUS_GRANT=retained["grant"]),
                      prior=SimpleNamespace(FIELD=field,UNIT=ROUTE.previous_unit))
    need(route.previous(fleet)==fleet[field],"writer selected a different checkpoint")
    wrong_writer = refused(lambda:route.previous(wrong), "changed preceding 169 interval")
    rows = fleet["actual_active_private_diagnostics"]
    price_view = peer["prior_fleet"](reader, fleet)
    need(price_view==fleet and price_view["actual_active_private_diagnostics"]==rows and
         not any(row["epoch"]==169 for row in rows), "unregistered 169 or missing private sibling")
    closed = {k:fleet[field][k] for k in ("phase","producer_invocation_id","terminal","held_owner")}
    return dict(previous=closed,archive=retained["archive_sha256"],refused=dict(price_iid=bad_iid,
                price_missing_grant=without_grant,writer_iid=wrong_writer),
                existing_private_units=[r["unit"]["Id"] if isinstance(r["unit"],dict) else r["unit"] for r in rows],
                seventh162=seventh162_cases(contract, price, writer, fleet, ready))


def derive(revision, fleet_ref):
    pv,pdir,parent,wv,owner,active,ready=shared.current()
    contract=Contract()
    contract.parents(read(frozen(pdir/"SOURCE.json")), ready)
    price_dir,price = prices.derive(read_package(pdir,parent["sha256"]),parent,revision,contract)
    wdir=Path(ready["package"]["path"]).parent
    inherited=read_package(wdir,ready["package"]["sha256"])
    writer_dir,updates=writers.build(inherited,owner,ready["package"],active,wv,contract)
    writer={k:v for k,v in inherited.items() if k not in ("SOURCE.json","SHA256SUMS")}
    writer.update({n:(b,inherited.get(n,(None,0o444))[1]) for n,b in updates.items()})
    writer["SOURCE.json"]=json_bytes(dict(source_commit=revision,preceding_writer=owner,preceding_package=ready["package"],
        interface=contract.interface,previous=contract.previous,changed=sorted(updates))),0o444
    need((pv,wv,price_dir.name,writer_dir.name)==(69,100,"issued-price-v70","tools-cold168-retry5-failed166-v101-entry146") and
         (len(price),len(writer)) == (90,362) and
         contract.info["reader"]["sha256"]==sha256(writer[KEY+"_status.py"][0]).hexdigest(),"incorrect targets or reader")
    # These native programs and the two independent route implementations must survive byte-for-byte.
    for name in ("fourth143_guard.py","sixth162_peer.py","sixth162_price.py","seventh162_peer.py","seventh162_price.py",
                 "checkpoint169_third_geometry.py","held_guard_floors.py"):
        raw=(pdir/name).read_bytes().replace(bytes(pdir),bytes(price_dir))
        need(price[name][0]==raw, "changed independent price code "+name)
    for name in ("fourth_hourly143.py","transition_v99.py","transition_v100.py","cutover100.py","sixth162_route.py",
                 "seventh162_route.py","seventh162_status.py","seventh162_bindings.py","seventh162_progress.py","seventh162_provider.json"):
        need(writer[name]==inherited[name],"changed independent writer code "+name)
    for name in ("fifth162_runways.py", "price143_floor_retry.py", "fifth162_peer.py"):
        selected = [line for line in (pdir/name).read_bytes().splitlines() if b'"seventh_162_accounting"' in line]
        need(selected and all(line in price[name][0].splitlines() for line in selected), "changed seventh 162 selection in "+name)
    cycle = writer["status_cycle.py"][0]
    transition = writer["transition_v101.py"][0]
    need(b"import seventh162_route as second162_route" in cycle and b"import transition_v100 as prior" in transition
         and ("import "+KEY+"_route as route").encode() in transition
         and b"prior.route.ready_fields(old)" in transition, "changed inherited seventh 162 writer registration")
    ledger=json.loads(price["SOURCE.json"][0])
    need(ledger[KEY+"_interface"]==contract.interface and ledger[KEY+"_held_index_access"]==contract.additional["held_index_access"]
         and ledger[OLD_KEY+"_interface"]==contract.info["previous_interface"] and
         "'"+KEY+"_joint_guard_requirement'" in price["fourth143_account.py"][0].decode() and
         (ACCOUNT+"_accounting") in price["fifth162_runways.py"][0].decode() and
         all(ledger[k] == ready[k] and ledger[k]["sha256"] == digest for k,digest in SEVENTH162.items()),
         "missing joint guard protection or seventh 162 custody")
    return dict(revision=revision,price_parent=parent,writer_parent=owner,writer_parent_package=ready["package"],fleet=fleet_ref,
                price=dict(path=str(price_dir),**fingerprint(price)),writer=dict(path=str(writer_dir),**fingerprint(writer)),
                interface=contract.interface,held_indexes=contract.additional["held_index_access"],checks=checks(contract,price,writer,fleet_ref,ready))


def run(revision, head):
    first=derive(revision,head)
    need(first==derive(revision,head),"non-deterministic registration or changed parents")
    return dict(first,derivations=2,private_mount_qualification=False,producer_started=False,shared_packages_issued=False)


if __name__ == "__main__":
    if len(sys.argv)!=3:
        raise SystemExit("supply the path and SHA-256 of the accepted Anza fleet")
    rev=deployment.revision(following=True,postguard=True,after_73279774=True)
    print(json.dumps(run(rev, dict(path=sys.argv[1],sha256=sys.argv[2])),sort_keys=True),flush=True)
