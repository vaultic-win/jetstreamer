"""Add the checkpoint reader to the incumbent cadence and preserve its earlier 169 projections."""
from pathlib import Path
import json
import re

from checkpoint169_registration import ROUTE, KEY, HERE, renamed, need, read
from checkpoint169_operator import one
from stage_next_hourly170_cadence import lift


def cycle(source, before):
    text = lift(source,before,before+1)
    label = 'successor169_prior'
    anchor = '                                import successor169_route as retry169_status'
    text = one(text,anchor,anchor+'\n                                '+label+' = retry169_status\n'
               +f'                                if FAILED166_VERSION >= {before+1}:\n'
               +f'                                    import {KEY}_route as retry169_status')
    anchor = '                                            modules += [next169_prior,next169_prior.live,next169_prior.progress,next169_prior.refs]'
    return one(text,anchor,anchor+f'\n                                            if FAILED166_VERSION >= {before+1}:\n'
               +'                                                modules += [successor169_prior,successor169_prior.live,successor169_prior.progress,successor169_prior.refs]')


def route(text):
    return renamed(text,{
        'import next169_route as prior':'import successor169_route as prior','successor169_':KEY+'_',
        '73259077':'73265924','73252243':'73259077','73_259_077':'73_265_924',
        '73_259_078':'73_265_925','73_265_924':'73_272_879','73,259,077':'73,265,924',
        '02db717f7c2c4d3b804a5e40aa1160f4':ROUTE.previous_iid})


def history(source):
    """Keep the full head for its independent rechecks and project only at each old reader."""
    changed = {}
    name = 'transition_v80.py'
    text = source(name)
    anchor = '    active, closed = prior.native_assignments(fleet, preceding_169_view=route.legacy_fleet(fleet))'
    text = one(text,anchor,f'    from {KEY}_route import legacy_fleet as before_checkpoint\n'
               +'    previous = before_checkpoint(fleet)\n'+anchor.replace('route.legacy_fleet(fleet)','route.legacy_fleet(previous)'))
    changed[name] = one(text,'    row = route.live.current(fleet)','    row = route.live.current(previous)')
    name = 'transition_v70.py'
    anchor = '    fleet = successor169_route.legacy_fleet(fleet)'
    changed[name] = one(source(name),anchor,f'    from {KEY}_route import legacy_fleet as before_checkpoint\n'
                        +anchor.replace('legacy_fleet(fleet)','legacy_fleet(before_checkpoint(fleet))'))
    for number in (64,65,67):
        name = f'transition_v{number}.py'
        anchor = '    import successor169_route'
        text = one(source(name),anchor,anchor+f'\n    from {KEY}_route import legacy_fleet as before_checkpoint')
        changed[name] = one(text,'successor169_route.legacy_fleet(confirmed)',
                            'successor169_route.legacy_fleet(before_checkpoint(confirmed))')
    # A 143 launch may have cleared its own native guard since the signed fleet cutoff.
    name = 'transition_v81.py'
    anchor = '    row = fleet.get(third.PROFILE.field)'
    changed[name] = one(source(name),anchor,'''    from types import SimpleNamespace
    recorded = fleet.get(third.PROFILE.field)
    row = third.census(SimpleNamespace(fleet=fleet,sample_ref=recorded.get("observer") if recorded else None),
                       fleet.get(ram_retry143.PROFILE.field))
'''.rstrip())
    return changed


def build(files, owner, package, active, before, contract):
    source = lambda name: files[name][0].decode()
    info, old = contract.info,contract.old
    prior = read(active['ready'])
    old_dir = Path(package['path']).parent
    target = old_dir.with_name(f'tools-cold168-retry5-failed166-v{before+1}-entry146')
    need(active['new']['program'] == str(old_dir/'status_cycle.py') and package == prior['package']
         and prior['successor169_interface'] == info['previous_interface'] and KEY+'_interface' not in prior,
         'writer was replaced or already has this registration')
    names = dict(INTERFACE=contract.interface,SCOPE=info['scope'],OPERATOR=info['provider'],READER=info['reader'],
                 PREVIOUS=contract.previous,PREVIOUS_HELD=info['previous_held'],PREVIOUS_GRANT=info['previous_grant'],
                 DONOR=info['previous_lease'])
    additions = history(source)
    progress = renamed(source('successor169_progress.py'),{'from-73259077':'from-73265924',
        '73_259_078 <= slot <= 73_265_924':'73_265_925 <= slot <= 73_272_879',old['guard']['sha256']:info['guard']['sha256']})
    additions.update({KEY+'_bindings.py':''.join(f'{k} = {v!r}\n' for k,v in names.items()),
        KEY+'_provider.json':json.dumps(info['provider'],sort_keys=True)+'\n',
        KEY+'_status.py':Path(info['reader']['path']).read_text(),KEY+'_route.py':route(source('successor169_route.py')),
        KEY+'_progress.py':progress,'status_cycle.py':cycle(source('status_cycle.py'),before)})

    # The next transition receives the signed head; only its predecessor's actual call sites are projected.
    transition = (HERE/'transition_v80.py').read_text()
    transition = renamed(transition,{'import transition_v79':'import transition_v'+str(before),
        'import successor169_route':'import '+KEY+'_route','V79':f'V{before}',
        'SUCCESSOR169_ENROLLMENT':KEY.upper()+'_ENROLLMENT'})
    for token,value in [('OWNER',owner),('PACKAGE',package),('READY',active['ready']['sha256'])]:
        transition = one(transition,f'V{before}_{token} = None',f'V{before}_{token} = {value!r}')
    anchor = '         and inherited["next_hourly170_interface"] and inherited["fourth162_interface"]'
    transition = one(transition,anchor,anchor+'\n         and inherited["adjacent_hourly170_interface"] and inherited["fifth162_interface"]'
                     +' and inherited["third_hourly143_contract"]')
    additions[f'transition_v{before+1}.py'] = transition
    previous = read(read(prior['old_owner'])['ready'])['package']
    template = source(f'cutover{before}.py')
    cut = re.sub(r'(cutover|[vV])('+str(before-1)+'|'+str(before)+')',lambda m:m[1]+str(int(m[2])+1),template)
    for name,path in [('OLD',old_dir.name),('NEW',target.name)]:
        cut,count = re.subn('^'+name+r' = BASE / [^\n]+',name+' = BASE / '+repr(path),cut,flags=re.M)
        need(count==1,'different '+name+' cutover path')
    cut = one(cut,previous['sha256'],package['sha256'])
    additions[f'cutover{before+1}.py'] = one(cut,prior['old_owner']['sha256'],owner['sha256'])
    for name in ('full170_status.py','cold170_status.py','joint168_status.py'):
        additions[name] = renamed(source(name),{repr(old_dir.name)+')':repr(old_dir.name)+', '+repr(target.name)+')'})
    additions['split_wire.py'] = one(source('split_wire.py'),repr(old['unit'])+'):',
                                     repr(old['unit'])+', '+repr(info['unit'])+'):')
    return target,{k:v.encode() for k,v in additions.items()}
