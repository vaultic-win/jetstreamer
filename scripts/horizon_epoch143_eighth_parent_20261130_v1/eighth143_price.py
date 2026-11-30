"""Enroll the eighth guarded epoch 143 replay after the seventh workspace and both compilers drain."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import eighth143_predecessor as prefix
import seventh143_price as old
from eighth143_inputs import IID, need, read, reference
from sixth143_parent import one

RUNWAY="cfb13d940b30e250a5e25eac0c8444b6bd194b3ab5afaa5f9e58e74856a19480"
ACCOUNT="cde5434eee40ebac3d8b40518882b7f85d4dd15b90ac96598501484031b16590"


def controls(files,contract):
    acceptance=reference(prefix.READER.acceptance)
    r=read(acceptance)
    need(r["reader_drained"] and r["producer_invocation_id"]==IID and r["terminal_slot"]==prefix.READER.last
         and r["terminal"]==read(reference(prefix.DRAIN))["closure"]["native"] and not r["publication_authorized"],
         "unexpected independently read seventh prefix")
    return intervals(files,contract,acceptance)


def intervals(files,contract,acceptance):
    owner,room=(files[n][0] for n in ("seventh143_account.py","seventh143_runway.py"))
    need(sha256(owner).hexdigest()==ACCOUNT and sha256(room).hexdigest()==RUNWAY,"foreign seventh owner or runway")
    ordinals={"sixth":"seventh","seventh":"eighth","SIXTH":"SEVENTH","SEVENTH":"EIGHTH"}
    shift=lambda text:re.sub("|".join(ordinals),lambda m:ordinals[m[0]],text)
    owner=old.old.section(shift(owner.decode()),"CONTRACT = {","def need(",f"CONTRACT = {contract!r}\n\n\n")
    owner=one(owner,old.IID,IID)
    room=one(shift(room.decode()),old.IID,IID)
    room=one(room,old.ACCEPTANCE["sha256"],acceptance["sha256"])
    room=one(room,"(61_819_934, 61_825_621)","(61_825_622, 61_827_172)")
    return owner.encode(),room.encode()


def derive(files,parent,static,revision,guard):
    directory=Path(parent["path"]).parent
    match=re.fullmatch(r"issued-price-v([1-9][0-9]*)",directory.name)
    need(match and "eighth143_account.py" not in files and "eighth143_room.py" in files,
         "missing eighth compiler enrollment or duplicate actor")
    target=directory.with_name(f"issued-price-v{int(match[1])+1}")
    out={name:(body.replace(bytes(directory),bytes(target)) if name.endswith(".py") else body,mode)
         for name,(body,mode) in files.items() if name!="SHA256SUMS"}
    owner,room=controls(files,static["contract"])
    out.update({"eighth143_account.py":(owner,0o444),"eighth143_runway.py":(room,0o444),
                "eighth143_guard.py":(guard.encode(),0o444)})

    def edit(name, before, after):
        body,mode=out[name]
        out[name]=one(body.decode(),before,after).encode(),mode

    table="capacity.py"
    anchor="'seventh143_account.py','seventh143_guard.py','seventh143_runway.py'"
    edit(table,anchor,anchor+",'eighth143_account.py','eighth143_guard.py','eighth143_runway.py'")
    edit(table,"seventh143=None, active143_for_retry=False):","seventh143=None, eighth143=None, active143_for_retry=False):")
    anchor="def seventh143_roster():"
    edit(table,anchor,'''def eighth143_roster():
    return complete_roster(False, eighth143="prestart")


def eighth143_held_quote():
    return complete_roster(False, eighth143="postguard")


'''+anchor)
    active="third143 or fourth143 or fifth143 or sixth143 or seventh143"
    anchor='    return room["account"](debited, compiler, '+active+')'
    # Both previously deployed compilers and the eighth compiler share this admission signal.
    text,mode=out[table]
    before=active+")"
    need(text.decode().count(before)==4,"different compiler/replay mutual exclusion population")
    out[table]=(text.decode().replace(before,active+" or eighth143)").encode(),mode)
    anchor=anchor.replace(before,active+" or eighth143)")
    edit(table,anchor,anchor.replace("return ", "debited = ")+"""
    eighth_owner = runpy.run_path(str(Path(__file__).with_name("eighth143_account.py")))
    eighth_price = runpy.run_path(str(Path(__file__).with_name("eighth143_runway.py")))
    return eighth_price["account"](debited, base["native"]["raw"]["eighth_hourly_143_owner"], eighth_owner["native"](), eighth143, eighth_owner)""")
    loader="runpy.run_path(str(Path(__file__).with_name('eighth143_account.py')))"
    anchor="    effective143 = seventh['select'](effective143,seventh143)"
    edit("continuation_price.py",anchor,anchor+"\n    eighth = "+loader+
         "\n    eighth143 = eighth['native']()\n    effective143 = eighth['select'](effective143,eighth143)")
    anchor="seventh_hourly_143_owner=seventh143,"
    edit("continuation_price.py",anchor,anchor+" eighth_hourly_143_owner=eighth143,")
    for name in ("after_stop.py","price143_floor_retry.py"):
        anchor="raw['seventh_hourly_143_owner'] or raw['sixth_hourly_143_owner']"
        edit(name,anchor,"raw['eighth_hourly_143_owner'] or "+anchor)
    anchor="    current = seventh['select'](current,seventh_owner)"
    edit("idle143_compute_return.py",anchor,anchor+"\n    eighth = "+loader+
         "\n    eighth_owner = eighth['native']()\n    current = eighth['select'](current,eighth_owner)")
    anchor="(seventh if seventh_owner else sixth if latest else fifth if successor else fourth if following else third)"
    edit("idle143_compute_return.py",anchor,"(eighth if eighth_owner else "+anchor[1:])
    history=json.loads(out["SOURCE.json"][0])
    history.update(revision=revision,prior_shared_price=parent,eighth_hourly143_contract=static["contract"],
                   eighth_hourly143_inputs=static["inputs"],eighth_hourly143_operator=static["operator"])
    out["SOURCE.json"]=(json.dumps(history,sort_keys=True,indent=2)+"\n").encode(),0o444
    for name,(body,_) in out.items():
        if name.endswith(".py"):
            compile(body,name,"exec")
    return target,out
