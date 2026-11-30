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


def roster(source, scope, package, *, receiver=receiver, previous_roster_sha=PREVIOUS_ROSTER_SHA):
    route, prefix, old = receiver.route, receiver.PREFIX, receiver.OLD
    need(sha256(source).hexdigest() == previous_roster_sha, "different predecessor 170 roster")
    older = route.prior.PREVIOUS_ACCOUNT
    body = source.decode().replace(route.prior.UNIT, route.UNIT).replace(route.prior.ROOT.name, route.ROOT.name)
    body = body.replace(old, prefix)
    # The path in each pinned reference moved above; bind the exact receiver and scope digests.
    for before, after in ((route.SCOPE, scope), (receiver.PACKAGE, package)):
        projected = dict(before, path=before["path"].replace(route.prior.ROOT.name, route.ROOT.name))
        body = once(body, repr(projected), repr(after))
    body = once(body, repr(older+"_accounting"), repr(old+"_accounting"))
    body = once(body, repr(route.prior.IID), repr(route.IID))
    previous_zero = f'              and native["{older}_residency"]["realized_bytes"] == 0'
    return once(body, previous_zero, previous_zero.replace(older, old) + "\n" + previous_zero)


def derive(files, parent, revision, scope, package, terminal, *, receiver=receiver,
           previous_roster_sha=PREVIOUS_ROSTER_SHA, ordinal="eighth", predecessor_ordinal="seventh"):
    route, PREFIX, OLD = receiver.route, receiver.PREFIX, receiver.OLD
    ROSTER = PREFIX + "_roster.py"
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
    predecessor = predecessor_ordinal + "170"
    candidate = ordinal + "170"
    prior_live = "live_seventh170 or live_current170 or live_next_slot or live_slot170 or active_adjacent170 or active_next_hourly or active_hourly or live_successor"
    if predecessor_ordinal != "seventh":
        prior_live = f"live_{predecessor} or " + prior_live
    anchor = "    effective = "+prior_live
    edit(name, anchor, f"""    {candidate}_ops = runpy.run_path(str(directory/{ROSTER!r}))
    {candidate} = {candidate}_ops['owner'](core,fleet)
    live_{candidate} = {candidate} if {candidate} and {candidate}['phase'] != 'terminal' else None
    core.need(not {candidate} or ({predecessor} and {predecessor}['phase'] == 'terminal'
              and {predecessor}['interface'] == {route.SCOPE!r} and {predecessor}['invocation'] == {route.IID!r}
              and not ({prior_live})), 'overlapping or unrelated {ordinal} epoch 170 owner')
    effective = live_{candidate} or {prior_live}""")
    for block in (f"    {predecessor}_view = {{'receiver': {predecessor}_ops['receiver']}}\n"
                  f"    {predecessor}_before = residency['sample'](core,{predecessor}_view,{predecessor})",
                  f"    {predecessor}_after = residency['sample'](core,{predecessor}_view,{predecessor})\n"
                  f"    {predecessor}_ops['apply_residency'](core,native,residency,{predecessor}_before,{predecessor}_after)",
                  f"              and {predecessor}_ops['stable']({predecessor}_ops['owner'](core,fleet))=={predecessor}_ops['stable']({predecessor})"):
        after(name, block, block.replace(predecessor, candidate))
    after(name, f"    native['{OLD}'] = {predecessor}", f"    native['{PREFIX}'] = {candidate}")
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
    out[ROSTER] = roster(files[OLD+"_roster.py"][0],scope,package,receiver=receiver,
                         previous_roster_sha=previous_roster_sha).encode(), 0o444
    ledger.update(revision=revision, prior_shared_price=parent)
    ledger.update({PREFIX+"_interface":scope, PREFIX+"_receiver":package, PREFIX+"_terminal":terminal})
    out["SOURCE.json"] = (json.dumps(ledger,indent=2,sort_keys=True)+"\n").encode(), 0o444
    for n,(src,_) in out.items():
        if n.endswith(".py"):
            ast.parse(src,filename=n)
    return target,out
