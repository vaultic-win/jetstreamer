"""Extend the current native roster and cadence for the guarded fifth epoch 170 attempt."""
import json
from pathlib import Path
import re

import fifth_retry73794079_receiver as fifth
import fourth_retry73794079_packages as prior
from following_prepare import git,need,read,reference
from stage_next_hourly170_cadence import lift

reg,once,encoded=prior.reg,prior.once,prior.encoded
HERE=Path(__file__).resolve().parent
SCOPE,DRAIN,GUARD=fifth.identity()
QA=fifth.root_ref(fifth.CONTROL/'OBSERVER_QA.json')
ENROLL='--enroll-fifth-170-from-73794079'


def parents(price_sha,owner_sha):
    return prior.parents(price_sha,owner_sha,history=prior.fourth,history_scope=prior.SCOPE,successor=fifth)


def price(files,p,receiver,revision):
    entries={name:(data.replace(bytes(p.price()),bytes(p.price(1))) if name.endswith('.py') else data,mode)
             for name,(data,mode) in files.items() if name!='SHA256SUMS'}
    source=entries[reg.ROSTER][0].decode()
    start=source.index('FOURTH_SCOPE = ')
    earlier,old=source[:start],source[start:]
    earlier=once(earlier,'in (SCOPE, RETRY_SCOPE, THIRD_SCOPE, FOURTH_SCOPE)','in (SCOPE, RETRY_SCOPE, THIRD_SCOPE, FOURTH_SCOPE, FIFTH_SCOPE)')
    saved=old
    for op in ('selected_receiver','owner','register'):
        saved=once(saved,'def '+op+'(','def fourth_'+op+'(')
    nxt=old.replace('FOURTH_','FIFTH_').replace('fourth73794079','fifth73794079').replace('retry-v4','retry-v5')
    for key,pin in dict(FIFTH_SCOPE=SCOPE,FIFTH_RECEIVER=receiver,FIFTH_DRAIN=DRAIN).items():
        previous,=re.findall(r'^'+key+r' = (.*)$',nxt,re.M)
        nxt=once(nxt,key+' = '+previous,key+' = '+repr(pin))
    nxt=once(nxt,'FIFTH_FAILED_IID = "'+prior.fourth.IID+'"','FIFTH_FAILED_IID = "'+fifth.IID+'"')
    nxt=nxt.replace(prior.fourth.READY,fifth.READY).replace(prior.fourth.FAILURE_KEY,fifth.FAILURE_KEY)
    nxt=nxt.replace('fourth_receiver','fifth_receiver').replace('    third_receiver(core)','    fourth_receiver(core)')
    for method in ('selected_receiver','owner','register'):
        nxt=nxt.replace('return third_'+method+'(','return fourth_'+method+'(')
    nxt=once(nxt,'(FAILURE_IID, THIRD_FAILED_IID, FIFTH_FAILED_IID)','(FAILURE_IID, THIRD_FAILED_IID, FOURTH_FAILED_IID, FIFTH_FAILED_IID)')
    nxt,n=re.subn(r'price\["epoch169_account"\] == [\'"]checkpoint_169_\d+_accounting[\'"]',
                    'price["epoch169_account"] == '+repr(f'checkpoint_169_{p.peer_bank}_accounting'),nxt)
    need(n==1, 'previous 169 price binding missing')
    entries[reg.ROSTER]=(earlier+saved+'\n'+nxt).encode(),files[reg.ROSTER][1]
    src=json.loads(files['SOURCE.json'][0])
    need(src[prior.fourth.READY]==prior.SCOPE and src[prior.fourth.FAILURE_KEY]==prior.fourth.DRAIN,'different parent price')
    src.update(revision=revision,prior_shared_price=p.price_seal)
    src.update({fifth.READY:SCOPE,fifth.FAILURE_KEY:DRAIN,reg.PREFIX+'_fifth_receiver':receiver})
    entries['SOURCE.json']=encoded(src),0o444
    return entries


def cycle(raw,p):
    n=p.writer_version
    raw=lift(raw,n,n+1)
    point='import fourth73794079_status as hourly170_from_73794079_status'
    m,=re.finditer(r'^( *)'+point+'$',raw,re.M); pad=m[1]
    raw=once(raw,pad+point,pad+point+'\n'+pad+f'if FAILED166_VERSION >= {n+1}:\n'+pad+'    import fifth73794079_status as hourly170_from_73794079_status')
    point="                need(ready[key] == hourly170_from_73794079_status.INTERFACE, 'unregistered private 170 receiver')"
    raw=once(raw,point,f'                if FAILED166_VERSION >= {n+1}:\n                    key = {fifth.READY!r}\n'+point)
    point='        for module in modules:'
    raw=once(raw,point,f'        if FAILED166_VERSION >= {n+1}:\n            previous = hourly170_from_73794079_status.history.history.history\n            modules.extend([previous, previous.contract, previous.gap])\n'+point)
    point=f"    if FAILED166_VERSION >= 113 and len(sys.argv) == 4 and sys.argv[1] == '{prior.ENROLL}':"
    start=raw.index(point)
    old=raw[start:raw.index('        return\n',start)+len('        return\n')]
    nxt=old.replace('>= 113',f'>= {n+1}').replace(prior.ENROLL,ENROLL)
    return once(raw,old,nxt+old.replace('FAILED166_VERSION >= 113',f'113 <= FAILED166_VERSION <= {n}'))


def writer(files,p,modules,revision):
    n=p.writer_version
    src=lambda name:files[name][0].decode()
    active=read(p.owner);ready=read(active['ready'])
    updates={name:raw.decode() for name,(raw,mode) in modules.items()}
    updates['status_cycle.py']=cycle(src('status_cycle.py'),p)
    transition=prior.shared.transition(p,ready,active)
    transition=once(transition,'import third73794079_status as route','import fifth73794079_status as route')
    updates[f'transition_v{n+1}.py']=transition.replace(prior.third.READY,fifth.READY).replace(prior.third.FAILURE_KEY,fifth.FAILURE_KEY)
    point='    state = node.native.props(unit, node.PROPS)'
    updates['transition_v113.py']=once(src('transition_v113.py'),point,'''    from fifth73794079_status import contract as successor
    if (successor.CONTROL / "SUCCESSOR_ACTOR.json").exists():
        successor.require_failed(row)
        need(iid == successor.FAILURE_IID, "different retained fourth epoch 170 gate")
        closed[unit] = iid
        return active, closed
'''+point)
    point='    """Project the old native terminal into earlier cutover validators."""'
    updates['fourth73794079_status.py']=once(src('fourth73794079_status.py'),point,point+'''
    from fifth73794079_status import legacy_fleet as before_fifth
    fleet = before_fifth(fleet)''')
    old=src('fourth73794079_native.py')
    point='         and prior["actor_ref"] == bound(ACTOR) and prior["observer"] == fleet["observer"]'
    old=once(old,point,'         and prior["actor_ref"] == bound(ACTOR)\n         and (prior["observer"] == fleet["observer"] or retained_terminal(fleet,prior))')
    point='def retained_population(fleet, config):'
    updates['fourth73794079_native.py']=once(old,point,'''def retained_terminal(fleet, row):
    from fifth73794079_status import FAILED_FIELD, contract
    if row != fleet.get(FAILED_FIELD):
        return False
    contract.require_failed(row)
    checked(row["observer"])
    return True


'''+point)
    return prior.finish_writer(files,p,updates,revision,SCOPE,QA,DRAIN)


def derive(p):
    qa=read(QA); receiver=qa['package']
    modules=reg.read_package(fifth.DEST,receiver['sha256'])
    need(qa['interface']==SCOPE and qa['drain']==DRAIN and not qa['producer_started'] and qa['guard']==GUARD
         and qa['verifies_physical_guard_and_overlap'] and modules==fifth.members(SCOPE), 'unqualified fifth receiver')
    revision=git(HERE.parents[1],'rev-parse','HEAD').decode().strip()
    proposals=dict(price=price(reg.read_package(p.price(),p.price_seal['sha256']),p,receiver,revision),
                   writer=writer(reg.read_package(p.writer(),p.writer_seal['sha256']),p,modules,revision))
    return proposals,dict(source_commit=revision,price_parent=p.price_seal,writer_parent=p.owner,writer_parent_package=p.writer_seal,
        interface=SCOPE,receiver=receiver,receiver_qa=QA,prior_drain=DRAIN,peer_bank=p.peer_bank,packages=prior.package_checks(proposals))

