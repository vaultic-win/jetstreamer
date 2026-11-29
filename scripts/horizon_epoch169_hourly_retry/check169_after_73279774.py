"""Derive both candidate packages twice in memory from the sealed P68/V99 parents."""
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
from registered169_after_73279774 import ACCOUNT, KEY, OLD_ACCOUNT, OLD_KEY, ROUTE, Contract


def fingerprint(file_map):
    manifest = deployment.member_values(file_map)
    for name,(raw,mode) in file_map.items():
        if name.endswith(".py"):
            compile(raw, name, "exec")
    return dict(members=len(manifest), manifest_sha256=sha256(json_bytes(manifest)).hexdigest())


def checks(contract, price, writer, fleet_ref):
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
    route = {"checked":read,"need":need,"OLD_IID":ROUTE.previous_iid,
             "refs": SimpleNamespace(PREVIOUS=contract.previous,PREVIOUS_HELD=retained["held"],PREVIOUS_GRANT=retained["grant"]),
             "prior":SimpleNamespace(FIELD=field,UNIT=ROUTE.previous_unit)}
    body=ast.parse(writer[KEY+"_route.py"][0]).body
    previous, = [n for n in body if isinstance(n,ast.FunctionDef) and n.name=="previous"]
    exec(compile(ast.Module(body=[previous],type_ignores=[]),KEY+"_route.py","exec"),route)
    need(route["previous"](fleet)==fleet[field],"writer selected a different checkpoint")
    wrong_writer = refused(lambda:route["previous"](wrong), "changed preceding 169 interval")
    rows = fleet["actual_active_private_diagnostics"]
    price_view = peer["prior_fleet"](reader, fleet)
    need(price_view==fleet and price_view["actual_active_private_diagnostics"]==rows and
         not any(row["epoch"]==169 for row in rows), "unregistered 169 or missing private sibling")
    closed = {k:fleet[field][k] for k in ("phase","producer_invocation_id","terminal","held_owner")}
    return dict(previous=closed,archive=retained["archive_sha256"],refused=dict(price_iid=bad_iid,
                price_missing_grant=without_grant,writer_iid=wrong_writer),
                existing_private_units=[r["unit"]["Id"] if isinstance(r["unit"],dict) else r["unit"] for r in rows])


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
    need((pv,wv,price_dir.name,writer_dir.name)==(68,99,"issued-price-v69","tools-cold168-retry5-failed166-v100-entry146") and
         contract.info["reader"]["sha256"]==sha256(writer[KEY+"_status.py"][0]).hexdigest(),"incorrect targets or reader")
    # These native programs and the two independent route implementations must survive byte-for-byte.
    for name in ("fourth143_guard.py","sixth162_peer.py","sixth162_price.py","checkpoint169_third_geometry.py","held_guard_floors.py"):
        raw=(pdir/name).read_bytes().replace(bytes(pdir),bytes(price_dir))
        need(price[name][0]==raw, "changed independent price code "+name)
    for name in ("fourth_hourly143.py","transition_v99.py","sixth162_route.py"):
        need(writer[name]==inherited[name],"changed independent writer code "+name)
    ledger=json.loads(price["SOURCE.json"][0])
    need(ledger[KEY+"_interface"]==contract.interface and ledger[KEY+"_held_index_access"]==contract.additional["held_index_access"]
         and ledger[OLD_KEY+"_interface"]==contract.info["previous_interface"] and
         "'"+KEY+"_joint_guard_requirement'" in price["fourth143_account.py"][0].decode() and
         (ACCOUNT+"_accounting") in price["fifth162_runways.py"][0].decode(), "missing joint guard protection")
    return dict(revision=revision,price_parent=parent,writer_parent=owner,writer_parent_package=ready["package"],fleet=fleet_ref,
                price=dict(path=str(price_dir),**fingerprint(price)),writer=dict(path=str(writer_dir),**fingerprint(writer)),
                interface=contract.interface,held_indexes=contract.additional["held_index_access"],checks=checks(contract,price,writer,fleet_ref))


def run(revision, head):
    first=derive(revision,head)
    need(first==derive(revision,head),"non-deterministic registration or changed parents")
    return dict(first,derivations=2,private_mount_qualification=False,producer_started=False,shared_packages_issued=False)


if __name__ == "__main__":
    if len(sys.argv)!=3:
        raise SystemExit("supply the path and SHA-256 of the accepted Anza fleet")
    rev=deployment.revision(following=True,postguard=True,after_73279774=True)
    print(json.dumps(run(rev, dict(path=sys.argv[1],sha256=sys.argv[2])),sort_keys=True),flush=True)
