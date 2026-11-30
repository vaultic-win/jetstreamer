"""Derive the 170 retry's price and cadence changes from a named incumbent pair."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import third_retry73794079_receiver as third
from following_prepare import git, need, read, reference
from derive_retry73794079 import Registration, read_package
from stage_next_hourly170_cadence import lift

reg = third.retry.registration
once = third.once
QA = dict(path=str(third.CONTROL / 'OBSERVER_QA.json'),
          sha256='ff1a31832c9353507a6ebe6930dbbc55190da4643109c7e9ee809cd3319d37e8')
ENTRY = reg.ROOT / 'epoch169-from-73286733-20261129-v1/input-operator-v1/stage.py'
ENTRY_SHA = '33802a8957c544b1903aed2dbef670cd576b5202013d0fad1d6c661966f51d00'
THIRD_RECEIVER = reg.PREFIX + '_third_receiver'
ENROLL = '--enroll-third-170-from-73794079'


def parents(price_sha, owner_sha):
    need(reference(ENTRY)['sha256'] == ENTRY_SHA, 'unexpected shared roster selector')
    api = runpy.run_path(str(ENTRY))
    (pv, price_dir), (wv, owner_path) = api['current']()
    price_seal, owner = api['package'](price_dir), reference(owner_path)
    need(price_seal['sha256'] == price_sha and owner['sha256'] == owner_sha,
         'another price or writer now owns the registration')
    active = read(owner)
    ready = read(active['ready'])
    historical = read(reference(price_dir/'SOURCE.json'))
    def banks(document):
        return {int(match[1]) for key in document if (match := re.fullmatch('checkpoint169_([0-9]+)_interface',key))}
    need(banks(historical) == banks(ready) and banks(ready)
         and historical[reg.KEY] == ready[reg.KEY] == third.retry.SCOPE
         and historical[reg.FAILURE_KEY] == ready[reg.FAILURE_KEY] == reg.DRAIN
         and 'ninth162_interface' in ready and ready['ninth162_interface'] == historical['ninth162_interface']
         and historical['publication167'] and ready['publication167']
         and third.READY not in ready and third.READY not in historical, 'unknown or already amended parent')
    result = Registration(wv,owner,ready['package'],pv,price_seal,max(banks(ready)))
    need(result.writer()/'status_cycle.py' == Path(active['new']['program'])
         and result.writer()/'deployment-seal-receipt.json' == Path(ready['package']['path'])
         and result.price() == price_dir, 'unexpected registration paths')
    return result


def price(files, parent, receiver, revision):
    previous, target = parent.price(), parent.price(1)
    out = {name:(data.replace(bytes(previous),bytes(target)) if name.endswith('.py') else data,mode)
           for name,(data,mode) in files.items() if name != 'SHA256SUMS'}
    body = out[reg.ROSTER][0].decode()
    for name in ('owner','register','selected_receiver'):
        body = once(body, 'def '+name+'(', 'def second_'+name+'(')
    body = once(body, 'in (SCOPE, RETRY_SCOPE)', 'in (SCOPE, RETRY_SCOPE, THIRD_SCOPE)')
    # Reuse the accepted second-attempt pricing checks, preserving the original
    # handler for its stored intent and the original, lower-level owner.
    adapter = (HERE/'retry73794079_price.py').read_text()
    for key,value in (('RETRY_SCOPE','THIRD_SCOPE'),('RETRY_RECEIVER','THIRD_RECEIVER'),
                      ('FAILURE_IID','THIRD_FAILED_IID'),('FAILURE','THIRD_DRAIN'),
                      ('READY_KEY','THIRD_READY_KEY'),('retry_receiver','third_receiver'),
                      ('retry73794079','third73794079'),('retry-v2','retry-v3')):
        adapter = adapter.replace(key,value)
    for key,pin in (('THIRD_SCOPE',third.SCOPE),('THIRD_RECEIVER',receiver),('THIRD_DRAIN',third.DRAIN)):
        adapter = once(adapter,key+' = None',key+' = '+repr(pin))
    adapter = once(adapter,'module.contract.THIRD_DRAIN', 'module.contract.FAILURE')
    adapter = once(adapter,reg.IID,third.IID)
    adapter = once(adapter,reg.KEY,third.READY)
    adapter = once(adapter,reg.FAILURE_KEY,third.FAILURE_KEY)
    adapter = once(adapter,'    receiver(core)','    retry_receiver(core)')
    adapter = once(adapter,'    return receiver(core)','    return second_selected_receiver(core)')
    adapter = once(adapter,'return owner_view(core, fleet, SCOPE, receiver)','return second_owner(core, fleet)')
    adapter = once(adapter,'    prior = fleet[callback.FIELD]',
                   '    callback.history.contract.require_failed(fleet[callback.history.FAILED_FIELD])\n'
                   '    prior = fleet[callback.FIELD]')
    adapter = once(adapter,'    registered = register_initial(core, whole)', '''    occupied = whole["base_169"]["native"]["hourly170_from_73794079"]
    if not occupied or occupied["interface"] != THIRD_SCOPE:
        return second_register(core, whole)
    registered = register_initial(core, whole)''')
    adapter = once(adapter,'    if not current or current["interface"] == SCOPE:\n        return registered\n','')
    adapter = once(adapter,'current["invocation"] != THIRD_FAILED_IID',
                   'current["invocation"] not in (FAILURE_IID, THIRD_FAILED_IID)')
    adapter = once(adapter,'price["epoch169_account"] == "checkpoint_169_73286733_accounting"',
                   'price["epoch169_account"] == '+repr(f'checkpoint_169_{parent.peer_bank}_accounting'))
    out[reg.ROSTER] = (body+'\n'+adapter).encode(), files[reg.ROSTER][1]
    history = json.loads(files['SOURCE.json'][0])
    need(history[reg.PREFIX+'_retry_receiver'] == third.retry.RECEIVER and history[reg.KEY] == third.retry.SCOPE,
         'price lost its preceding receiver')
    history.update(revision=revision, prior_shared_price=parent.price_seal)
    history.update({third.READY:third.SCOPE, third.FAILURE_KEY:third.DRAIN, THIRD_RECEIVER:receiver})
    out['SOURCE.json'] = encoded(history),0o444
    return out


def cycle(text, number):
    after = number+1
    text = lift(text,number,after)
    point = 'import retry73794079_status as hourly170_from_73794079_status'
    match, = re.finditer(r'^( *)'+point+'$',text,re.M)
    indent = match[1]
    text = once(text,indent+point,indent+point+'\n'+indent+f'if FAILED166_VERSION >= {after}:\n'
                +indent+'    import third73794079_status as hourly170_from_73794079_status')
    point = "                need(ready[key] == hourly170_from_73794079_status.INTERFACE, 'unregistered private 170 receiver')"
    text = once(text,point,f'                if FAILED166_VERSION >= {after}:\n                    key = {third.READY!r}\n'+point)
    point = "    if FAILED166_VERSION >= 107 and len(sys.argv) == 4 and sys.argv[1] == '--enroll-retry-170-from-73794079':"
    module_check = '        for module in modules:'
    text = once(text,module_check,f'        if FAILED166_VERSION >= {after}:\n'
                '            previous = hourly170_from_73794079_status.history\n'
                '            modules.extend([previous, previous.contract, previous.gap])\n'+module_check)
    start = text.index(point)
    end = text.index('        return\n',start)+len('        return\n')
    previous = text[start:end]
    command = previous.replace('>= 107',f'>= {after}').replace('--enroll-retry-170-from-73794079',ENROLL)
    return once(text,previous,command+previous.replace('FAILED166_VERSION >= 107',f'107 <= FAILED166_VERSION <= {number}'))


def transition(parent, ready, active):
    text = (HERE/'retry73794079_transition.py').read_text()
    text = text.replace('import retry73794079_status as route', 'import third73794079_status as route\nimport publication167')
    text = text.replace(reg.KEY,third.READY).replace(reg.FAILURE_KEY,third.FAILURE_KEY)
    text = once(text,'inherited["hourly170_from_73794079_interface"]', 'inherited[route.history.contract.READY_KEY]')
    start = text.index('         and all(inherited[key] == value for key, value in prior.route.ready_fields(old).items())')
    end = text.index(',\n         "different V105 writer',start)
    text = text[:start]+('         and inherited["ninth162_interface"]\n'
          f'         and inherited[{parent.peer_field!r}]\n'
          '         and all(inherited[k] == v for k,v in publication167.ready_fields(old).items())')+text[end:]
    point = '    route.contract.require_failed(fleet[route.FIELD])'
    text = once(text,point,point+'\n    route.history.contract.require_failed(fleet[route.history.FAILED_FIELD])')
    if 'protected_172_publisher' in ready:
        point = '    return inherited | copies | dict('
        text = once(text,point,'    import publication172\n    from datetime import datetime, timezone\n'+point)
        point = 'protected_167_publisher=adopt167_169.current(fleet),'
        text = once(text,point,point+'\n        protected_172_publisher=publication172.sample(datetime.now(timezone.utc)),')
    number = parent.writer_version
    text = re.sub(r'([vV])(105|106)(?!\d)',lambda m:m[1]+str(number if m[2]=='105' else number+1),text)
    for key,value in (('OWNER',parent.owner),('PACKAGE',parent.writer_seal),('READY',active['ready']['sha256'])):
        text = once(text,f'V{number}_{key} = None',f'V{number}_{key} = {value!r}')
    return once(text,f'V{number}_SHA = V{number}_SEAL = None',
                f'V{number}_SHA = V{number}_OWNER["sha256"]\nV{number}_SEAL = V{number}_PACKAGE["sha256"]')


def writer(files, parent, receiver_files, revision):
    number, after = parent.writer_version, parent.writer_version+1
    def source(name):
        return files[name][0].decode()
    active = read(parent.owner)
    ready = read(active['ready'])
    updates = {name:raw.decode() for name,(raw,_) in receiver_files.items()}
    updates['status_cycle.py'] = cycle(source('status_cycle.py'),number)
    updates[f'transition_v{after}.py'] = transition(parent,ready,active)
    # Historical validators must read the retained PID 1 terminal once a later
    # invocation occupies the same unit, including between two cadence ticks.
    old = source('transition_v107.py')
    point = '    state = node.native.props(unit, node.PROPS)'
    updates['transition_v107.py'] = once(old,point,'''    from third73794079_status import contract as later
    if (later.CONTROL / "SUCCESSOR_ACTOR.json").exists():
        later.require_failed(row)
        need(iid == later.FAILURE_IID, "different retained second 170 gate")
        closed[unit] = iid
        return active, closed
'''+point)
    old = source('retry73794079_status.py')
    point = '    """Project the old native terminal into earlier cutover validators."""'
    updates['retry73794079_status.py'] = once(old,point,point+'''
    from third73794079_status import legacy_fleet as before_third
    fleet = before_third(fleet)''')
    old = source('retry73794079_native.py')
    point = '         and prior["actor_ref"] == bound(ACTOR) and prior["observer"] == fleet["observer"]'
    old = once(old,point,'         and prior["actor_ref"] == bound(ACTOR)\n'
                         '         and (prior["observer"] == fleet["observer"] or retained_terminal(fleet,prior))')
    point = 'def retained_population(fleet, config):'
    updates['retry73794079_native.py'] = once(old,point,'''def retained_terminal(fleet, row):
    from third73794079_status import FAILED_FIELD, contract
    if row != fleet.get(FAILED_FIELD):
        return False
    contract.require_failed(row)
    checked(row["observer"])
    return True


'''+point)
    cut = re.sub(rf'(cutover|[vV])({number-1}|{number})(?!\d)',lambda m:m[1]+str(int(m[2])+1),
                 source(f'cutover{number}.py'))
    old_package = read(read(ready['old_owner'])['ready'])['package']
    cut = once(cut,old_package['sha256'],parent.writer_seal['sha256'])
    cut = once(cut,ready['old_owner']['sha256'],parent.owner['sha256'])
    updates[f'cutover{after}.py'] = cut
    for name,count in (('full170_status.py',1),('cold170_status.py',5),('joint168_status.py',3)):
        anchor = repr(parent.writer().name)+')'
        old = source(name)
        need(old.count(anchor) == count,'different previous writer allowlist in '+name)
        updates[name] = old.replace(anchor,repr(parent.writer().name)+', '+repr(parent.writer(1).name)+')')
    result = {name:row for name,row in files.items() if name != 'SHA256SUMS'}
    for name,body in updates.items():
        result[name] = body.encode(),files.get(name,(None,0o444))[1]
    result['SOURCE.json'] = encoded(dict(source_commit=revision, preceding_writer=parent.owner,
        preceding_package=parent.writer_seal, interface=third.SCOPE, receiver_qualification=QA,
        prior_drain=third.DRAIN, changed=sorted(updates))),0o444
    return result


def encoded(value):
    return (json.dumps(value,indent=2,sort_keys=True)+'\n').encode()


def derive(parent):
    qa = read(QA)
    receiver = qa['package']
    modules = read_package(third.DEST,receiver['sha256'])
    need(receiver == reference(third.DEST/'deployment-seal-receipt.json') and modules == third.members()
         and qa['interface'] == third.SCOPE and qa['drain'] == third.DRAIN and qa['producer_started'] is False,
         'different qualified third receiver')
    repo = HERE.parents[1]
    revision = git(repo,'rev-parse','HEAD').decode().strip()
    writer_files = read_package(parent.writer(),parent.writer_seal['sha256'])
    price_files = read_package(parent.price(),parent.price_seal['sha256'])
    packages = dict(price=price(price_files,parent,receiver,revision),
                    writer=writer(writer_files,parent,modules,revision))
    checks = {}
    for part,files in packages.items():
        for name,(raw,_) in files.items():
            if name.endswith('.py'):
                compile(raw,name,'exec')
        manifest = [(n,sha256(b).hexdigest(),m) for n,(b,m) in sorted(files.items())]
        checks[part] = dict(member_count=len(files),sha256=sha256(encoded(manifest)).hexdigest())
    return packages, dict(source_commit=revision,price_parent=parent.price_seal,writer_parent=parent.owner,
        writer_parent_package=parent.writer_seal,interface=third.SCOPE,receiver=receiver,receiver_qa=QA,
        prior_drain=third.DRAIN,peer_bank=parent.peer_bank,packages=checks)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('price_sha')
    parser.add_argument('owner_sha')
    args = parser.parse_args()
    _, result = derive(parents(args.price_sha,args.owner_sha))
    print(json.dumps(result,indent=2))
