"""Reprice the new epoch 169 image while retaining its failed attempt and the original compute loan."""

import ast
import json
from pathlib import Path

from checkpoint169_retry_operator import (ACCOUNT, CLOSED, FIELD, GRANT, HELD, IID, KEY, LEASE,
                                          OLD_INTERFACE, OP, UNIT, move, original)
from checkpoint169_registration import json_bytes, need, read

OLD_ACCOUNT, OLD_KEY = original.ACCOUNT, original.KEY

def change(text, old, new, count=1):
    need(text.count(old)==count,"changed shared registration anchor: "+old)
    return text.replace(old,new)

def route_names(text):
    return move(text).replace(OLD_ACCOUNT,ACCOUNT).replace(OLD_KEY,KEY).replace(OLD_KEY.upper(),KEY.upper())

def retry_peer(source, contract):
    info,prior=contract.info,read(OLD_INTERFACE)
    text=route_names(source)
    for x,y in ((OLD_INTERFACE,contract.interface),(prior["provider"], info["provider"]),(prior["reader"],info["reader"])):
        text=change(text,move(repr(x)),repr(y))
    text=change(text,'FIELD = '+repr(original.ROUTE.field),'FIELD = '+repr(FIELD))
    text=change(text,'horizon-private-169-checkpoint-73265924-enrollment-v1','horizon-private-169-checkpoint-73265924-retry-enrollment-v1')
    text=change(text,'    return dict(fleet,actual_active_private_diagnostics=',
                '    return dict({k:v for k,v in fleet.items() if k != FIELD},actual_active_private_diagnostics=')
    text=change(text,'    stable(before, after)',f'''    stable(before, after)
    failed = native["{OLD_ACCOUNT}_after"]
    need(failed["phase"] == "terminal" and failed["owner"]["actor"] == {HELD!r}
         and failed["owner"]["lease"] == {LEASE!r} and failed["owner"]["invocation_id"] == {IID!r}
         and not native["{OLD_ACCOUNT}_owner"] and not native["{OLD_ACCOUNT}_resident_bytes"]
         and (not before["owner"] or before["owner"]["invocation_id"] != {IID!r}),
         "failed 169 still occupies the compute loan or retry reused its invocation")''')
    text=change(text,'    need(spec["schema"]',f'    need(spec["failed"] == ready["{KEY}_failed"] == scope["failed_terminal"] == {CLOSED!r}\n'
                f'         and spec["failed_attempt"] == ready["{KEY}_failed_attempt"] == scope["failed_attempt"]\n'
                f'         and spec["prior_interface"] == ready["{KEY}_prior_interface"] == {OLD_INTERFACE!r} and spec["schema"]')
    text=change(text,f'    peer["need"](ready["{KEY}_reader"]',
                f'    peer["need"](ready["{KEY}_failed"] == {CLOSED!r} and ready["{KEY}_reader"]')
    a='    reserve(whole, prospective)'
    text=change(text,a,f'''    failed = whole["{OLD_ACCOUNT}_accounting"]
    need(failed["phase"]=="terminal" and failed["charged"] and failed["owner"]["actor"]=={HELD!r}
         and failed["owner"]["lease"]=={LEASE!r} and failed["owner"]["invocation_id"]=={IID!r}
         and failed["additional_home"]==OUTPUT+CONTROL and failed["resident_bytes"]==failed["additional_ram"]==0,
         "failed 169 image and controls must stay charged")
'''+a)
    # The previous live reader reports PID1 on a closed attempt. Independently recheck its retained inode and grant.
    text=change(text,"    previous = custody(peer,fleet)","    failed = failed_custody(peer,fleet)\n    previous = custody(peer,fleet)")
    text=change(text,"return dict(row,previous=previous,enrollment=funded)","return dict(row,previous=previous,enrollment=funded,failed=failed)")
    text=change(text,'("phase","owner","previous","enrollment","enrolled","floor")','("phase","owner","previous","enrollment","enrolled","floor","failed")')
    text=change(text,'previous=after["previous"],predecessor=TERMINAL','previous=after["previous"],failed=after["failed"],predecessor=TERMINAL')
    text+=f'''

def failed_custody(peer,fleet):
    ref = {info["failed_attempt"]!r}
    failure = peer["bound"](ref)
    end, held, grant, lease = (peer["bound"](r) for r in ({CLOSED!r},{HELD!r},{GRANT!r},{LEASE!r}))
    row = fleet[{original.ROUTE.field!r}]
    image = Path(end["image_path"])
    node = image.lstat()
    need(failure["terminal"]=={CLOSED!r} and failure["grant"]=={GRANT!r} and failure["held"]=={HELD!r}
         and failure["lease"]=={LEASE!r} and failure["interface"]=={OLD_INTERFACE!r}
         and row["phase"]=="terminal" and row["terminal"]==end["pid1"] and end["pid1"]["EXIT_STATUS"]=="1"
         and row["unit"]["Id"]==held["producer_unit"]=={original.ROUTE.unit!r}
         and row["producer_invocation_id"]==failure["invocation"]==held["producer_invocation_id"]==grant["iid"]=={IID!r}
         and row["held_owner"]==end["held"]==grant["held"]==failure["held"]
         and peer["bound"](held["intent"])["lease"]==failure["lease"] and lease["donor"]==DONOR
         and not any(end[k] for k in ("private_checkpoint_matched","resource_credit_bytes","canonical_writes"))
         and failure["image_path"]==str(image) and image.resolve(strict=True)==image and stat.S_ISREG(node.st_mode)
         and node.st_uid==0 and node.st_nlink==1 and not node.st_mode&0o222 and node.st_size==OUTPUT
         and end["image"]==failure["image"]==held["mounts"]["image"]==[node.st_dev,node.st_ino,node.st_size],
         "failed 169 custody, grant or retained inode changed")
    for unit in ({original.ROUTE.unit!r},{original.ROUTE.unit.replace('qualify','guard')!r},
                 {original.ROUTE.unit.replace('qualify','guard').replace('.service','.timer')!r}):
        peer["idle"](unit)
    return ref
'''
    return text

def runways(text):
    anchor="    runway169 = successor['remaining_output'] if successor['charged'] and successor['phase'] != 'terminal' else 0"
    text=change(text,anchor,f'''    need(successor['phase']=='terminal' and successor['owner']['actor']=={HELD!r}
         and successor['owner']['lease']=={LEASE!r} and successor['owner']['invocation_id']=={IID!r}
         and successor['charged'] and successor['additional_home']==4*G+CONTROL and successor['resident_bytes']==0,
         'failed 169 custody is not fully charged')
    successor = whole['{ACCOUNT}_accounting']
'''+anchor)
    # Retain the original reporter as the predecessor of the retry for all users of the reporting API.
    start=text.index("def report169(");end=text.index("\ndef protect170",start)
    report=text[start:end]
    text=text[:start]+text[start:].replace('def report169(whole, bound):','def checkpoint169_report(whole, bound):',1)
    added=route_names(report)
    added=change(added,"previous = predecessor169(whole,bound)", "previous = checkpoint169_report(whole, bound)")
    # The successful Bank remains the common input and compute donor. The predecessor just proved failed.
    added=change(added,"previous['phase']=='terminal' and custody['grant']==GRANT",f"previous['phase']=='terminal' and previous['invocation_id']=={IID!r} and custody['grant']==GRANT")
    text=text+'\n\n'+added
    text=text.replace("whole['"+OLD_KEY+"_joint_guard_requirement']","whole['"+KEY+"_joint_guard_requirement']")
    text=change(text,"def protect170(candidate,whole):\n    lane = whole['"+OLD_ACCOUNT+"_accounting']","def protect170(candidate,whole):\n    lane = whole['"+ACCOUNT+"_accounting']")
    return text

def derive(files,prior,revision,contract):
    parent=Path(prior["path"]).parent
    version=int(parent.name.removeprefix("issued-price-v"))
    target=parent.with_name("issued-price-v"+str(version+1))
    result={n:(b.replace(bytes(parent),bytes(target)) if n.endswith('.py') else b,m) for n,(b,m) in files.items() if n!='SHA256SUMS'}
    def source(n):return result[n][0].decode()
    def put(n,t):result[n]=t.encode(),result.get(n,(None,0o444))[1]
    def edit(n,old,new,count=1):put(n,change(source(n),old,new,count))
    put(KEY+'_peer.py',retry_peer(source(OLD_KEY+'_peer.py'),contract))
    price=route_names(source(OLD_KEY+'_price.py')).replace("checkpoint-73265924-fleet-price-v1","checkpoint-73265924-retry-fleet-price-v1")
    price=change(price,'    remaining=lane["remaining_output"]',f'''    failed=whole["{OLD_ACCOUNT}_accounting"]
    need(failed["charged"] and failed["phase"]=="terminal" and failed["owner"]["actor"]=={HELD!r}
         and failed["owner"]["lease"]=={LEASE!r} and failed["owner"]["invocation_id"]=={IID!r}
         and failed["additional_home"]==OUTPUT+CONTROL and failed["additional_ram"]==failed["resident_bytes"]==0,
         "underpaid failed epoch 169 booking")
    remaining=lane["remaining_output"]''')
    price=change(price,'and installed>0 and not held["release"]',f'and installed>0 and held["unit"]["Id"]=={UNIT!r}'
                 f' and held["actor"]!={HELD!r} and iid!={IID!r} and not held["release"]')
    price=change(price,'and model["previous"]==info["previous"]==spec["previous"]',
                 f'and spec["failed"]==info["failed_terminal"]=={CLOSED!r} and spec["failed_attempt"]==model["failed_attempt"]'
                 f' and spec["prior_interface"]==info["prior_interface"]=={OLD_INTERFACE!r}\n         and model["previous"]==info["previous"]==spec["previous"]')
    put(KEY+'_price.py',price)
    put('fifth162_runways.py',runways(source('fifth162_runways.py')))
    n='following_peers.py'
    point="    checkpoint = runpy.run_path(str(Path(__file__).with_name('"+OLD_KEY+"_peer.py')))"
    edit(n,point,point+'\n'+point.replace('checkpoint =','repeat =').replace(OLD_KEY,KEY))
    point="checkpoint['prior_fleet'](peer162,full)"
    edit(n,point,"checkpoint['prior_fleet'](peer162,repeat['prior_fleet'](peer162,full))",2)
    point="    successor_view = checkpoint['prior_fleet'](peer162,fleet)"
    edit(n,point,"    checkpoint_view = repeat['prior_fleet'](peer162,fleet)\n"+point.replace('peer162,fleet','peer162,checkpoint_view'))
    point="    checkpoint_before = checkpoint['sample'](peer162,fleet,writer)"
    edit(n,point,point.replace('peer162,fleet','peer162,checkpoint_view')+"\n    repeat_before = repeat['sample'](peer162,fleet,writer)")
    point=OLD_ACCOUNT+'=checkpoint_before,'
    edit(n,point,point+' '+ACCOUNT+'=repeat_before,')
    n='after_stop.py'
    point='    checkpoint = runpy.run_path(str(directory/"'+OLD_KEY+'_peer.py"))'
    edit(n,point,point+'\n'+point.replace('checkpoint =','repeat =').replace(OLD_KEY,KEY))
    point='    successor_fleet = checkpoint["prior_fleet"](operations[2],fleet)'
    edit(n,point,'    checkpoint_fleet=repeat["prior_fleet"](operations[2],fleet)\n'+point.replace('operations[2],fleet','operations[2],checkpoint_fleet'))
    point='    census169 = checkpoint["live"](first["'+OLD_ACCOUNT+'"])'
    edit(n,point,'    core.need(not checkpoint["live"](first["'+OLD_ACCOUNT+'"]) and first["'+OLD_ACCOUNT+'"]["phase"]=="terminal","failed 169 still occupies compute")\n'+point.replace('checkpoint["live"]','repeat["live"]').replace(OLD_ACCOUNT,ACCOUNT))
    point='    last_checkpoint = checkpoint["sample"](operations[2],fleet,first["writer"])'
    edit(n,point,point.replace('operations[2],fleet','operations[2],checkpoint_fleet'))
    point='    checkpoint["apply"](native,first["'+OLD_ACCOUNT+'"],last_checkpoint)'
    edit(n,point,point+'\n    last_repeat = repeat["sample"](operations[2],fleet,first["writer"])\n    repeat["apply"](native,first["'+ACCOUNT+'"],last_repeat)')
    point=repr(original.ROUTE.unit)+')'
    edit('successor_price.py',point,repr(original.ROUTE.unit)+', '+repr(UNIT)+')',2)
    point='"'+OLD_ACCOUNT+'_owner",'
    edit('price143_floor_retry.py',point,point+' "'+ACCOUNT+'_owner",')
    n='capacity.py'
    point=repr(OLD_KEY+'_peer.py')+','+repr(OLD_KEY+'_price.py')+','
    edit(n,point,point+repr(KEY+'_peer.py')+','+repr(KEY+'_price.py')+',')
    point=OLD_KEY+'=False,'
    edit(n,point,point+' '+KEY+'=False,')
    point='    checkpoint["checked_reserve"](custody,'+OLD_KEY+')'
    edit(n,point,point+'\n    repeat = runpy.run_path(str(STOPPED.parent/"'+KEY+'_peer.py"))\n    repeat["checked_reserve"](custody,'+KEY+')')
    ledger=json.loads(files['SOURCE.json'][0])
    need(ledger[OLD_KEY+'_interface']==OLD_INTERFACE and ledger['third143_guard_retry'],"missing prior 143/169 registrations")
    ledger.update(revision=revision,prior_shared_price=prior)
    info=contract.info
    ledger.update({KEY+'_interface':contract.interface,KEY+'_predecessor':info['previous'],KEY+'_donor':info['previous_lease'],
                   KEY+'_provider':info['provider'],**{KEY+'_'+k:v for k,v in contract.additional.items()}})
    result['SOURCE.json']=json_bytes(ledger),0o444
    for n,(b,_) in result.items():
        if n.endswith('.py'):ast.parse(b,filename=n)
    return target,result
