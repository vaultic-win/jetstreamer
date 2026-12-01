"""Enroll the ninth guarded epoch 143 replay after the eighth workspace and both compilers drain."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import ninth143_predecessor as prefix
import eighth143_price as old
from ninth143_inputs import IID, need, read, reference
from sixth143_parent import one
from sixth143_price import section

RUNWAY="c948805f9833ccf490f72c62bf80536c076242c6c2130ce51e10c3fdcf74938b"
ACCOUNT="1af14649eb58a873d118f6ea5d4fd5a017980c6b95a3128260b80c3ace1b4aa0"


def controls(files,contract):
    acceptance=reference(prefix.READER.acceptance)
    r=read(acceptance)
    need(r["reader_drained"] and r["producer_invocation_id"]==IID and r["terminal_slot"]==prefix.READER.last
         and r["terminal"]==read(reference(prefix.DRAIN))["closure"]["native"] and not r["publication_authorized"],
         "unexpected independently read eighth prefix")
    return intervals(files,contract,acceptance)


def intervals(files,contract,acceptance):
    owner,room=(files[n][0] for n in ("eighth143_account.py","eighth143_runway.py"))
    need(sha256(owner).hexdigest()==ACCOUNT and sha256(room).hexdigest()==RUNWAY,"foreign eighth owner or runway")
    ordinals={"seventh":"eighth","eighth":"ninth","SEVENTH":"EIGHTH","EIGHTH":"NINTH"}
    shift=lambda text:re.sub("|".join(ordinals),lambda m:ordinals[m[0]],text)
    owner=section(shift(owner.decode()),"CONTRACT = {","def need(",f"CONTRACT = {contract!r}\n\n\n")
    owner=one(owner,old.IID,IID)
    room=one(shift(room.decode()),old.IID,IID)
    room=one(room,old.reference(old.prefix.READER.acceptance)["sha256"],acceptance["sha256"])
    room=one(room,"(61_825_622, 61_827_172)","(61_827_173, 61_832_751)")
    return owner.encode(),room.encode()


def derive(files,parent,static,revision,guard):
    directory=Path(parent["path"]).parent
    match=re.fullmatch(r"issued-price-v([1-9][0-9]*)",directory.name)
    need(match and "ninth143_account.py" not in files and "ninth143_room.py" in files,
         "missing ninth compiler enrollment or duplicate actor")
    target=directory.with_name(f"issued-price-v{int(match[1])+1}")
    out={name:(body.replace(bytes(directory),bytes(target)) if name.endswith(".py") else body,mode)
         for name,(body,mode) in files.items() if name!="SHA256SUMS"}
    owner,room=controls(files,static["contract"])
    out.update({"ninth143_account.py":(owner,0o444),"ninth143_runway.py":(room,0o444),
                "ninth143_guard.py":(guard.encode(),0o444)})

    def edit(name, before, after):
        body,mode=out[name]
        out[name]=one(body.decode(),before,after).encode(),mode

    table="capacity.py"
    anchor="'eighth143_account.py','eighth143_guard.py','eighth143_runway.py'"
    edit(table,anchor,anchor+",'ninth143_account.py','ninth143_guard.py','ninth143_runway.py'")
    edit(table,"eighth143=None, active143_for_retry=False):","eighth143=None, ninth143=None, active143_for_retry=False):")
    anchor="def eighth143_roster():"
    edit(table,anchor,'''def ninth143_roster():
    return complete_roster(False, ninth143="prestart")


def ninth143_held_quote():
    return complete_roster(False, ninth143="postguard")


'''+anchor)
    active="third143 or fourth143 or fifth143 or sixth143 or seventh143 or eighth143"
    anchor='    return room["account"](debited, compiler, '+active+')'
    # The held replay and every compiler provider share this admission signal.
    text,mode=out[table]
    before=active+")"
    need(text.decode().count(before)==5,"different compiler/replay mutual exclusion population")
    out[table]=(text.decode().replace(before,active+" or ninth143)").encode(),mode)
    anchor=anchor.replace(before,active+" or ninth143)")
    edit(table,anchor,anchor.replace("return ", "debited = ")+"""
    ninth_owner = runpy.run_path(str(Path(__file__).with_name("ninth143_account.py")))
    ninth_price = runpy.run_path(str(Path(__file__).with_name("ninth143_runway.py")))
    return ninth_price["account"](debited, base["native"]["raw"]["ninth_hourly_143_owner"], ninth_owner["native"](), ninth143, ninth_owner)""")
    loader="runpy.run_path(str(Path(__file__).with_name('ninth143_account.py')))"
    anchor="    effective143 = eighth['select'](effective143,eighth143)"
    edit("continuation_price.py",anchor,anchor+"\n    ninth = "+loader+
         "\n    ninth143 = ninth['native']()\n    effective143 = ninth['select'](effective143,ninth143)")
    anchor="eighth_hourly_143_owner=eighth143,"
    edit("continuation_price.py",anchor,anchor+" ninth_hourly_143_owner=ninth143,")
    for name in ("after_stop.py","price143_floor_retry.py"):
        anchor="raw['eighth_hourly_143_owner'] or raw['seventh_hourly_143_owner']"
        edit(name,anchor,"raw['ninth_hourly_143_owner'] or "+anchor)
    anchor="    current = eighth['select'](current,eighth_owner)"
    edit("idle143_compute_return.py",anchor,anchor+"\n    ninth = "+loader+
         "\n    ninth_owner = ninth['native']()\n    current = ninth['select'](current,ninth_owner)")
    anchor="(eighth if eighth_owner else seventh if seventh_owner else sixth if latest else fifth if successor else fourth if following else third)"
    edit("idle143_compute_return.py",anchor,"(ninth if ninth_owner else "+anchor[1:])
    history=json.loads(out["SOURCE.json"][0])
    history.update(revision=revision,prior_shared_price=parent,ninth_hourly143_contract=static["contract"],
                   ninth_hourly143_inputs=static["inputs"],ninth_hourly143_operator=static["operator"])
    out["SOURCE.json"]=(json.dumps(history,sort_keys=True,indent=2)+"\n").encode(),0o444
    for name,(body,_) in out.items():
        if name.endswith(".py"):
            compile(body,name,"exec")
    return target,out
