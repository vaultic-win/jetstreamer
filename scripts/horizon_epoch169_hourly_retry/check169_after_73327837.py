"""Derive the next price and writer twice against actual sealed parent packages and a saved fleet price."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import checkpoint169_turnover as deploy
import price169_after_73327837 as prices
import writer169_after_73327837 as writers
from check169_after_73279774 import fingerprint
from check169_after_73293577 import publisher_cases, writer_cases
from checkpoint169_registration import frozen, json_bytes, need, read, shared
from derive143_bootstrap_retry import read_package
from registered169_after_73327837 import ACCOUNT, Contract, KEY, OLD_ACCOUNT, OLD_KEY, ROUTE


def closed_view(fleet, base, contract):
    """Exercise elapsed cadence from the saved two-sided native terminal and the original worker's signed identity."""
    previous = fleet[contract.old["field"]]
    if previous["phase"] == "terminal":
        return fleet, False
    route = contract.route
    charge = base[f"checkpoint_169_{route.previous_first-1}_accounting"]
    owner = charge["owner"]
    rows = fleet["actual_active_private_diagnostics"]
    need([r for r in rows if r["epoch"] == 169] == [previous] and previous["phase"] in ("worker","bootstrap")
         and charge["phase"] == owner["phase"] == "terminal" and charge["charged"]
         and owner["invocation_id"] == previous["producer_invocation_id"] == route.previous_iid
         and owner["actor"] == previous["held_owner"] == contract.info["previous_held"]
         and owner["terminal"] == contract.end["pid1"] and owner["unit"]["Id"] == previous["unit"]["Id"] == route.previous_unit,
         "different stale cadence identity or incomplete actual terminal")
    row = dict(previous,phase="terminal",unit=owner["unit"],terminal=owner["terminal"],worker=None)
    return dict(fleet, **{contract.old["field"]:row}, actual_active_private_diagnostics=[item for item in rows if item != previous]), True


def derive(revision, roster_pin, contract=None, *, price_module=prices, writer_module=writers, publisher_check=None):
    pv,pdir,parent,wv,owner,active,ready=shared.current()
    contract = contract if contract is not None else Contract()
    key, route = contract.key, contract.route
    saved = read(roster_pin)
    base = saved.get("whole_roster", saved)
    need(base["package"] == parent and base["writer"] == owner, "different saved price or current parent")
    fleet, advanced = closed_view(read(base["fleet"]),base,contract)
    ledger = read(frozen(pdir/"SOURCE.json"))
    contract.parents(ledger,ready)
    pfiles = read_package(pdir,parent["sha256"])
    ptarget,price = price_module.derive(pfiles,parent,revision,contract)
    wdir = Path(ready["package"]["path"]).parent
    wfiles = read_package(wdir,ready["package"]["sha256"])
    wtarget,added = writer_module.build(wfiles,owner,ready["package"],active,wv,contract)
    writer = {k:v for k,v in wfiles.items() if k not in ("SOURCE.json","SHA256SUMS")}
    writer.update({n:(b,wfiles.get(n,(None,0o444))[1]) for n,b in added.items()})
    writer["SOURCE.json"] = json_bytes(dict(source_commit=revision,preceding_writer=owner,preceding_package=ready["package"],
                        interface=contract.interface,previous=contract.previous,changed=sorted(added))),0o444
    need(ptarget.name == f"issued-price-v{pv+1}" and wtarget.name == f"tools-cold168-retry5-failed166-v{wv+1}-entry146" and
         contract.info["reader"]["sha256"] == sha256(writer[key+"_status.py"][0]).hexdigest(),"different registration destinations or reader")
    price_changes = {"following_peers.py","after_stop.py","fifth162_runways.py","successor_price.py","price143_floor_retry.py",
                     "capacity.py","fourth143_account.py","SOURCE.json"}
    for name,(raw,mode) in pfiles.items():
        if name != "SHA256SUMS" and name not in price_changes:
            expected = raw.replace(bytes(pdir),bytes(ptarget)) if name.endswith(".py") else raw
            need(price[name] == (expected,mode), "unexpected change to inherited price member "+name)
    need({k:v for k,v in pfiles.items() if k.startswith("tenth162_")} and "publication167.py" in writer
         and all(writer[name]==row for name,row in wfiles.items() if name not in added and name not in ("SHA256SUMS","SOURCE.json")),
         "different sibling account or status reader")
    proof = json.loads(price["SOURCE.json"][0])
    need(proof[key+"_held_index_access"] == contract.additional["held_index_access"] and
         all(proof[name]==value for name,value in ledger.items() if name not in ("prior_shared_price","revision")),
         "different inherited price provenance")
    # Only the isolated fixture has the candidate price installed alongside its
    # authenticated siblings and can take an admissible physical observation.
    for name in (key+"_price.py", key+"_peer.py", f"physical169_{route.first-1}.py", "physical169_checkpoint.py", "physical170_price.py"):
        compile(price[name][0], str(ptarget/name), "exec")
    cadence = writer_cases(writer,contract,fleet,key=key,route_type=route,transition_name=f"transition_v{wv+1}")
    return dict(revision=revision, price_parent=parent, writer_parent=owner, writer_parent_package=ready["package"], fleet=base["fleet"],
                actual_roster=roster_pin, terminal_projection_for_saved_fleet=advanced, previous=contract.previous, interface=contract.interface,
                indexes=contract.additional["held_index_access"], price=dict(path=str(ptarget),**fingerprint(price)),
                writer=dict(path=str(wtarget),**fingerprint(writer)), price_geometry_exercised=False, writer_cases=cadence,
                publisher=(publisher_cases(fleet,base["publication167_allocation"]) if publisher_check is None else
                           publisher_check(wdir,base["publication167_allocation"],fleet=fleet)))


def run(revision, roster):
    result=derive(revision,roster)
    need(result==derive(revision,roster),"nonrepeatable 169 registration")
    return dict(result,derivations=2,private_mount_qualification=False,shared_packages_issued=False,producer_started=False)


if __name__=="__main__":
    if len(sys.argv)!=3:
        raise SystemExit("supply the full saved roster path and SHA-256")
    revision=deploy.revision(following=True,postguard=True,after_73279774=True,after_73286733=True,after_73293577=True,
                            after_73300335=True,after_73307237=True,after_73314141=True,after_73320933=True,after_73327837=True)
    print(json.dumps(run(revision,dict(path=sys.argv[1],sha256=sys.argv[2])),sort_keys=True))
