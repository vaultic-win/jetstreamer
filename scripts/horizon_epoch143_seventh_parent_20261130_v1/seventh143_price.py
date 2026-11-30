"""Enroll the seventh guarded epoch 143 replay after the sixth workspace and both compilers drain."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import seventh143_predecessor as prefix
import sixth143_price as old
from seventh143_inputs import IID, need, read, reference
from sixth143_parent import one

ACCEPTANCE = dict(path=str(prefix.READER.acceptance),sha256="c679aeae8a71cea0b0d627929916cd26fe529361a58f9fd8014ba49d33c28faf")
RUNWAY = "5d9f2300887bc4e1764f45af4f72d495f7bd0089858fc301a5c29ccbd66ca590"
ACCOUNT = "cb0f5259662bd95b5adb14402c1e9c4c8745717bb4e58673f0d398fbf966bb67"


def controls(files, contract):
    accepted=read(ACCEPTANCE)
    need(accepted["reader_drained"] and accepted["producer_invocation_id"]==IID and accepted["terminal_slot"]==prefix.READER.last
         and accepted["terminal"]==read(reference(prefix.DRAIN))["closure"]["native"] and not accepted["publication_authorized"],
         "different independently read sixth prefix")
    owner,room=(files[n][0] for n in ("sixth143_account.py","sixth143_runway.py"))
    need(sha256(owner).hexdigest()==ACCOUNT and sha256(room).hexdigest()==RUNWAY,"foreign sixth owner or runway")
    ordinals={"fifth":"sixth","sixth":"seventh","FIFTH":"SIXTH","SIXTH":"SEVENTH"}
    owner=re.sub("|".join(ordinals),lambda m:ordinals[m[0]],owner.decode())
    owner=old.section(owner,"CONTRACT = {","def need(",f"CONTRACT = {contract!r}\n\n\n")
    owner=one(owner,old.IID,IID)
    room=room.decode().replace('sixth','seventh').replace('fifth_hourly_143_accounting','sixth_hourly_143_accounting')
    room=room.replace('fifth143_compiler_accounting','sixth143_compiler_accounting')
    room=one(room,old.IID,IID)
    room=one(room,"34d142edd84b6710787bcc4ea14b98f553acc0269dd66c25ded108f974ef1e92",ACCEPTANCE["sha256"])
    room=one(room,"(61_818_363, 61_819_933)","(61_819_934, 61_825_621)")
    return owner.encode(),room.encode()


def derive(files,parent,static,revision,guard):
    directory=Path(parent["path"]).parent
    match=re.fullmatch(r"issued-price-v([1-9][0-9]*)",directory.name)
    need(match and "seventh143_account.py" not in files and "seventh143_room.py" in files,
         "missing seventh compiler enrollment or duplicate actor")
    target=directory.with_name(f"issued-price-v{int(match[1])+1}")
    out={name:(body.replace(bytes(directory),bytes(target)) if name.endswith(".py") else body,mode)
         for name,(body,mode) in files.items() if name!="SHA256SUMS"}
    owner,room=controls(files,static["contract"])
    out.update({"seventh143_account.py":(owner,0o444),"seventh143_runway.py":(room,0o444),
                "seventh143_guard.py":(guard.encode(),0o444)})

    def edit(name, before, after):
        body,mode=out[name]
        out[name]=one(body.decode(),before,after).encode(),mode

    table="capacity.py"
    anchor="'sixth143_account.py','sixth143_guard.py','sixth143_runway.py'"
    edit(table,anchor,anchor+",'seventh143_account.py','seventh143_guard.py','seventh143_runway.py'")
    edit(table,"sixth143=None, active143_for_retry=False):","sixth143=None, seventh143=None, active143_for_retry=False):")
    anchor="def sixth143_roster():"
    edit(table,anchor,'''def seventh143_roster():
    return complete_roster(False, seventh143="prestart")


def seventh143_held_quote():
    return complete_roster(False, seventh143="postguard")


'''+anchor)
    anchor='    return room["account"](debited, compiler, third143 or fourth143 or fifth143 or sixth143)'
    edit(table,anchor,'''    debited = room["account"](debited, compiler, third143 or fourth143 or fifth143 or sixth143 or seventh143)
    new_owner = runpy.run_path(str(Path(__file__).with_name("seventh143_account.py")))
    new_price = runpy.run_path(str(Path(__file__).with_name("seventh143_runway.py")))
    return new_price["account"](debited, base["native"]["raw"]["seventh_hourly_143_owner"], new_owner["native"](), seventh143, new_owner)''')
    for anchor in ("compiler143['account'](whole,third143 or fourth143 or fifth143 or sixth143)",
                   'room["account"](debited, sixth, third143 or fourth143 or fifth143 or sixth143)'):
        edit(table,anchor,anchor[:-1]+" or seventh143)")
    loader="runpy.run_path(str(Path(__file__).with_name('seventh143_account.py')))"
    anchor="    effective143 = sixth['select'](effective143,sixth143)"
    edit("continuation_price.py",anchor,anchor+"\n    seventh = "+loader+
         "\n    seventh143 = seventh['native']()\n    effective143 = seventh['select'](effective143,seventh143)")
    anchor="sixth_hourly_143_owner=sixth143,"
    edit("continuation_price.py",anchor,anchor+" seventh_hourly_143_owner=seventh143,")
    for name in ("after_stop.py","price143_floor_retry.py"):
        anchor="raw['sixth_hourly_143_owner'] or raw['fifth_hourly_143_owner']"
        edit(name,anchor,"raw['seventh_hourly_143_owner'] or "+anchor)
    anchor="    current = sixth['select'](current,latest)"
    edit("idle143_compute_return.py",anchor,anchor+"\n    seventh = "+loader+
         "\n    seventh_owner = seventh['native']()\n    current = seventh['select'](current,seventh_owner)")
    anchor="(sixth if latest else fifth if successor else fourth if following else third)"
    edit("idle143_compute_return.py",anchor,"(seventh if seventh_owner else "+anchor[1:])
    history=json.loads(out["SOURCE.json"][0])
    history.update(revision=revision,prior_shared_price=parent,seventh_hourly143_contract=static["contract"],
                   seventh_hourly143_inputs=static["inputs"],seventh_hourly143_operator=static["operator"])
    out["SOURCE.json"]=(json.dumps(history,sort_keys=True,indent=2)+"\n").encode(),0o444
    for name,(body,_) in out.items():
        if name.endswith(".py"):
            compile(body,name,"exec")
    return target,out
