"""Add one independently priced output image to the retained epoch 169 route and shared roster."""
import ast
import json
from pathlib import Path

import checkpoint169_third_operator as op
from checkpoint169_registration import json_bytes,need
from checkpoint169_retry_price import change

KEY,ACCOUNT=op.KEY,op.ACCOUNT
OLD_KEY,OLD_ACCOUNT=op.first.KEY,op.first.ACCOUNT
GATE=op.gate


def retained():
    return f'''    retained=whole[{OLD_ACCOUNT+'_accounting'!r}]
    need(retained["charged"] and retained["phase"]=="terminal" and retained["owner"]["actor"]=={GATE.HELD!r}
         and retained["owner"]["lease"]=={GATE.LEASE!r} and retained["owner"]["invocation_id"]=={GATE.IID!r}
         and retained["additional_home"]==OUTPUT+CONTROL and retained["additional_ram"]==retained["additional_cpu"]==retained["resident_bytes"]==0,
         "underpaid closed second 169 booking")
'''


def peer(source,contract):
    text=op.rename(source)
    for old,new in [(op.second.INTERFACE,contract.interface),(contract.old['provider'],contract.info['provider']),
                    (contract.old['reader'],contract.info['reader'])]:
        text=change(text,op.rename(repr(old)),repr(new))
    text=change(text,'PKG = ROOT/"operator-48-v1"','PKG = ROOT/'+repr(op.OP.name))
    text=change(text,op.move(repr(contract.old['failed_attempt'])),repr(contract.old['failed_attempt']))
    marker='    failed = native["checkpoint_169_73265924_after"]'
    text=change(text,marker,f'''    prior_gate=native[{OLD_ACCOUNT+'_after'!r}]
    need(prior_gate["phase"]=="terminal" and prior_gate["owner"]["actor"]=={GATE.HELD!r} and prior_gate["owner"]["lease"]=={GATE.LEASE!r}
         and prior_gate["owner"]["invocation_id"]=={GATE.IID!r} and not native[{OLD_ACCOUNT+'_owner'!r}]
         and not native[{OLD_ACCOUNT+'_resident_bytes'!r}] and (not before["owner"] or before["owner"]["invocation_id"]!={GATE.IID!r}),
         "second 169 still occupies compute")
'''+marker)
    text=change(text,'    reserve(whole, prospective)',retained()+'    reserve(whole, prospective)')
    text=change(text,'    failed = failed_custody(peer,fleet)',f'''    old_gate=fleet[{op.first.FIELD!r}]
    gate=runpy.run_path(str(Path(__file__).with_name("closed169_gate.py")))
    closed=gate["validate"](peer["bound"],old_gate["producer_invocation_id"],old_gate["unit"]["Id"],old_gate["held_owner"],
                            peer["bound"](old_gate["actor"]["intent"])["lease"],gate["ENROLL"],old_gate["terminal"])
    durable=peer["bound"]({op.CLOSURE!r})
    need(old_gate["phase"]=="terminal" and all(durable[k]==v for k,v in closed.items()) and durable["no_grant"],
         "different preceding held gate closure")
    failed = failed_custody(peer,fleet)''')
    text=change(text,'    need(spec["failed"]',f'''    need(spec["closed_retry"]==scope["closed_retry"]==ready[{KEY+'_closed_retry'!r}]=={op.CLOSURE!r}
         and spec["retry_terminal"]==scope["retry_terminal"]==ready[{KEY+'_retry_terminal'!r}]=={GATE.TERMINAL!r}
         and spec["retry_interface"]==scope["retry_interface"]==ready[{KEY+'_retry_interface'!r}]=={op.second.INTERFACE!r}
         and spec["failed"]''')
    a='''        module=runpy.run_path(str(Path(__file__).with_name("closed169_gate.py")))
        module["validate"](peer["bound"],iid,UNIT,row["held_owner"],lease_ref,enrolled_ref,row["terminal"])'''
    text=change(text,a,'''        pin=row["unreleased_guard_closure"]
        saved=peer["bound"](pin)
        need(pin["path"]==str(layout.DATA/"UNRELEASED_GUARD_CLOSURE.json") and saved["invocation"]==iid
             and saved["held"]==row["held_owner"] and saved["unit"]==UNIT and saved["lease"]==lease_ref
             and saved["enrollment"]==enrolled_ref and saved["pid1"]==row["terminal"] and saved["no_grant"],
             "unproven retained third held gate")''')
    return change(text,'worker=row.get("worker"), mounts=row.get("mounts"), terminal=row["terminal"])',
                  'worker=row.get("worker"), mounts=row.get("mounts"), terminal=row["terminal"],unreleased_guard_closure=row.get("unreleased_guard_closure"))')


def runways(text):
    marker="    runway169 = successor['remaining_output'] if successor['charged'] and successor['phase'] != 'terminal' else 0"
    text=change(text,marker,f'''    need(successor['phase']=='terminal' and successor['owner']['actor']=={GATE.HELD!r} and successor['owner']['lease']=={GATE.LEASE!r}
         and successor['owner']['invocation_id']=={GATE.IID!r} and successor['charged'] and successor['additional_home']==4*G+CONTROL
         and not successor['resident_bytes'],'second 169 custody must remain funded')
    successor=whole[{ACCOUNT+'_accounting'!r}]
'''+marker)
    marker='def protect170(candidate,whole):\n    lane = whole['+repr(OLD_ACCOUNT+'_accounting')+']'
    text=change(text,marker,marker.replace(OLD_ACCOUNT,ACCOUNT))
    text=text.replace(repr(OLD_KEY+'_joint_guard_requirement'),repr(KEY+'_joint_guard_requirement'))
    i=text.index('def report169(whole, bound):')
    current=text[i:].rstrip()
    text=text[:i]+current.replace('def report169(', 'def second_gate_report(',1)
    new=op.rename(current)
    new=change(new,'previous = checkpoint169_report(whole, bound)','previous = second_gate_report(whole, bound)')
    new=change(new,repr(op.first.IID),repr(GATE.IID))
    old="""        import runpy
        module=runpy.run_path(str(Path(__file__).with_name('closed169_gate.py')))
        module['validate'](bound,iid,lease['unit'],owner['actor'],owner['lease'],lane['enrollment'],owner['terminal'])"""
    new=change(new,old,'''        pin=owner["unreleased_guard_closure"]
        outcome=bound(pin)
        need(pin["path"]==str(root/"split-v1/UNRELEASED_GUARD_CLOSURE.json") and outcome["no_grant"]
             and outcome["held"]==owner["actor"] and outcome["lease"]==owner["lease"] and outcome["invocation"]==iid
             and outcome["pid1"]==owner["terminal"] and outcome["enrollment"]==lane["enrollment"],"unproven third 169 no-grant closure")''')
    return text+'\n\n\n'+new+'\n'


def prices(text):
    text=op.rename(text).replace('ROOT/"operator-48-v1/layout.py"','ROOT/'+repr(op.OP.name+'/layout.py'))
    marker='    remaining=lane["remaining_output"]'
    text=change(text,marker,retained()+marker)
    mark='    startup(layout["bound"])'
    text=change(text,mark,mark+'\n    runpy.run_path(str(Path(__file__).with_name("checkpoint169_third_geometry.py")))["evidence"](layout["bound"])')
    start=text.index('    # Arm the historical')
    end=text.index('\n\ndef quote',start)
    text=text[:start]+'''    policy=runpy.run_path(str(Path(__file__).with_name("checkpoint169_third_geometry.py")))
    result=policy["budget"](whole,free,min(available_ram,whole["available_ram"]),fair,growth,mandatory,installed,phase)
    return dict(result,protected_143_remaining=run143,protected_162_remaining=run162,protected_170_remaining=run170,
                charged_169_remaining=remaining,startup_floor_fixture=STARTUP)
'''+text[end:]
    marker='    whole=engine["complete_roster"]'
    return change(text,marker,f'''    need(spec["closed_retry"]==model["closed_retry"]==info["closed_retry"]=={op.CLOSURE!r}
         and spec["retry_terminal"]==model["retry_terminal"]=={GATE.TERMINAL!r}
         and spec["retry_interface"]==model["retry_interface"]=={op.second.INTERFACE!r}, "different preceding closed gate")
'''+marker)


def derive(files,prior,revision,contract):
    parent=Path(prior['path']).parent
    target=parent.with_name('issued-price-v'+str(int(parent.name.removeprefix('issued-price-v'))+1))
    result={n:(b.replace(bytes(parent),bytes(target)) if n.endswith('.py') else b,m) for n,(b,m) in files.items() if n!='SHA256SUMS'}
    source=lambda n:result[n][0].decode()
    def put(n,s):result[n]=s.encode(),result.get(n,(None,0o444))[1]
    def replace(n,old,new,count=1):put(n,change(source(n),old,new,count))
    put(KEY+'_peer.py',peer(source(OLD_KEY+'_peer.py'),contract))
    put(KEY+'_price.py',prices(source(OLD_KEY+'_price.py')))
    put('fifth162_runways.py',runways(source('fifth162_runways.py')))
    g='checkpoint169_third_geometry.py'
    put(g,(op.HERE/g).read_text())
    n='following_peers.py'
    a="    repeat = runpy.run_path(str(Path(__file__).with_name('"+OLD_KEY+"_peer.py')))"
    replace(n,a,a+'\n'+a.replace('repeat =','third_gate =').replace(OLD_KEY,KEY))
    a="repeat['prior_fleet'](peer162,full)"
    replace(n,a,"repeat['prior_fleet'](peer162,third_gate['prior_fleet'](peer162,full))",2)
    a="    checkpoint_view = repeat['prior_fleet'](peer162,fleet)"
    replace(n,a,"    retry_view = third_gate['prior_fleet'](peer162,fleet)\n"+a.replace('peer162,fleet','peer162,retry_view'))
    a="    repeat_before = repeat['sample'](peer162,fleet,writer)"
    replace(n,a,a.replace('peer162,fleet','peer162,retry_view')+'\n'+a.replace('repeat','third_gate'))
    a=OLD_ACCOUNT+'=repeat_before,'
    replace(n,a,a+' '+ACCOUNT+'=third_gate_before,')
    n='after_stop.py'
    a='    repeat = runpy.run_path(str(directory/"'+OLD_KEY+'_peer.py"))'
    replace(n,a,a+'\n'+a.replace('repeat =','third_gate =').replace(OLD_KEY,KEY))
    a='    checkpoint_fleet=repeat["prior_fleet"](operations[2],fleet)'
    replace(n,a,'    retry_fleet=third_gate["prior_fleet"](operations[2],fleet)\n'+a.replace('operations[2],fleet','operations[2],retry_fleet'))
    a='    census169 = repeat["live"](first["'+OLD_ACCOUNT+'"])'
    replace(n,a,'    core.need(not repeat["live"](first["'+OLD_ACCOUNT+'"]) and first["'+OLD_ACCOUNT+'"]["phase"]=="terminal","second 169 owns compute")\n'+
            a.replace('repeat["live"]','third_gate["live"]').replace(OLD_ACCOUNT,ACCOUNT))
    a='    last_repeat = repeat["sample"](operations[2],fleet,first["writer"])'
    replace(n,a,a.replace('operations[2],fleet','operations[2],retry_fleet'))
    a='    repeat["apply"](native,first["'+OLD_ACCOUNT+'"],last_repeat)'
    replace(n,a,a+'\n    last_third_gate = third_gate["sample"](operations[2],fleet,first["writer"])\n'+a.replace('repeat','third_gate').replace(OLD_ACCOUNT,ACCOUNT))
    a=repr(GATE.UNIT)+')'
    replace('successor_price.py',a,repr(GATE.UNIT)+', '+repr(op.UNIT)+')',2)
    a='"'+OLD_ACCOUNT+'_owner",'
    replace('price143_floor_retry.py',a,a+' "'+ACCOUNT+'_owner",')
    n='capacity.py';a=repr(OLD_KEY+'_price.py')+','
    replace(n,a,a+repr(KEY+'_peer.py')+','+repr(KEY+'_price.py')+','+repr(g)+',')
    a=OLD_KEY+'=False,'
    replace(n,a,a+' '+KEY+'=False,')
    a='    repeat["checked_reserve"](custody,'+OLD_KEY+')'
    replace(n,a,a+'\n    third_gate=runpy.run_path(str(STOPPED.parent/'+repr(KEY+'_peer.py')+'))\n    third_gate["checked_reserve"](custody,'+KEY+')')
    history=json.loads(files['SOURCE.json'][0])
    need(history.get('closed169_retry')==op.CLOSURE and history[OLD_KEY+'_interface']==op.second.INTERFACE,'missing retained second gate')
    history.update(revision=revision,prior_shared_price=prior)
    vals=dict(interface=contract.interface,predecessor=contract.previous,donor=contract.info['previous_lease'],
              provider=contract.info['provider'],**contract.additional)
    history.update({KEY+'_'+k:v for k,v in vals.items()})
    result['SOURCE.json']=json_bytes(history),0o444
    for n,(b,_) in result.items():
        if n.endswith('.py'):ast.parse(b,filename=n)
    return target,result
