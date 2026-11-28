"""Replay the sealed lane provider with a captured whole roster and the actual held-index fixture."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import subprocess
import sys
from types import SimpleNamespace

import fifth162_third_turnover as deploy
from fifth162_third_turnover import op, pkg, need, read, save, frozen
from qualify_fifth162_retry import refusal


def peer170(whole):
    """Invoke the issuer's own unchanged 170 accounting code with the same live 169 and fixture 162."""
    operator=Path(whole['hourly170_from_73787145_accounting']['scope']['path']).parent/'operator-v1'
    seal=frozen(operator/'deployment-seal-receipt.json')
    members={m['name']:m for m in read(seal)['members']}
    entry=operator/'runways_73787145.py'
    need(members[entry.name]['sha256']==frozen(entry)['sha256'],'unsealed 170 runway issuer')
    script="""import json, runpy, sys
from pathlib import Path
path=Path(sys.argv[1]);sys.path.insert(0,str(path.parent))
print(json.dumps(runpy.run_path(str(path))['price'](json.load(sys.stdin),0)))"""
    quote=json.loads(subprocess.check_output([sys.executable,'-IB','-c',script,str(entry)],input=json.dumps(whole).encode(),timeout=30))
    protected=quote['protected_peer_output']
    need(protected.get(pkg.ACCOUNT)==whole['fifth162_simultaneous_runways']['epoch162']
         and len([k for k in protected if '162' in k.split('_')])==1
         and quote['producer_memory_max']==56<<30 and quote['guard_memory_max']==1<<30
         and quote['future_home_existing_booking']==8<<30,'unregistered peer runway in the 170 issuer')
    return dict(seal=seal,protected_peer_output=protected,guard_floor=quote['guard_floor'])


def exercise(directory,source,ready,ready_ref,qualified,staging,revision):
    captured=read(pkg.INDEX)['actual']
    previous=read(op.incident.CLOSURE)
    iid=captured['invocation']
    scratch=staging/'complete-provider'
    scratch.mkdir(mode=0o700)
    issuer=runpy.run_path(str(directory/'fifth162_third_price.py'))
    quote=issuer['quote']
    launcher=runpy.run_path(str(op.PKG/'launch.py'))
    layout=launcher['l']
    owner=save(scratch/'FIXTURE_WRITER.json',dict(ready=ready_ref,new=dict(program=ready['package']['path'])))
    c=(None,directory,source['package'],None,owner,None,ready)
    enrollment=save(scratch/'ENROLLMENT.json',deploy.enrollment(layout,c,revision))
    state=deepcopy(source)
    state.update(writer=owner,available_home=source['available_home']+(128<<30),available_ram=source['available_ram']+(64<<30),
                 home_margin=source['home_margin']+(128<<30),ram_margin=source['ram_margin']+(64<<30),fits=True)
    lane=state[pkg.ACCOUNT]
    lane.update(writer_enrolled=True,enrollment=enrollment,prospective=False)
    data=scratch/'split-v1'
    data.mkdir(mode=0o700)
    image=scratch/'fixture-image'
    mem=scratch/'meminfo'
    mem.write_text('MemAvailable: '+str(state['available_ram']//1024)+' kB\n')
    real_provider=issuer['provider']
    queries=[]
    def snapshot(layout_dict,spec):
        # Validate every deployed price member with the same production verifier.
        module=real_provider(layout_dict,spec)
        def booked(build,**opts):
            need(build is False and opts==dict(fifth162_third=lane['phase']=='precharged',active143_for_retry=True),'unexpected whole-fleet census request')
            queries.append(dict(phase=lane['phase'],package=state['package'],writer=owner))
            return deepcopy(state)
        return dict(module,complete_roster=booked)
    def manager(unit):
        if unit==op.UNIT:
            return dict(InvocationID=iid,MainPID=str(captured['pid']),ActiveState='active',Job='')
        return layout.manager(unit)
    def load(path):
        module=runpy.run_path(str(path))
        if Path(path)==op.PKG/'layout.py':
            return dict(module,DATA=data,IMAGE=image,manager=manager)
        return module
    # Only the commissioned 162 fixture, its enrolled writer, and the amount of available physical
    # headroom are simulated. All scope, donor, predecessor, grant and actual 169 checks run unchanged.
    quote.__globals__.update(provider=snapshot,runpy=SimpleNamespace(run_path=load),
        os=SimpleNamespace(geteuid=issuer['os'].geteuid,path=issuer['os'].path,
                           statvfs=lambda _:SimpleNamespace(f_bavail=state['available_home'],f_frsize=1)),
        Path=lambda p:mem if str(p)=='/proc/meminfo' else Path(p))
    def full(phase):
        return quote(phase,iid if phase=='postguard' else None,layout.profile(36),enrollment)
    pre=full('prestart')
    need(pre['fits'] and pre['guard_floor']==qualified['prestart']['guard_floor'],'different full prestart geometry')
    with image.open('xb') as stream:
        stream.truncate(3<<30)
    held=save(data/'HELD_OWNER.json',dict(producer_unit=op.UNIT,producer_pid=captured['pid'],start_ticks=captured['start_ticks'],
        producer_invocation_id=iid,held_indexes=captured,mounts=dict(image=layout.identity(image)[:3])))
    lease=save(data/'LEASE.json',dict(unit=op.UNIT,owner_enrollment=enrollment,preceding_native_closure=op.incident.CLOSURE))
    lane.update(phase='held',observed_floor=pre['guard_floor'],owner=dict(unit=dict(Id=op.UNIT),invocation_id=iid,
                                                                       actor=held,lease=lease,phase='held',release=None))
    post=full('postguard')
    need(post['fits'] and post['whole_roster'][pkg.ACCOUNT]['owner']['lease']==lease and post['guard_floor']==pre['guard_floor']
         and post['protected_170_runway']==8<<30 and post['protected_169_runway']==source['fifth162_simultaneous_runways']['epoch169'],
         'full postguard lost its lease or protected sibling')
    launcher['validate_quote'](post,'postguard',iid,enrollment)
    census=runpy.run_path(str(op.PKG/'fifth162_gate_census.py'))
    census['current_release'](layout,post)
    check170=peer170(state)
    lane['owner']['actor']=previous['held']
    bad=refusal(lambda:full('postguard'),'unbound fifth held image or owner')
    lane['owner']['actor']=held
    state['ram_margin']=-1
    state['available_ram']=state['required_ram']-1
    short=full('postguard')
    need(not short['fits'] and short['ram_margin']==-1 and len(queries)==4,'full negative postguard was lost')
    return dict(mounted_indexes=pkg.INDEX,real_169=post['peers']['169'],real_170_issuer=check170,queries=queries,
                injected_available_home=128<<30,injected_available_ram=64<<30,earlier_actor_rejected=bad,
                funded_postguard={k:post[k] for k in ('fits','guard_floor','home_margin','ram_margin')},
                negative_postguard={k:short[k] for k in ('fits','guard_floor','home_margin','ram_margin')},
                real_sibling_guard_checked=True,simulated_162=True,production_grant_created=False)
