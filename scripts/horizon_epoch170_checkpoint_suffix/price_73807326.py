"""Fold the next epoch 170 replay and its retained reservation into the current fleet."""
import ast
import json
from pathlib import Path

import receiver_73807326 as receiver
from derive_ram170_writer import once
from following_prepare import need, read, reference
from stage_adjacent_hourly170 import frozen

route, PREFIX, OLD = receiver.route, receiver.PREFIX, receiver.OLD
ROSTER = PREFIX+"_roster.py"
OLD_ROSTER_SHA = "a42c3f83b5aea0ecc91779251e7e312dfe231e7f24e250769dd2f692b21d0e7d"


def certificates(receiver=receiver):
    route = receiver.route
    scope = frozen(receiver.INTERFACE)
    record = frozen(route.ROOT/"OBSERVER_QA.json")
    qa = read(record)
    need(qa["interface"]==scope and qa["predecessor"]==route.SCOPE and
         qa["predecessor_terminal"]["INVOCATION_ID"]==route.IID and
         qa["predecessor_actor"]==route.restore.reader.bindings()["actor"] and
         read(scope)["expected_producer_unit"]==route.UNIT and not qa["producer_started"] and
         qa["package"]==frozen(route.ROOT/"observer-modules-v1/deployment-seal-receipt.json"),
         "different terminal or 170 observer")
    return scope, qa["package"]


def roster(raw, scope, package):
    from hashlib import sha256
    need(sha256(raw).hexdigest()==OLD_ROSTER_SHA, "different incumbent 170 resource census")
    text=once(raw.decode(),"SCOPE = "+repr(route.SCOPE),"SCOPE = "+repr(scope))
    text=once(text,"RECEIVER = "+repr(receiver.PACKAGE),"RECEIVER = "+repr(package))
    # Protect both new pins while renaming the current and predecessor fields.
    text=(text.replace(route.prior.UNIT,route.UNIT).replace(route.prior.ROOT.name,route.ROOT.name)
          .replace("170_from_73800728","170_from_73807326"))
    text=once(text,repr("hourly170_from_73794079_accounting"),repr(OLD+"_accounting"))
    text=once(text,repr(route.prior.IID),repr(route.IID))
    anchor='              and native["hourly170_from_73794079_residency"]["realized_bytes"] == 0'
    return once(text,anchor,'              and native["'+OLD+'_residency"]["realized_bytes"] == 0\n'+anchor)


def derive(files,parent,revision,scope,package,terminal):
    directory=Path(parent["path"]).parent
    dest=directory.with_name("issued-price-v"+str(int(directory.name.removeprefix("issued-price-v"))+1))
    ledger=json.loads(files["SOURCE.json"][0])
    need(ledger[OLD+"_interface"]==route.SCOPE and ledger[OLD+"_receiver"]==receiver.PACKAGE
         and ROSTER not in files and PREFIX+"_interface" not in ledger, "different preceding resource ownership")
    out={n:(b.replace(bytes(directory),bytes(dest)) if n.endswith(".py") else b,m) for n,(b,m) in files.items()
         if n not in ("SHA256SUMS","SOURCE.json")}

    def edit(name, old, new):
        data,mode=out[name]
        out[name]=once(data.decode(),old,new).encode(),mode

    def append(name,old,new):
        edit(name,old,old+"\n"+new)

    name="after_stop.py"
    anchor="    effective = live_current170 or live_next_slot or live_slot170 or active_adjacent170 or active_next_hourly or active_hourly or live_successor"
    edit(name,anchor,f"""    seventh170_ops = runpy.run_path(str(directory/{ROSTER!r}))
    seventh170 = seventh170_ops['owner'](core,fleet)
    live_seventh170 = seventh170 if seventh170 and seventh170['phase'] != 'terminal' else None
    core.need(not seventh170 or (current170 and current170['phase'] == 'terminal'
              and current170['interface'] == {route.SCOPE!r} and current170['invocation'] == {route.IID!r}
              and not (live_current170 or live_next_slot or live_slot170 or active_adjacent170 or active_next_hourly or active_hourly or live_successor)),
              'overlapping or unrelated private 170 owners')
"""+anchor.replace("= ","= live_seventh170 or "))
    anchor="    current170_before = residency['sample'](core,current170_view,current170)"
    append(name,anchor,"    seventh170_view = {'receiver': seventh170_ops['receiver']}\n"
                        "    seventh170_before = residency['sample'](core,seventh170_view,seventh170)")
    append(name,f"    native['{OLD}'] = current170",f"    native['{PREFIX}'] = seventh170")
    anchor="    current170_ops['apply_residency'](core,native,residency,current170_before,current170_after)"
    append(name,anchor,"    seventh170_after = residency['sample'](core,seventh170_view,seventh170)\n"
                       "    seventh170_ops['apply_residency'](core,native,residency,seventh170_before,seventh170_after)")
    anchor="              and current170_ops['stable'](current170_ops['owner'](core,fleet))==current170_ops['stable'](current170)"
    append(name,anchor,anchor.replace("current170","seventh170"))
    name="successor_price.py"
    first=f'        if gap170 and gap170["unit"] == "{route.prior.UNIT}"'
    section=out[name][0].decode().split(first,1)[1].split("        elif ",1)[0]
    original=first+section
    new=original.replace(route.prior.UNIT,route.UNIT).replace(OLD+"_roster.py",ROSTER)
    edit(name,original,new+original.replace("        if gap170","        elif gap170",1))
    edit(name,repr(route.prior.UNIT)+"):",repr(route.prior.UNIT)+", "+repr(route.UNIT)+"):")
    prior_file=repr(OLD+"_roster.py")
    edit("capacity.py",prior_file+",",prior_file+","+repr(ROSTER)+",")
    anchor=f"    registered = runpy.run_path(str(STOPPED.parent/{prior_file}))['register'](core,registered)"
    append("capacity.py",anchor,anchor.replace(prior_file,repr(ROSTER)))
    anchor=f"    current_170=whole['{OLD}_accounting']['actor']"
    edit("fourth143_account.py",anchor,f"    current_170=whole['{PREFIX}_accounting']['actor'] or "+anchor.split("=",1)[1])
    out[ROSTER]=roster(files[OLD+"_roster.py"][0],scope,package).encode(),0o444
    ledger.update(revision=revision,prior_shared_price=parent)
    ledger.update({PREFIX+"_interface":scope,PREFIX+"_receiver":package,PREFIX+"_terminal":terminal})
    out["SOURCE.json"]=(json.dumps(ledger,indent=2,sort_keys=True)+"\n").encode(),0o444
    for n,(src,_) in out.items():
        if n.endswith(".py"): ast.parse(src,filename=n)
    return dest,out
