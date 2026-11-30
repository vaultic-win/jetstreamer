"""Register the eighth epoch 170 owner, guard floor and reused seventh booking."""
import ast
from hashlib import sha256
import json
from pathlib import Path

from derive_ram170_writer import once
from following_prepare import need
from price_73807326 import certificates as checked_receiver
import receiver_73814094 as receiver

route, PREFIX, OLD = receiver.route, receiver.PREFIX, receiver.OLD
ROSTER = PREFIX + "_roster.py"
PREVIOUS_ROSTER_SHA = "6cad9e831b7fe3d101c386618cd2cecaa4224b8dfa54a442a2671c1262c03d65"


def certificates():
    return checked_receiver(receiver)


def roster(source, scope, package):
    need(sha256(source).hexdigest() == PREVIOUS_ROSTER_SHA, "different seventh roster")
    older = route.prior.PREVIOUS_ACCOUNT
    body = source.decode().replace(route.prior.UNIT, route.UNIT).replace(route.prior.ROOT.name, route.ROOT.name)
    body = body.replace(OLD, PREFIX)
    # The path in each pinned reference moved above; bind the exact receiver and scope digests.
    for before, after in ((route.SCOPE, scope), (receiver.PACKAGE, package)):
        projected = dict(before, path=before["path"].replace(route.prior.ROOT.name, route.ROOT.name))
        body = once(body, repr(projected), repr(after))
    body = once(body, repr(older+"_accounting"), repr(OLD+"_accounting"))
    body = once(body, repr(route.prior.IID), repr(route.IID))
    previous_zero = f'              and native["{older}_residency"]["realized_bytes"] == 0'
    return once(body, previous_zero, previous_zero.replace(older, OLD) + "\n" + previous_zero)


def derive(files, parent, revision, scope, package, terminal):
    directory = Path(parent["path"]).parent
    target = directory.with_name("issued-price-v"+str(int(directory.name.removeprefix("issued-price-v"))+1))
    ledger = json.loads(files["SOURCE.json"][0])
    need(ledger[OLD+"_interface"] == route.SCOPE and ledger[OLD+"_receiver"] == receiver.PACKAGE
         and ROSTER not in files and PREFIX+"_interface" not in ledger, "different preceding 170 owner")
    out = {n:(b.replace(bytes(directory),bytes(target)) if n.endswith(".py") else b, mode)
           for n,(b,mode) in files.items() if n not in ("SHA256SUMS","SOURCE.json")}

    def edit(name, old, new):
        data, mode = out[name]
        out[name] = once(data.decode(), old, new).encode(), mode

    def after(name, old, new):
        edit(name, old, old+"\n"+new)

    name = "after_stop.py"
    prior_live = "live_seventh170 or live_current170 or live_next_slot or live_slot170 or active_adjacent170 or active_next_hourly or active_hourly or live_successor"
    anchor = "    effective = "+prior_live
    edit(name, anchor, f"""    eighth170_ops = runpy.run_path(str(directory/{ROSTER!r}))
    eighth170 = eighth170_ops['owner'](core,fleet)
    live_eighth170 = eighth170 if eighth170 and eighth170['phase'] != 'terminal' else None
    core.need(not eighth170 or (seventh170 and seventh170['phase'] == 'terminal'
              and seventh170['interface'] == {route.SCOPE!r} and seventh170['invocation'] == {route.IID!r}
              and not ({prior_live})), 'overlapping or unrelated eighth epoch 170 owner')
    effective = live_eighth170 or {prior_live}""")
    for block in ("    seventh170_view = {'receiver': seventh170_ops['receiver']}\n"
                  "    seventh170_before = residency['sample'](core,seventh170_view,seventh170)",
                  "    seventh170_after = residency['sample'](core,seventh170_view,seventh170)\n"
                  "    seventh170_ops['apply_residency'](core,native,residency,seventh170_before,seventh170_after)",
                  "              and seventh170_ops['stable'](seventh170_ops['owner'](core,fleet))==seventh170_ops['stable'](seventh170)"):
        after(name, block, block.replace("seventh170","eighth170"))
    after(name, f"    native['{OLD}'] = seventh170", f"    native['{PREFIX}'] = eighth170")
    name = "successor_price.py"
    first = f'        if gap170 and gap170["unit"] == "{route.prior.UNIT}"'
    original = first + out[name][0].decode().split(first,1)[1].split("        elif ",1)[0]
    updated = original.replace(route.prior.UNIT,route.UNIT).replace(OLD+"_roster.py",ROSTER)
    edit(name, original, updated+original.replace("        if gap170", "        elif gap170",1))
    edit(name, repr(route.prior.UNIT)+"):", repr(route.prior.UNIT)+", "+repr(route.UNIT)+"):")
    old_file = repr(OLD+"_roster.py")
    edit("capacity.py", old_file+",", old_file+","+repr(ROSTER)+",")
    line = f"    registered = runpy.run_path(str(STOPPED.parent/{old_file}))['register'](core,registered)"
    after("capacity.py", line, line.replace(old_file,repr(ROSTER)))
    anchor = f"    current_170=whole['{OLD}_accounting']['actor']"
    edit("fourth143_account.py", anchor, anchor.replace(OLD,PREFIX)+" or "+anchor.split("=",1)[1])
    name = "price143_floor_retry.py"
    edit(name, f'"{OLD}"):', f'"{OLD}", "{PREFIX}"):')
    edit(name, f'newer = native.get("{OLD}")', f'newer = native.get("{PREFIX}") or native.get("{OLD}")')
    out[ROSTER] = roster(files[OLD+"_roster.py"][0],scope,package).encode(), 0o444
    ledger.update(revision=revision, prior_shared_price=parent)
    ledger.update({PREFIX+"_interface":scope, PREFIX+"_receiver":package, PREFIX+"_terminal":terminal})
    out["SOURCE.json"] = (json.dumps(ledger,indent=2,sort_keys=True)+"\n").encode(), 0o444
    for n,(src,_) in out.items():
        if n.endswith(".py"):
            ast.parse(src,filename=n)
    return target,out
