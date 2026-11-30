"""Extend the currently active price and its single cadence writer by one 170 attempt."""
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy

import fourth_retry73794079_receiver as fourth
import third_retry73794079_packages as shared
from following_prepare import git, need, read, reference
from derive_retry73794079 import Registration, read_package
from stage_next_hourly170_cadence import lift

reg, once = shared.reg, shared.once
third = fourth.previous
HERE = Path(__file__).resolve().parent
QA = dict(path=str(fourth.CONTROL/'OBSERVER_PHYSICAL_QA.json'), sha256='e970c95d8782cd5649ebb2ba47cbf5f3b223ded253d28a969798e95cc89ee83e')
SCOPE = dict(path=str(fourth.CONTROL/'RETRY_WRITER_INTERFACE.json'),sha256='98ecf37d5a8a966cf400b1ad9c1f365b271e5a9918680b8cdd3d4bb7cbbf4196')
ENROLL = '--enroll-fourth-170-from-73794079'
encoded = shared.encoded


def parents(price_sha, owner_sha, *, history=third, history_scope=third.SCOPE, successor=fourth):
    need(reference(shared.ENTRY)['sha256'] == shared.ENTRY_SHA, 'unrecognized roster selector')
    api=runpy.run_path(str(shared.ENTRY))
    (pv,folder),(wv,owner_path)=api['current']()
    price, owner = api['package'](folder), reference(owner_path)
    need(price['sha256']==price_sha and owner['sha256']==owner_sha, 'registration parent changed')
    ready=read(read(owner)['ready']); src=read(reference(folder/'SOURCE.json'))
    banks={int(k.removeprefix('checkpoint169_').removesuffix('_interface')) for k in ready if re.fullmatch(r'checkpoint169_\d+_interface',k)}
    need(banks and all(ready[k]==src[k] for k in ready if re.fullmatch(r'checkpoint169_\d+_interface|(?:ninth|tenth)162_interface',k))
         and src[history.READY]==ready[history.READY]==history_scope and src[history.FAILURE_KEY]==ready[history.FAILURE_KEY]==history.DRAIN
         and successor.READY not in src and successor.READY not in ready and ready['publication167'] and src['publication167'],
         'parent lost an accepted receiver or already added this fourth attempt')
    p=Registration(wv,owner,ready['package'],pv,price,max(banks))
    need(p.price()==folder and p.writer()/'status_cycle.py'==Path(read(owner)['new']['program'])
         and reference(p.writer()/'deployment-seal-receipt.json')==p.writer_seal,'different parent runtime')
    return p


def price(files,p,receiver,revision):
    entries={name:(data.replace(bytes(p.price()),bytes(p.price(1))) if name.endswith('.py') else data,mode)
             for name,(data,mode) in files.items() if name!='SHA256SUMS'}
    source=entries[reg.ROSTER][0].decode()
    cut=source.index('THIRD_SCOPE = ')
    earlier,prior=source[:cut],source[cut:]
    earlier=once(earlier,'in (SCOPE, RETRY_SCOPE, THIRD_SCOPE)','in (SCOPE, RETRY_SCOPE, THIRD_SCOPE, FOURTH_SCOPE)')
    saved=prior
    for method in ('selected_receiver','owner','register'):
        saved=once(saved,'def '+method+'(','def third_'+method+'(')
    stable=earlier+saved
    adapter=prior
    mappings=dict(THIRD_SCOPE=SCOPE, THIRD_RECEIVER=receiver, THIRD_DRAIN=fourth.DRAIN)
    for key,pin in mappings.items():
        before=re.search(r'^'+key+r' = (.*)$',adapter,re.M)
        need(before is not None, 'missing preceding receiver binding '+key)
        adapter=once(adapter,before[0],key+' = '+repr(pin))
    adapter=adapter.replace('THIRD_','FOURTH_').replace('third73794079','fourth73794079').replace('retry-v3','retry-v4')
    # Path substitutions above also affect explicitly pinned objects in earlier attempt directories.
    for key,pin in mappings.items():
        k=key.replace('THIRD','FOURTH')
        m=re.search(r'^'+k+r' = (.*)$',adapter,re.M)
        adapter=once(adapter,m[0],k+' = '+repr(pin))
    adapter=once(adapter,'directory = ROOT/"retry-v4"/"observer-modules"',
                 'directory = ROOT/"retry-v4"/'+repr(fourth.DEST.name))
    adapter=once(adapter,third.IID,fourth.IID)
    adapter=adapter.replace(third.READY,fourth.READY).replace(third.FAILURE_KEY,fourth.FAILURE_KEY)
    adapter=adapter.replace('third_receiver','fourth_receiver').replace('    retry_receiver(core)','    third_receiver(core)')
    adapter=adapter.replace('second_selected_receiver','third_selected_receiver').replace('second_owner','third_owner').replace('second_register','third_register')
    adapter=once(adapter,'(FAILURE_IID, FOURTH_FAILED_IID)','(FAILURE_IID, THIRD_FAILED_IID, FOURTH_FAILED_IID)')
    adapter,count=re.subn(r'price\["epoch169_account"\] == [\'"]checkpoint_169_\d+_accounting[\'"]',
                         'price["epoch169_account"] == '+repr(f'checkpoint_169_{p.peer_bank}_accounting'),adapter)
    need(count==1,'unknown prior 169 price binding')
    anchor='and price["resource_credit_bytes"] == 0 and not price["replay_launch_authorized"]'
    adapter=once(adapter,anchor,anchor+'''
              and price["disk_policy"] == "live-guard-overlap-and-century-reserve-v1"
              and price["selected_guard_floor"] == price["minimum_guard_floor"] == price["physical_disk"]["guard_floor"]
              and price["physical_disk"]["margin"] >= 0
              and price["physical_disk"]["available"] >= price["physical_disk"]["required"]''')
    entries[reg.ROSTER]=(stable+'\n'+adapter).encode(),files[reg.ROSTER][1]
    src=json.loads(files['SOURCE.json'][0])
    need(src[third.READY]==third.SCOPE and src[third.FAILURE_KEY]==third.DRAIN,'unknown third price')
    src.update(revision=revision,prior_shared_price=p.price_seal)
    src.update({fourth.READY:SCOPE,fourth.FAILURE_KEY:fourth.DRAIN,reg.PREFIX+'_fourth_receiver':receiver})
    entries['SOURCE.json']=encoded(src),0o444
    return entries


def cycle(raw,p):
    number=p.writer_version
    raw=lift(raw,number,number+1)
    anchor='import third73794079_status as hourly170_from_73794079_status'
    match,=re.finditer(r'^( *)'+anchor+'$',raw,re.M);pad=match[1]
    raw=once(raw,pad+anchor,pad+anchor+'\n'+pad+f'if FAILED166_VERSION >= {number+1}:\n'+pad+'    import fourth73794079_status as hourly170_from_73794079_status')
    anchor="                need(ready[key] == hourly170_from_73794079_status.INTERFACE, 'unregistered private 170 receiver')"
    raw=once(raw,anchor,f'                if FAILED166_VERSION >= {number+1}:\n                    key = {fourth.READY!r}\n'+anchor)
    anchor='        for module in modules:'
    raw=once(raw,anchor,f'        if FAILED166_VERSION >= {number+1}:\n            previous = hourly170_from_73794079_status.history.history\n            modules.extend([previous, previous.contract, previous.gap])\n'+anchor)
    point="    if FAILED166_VERSION >= 110 and len(sys.argv) == 4 and sys.argv[1] == '--enroll-third-170-from-73794079':"
    i=raw.index(point);j=raw.index('        return\n',i)+len('        return\n')
    command=raw[i:j]
    new=command.replace('>= 110',f'>= {number+1}').replace(shared.ENROLL,ENROLL)
    return once(raw,command,new+command.replace('FAILED166_VERSION >= 110',f'110 <= FAILED166_VERSION <= {number}'))


def writer(files,p,modules,revision):
    num=p.writer_version;after=num+1
    src=lambda name:files[name][0].decode()
    active=read(p.owner);ready=read(active['ready'])
    updates={n:raw.decode() for n,(raw,_) in modules.items()}
    updates['status_cycle.py']=cycle(src('status_cycle.py'),p)
    transition=shared.transition(p,ready,active)
    transition=once(transition,'import third73794079_status as route','import fourth73794079_status as route')
    transition=transition.replace(third.READY,fourth.READY).replace(third.FAILURE_KEY,fourth.FAILURE_KEY)
    updates[f'transition_v{after}.py']=transition
    old=src('transition_v110.py');key='    state = node.native.props(unit, node.PROPS)'
    updates['transition_v110.py']=once(old,key,'''    from fourth73794079_status import contract as next_attempt
    if (next_attempt.CONTROL / "SUCCESSOR_ACTOR.json").exists():
        next_attempt.require_failed(row)
        need(iid == next_attempt.FAILURE_IID, "different retained third 170 gate")
        closed[unit] = iid
        return active, closed
'''+key)
    old=src('third73794079_status.py');key='    """Project the old native terminal into earlier cutover validators."""'
    updates['third73794079_status.py']=once(old,key,key+'''
    from fourth73794079_status import legacy_fleet as before_fourth
    fleet = before_fourth(fleet)''')
    old=src('third73794079_native.py')
    key='         and prior["actor_ref"] == bound(ACTOR) and prior["observer"] == fleet["observer"]'
    old=once(old,key,'         and prior["actor_ref"] == bound(ACTOR)\n         and (prior["observer"] == fleet["observer"] or retained_terminal(fleet,prior))')
    key='def retained_population(fleet, config):'
    updates['third73794079_native.py']=once(old,key,'''def retained_terminal(fleet, row):
    from fourth73794079_status import FAILED_FIELD, contract
    if row != fleet.get(FAILED_FIELD):
        return False
    contract.require_failed(row)
    checked(row["observer"])
    return True


'''+key)
    return finish_writer(files,p,updates,revision,SCOPE,QA,fourth.DRAIN)


def finish_writer(files,p,updates,revision,scope,qualification,drain):
    num=p.writer_version
    after=num+1
    src=lambda name:files[name][0].decode()
    ready=read(read(p.owner)['ready'])
    cut=re.sub(rf'(cutover|[vV])({num-1}|{num})(?!\d)',lambda m:m[1]+str(int(m[2])+1),src(f'cutover{num}.py'))
    predecessor=read(read(ready['old_owner'])['ready'])['package']
    cut=once(cut,predecessor['sha256'],p.writer_seal['sha256'])
    cut=once(cut,ready['old_owner']['sha256'],p.owner['sha256'])
    updates[f'cutover{after}.py']=cut
    for name,count in (('full170_status.py',1),('cold170_status.py',5),('joint168_status.py',3)):
        anchor=repr(p.writer().name)+')'
        body=src(name);need(body.count(anchor)==count,'unexpected old path allowlist '+name)
        updates[name]=body.replace(anchor,repr(p.writer().name)+', '+repr(p.writer(1).name)+')')
    result={name:value for name,value in files.items() if name!='SHA256SUMS'}
    for name,body in updates.items():
        result[name]=body.encode(),files.get(name,(None,0o444))[1]
    result['SOURCE.json']=encoded(dict(source_commit=revision,preceding_writer=p.owner,preceding_package=p.writer_seal,
        interface=scope,receiver_qualification=qualification,prior_drain=drain,changed=sorted(updates))),0o444
    return result


def derive(p):
    qa=read(QA);receiver=qa['package'];modules=read_package(fourth.DEST,receiver['sha256'])
    need(qa['interface']==SCOPE and qa['drain']==fourth.DRAIN and qa['producer_started'] is False
         and qa['verifies_physical_guard_and_overlap'] and modules==fourth.members(SCOPE),'different qualified fourth receiver')
    revision=git(HERE.parents[1],'rev-parse','HEAD').decode().strip()
    proposals=dict(price=price(read_package(p.price(),p.price_seal['sha256']),p,receiver,revision),
        writer=writer(read_package(p.writer(),p.writer_seal['sha256']),p,modules,revision))
    checks=package_checks(proposals)
    return proposals,dict(source_commit=revision,price_parent=p.price_seal,writer_parent=p.owner,writer_parent_package=p.writer_seal,
        interface=SCOPE,receiver=receiver,receiver_qa=QA,prior_drain=fourth.DRAIN,peer_bank=p.peer_bank,packages=checks)


def package_checks(proposals):
    checks={}
    for name,parts in proposals.items():
        for fn,(raw,_) in parts.items():
            if fn.endswith('.py'):compile(raw,fn,'exec')
        manifest=[(n,sha256(raw).hexdigest(),mode) for n,(raw,mode) in sorted(parts.items())]
        checks[name]=dict(member_count=len(parts),sha256=sha256(encoded(manifest)).hexdigest())
    return checks
