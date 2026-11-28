"""Preserve normal grant validation while admitting the exact unreleased 169 terminal to price and cadence."""
import ast
import json
from pathlib import Path
import re

import checkpoint169_retry_operator as op
from checkpoint169_retry_price import change
from checkpoint169_registration import json_bytes,need,read
from stage_next_hourly170_cadence import lift
import closed169_gate as gate

HERE=Path(__file__).resolve().parent
CLOSURE=gate.ref(gate.ROOT/'UNRELEASED_GUARD_CLOSURE.json','da8d3efc0ebe5fda1b0e14bc21aa32968bd7bbfb297b7519da1cf447de73d67e')
PRICE='149cc11ab1c911f602d6ffaf6c8cc531a76455938ea0904124f0b8868a8e92b7'
WRITER='7e78678cf697ab4c65ff70483483d1c04e9eb3f973767e6063e9c5196b8419b1'
NAME='closed169_gate.py'


def patch_price(files,parent,target,prior,revision):
    result={k:(v.replace(bytes(parent),bytes(target)) if k.endswith('.py') else v,m)
            for k,(v,m) in files.items() if k!='SHA256SUMS'}
    def edit(name,old,new):
        code,mode=result[name]
        result[name]=(change(code.decode(),old,new).encode(),mode)
    need(prior['sha256']==PRICE and NAME not in files,'different V53 source')
    result[NAME]=((HERE/NAME).read_bytes(),0o444)
    peer=op.KEY+'_peer.py'
    before='    else:\n        grant, grant_ref = peer["read"](layout.DATA/"GRANT.json")'
    edit(peer,before,'''    elif phase=="terminal" and not os.path.lexists(layout.DATA/"GRANT.json"):
        module=runpy.run_path(str(Path(__file__).with_name("closed169_gate.py")))
        module["validate"](peer["bound"],iid,UNIT,row["held_owner"],lease_ref,enrolled_ref,row["terminal"])
'''+before)
    runways='fifth162_runways.py'
    anchor='    grant_path = root/\'split-v1/GRANT.json\'\n    if phase==\'held\':'
    code,mode=result[runways];t=code.decode();i=t.index('def report169(whole, bound):')
    t=t[:i]+change(t[i:],anchor,'''    grant_path = root/'split-v1/GRANT.json'
    if phase=='terminal' and not os.path.lexists(grant_path):
        import runpy
        module=runpy.run_path(str(Path(__file__).with_name('closed169_gate.py')))
        module['validate'](bound,iid,lease['unit'],owner['actor'],owner['lease'],lane['enrollment'],owner['terminal'])
    elif phase=='held':''').replace('        import os\n','')
    result[runways]=('import os\n'+t).encode(),mode
    edit('capacity.py',repr(op.KEY+'_price.py')+',',repr(op.KEY+'_price.py')+','+repr(NAME)+',')
    source=json.loads(files['SOURCE.json'][0]);source.update(revision=revision,prior_shared_price=prior,closed169_retry=CLOSURE)
    result['SOURCE.json']=json_bytes(source),0o444
    for name,(body,_) in result.items():
        if name.endswith('.py'):ast.parse(body,filename=name)
    return result


def writer(files,old,target,version,owner,active,ready,revision):
    need(version==87 and ready['package']['sha256']==WRITER and NAME not in files,'different V87 source')
    def source(n):return files[n][0].decode()
    route=op.KEY+'_route.py'
    module=source(route)
    marker='    return row or saved,original,original_ctx'
    module=change(module,marker,'''    if ours(row) and row["phase"]=="terminal":
        evidence=unreleased(row)
        if evidence:
            row=dict(row,unreleased_guard_closure=evidence)
'''+marker)
    marker='    return result\n\n\ndef needs_forecast'
    module=change(module,marker,'''    if ours(row) and row["phase"]=="terminal":
        proof=unreleased(row)
        if proof:
            result["private169_from_73265924_retry_closed_before_release"]=proof
            result["private169_from_73265924_retry_grant"]=None
    return result


def needs_forecast''')
    module+='''

def unreleased(row):
    import os
    import runpy
    gate=runpy.run_path(str(Path(__file__).with_name("closed169_gate.py")))
    if os.path.lexists(gate["DATA"]/"GRANT.json"):
        return None
    proof=gate["validate"](checked,row["producer_invocation_id"],row["unit"]["Id"],row["held_owner"],
                           checked(row["actor"]["intent"])["lease"],gate["ENROLL"],row["terminal"])
    closure=CLOSED_GATE_169
    evidence=checked(closure)
    need(all(evidence[k]==v for k,v in proof.items()) and not row.get("worker") and not row.get("release")
         and not row["transaction_replay_claimed"],"foreign unreleased 169 closure")
    return closure
'''
    module+='\nCLOSED_GATE_169='+repr(CLOSURE)+'\n'
    cycle=lift(source('status_cycle.py'),version,version+1)
    transition=(HERE/'transition_closed169_gate.py').read_text()
    for name,value in [('OWNER',owner),('PACKAGE',ready['package']),('READY',active['ready']),('CLOSURE',CLOSURE)]:
        transition=change(transition,name+' = None',name+' = '+repr(value))
    # A native 170 may already have finished while the preceding 30-minute fleet still lists the exact worker.
    old170=source('transition_v83.py')
    marker="        native=gate.terminal(actor)"
    fix=marker+'''
        recorded=active.get(unit)
        if recorded:
            need(recorded==dict(unit=unit,iid=iid,pid=str(actor["producer_pid"]),intent=ref)
                 and native["INVOCATION_ID"]==iid and native["UNIT"]==unit and not gate.CGROUP.exists()
                 and props["MainPID"]=="0" and not props["Job"] and release and grant,
                 "different recorded or native 170 worker")
            del active[unit]'''
    old170=change(old170,marker,fix)
    number=version+1
    changes={'transition_v83.py':old170,route:module,NAME:(HERE/NAME).read_text(),f'transition_v{number}.py':transition,'status_cycle.py':cycle}
    cut=re.sub(r'(cutover|[vV])(86|87)',lambda m:m[1]+str(int(m[2])+1),source('cutover87.py'))
    for name,path in [('OLD',old),('NEW',target)]:
        cut,n=re.subn('^'+name+r' = BASE / [^\n]+',name+' = BASE / '+repr(path.name),cut,flags=re.M)
        need(n==1,'different writer path')
    last=read(read(ready['old_owner'])['ready'])['package']
    cut=change(cut,last['sha256'],ready['package']['sha256'])
    changes[f'cutover{number}.py']=change(cut,ready['old_owner']['sha256'],owner['sha256'])
    for name,count in [('full170_status.py',1),('cold170_status.py',5),('joint168_status.py',3)]:
        changes[name]=change(source(name),repr(old.name)+')',repr(old.name)+', '+repr(target.name)+')',count)
    result={n:v for n,v in files.items() if n not in ('SOURCE.json','SHA256SUMS')}
    for n,text in changes.items():
        if n.endswith('.py'):ast.parse(text,filename=n)
        result[n]=(text.encode(),files.get(n,(None,0o444))[1])
    result['SOURCE.json']=json_bytes(dict(source_commit=revision,preceding_writer=owner,preceding_package=ready['package'],closed169_retry=CLOSURE,changed=sorted(changes))),0o444
    return result
