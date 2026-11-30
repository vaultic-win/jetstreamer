"""Derive the guarded 170 launcher from the tested adjacent operator with a physical lifetime price."""
from pathlib import Path

from derive_ram170_writer import once
from following_prepare import read
import receiver_73800728 as receiver
import writer_73800728 as writer

route = receiver.route
HERE = Path(__file__).resolve().parent
OLD = route.prior.ROOT / "operator-v1"
OLD_SEAL = "fc504dc010819a250cff88535a8743cc268ccde7906308649a1dc2b6ddf8050f"


def members(files):
    result = {name:files[name][0] for name in ("continuation_dispatch.py","ram170_workspace.py","closed_successor.py","following_prepare.py")}
    bindings = dict(ALIAS=route.ALIAS, IID=route.IID, SCOPE=route.SCOPE, PREVIOUS=str(route.PREVIOUS),
                    ROOT=str(route.ROOT), UNIT=route.UNIT)
    result["checkpoint_73800728.py"] = ("from pathlib import Path\n"+"".join(
        f"{name} = Path({value!r})\n" if name in ("ROOT","PREVIOUS") else f"{name} = {value!r}\n"
        for name,value in bindings.items())).encode()
    name = receiver.OLD + "_issuer.py"
    body = files[name][0].decode()
    body = once(body,"from next_hourly170_price import candidate","import funding_73800728 as funding")
    body = body.replace("import "+receiver.OLD+" as route","import checkpoint_73800728 as route")
    body = once(body,"from "+receiver.OLD+" import ALIAS", "from checkpoint_73800728 import ALIAS")
    body = once(body,'BRIDGE = '+repr(route.prior.preceding.UNIT),'BRIDGE = '+repr(route.prior.UNIT))
    body = body.replace(receiver.OLD+"_interface",receiver.READY).replace('hourly170_from_73787145_interface',receiver.OLD_READY)
    body = once(body,receiver.OLD+"_receiver",receiver.PREFIX+"_receiver")
    body = once(body,"--enroll-170-from-73794079",writer.ENROLL)
    spot = "    fit = candidate(whole,proof[\"predecessor\"],proof[\"staged_layout\"],scope_ref,DRAW,phase=phase,route=route)"
    body = once(body,spot,'''    disk = funding.physical(whole,PROVIDER)
    fit = funding.evaluate(whole,scope_ref,proof,disk,phase)
    if phase == "held" and Path(proof["plan_path"]).exists():
        plan = checked(reference(Path(proof["plan_path"])))
        need(plan["unit"] == UNIT and plan["invocation_id"] == checked(fit["actor"])["producer_invocation_id"]
             and plan["archive_inventory"] == disk["inventory"]["inventory"] and plan["minimum_free_bytes"] == fit["guard_floor"],
             "guard changed its inventory or floor")
        fit["phase"] = "post-guard"''')
    result[receiver.PREFIX+"_issuer.py"] = body.encode()
    result["funding_73800728.py"] = (HERE/"funding_73800728.py").read_bytes()
    name = "bounded_successor.py"
    cli = files[name][0].decode()
    cli = once(cli,route.prior.ROOT.name+"/operator-v1",route.ROOT.name+"/operator-v1")
    cli = once(cli,repr(receiver.OLD+"_issuer").replace("'",'"'),repr(receiver.PREFIX+"_issuer"))
    anchor = '    pr=save("ACTUAL_GUARD_PLAN.json",plan)'
    cli = once(cli,anchor,'    plan["archive_inventory"] = fit["physical_disk"]["inventory"]["inventory"]\n'+anchor)
    result[name] = cli.encode()
    name = "continuation_progress.py"
    result[name] = once(files[name][0].decode(),route.prior.ROOT.name,route.ROOT.name).encode()
    return result
