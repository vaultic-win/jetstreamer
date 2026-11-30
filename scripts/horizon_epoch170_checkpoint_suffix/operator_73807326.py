"""Derive the private 170 successor's launcher from the sealed direct predecessor."""
from pathlib import Path

from derive_ram170_writer import once
import receiver_73807326 as receiver

route=receiver.route
OLD=route.PREVIOUS/"operator-v1"
OLD_SEAL="05c9780f78529b0ffb2c7b7a7a7c470a39176a8c2788768615ec8c13a123c21e"
HERE=Path(__file__).resolve().parent


def members(files):
    return adjacent_members(files, receiver, "hourly170_from_73794079_fifth_interface",
                            ("funding_73807326.py", "funding_73800728.py"))


def adjacent_members(files, receiver, older_interface, funding_modules):
    route = receiver.route
    current = str(route.SLOTS[0])
    previous = str(route.prior.SLOTS[0])
    result = {n:files[n][0] for n in ("continuation_dispatch.py","ram170_workspace.py","closed_successor.py","following_prepare.py")}
    bindings = dict(ALIAS=route.ALIAS, IID=route.IID, SCOPE=route.SCOPE, PREVIOUS=str(route.PREVIOUS),
                    ROOT=str(route.ROOT), UNIT=route.UNIT)
    result[f"checkpoint_{current}.py"] = ("from pathlib import Path\n"+"".join(
        f"{name} = Path({value!r})\n" if name in ("ROOT","PREVIOUS") else f"{name} = {value!r}\n"
        for name,value in bindings.items())).encode()
    old = receiver.OLD
    body = files[old+"_issuer.py"][0].decode()
    body = once(body,f"import funding_{previous} as funding",f"import funding_{current} as funding")
    body = body.replace("checkpoint_"+previous, "checkpoint_"+current)
    body = once(body,"BRIDGE = "+repr(route.prior.prior.UNIT),"BRIDGE = "+repr(route.prior.UNIT))
    body = body.replace(old+"_interface",receiver.READY).replace(older_interface,receiver.OLD_READY)
    body = once(body,old+"_receiver",receiver.PREFIX+"_receiver")
    body = once(body,"--enroll-170-from-"+previous,"--enroll-170-from-"+current)
    result[receiver.PREFIX+"_issuer.py"] = body.encode()
    for n in funding_modules:
        result[n]=(HERE/n).read_bytes()
    cli=files["bounded_successor.py"][0].decode()
    cli=once(cli,route.prior.ROOT.name+"/operator-v1", route.ROOT.name+"/operator-v1")
    cli=once(cli,repr(old+"_issuer"),repr(receiver.PREFIX+"_issuer"))
    result["bounded_successor.py"]=cli.encode()
    progress=files["continuation_progress.py"][0].decode()
    result["continuation_progress.py"]=once(progress,route.prior.ROOT.name,route.ROOT.name).encode()
    return result
