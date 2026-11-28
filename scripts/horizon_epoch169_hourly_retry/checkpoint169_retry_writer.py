"""Extend the current sole writer with the retry and keep the failed attempt in its own status fields."""
from pathlib import Path
import ast
import json
import re

from checkpoint169_registration import HERE, need, read
import checkpoint169_retry_operator as op
from checkpoint169_retry_price import change, route_names
from stage_next_hourly170_cadence import lift

KEY = op.KEY
OLD_KEY = op.original.KEY


def route(source):
    text = route_names(source)
    text = change(text,'import successor169_route as prior',f'import {OLD_KEY}_route as prior')
    text = change(text,'OLD_IID = "'+op.original.ROUTE.previous_iid+'"',f'OLD_IID = "{op.IID}"')
    text = text.replace('private169_from_73265924_', 'private169_from_73265924_retry_')
    text = text.replace('private169_from_73259077_', 'private169_from_73265924_')
    start = text.index('def previous(')
    end = text.index('def legacy_fleet(',start)
    text = text[:start]+'''def previous(fleet):
    row = fleet[prior.FIELD]
    previous_bank = prior.previous(fleet)
    end, held, grant, lease = map(checked,(refs.FAILED,refs.FAILED_HELD,refs.FAILED_GRANT,refs.FAILED_LEASE))
    closed = checked(refs.FAILED_ATTEMPT)
    need(previous_bank["terminal"] == checked(refs.PREVIOUS)["pid1"]
         and closed["terminal"] == refs.FAILED and closed["held"] == refs.FAILED_HELD
         and closed["grant"] == refs.FAILED_GRANT and closed["lease"] == refs.FAILED_LEASE
         and row["phase"] == "terminal" and row["unit"]["Id"] == held["producer_unit"] == prior.UNIT
         and row["producer_invocation_id"] == held["producer_invocation_id"] == grant["iid"] == closed["invocation"] == OLD_IID
         and row["held_owner"] == closed["held"] == end["held"] == grant["held"]
         and checked(held["intent"])["lease"] == closed["lease"] and lease["donor"] == refs.DONOR
         and row["terminal"] == end["pid1"] and end["pid1"]["EXIT_STATUS"] == "1"
         and closed["image"] == end["image"] == held["mounts"]["image"] and not end["private_checkpoint_matched"]
         and not end["canonical_writes"] and not end["resource_credit_bytes"], "changed failed 169 invocation or custody")
    return row


'''+text[end:]
    text = change(text,'    return dict(fleet,actual_active_private_diagnostics=', '    return dict({k:v for k,v in fleet.items() if k != FIELD},actual_active_private_diagnostics=')
    text = change(text,'previous_terminal=refs.PREVIOUS','previous_terminal=refs.FAILED,previous_invocation=OLD_IID,bootstrap_terminal=refs.PREVIOUS')
    text = change(text,'spec["previous_interface"] == prior.refs.INTERFACE',
                  'spec["prior_interface"] == prior.refs.INTERFACE == refs.PRIOR_INTERFACE and spec["failed_terminal"] == refs.FAILED\n'
                  '         and spec["failed_attempt"] == model["failed_attempt"] == refs.FAILED_ATTEMPT\n'
                  '         and spec["previous_interface"] == prior.prior.refs.INTERFACE')
    return change(text,f'{KEY}_donor=refs.DONOR)',f'{KEY}_donor=refs.DONOR,{KEY}_failed=refs.FAILED,\n'
                  f'                {KEY}_failed_attempt=refs.FAILED_ATTEMPT,{KEY}_prior_interface=refs.PRIOR_INTERFACE)')


def build(files,owner,package,active,before,contract):
    def source(name):
        return files[name][0].decode()
    info, original = contract.info, contract.old
    ready=read(active['ready'])
    old=Path(package['path']).parent
    target=old.with_name(f'tools-cold168-retry5-failed166-v{before+1}-entry146')
    need(ready[OLD_KEY+'_interface']==op.OLD_INTERFACE and ready['fifth162_retry_interface']
         and ready['fifth162_retry_closed'] and KEY+'_interface' not in ready
         and ready['package']==package and active['new']['program']==str(old/'status_cycle.py'),
         'different original checkpoint or preceding writer')
    names=dict(INTERFACE=contract.interface, SCOPE=info['scope'], OPERATOR=info['provider'], READER=info['reader'],
               PREVIOUS=contract.previous, PREVIOUS_HELD=info['previous_held'], PREVIOUS_GRANT=info['previous_grant'],
               DONOR=info['previous_lease'], PRIOR_INTERFACE=op.OLD_INTERFACE, FAILED=op.CLOSED,
               FAILED_HELD=op.HELD, FAILED_GRANT=op.GRANT, FAILED_LEASE=op.LEASE, FAILED_ATTEMPT=info['failed_attempt'])
    cycle=lift(source('status_cycle.py'),before,before+1)
    anchor=f'import {OLD_KEY}_route as retry169_status'
    match,=re.finditer(r'^( *)'+anchor+'$',cycle,re.M)
    indent=match[1]
    cycle=change(cycle,match[0],match[0]+'\n'+indent+'checkpoint169_prior = retry169_status\n'+indent+f'if FAILED166_VERSION >= {before+1}:\n'
                 +indent+'    '+anchor.replace(OLD_KEY,KEY))
    anchor='modules += [successor169_prior,successor169_prior.live,successor169_prior.progress,successor169_prior.refs]'
    match,=re.finditer(r'^( *)'+re.escape(anchor)+'$',cycle,re.M)
    indent=match[1]
    cycle=change(cycle,match[0],match[0]+'\n'+indent+f'if FAILED166_VERSION >= {before+1}:\n'+indent+'    '+anchor.replace('successor169_prior','checkpoint169_prior'))
    predecessor=source(OLD_KEY+'_route.py')
    projection=f'    from {KEY}_route import legacy_fleet as before_retry\n'
    installed=change(predecessor,'def legacy_fleet(fleet):\n','def legacy_fleet(fleet):\n'+projection+'    fleet = before_retry(fleet)\n')
    transition84=change(source('transition_v84.py'),'    row = route.live.current(fleet)',projection+'    row = route.live.current(before_retry(fleet))')
    progress=change(op.move(source(OLD_KEY+'_progress.py')),original['guard']['sha256'],info['guard']['sha256'])
    changes={KEY+'_bindings.py':''.join(f'{k} = {v!r}\n' for k,v in names.items()),KEY+'_status.py':Path(info['reader']['path']).read_text(),
             KEY+'_route.py':route(predecessor), KEY+'_provider.json':json.dumps(info['provider'],sort_keys=True)+'\n',
             KEY+'_progress.py':progress,OLD_KEY+'_route.py':installed,'status_cycle.py':cycle,'transition_v84.py':transition84}
    tx=(HERE/'transition_v80.py').read_text()
    tx=tx.replace('import transition_v79 as prior',f'import transition_v{before} as prior')
    tx=tx.replace('import successor169_route as route',f'import {KEY}_route as route').replace('V79',f'V{before}').replace('across V80',f'across V{before+1}')
    tx=change(tx,'SUCCESSOR169_ENROLLMENT',KEY.upper()+'_ENROLLMENT')
    tx=change(tx,'         and inherited["next_hourly170_interface"]','         and inherited["fifth162_retry_interface"] and inherited["fifth162_retry_closed"]'
              ' and inherited["third143_guard_retry"]\n         and inherited["next_hourly170_interface"]')
    for k,v in [('OWNER',owner),('PACKAGE',package),('READY',active['ready']['sha256'])]:
        tx=change(tx,f'V{before}_{k} = None',f'V{before}_{k} = {v!r}')
    changes[f'transition_v{before+1}.py']=tx
    cut=re.sub(r'(cutover|[vV])('+str(before-1)+'|'+str(before)+')',lambda m:m[1]+str(int(m[2])+1),source(f'cutover{before}.py'))
    for name,path in [('OLD',old),('NEW',target)]:
        cut,n=re.subn('^'+name+r' = BASE / [^\n]+',name+' = BASE / '+repr(path.name),cut,flags=re.M)
        need(n==1,'different cutover '+name)
    previous=read(read(ready['old_owner'])['ready'])['package']
    cut=change(cut,previous['sha256'],package['sha256'])
    changes[f'cutover{before+1}.py']=change(cut,ready['old_owner']['sha256'],owner['sha256'])
    for name,count in [('full170_status.py',1),('cold170_status.py',5),('joint168_status.py',3)]:
        changes[name]=change(source(name),repr(old.name)+')',repr(old.name)+', '+repr(target.name)+')',count)
    changes['split_wire.py']=change(source('split_wire.py'),repr(original['unit'])+'):',repr(original['unit'])+', '+repr(op.UNIT)+'):')
    for name,body in changes.items():
        if name.endswith('.py'):
            ast.parse(body,filename=name)
    return target,{n:b.encode() for n,b in changes.items()}
