"""Carry both retained epoch 169 owners through the sole writer and add the third attempt."""
import ast
import json
from pathlib import Path
import re

import checkpoint169_third_operator as op
from checkpoint169_registration import need,read
from checkpoint169_retry_price import change
from stage_next_hourly170_cadence import lift

KEY, OLD_KEY = op.KEY,op.first.KEY


def route(text):
    s=op.rename(text).replace('import '+op.first.original.KEY+'_route as prior','import '+OLD_KEY+'_route as prior')
    s=change(s,repr(op.first.IID).replace("'",'"'),repr(op.gate.IID))
    # Preserve the distinct status fields for every retry.
    s=s.replace('private169_from_73265924_retry_', 'private169_from_73265924_third_')
    for suffix in ('terminal','held'):
        s=s.replace('"private169_from_73265924_'+suffix+'"','"private169_from_73265924_retry_'+suffix+'"')
    pos=s.index('def previous('); end=s.index('def legacy_fleet(',pos)
    s=s[:pos]+'''def previous(fleet):
    row=fleet[prior.FIELD]
    first=prior.previous(fleet)
    pin=prior.unreleased(row)
    evidence=checked(pin)
    need(pin==refs.CLOSED_RETRY and evidence["terminal"]==refs.RETRY_TERMINAL and evidence["no_grant"]
         and first["phase"]=="terminal" and first["held_owner"]==refs.FAILED_HELD
         and row["phase"]=="terminal" and row["terminal"]==evidence["pid1"]
         and row["held_owner"]==evidence["held"] and row["producer_invocation_id"]==evidence["invocation"]==OLD_IID
         and row["unit"]["Id"]==prior.UNIT==evidence["unit"],"different preceding held gate or retained first image")
    return row


'''+s[end:]
    s=s.replace('previous_terminal=refs.FAILED,previous_invocation','previous_terminal=refs.RETRY_TERMINAL,previous_invocation')
    s=change(s,'spec["previous_interface"] == prior.prior.refs.INTERFACE','spec["previous_interface"] == prior.prior.prior.refs.INTERFACE')
    s=change(s,'spec["prior_interface"] == prior.refs.INTERFACE','spec["retry_interface"]==prior.refs.INTERFACE==refs.RETRY_INTERFACE\n'
             '         and spec["closed_retry"]==model["closed_retry"]==refs.CLOSED_RETRY and spec["retry_terminal"]==refs.RETRY_TERMINAL\n'
             '         and spec["prior_interface"] == prior.prior.refs.INTERFACE')
    s=change(s,KEY+'_prior_interface=refs.PRIOR_INTERFACE)',KEY+'_prior_interface=refs.PRIOR_INTERFACE,\n'
             '                '+KEY+'_closed_retry=refs.CLOSED_RETRY,'+KEY+'_retry_interface=refs.RETRY_INTERFACE,\n'
             '                '+KEY+'_retry_terminal=refs.RETRY_TERMINAL)')
    s=s[:s.index('def unreleased(row):')]+'''def unreleased(row):
    import os
    layout=live.api()
    if os.path.lexists(layout.DATA/"GRANT.json"):
        return None
    pin=row["unreleased_guard_closure"]
    proof=checked(pin)
    need(pin["path"]==str(layout.DATA/"UNRELEASED_GUARD_CLOSURE.json") and proof["pid1"]==row["terminal"]
         and proof["invocation"]==row["producer_invocation_id"] and proof["held"]==row["held_owner"]
         and proof["no_grant"] and not row.get("worker") and not row.get("release") and not row["transaction_replay_claimed"],
         "unproven third checkpoint held-gate closure")
    return pin
'''
    return s


def build(files,owner,package,active,version,contract):
    source=lambda n:files[n][0].decode()
    ready=read(active['ready'])
    old=Path(package['path']).parent
    target=old.with_name(f'tools-cold168-retry5-failed166-v{version+1}-entry146')
    need(ready['package']==package and ready[OLD_KEY+'_interface']==op.second.INTERFACE and ready['closed169_retry']==op.CLOSURE
         and KEY+'_interface' not in ready,'missing preceding writer enrollment')
    info=contract.info
    names=dict(INTERFACE=contract.interface,SCOPE=info['scope'],OPERATOR=info['provider'],READER=info['reader'],
               PREVIOUS=contract.previous,PREVIOUS_HELD=info['previous_held'],PREVIOUS_GRANT=info['previous_grant'],
               DONOR=info['previous_lease'],PRIOR_INTERFACE=op.first.OLD_INTERFACE,FAILED=op.first.CLOSED,
               FAILED_HELD=op.first.HELD,FAILED_GRANT=op.first.GRANT,FAILED_LEASE=op.first.LEASE,FAILED_ATTEMPT=info['failed_attempt'],
               RETRY_INTERFACE=op.second.INTERFACE,CLOSED_RETRY=op.CLOSURE,RETRY_TERMINAL=op.gate.TERMINAL)
    cycle=lift(source('status_cycle.py'),version,version+1)
    def insert(text,anchor,lines):
        match,=re.finditer('^( *)'+re.escape(anchor)+'$',text,re.M)
        indentation=match[1]
        return change(text,match[0],match[0]+''.join('\n'+indentation+line for line in lines))
    cycle=insert(cycle,f'import {OLD_KEY}_route as retry169_status',['checkpoint169_second = retry169_status',f'if FAILED166_VERSION >= {version+1}:',
                                                                    f'    import {KEY}_route as retry169_status'])
    anchor='modules += [checkpoint169_prior,checkpoint169_prior.live,checkpoint169_prior.progress,checkpoint169_prior.refs]'
    cycle=insert(cycle,anchor,[f'if FAILED166_VERSION >= {version+1}:','    '+anchor.replace('checkpoint169_prior','checkpoint169_second')])
    oldroute=source(OLD_KEY+'_route.py')
    projection='    from '+KEY+'_route import legacy_fleet as before_third\n    fleet=before_third(fleet)\n'
    predecessor=change(oldroute,'def legacy_fleet(fleet):\n','def legacy_fleet(fleet):\n'+projection)
    progress=change(op.move(source(OLD_KEY+'_progress.py')),contract.old['guard']['sha256'],info['guard']['sha256'])
    changes={KEY+'_bindings.py':''.join(f'{k} = {v!r}\n' for k,v in names.items()),KEY+'_status.py':Path(info['reader']['path']).read_text(),
             KEY+'_route.py':route(oldroute),KEY+'_provider.json':json.dumps(info['provider'],sort_keys=True)+'\n',
             KEY+'_progress.py':progress,OLD_KEY+'_route.py':predecessor,'status_cycle.py':cycle}
    tx=(op.HERE/'transition_v80.py').read_text()
    tx=tx.replace('import transition_v79 as prior',f'import transition_v{version} as prior').replace('import successor169_route as route',f'import {KEY}_route as route')
    tx=tx.replace('V79',f'V{version}').replace('across V80',f'across V{version+1}').replace('SUCCESSOR169_ENROLLMENT',KEY.upper()+'_ENROLLMENT')
    # Nested transition validators receive the already authenticated predecessor view while this third owner is live.
    tx=change(tx,'active, closed = prior.native_assignments(fleet)','active, closed = prior.native_assignments(route.legacy_fleet(fleet))')
    tx=change(tx,'         and inherited["next_hourly170_interface"]',f'         and inherited["closed169_retry"]=={op.CLOSURE!r} and inherited["fifth162_retry_interface"]\n'
              '         and inherited["next_hourly170_interface"]')
    for n,v in [('OWNER',owner),('PACKAGE',package),('READY',active['ready']['sha256'])]:
        tx=change(tx,f'V{version}_{n} = None',f'V{version}_{n} = {v!r}')
    changes[f'transition_v{version+1}.py']=tx
    cut=re.sub(r'(cutover|[vV])('+str(version-1)+'|'+str(version)+')',lambda m:m[1]+str(int(m[2])+1),source(f'cutover{version}.py'))
    for n,path in [('OLD',old),('NEW',target)]:
        cut,count=re.subn('^'+n+r' = BASE / [^\n]+',n+' = BASE / '+repr(path.name),cut,flags=re.M)
        need(count==1,'different cutover '+n)
    prev=read(read(ready['old_owner'])['ready'])['package']
    cut=change(cut,prev['sha256'],package['sha256'])
    changes[f'cutover{version+1}.py']=change(cut,ready['old_owner']['sha256'],owner['sha256'])
    for n,count in [('full170_status.py',1),('cold170_status.py',5),('joint168_status.py',3)]:
        changes[n]=change(source(n),repr(old.name)+')',repr(old.name)+', '+repr(target.name)+')',count)
    changes['split_wire.py']=change(source('split_wire.py'),repr(op.gate.UNIT)+'):',repr(op.gate.UNIT)+', '+repr(op.UNIT)+'):')
    for n,s in changes.items():
        if n.endswith('.py'):ast.parse(s,filename=n)
    return target,{n:s.encode() for n,s in changes.items()}
