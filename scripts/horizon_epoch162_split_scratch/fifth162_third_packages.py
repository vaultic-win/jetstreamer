"""Derive a complete shared price and a sole writer for the third fifth-interval epoch 162 gate."""
import ast
import json
from pathlib import Path
import re

import fifth162_third_operator as op
from fifth162_retry_packages import encoded,one
from following_prepare import read,need
from stage_adjacent_hourly170 import frozen
from stage_next_hourly170_cadence import lift

HERE=Path(__file__).resolve().parent
INTERFACE=dict(path=str(op.INTERFACE_FILE),sha256='f19919608e702dac163656f5f47be4955118e93cd6a7baa52f3c77d405280cd9')
INDEX=dict(path=str(op.NEW/'HELD_INDEX_ACCESS.json'),sha256='6c8f5191f5a45952988a6a1e221dfc0ff40772ee935c26afea3de318936fba33')
KEY=op.KEY
ACCOUNT='fifth_162_third_accounting'
REGISTRATIONS=('fifth162_retry_interface','checkpoint169_73265924_third_interface','adjacent_hourly170_interface','third143_guard_retry')


def checked():
    new,old=read(INTERFACE),read(op.incident.INTERFACE)
    need(new['retry_interface']==op.incident.INTERFACE and new['closed_retry']==op.incident.CLOSURE and new['provider_incident']==op.INCIDENT
         and new['retry_terminal']==read(op.incident.CLOSURE)['terminal'] and new['field']==op.FIELD and new['unit']==op.UNIT
         and new['guard_validation']==op.GUARD_PROOF and new['provider']==frozen(op.PKG/'deployment-seal-receipt.json')
         and new['reader']==frozen(op.PKG/'status162.py') and read(INDEX)['interface']==INTERFACE and read(INDEX)['native']==op.GUARD_PROOF
         and all(new[k]==old[k] for k in ('previous','first_slot','last_slot','bootstrap','terminal','failed_fifth_terminal','kernel_qualification')),
         'different fifth-interval seal or image')
    return new,old


def patch_price(files,parent,dest,digest,revision):
    info,old=checked()
    out={n:(b.replace(bytes(parent),bytes(dest)) if n.endswith('.py') else b,m) for n,(b,m) in files.items() if n!='SHA256SUMS'}
    def source(n):return out[n][0].decode()
    def put(n,s):
        if n.endswith('.py'):ast.parse(s,filename=n)
        out[n]=(s.encode(),out.get(n,(None,0o444))[1])
    history=json.loads(source('SOURCE.json'))
    need(all(history[k] for k in REGISTRATIONS) and history['fifth162_retry_interface']==op.incident.INTERFACE and KEY+'_interface' not in history,'different registration history')
    peer=op.names(source('fifth162_retry_peer.py')).replace('horizon-private-162-fifth-retry-enrollment-v1','horizon-private-162-fifth-third-enrollment-v1')
    for left,right in [(op.incident.INTERFACE,INTERFACE),(old['provider'],info['provider']),(old['reader'],info['reader'])]:
        peer=one(peer,op.names(repr(left)),repr(right))
    peer=one(peer,'    need(spec["failed_fifth"]',f'''    need(spec["closed_retry"]==info["closed_retry"]==ready["fifth162_third_closed_retry"]=={op.incident.CLOSURE!r}
         and spec["provider_incident"]==info["provider_incident"]=={op.INCIDENT!r} and spec["held_indexes"]=={INDEX!r}
         and spec["failed_fifth"]''')
    a=peer.index('def reserve(');b=peer.index('def protect_live',a)
    peer=peer[:a]+peer[a:b].replace('fifth_162_accounting',ACCOUNT)+peer[b:]
    put(KEY+'_peer.py',peer)
    root=source('fifth162_peer.py')
    for name,new in (('prior_fleet','second_projection'),('sample','second_sample'),('occupant','second_occupant'),('apply_resident','second_apply_resident'),('reserve','second_reserve')):
        root=one(root,'def '+name+'(','def '+new+'(')
    effective='whole["fifth_162_third_accounting"] if whole["fifth_162_third_accounting"]["charged"] else whole["fifth_162_accounting"]'
    need(root.count('lane = whole["fifth_162_accounting"]')==2,'unexpected fifth protection callers')
    root=root.replace('lane = whole["fifth_162_accounting"]','lane = '+effective)
    put('fifth162_peer.py',root+f'\nSECOND_IID={op.incident.IID!r}\nSECOND_CLOSURE={op.incident.CLOSURE!r}\n'+(HERE/'fifth162_third_account.py').read_text())
    text=one(source('fifth162_runways.py'),"fifth = whole['fifth_162_accounting']",'fifth = '+effective)
    put('fifth162_runways.py',text)
    put('price143_floor_retry.py',one(source('price143_floor_retry.py'),'fifth = quote["fifth_162_accounting"]','fifth = '+effective.replace('whole[','quote[')))
    successor=source('successor_price.py')
    for quote in ('"',"'"):
        end=quote+op.incident.UNIT+quote
        successor=one(successor,end+')',end+', '+quote+op.UNIT+quote+')')
    put('successor_price.py',successor)
    after=source('after_stop.py')
    start=after.index("    core.need(assembly['native_terminal']['INVOCATION_ID']=='f097aed2a8f647398854fa6139f02d32'")
    end=after.index('    # The failed producer',start)
    need("raw['candidate_170_growth_bytes'] == raw['required_home']-raw['guard_floor'] == 36*G" in after[start:end]
         and "raw['fleet'] == first['fleet']" in after[start:end],'unexpected inherited protection predicate')
    put('after_stop.py',after[:start]+'''    audit=runpy.run_path(str(directory/'fifth162_gate_census.py'))
    audit['check_protection'](assembly,raw,first,previous,paid)
'''+after[end:])
    put('fifth162_gate_census.py',(HERE/'fifth162_gate_census.py').read_text())
    lane=op.names(source('fifth162_retry_price.py')).replace('fifth_162_retry_accounting',ACCOUNT)
    lane=one(lane,op.incident.INTERFACE['sha256'],INTERFACE['sha256'])
    lane=one(lane,'fifth162_retry=phase==','fifth162_third=phase==')
    lane=one(lane,'and owner["phase"] == "held" and installed > 0', '''and owner["actor"] and owner["lease"] and owner["lease"] != FAILED_LEASE
             and owner["actor"] != second["owner"]["actor"] and owner["lease"] != second["owner"]["lease"]
             and held != second["owner"]["invocation_id"] and owner["phase"] == "held" and installed > 0''')
    lane=one(lane,'    remaining = accounting["remaining_output"]',f'''    second=whole["fifth_162_retry_accounting"]
    need(whole["fifth_162_accounting"]==second and second["phase"]=="terminal" and second["charged"]
         and second["owner"]["invocation_id"]=={op.incident.IID!r} and second["owner"]["actor"]=={read(op.incident.CLOSURE)['held']!r}
         and second["owner"]["lease"]=={read(op.incident.CLOSURE)['lease']!r} and second["additional_home"]==OUTPUT+CONTROL
         and second["additional_cpu"]==second["additional_ram"]==second["resident_credit"]==0,"missing second closed fifth lease")
    remaining = accounting["remaining_output"]''')
    lane=one(lane,'need(whole["fifth_162_accounting"]["owner"]["actor"] == ref',f'need(whole[{ACCOUNT!r}]["owner"]["actor"] == ref')
    lane=one(lane,'    whole = module["complete_roster"]',f'''    need(spec["closed_retry"]==scope["closed_retry"]==info["closed_retry"]=={op.incident.CLOSURE!r}
         and spec["provider_incident"]==scope["provider_incident"]=={op.INCIDENT!r} and spec["held_indexes"]=={INDEX!r},
         "different closed held gate or commissioned index proof")
    whole = module["complete_roster"]''')
    put(KEY+'_price.py',lane)
    cap=source('capacity.py')
    cap=one(cap,"'fifth162_retry_price.py',","'fifth162_retry_price.py','fifth162_third_price.py','fifth162_third_peer.py','fifth162_gate_census.py',")
    cap=one(cap,'fifth162_retry=False,','fifth162_retry=False, fifth162_third=False,')
    cap=one(cap,"fifth['reserve'](custody,early_fifth,later_fifth,fifth162_retry)","fifth['reserve'](custody,early_fifth,later_fifth,fifth162_third)")
    put('capacity.py',cap)
    history.update(revision=revision,prior_shared_price=digest,fifth162_third_revision=revision,fifth162_third_interface=INTERFACE,
                   fifth162_third_closed=op.prior.CLOSED,fifth162_third_closed_retry=op.incident.CLOSURE,fifth162_third_indexes=INDEX,
                   fifth162_third_provider=info['provider'],fifth162_third_kernel=info['kernel_qualification'])
    out['SOURCE.json']=encoded(history),0o444
    return out


def writer(files,old,target,number,owner,active,ready,revision):
    info,second=checked()
    get=lambda k:files[k][0].decode()
    closed=read(op.incident.CLOSURE)
    cycle=lift(get('status_cycle.py'),number,number+1)
    def insert(text,line,added):
        m,=re.finditer(r'^( *)'+re.escape(line)+r'$',text,re.M)
        return one(text,m[0],m[0]+''.join('\n'+m[1]+item for item in added))
    cycle=insert(cycle,'import fifth162_retry_route as second162_route',
                 ['fifth162_retry_route = second162_route',f'if FAILED166_VERSION >= {number+1}:', '    import fifth162_third_route as second162_route'])
    line='modules.extend([second162_route,second162_route.fifth,second162_route.progress,fifth162_retry_bindings])'
    cycle=insert(cycle,line,[f'if FAILED166_VERSION >= {number+1}:','    import fifth162_third_bindings',
                              '    modules.extend([second162_route,second162_route.fifth,second162_route.progress,fifth162_third_bindings])'])
    cycle=one(cycle,line,line.replace('second162_route','fifth162_retry_route'))
    prior_route=get('fifth162_retry_route.py')
    prefix='    from fifth162_third_route import earlier_fleet as before_third\n    fleet=before_third(fleet)\n'
    new_parent=one(prior_route,'    row = fleet.get(fifth.FIELD)',prefix+'    row = fleet.get(fifth.FIELD)')
    route=op.names(prior_route).replace('import fifth162_route as prior','import fifth162_retry_route as prior')
    route=route.replace('private162_fifth_retry_', 'private162_fifth_third_')
    route=one(route,repr(op.prior.OLD_IID),repr(op.incident.IID))
    route=one(route,'    recorded = fleet[prior.fifth.FIELD]','    recorded = fleet.get(prior.fifth.FIELD) or row')
    route=one(route,'and model["failed_fifth_terminal"] == info["failed_fifth_terminal"] == FAILED',
              'and model["retry_terminal"] == info["retry_terminal"] == FAILED and checked(info["closed_retry"])["terminal"] == FAILED')
    route=one(route,'fifth162_third_predecessor=PREVIOUS,fifth162_third_closed=FAILED)',
              'fifth162_third_predecessor=PREVIOUS,fifth162_third_closed=info["failed_fifth_terminal"],\n                fifth162_third_closed_retry=info["closed_retry"],fifth162_third_retry_terminal=FAILED)')
    a='''        need(old.get("private162_fifth_held") == before["held_owner"] and old["authenticated_readback"]'''
    route=one(route,a,f'''        wire_second=old.get("private162_fifth_retry_held")==before["held_owner"]
        wire_first=(not old.get("private162_fifth_retry_held") and old.get("private162_fifth_held")=={op.prior.HELD!r}
                    and checked({op.incident.CLOSURE!r})["no_grant"])
        need((wire_second or wire_first) and old["authenticated_readback"]''')
    route=one(route,'old.get("producer_invocation_id") in (IID,None)','old.get("producer_invocation_id") in ((IID,None) if wire_second else ('+repr(op.prior.OLD_IID)+',None))')
    route += '''

def earlier_assignments(head):
    """Derive exactly the view passed to the older assignment readers from an authenticated head."""
    from checkpoint169_73265924_third_route import legacy_fleet
    return legacy_fleet(earlier_fleet(checked(head)))
'''
    bindings=dict(INTERFACE=INTERFACE,OPERATOR=info['provider'],READER=info['reader'],SCOPE=info['scope'],
                  FAILED=closed['terminal'],FAILED_HELD=closed['held'],PREVIOUS=info['previous'])
    changes={'status_cycle.py':cycle,'fifth162_retry_route.py':new_parent,KEY+'_route.py':route,
             KEY+'_bindings.py':''.join(f'{k} = {v!r}\n' for k,v in bindings.items()),KEY+'_provider.json':json.dumps(info['provider'],sort_keys=True)+'\n',
             KEY+'_status.py':Path(info['reader']['path']).read_text(),
             KEY+'_progress.py':one(op.names(get('fifth162_retry_progress.py')),second['guard']['sha256'],info['guard']['sha256'])}
    for number_with_check in (70,71,83):
        name=f'transition_v{number_with_check}.py'
        source=get(name)
        changes[name]=one(source,'    need(checked(head) == fleet,',
                          '    from fifth162_third_route import earlier_assignments as authenticated_view\n'
                          '    need(authenticated_view(head) == fleet,')
    trans=get('transition_v86.py')
    trans=one(trans,'    need(fleet == checked(head) and actor["retry_scope"]',
              '    from fifth162_third_route import earlier_assignments as authenticated_view\n'
              '    need(fleet == authenticated_view(head) and actor["retry_scope"]')
    trans=one(trans,'    context = SimpleNamespace(fleet=fleet,fleet_ref=head,sample_ref=fleet["observer"])',
              '    context = SimpleNamespace(fleet=checked(head),fleet_ref=head,sample_ref=fleet["observer"])')
    header='    if row["phase"] == "terminal":\n        need(unit not in active and closed.get(unit,iid) == iid'
    recorder=dict(path='/var/lib/jetstreamer/horizon_runtime_data/epoch143-third-hourly-20261128-v1/guard-retry-v2/terminal-capture-v2/PID1_EXIT.json',
                  sha256='84d8b9be43de27dc35fae282fb5556b71e74ac437121e9cb2c276e759d2ca44c')
    trans=one(trans,header,'''    if row["phase"] == "terminal":
        if unit in active:
            recorded=fleet[third.PROFILE.field]
            previous=dict(unit=unit,iid=iid,pid=str(actor["producer_pid"]),intent=ref)
            capture=checked('''+repr(recorder)+''')
            final=capture["properties"]
            need(active[unit]==previous and recorded["phase"] in ("held","bootstrap","worker")
                 and recorded["held_owner"]==ref and recorded["actor"]==capture["actor"]==actor and recorded["unit"]["InvocationID"]==iid
                 and final["Id"]==unit and final["InvocationID"]==row["native_terminal"]["invocation_id"]==iid
                 and final["ExecMainPID"]==previous["pid"] and final["MainPID"]==final["ControlPID"]=="0"
                 and final["ActiveState"]=="inactive" and final["Result"]=="success" and final["ExecMainStatus"]=="0",
                 "recorded 143 owner lacks its exact native terminal")
            del active[unit]
        need(unit not in active and closed.get(unit,iid) == iid''')
    changes['transition_v86.py']=trans
    target58='def before_adjacent_170(fleet, config):'
    changes['transition_v58.py']=one(get('transition_v58.py'),target58,target58+'''
    import hourly170_from_73787145_status as latest
    config=latest.history_config(fleet,config)
    current=fleet.get(latest.FIELD)
    if latest.active(current):
        active=[row for row in fleet["actual_active_private_diagnostics"] if row["epoch"]==170]
        actor=checked(current["actor_ref"])
        need(active==[current] and current["actor"]==actor and current["unit"]["Id"]==latest.UNIT
             and current["unit"]["InvocationID"]==actor["producer_invocation_id"]
             and int(current["unit"]["MainPID"])==actor["producer_pid"]
             and current["phase"] in ("worker","bootstrap") and current["release"]==bound(Path(latest.interface()["release_path"])),
             "different current 170 in legacy handoff")
        fleet=dict(fleet,actual_active_private_diagnostics=[row for row in fleet["actual_active_private_diagnostics"] if row!=current])
''')
    tx=(HERE/'fifth162_transition.py').read_text()
    i=tx.index('def adjacent_170(');j=tx.index('def native_assignments(',i)
    tx=tx[:i]+tx[j:]
    tx=tx.replace('import transition_v82 as prior',f'import transition_v{number} as prior').replace('import fifth162_route as route','import fifth162_third_route as route')
    tx=one(tx,'    active, closed = prior.native_assignments(fleet)\n    adjacent_170(fleet,active,closed)\n    third_143(fleet,active,closed)',
           '    active, closed = prior.native_assignments(route.earlier_fleet(fleet))')
    tx=one(tx,'route.fourth_terminal(fleet)','route.failed_fifth(fleet)')
    tx=one(tx,"and inherited['third_hourly143_contract'] and inherited['successor169_interface']",
           "and inherited['third143_guard_retry'] and inherited['checkpoint169_73265924_third_interface'] and inherited['hourly170_from_73787145_interface']")
    for k,v in [('OWNER',owner),('PACKAGE',ready['package']),('READY',active['ready']['sha256'])]:tx=one(tx,k+' = None',k+' = '+repr(v))
    changes[f'transition_v{number+1}.py']=tx+f'\nV{number}_SHA=OWNER["sha256"]\nV{number}_SEAL=PACKAGE["sha256"]\n'
    cut=re.sub(r'(cutover|[vV])('+str(number-1)+'|'+str(number)+')',lambda m:m[1]+str(int(m[2])+1),get(f'cutover{number}.py'))
    for n,path in [('OLD',old),('NEW',target)]:
        cut,c=re.subn('^'+n+r' = BASE / [^\n]+',n+' = BASE / '+repr(path.name),cut,flags=re.M);need(c==1,'different cutover')
    previous=read(read(ready['old_owner'])['ready'])['package']
    cut=one(cut,previous['sha256'],ready['package']['sha256'])
    changes[f'cutover{number+1}.py']=one(cut,ready['old_owner']['sha256'],owner['sha256'])
    for n,k in [('full170_status.py',1),('cold170_status.py',5),('joint168_status.py',3)]:
        anchor=repr(old.name)+')';text=get(n)
        need(text.count(anchor)==k,'unexpected observer allowlist')
        changes[n]=text.replace(anchor,repr(old.name)+', '+repr(target.name)+')')
    result={n:v for n,v in files.items() if n not in ('SOURCE.json','SHA256SUMS')}
    for n,s in changes.items():
        if n.endswith('.py'):ast.parse(s,filename=n)
        result[n]=(s.encode(),files.get(n,(None,0o444))[1])
    result['SOURCE.json']=encoded(dict(source_commit=revision,preceding_writer=owner,preceding_package=ready['package'],
                                       interface=INTERFACE,provider_incident=op.INCIDENT,changed=sorted(changes))),0o444
    return result
