"""Exercise the exact held-gate incident, the current roster, and the next sole writer in private mounts."""
from copy import deepcopy
import datetime as dt
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from types import SimpleNamespace

import fifth162_third_turnover as deploy
from fifth162_third_turnover import op,pkg,INTERFACE,old
from qualify_fifth162_retry import refusal,compare_assignments
from qualify_adjacent_hourly170 import overlay
from following_prepare import read,need,save
from stage_adjacent_hourly170 import frozen
from fourth162_first_progress import event_reader

G=1<<30
CURRENT=pkg.ACCOUNT


def check_geometry(whole,directory):
    service=runpy.run_path(str(directory/'fifth162_third_price.py'))
    draw=service['MEASURED']
    def start(q,free,ram,proposal):
        return service['geometry'](q,'prestart',None,free,ram,draw,proposal=proposal)
    actual=start(whole,whole['available_home'],whole['available_ram'],True)
    checks=dict(unregistered=refusal(lambda:start(whole,whole['available_home'],whole['available_ram'],False),'fifth image or loan'))
    funded=deepcopy(whole)
    funded.update(available_home=whole['available_home']+128*G,available_ram=whole['available_ram']+64*G,
                  home_margin=whole['home_margin']+128*G,ram_margin=whole['ram_margin']+64*G,fits=True)
    headroom=funded['available_home'],funded['available_ram']
    positive=start(funded,*headroom,True)
    need(positive['fits'],'funded third image did not clear the unarmed cushion')
    protected=deepcopy(funded)
    h=protected[CURRENT]
    capture=read(pkg.INDEX)['actual']
    iid=capture['invocation']
    ref=dict(path=str(op.NEW/'split-v1/HELD_OWNER.json'),sha256='a'*64)
    h.update(phase='held',writer_enrolled=True,enrollment=dict(path='fixture',sha256='b'*64),observed_floor=positive['guard_floor'],
             owner=dict(unit=dict(Id=op.UNIT),phase='held',invocation_id=iid,actor=ref,lease=dict(path='fixture',sha256='c'*64),release=None))
    def post(who,view=protected):
        return service['geometry'](view,'postguard',who,*headroom,draw)
    held=post(iid)
    need(held['fits'] and held['guard_floor']==positive['guard_floor'],'unfunded installed fixture guard')
    for label,field,text in [('first','closed_fifth_162_accounting','missing closed fifth'),('second','fifth_162_retry_accounting','missing second closed')]:
        broken=deepcopy(funded)
        broken[field]['additional_home']-=1
        checks['retained_'+label]=refusal(lambda:start(broken,*headroom,True),text)
    checks.update(wrong_actor=refusal(lambda:post(op.incident.IID),'different held fifth producer'),
                  wrong_ram=not service['geometry'](protected,'postguard',iid,headroom[0],protected['required_ram']-1,draw)['fits'],
                  wrong_home=not service['geometry'](protected,'postguard',iid,actual['minimum_fair_floor']-1,headroom[1],draw)['fits'])
    for label,account in [('first','closed_fifth_162_accounting'),('second','fifth_162_retry_accounting')]:
        for member in ('invocation_id','lease','actor'):
            collision=deepcopy(protected)
            value=collision[account]['owner'][member]
            collision[CURRENT]['owner'][member]=value
            checks[label+'_'+member]=refusal(lambda:post(value if member=='invocation_id' else iid,collision),'different held fifth producer')
    runways=runpy.run_path(str(directory/'fifth162_runways.py'))
    peer=runways['report169'](whole,read)
    need(peer['phase'] in ('worker','bootstrap','terminal') and peer['invocation_id']=='46762b8bc63547f480b93ce7a436ad17'
         and peer['held']==whole['checkpoint_169_73265924_third_accounting']['owner']['actor'] and peer['grant'],'unregistered current 169')
    return actual,checks,dict(prestart=positive,postguard=held,resource_injection=dict(home=128*G,ram=64*G)),peer


def incident_cases(scratch):
    src=read(op.incident.CLOSURE)
    raw=runpy.run_path(str(op.prior.PKG/'status162.py'))
    old_api=raw['api']()
    census=runpy.run_path(str(op.PKG/'fifth162_gate_census.py'))
    recovered=runpy.run_path(str(op.PKG/'held162_outcome.py'))
    scope=read(op.INCIDENT)
    first,second=scope['predecessor_fleet'],scope['successor_fleet']
    proof=read(pkg.INDEX)['actual']
    actor=read(src['held'])
    # Source and process measurements are real. The E2E closure fixture adds the newly required descriptors to the stopped invocation.
    amended=dict(actor,held_indexes=dict(proof,unit=op.incident.UNIT,invocation=op.incident.IID,pid=actor['producer_pid'],start_ticks=actor['start_ticks']))
    spec=read(src['enrollment'])
    modern=dict(spec,whole_roster=frozen(op.NEW/'operator-54-v3/deployment-seal-receipt.json'))
    manifest=read(spec['whole_roster'])
    members=list(manifest['members'])+[dict(name='fifth162_gate_census.py',sha256=frozen(op.PKG/'fifth162_gate_census.py')['sha256']),
                                      dict(name='fifth162_third_price.py',sha256='e'*64)]
    def bound(pin):
        if pin==src['held']:return amended
        if pin==modern['whole_roster']:return dict(members=members)
        return read(pin)
    pins={'HELD_OWNER':src['held'],'PRESTART':src['prestart'],'INTENT':src['intent'],'TERMINAL':src['terminal']}
    def layout(directory):
        directory.mkdir(mode=0o700)
        def pinned(p):
            p=Path(p)
            if p.parent==directory and p.stem in pins:
                ref=pins[p.stem]
                return bound(ref),ref
            return old_api.pinned(p)
        return SimpleNamespace(**(vars(old_api)|dict(DATA=directory,bound=bound,pinned=pinned)))
    l=layout(scratch/'provider-failure')
    counter=[]
    def fail():
        counter.append(1)
        raise ValueError('different registered fixture budget')
    err=refusal(lambda:census['held_quote'](l,fail,op.incident.IID,src['enrollment'],modern),'different registered fixture budget')
    reason,reasonref=l.pinned(l.DATA/'POST_GUARD_PROVIDER_ERROR.json')
    need(len(counter)==1 and not reason['quote_returned'] and reason['owner']==src['held'] and reason['trace'] and not (l.DATA/'POST_GUARD_OBSERVED.json').exists(),'provider failure produced a numeric quote')
    failure=save(l.DATA/'HELD_ABORT.json',dict(held=src['held'],invocation=op.incident.IID,account=CURRENT,observed_postguard=None,provider_exception=reasonref,error=err,error_type='ValueError'))
    args=(l,SimpleNamespace(native_end=raw['native_end']),src['held'],src['lease'],src['enrollment'],src['pid1'])
    created=recovered['close'](*args,create=True)
    again=recovered['close'](*args)
    need(created==again and read(created)['guards']==src['guards'] and read(created)['reason']==failure and read(created)['no_grant'],'different repeat no-grant closure')
    save(l.DATA/'GRANT.json',dict(fixture=True))
    no_grant=refusal(lambda:recovered['close'](*args),'unproven held owner closure')
    # Use the real successive fleet names and byte identities in an isolated directory so the authorized retry cannot see a later real cycle.
    l2=layout(scratch/'turnover')
    head=scratch/'fleet-refs';leaf=head/'root-successor';leaf.mkdir(parents=True,mode=0o700)
    marker=leaf/'ROOT_COMPLETE_OPERATIONAL_FLEET.json';marker.touch()
    original_pin=l2.pinned
    l2.RT=head
    l2.pinned=lambda p: (read(second),second) if Path(p)==marker else original_pin(p)
    count=[]
    def once():
        count.append(1)
        if len(count)==1:raise census['FleetChangedDuringPrice'](dict(outer=first,inner=second))
        return dict(fleet=second,all_observations_repeated=True)
    result=census['held_quote'](l2,once,op.incident.IID,src['enrollment'],modern)
    need(len(count)==2 and result['fleet']==second and read(frozen(l2.DATA/'POST_GUARD_FLEET_RETRY.json'))['operands']==dict(outer=first,inner=second),'eligible adjacent fleet failed')
    # Drive the deployed launcher price() with a returned, intentionally unfunded fixture quote.
    l3=layout(scratch/'negative')
    prog=runpy.run_path(str(op.PKG/'launch.py'))
    pricing=prog['price'];post=dict(phase='postguard',fits=False,home_margin=-1,ram_margin=1,held_invocation=op.incident.IID)
    real_run=runpy.run_path
    def documents(path):
        if Path(path).name=='fifth162_gate_census.py':return census
        return {'quote':lambda **kwargs:post}
    pricing.__globals__.update(l=l3,enrollment=lambda:(modern,src['enrollment']),sealed_program=lambda _:Path('candidate.py'),runpy=SimpleNamespace(run_path=documents))
    negative=refusal(lambda:pricing('postguard',op.incident.IID),'no current positive 162 fleet')
    need(l3.pinned(l3.DATA/'POST_GUARD_OBSERVED.json')[0]==post and not (l3.DATA/'POST_GUARD_PROVIDER_ERROR.json').exists(),'negative quote lost')
    return dict(real_pid1=src['pid1'],real_native_guards=src['guards'],provider_error=reason['error'],numeric_refusal=negative,
                separate_no_grant_close=True,repeatable=again==created,unexpected_grant=no_grant,full_prices_attempted=len(count),new_fleet=second)


def next_tick(writer,head):
    # Run the next 162 wire transition on a genuine previous authenticated status. No conditional R2 writer runs in this fixture.
    api=runpy.run_path(str(writer/'status_cycle.py'))
    route=api['second162_route']
    fleet=read(head)
    ref=fleet['complete_active_status_receipts']['162']
    old_status=read(ref)
    prev=old_status['after_status']
    native=read(pkg.INDEX)['actual']
    held=save(Path('/tmp')/'NEXT_HELD.json',dict(producer_invocation_id=native['invocation'],start_ticks=native['start_ticks']))
    row=dict(epoch=162,unit={'Id':op.UNIT,'InvocationID':native['invocation']},actor=dict(producer_unit=op.UNIT),
             held_owner=held,producer_invocation_id=native['invocation'],phase='held',worker=None,native_diagnostic=None,
             canonical_replay_claimed=False,archive_publication_authorized=False)
    stamp=dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    context=SimpleNamespace(fleet=fleet,now=stamp,stamp=stamp.strftime('%Y-%m-%dT%H:%M:%SZ'))
    delivery=lambda *args:dict(total_millis=old_status['delivery_forecast']['total_millis'])
    from types import SimpleNamespace as NS
    out,extra=route.forecast(context,row,prev,old_status,ref,delivery)
    need(extra[route.STATUS_KEY]==held and extra['producer_invocation_id']==native['invocation']
         and extra['private162_fifth_third_turnover']['previous_receipt']==ref and out['phase']=='verification','next tick associated the old held owner')
    results={ref['sha256']:extra['private162_fifth_third_turnover']}
    # A swap just before the next cadence can encounter the authenticated V1 terminal on the wire.
    previous=read(op.INCIDENT)['predecessor_fleet']
    before=read(previous)['complete_active_status_receipts']['162']
    prior=read(before)
    need(not prior.get('private162_fifth_retry_held') and prior.get('private162_fifth_held')==op.prior.HELD,'no prior first-gate wire')
    _,extra=route.forecast(context,row,prior['after_status'],prior,before,delivery)
    results[before['sha256']]=extra['private162_fifth_third_turnover']
    need(results[before['sha256']]['previous_receipt']==before and route.STATUS_KEY=='private162_fifth_third_held','unbound first-gate fallback')
    return dict(previous_status=ref,new_status=out,producer=native['invocation'],verified_predecessors=results,remote_writes=0)


def run(c,rev):
    pv,d,price,wv,owner,active,ready=c
    need(not os.path.samefile('/proc/self/ns/mnt','/proc/1/ns/mnt') and not (op.NEW/'split-v1').exists(),'fixture requires private mounts and a vacant third gate')
    deploy.parents(d,ready)
    parent=runpy.run_path(str(d/'capacity.py'))['whole_roster']()
    group=Path('/sys/fs/cgroup')/Path(Path('/proc/self/cgroup').read_text().strip().removeprefix('0::/'))
    cap=int((group/'memory.max').read_text())
    quota,period=map(int,(group/'cpu.max').read_text().split())
    loan=parent['base_169']['native']['fourth162_effective_cap']
    need(cap<=512<<20 and quota<=2*period and int((group/'memory.swap.max').read_text())==0 and parent['package']==price
         and parent['writer']==owner and loan['selected'] and loan['producer_max']==54*G and loan['guard_max']==G
         and all(r['epoch']!=162 for r in parent['base_169']['native']['observed_actors'])
         and parent['available_ram']>=parent['required_ram']-loan['producer_max']+cap+(64<<20) and parent['home_margin']>=2<<20,
         'no independent in-lane fixture room')
    subprocess.run(['/usr/bin/mount','-t','tmpfs','-o','size=96M,noswap,mode=0700','tmpfs','/tmp'],check=True)
    scratch=Path('/tmp')
    for dest in (old.shared.price.PRICE_ROOT,old.shared.price.WRITER_ROOT):overlay(scratch,dest)
    p=deploy.stage('price',c,rev,scratch);w=deploy.stage('writer',c,rev,scratch)
    price_dir=Path(p['path']).parent;writer=Path(w['path']).parent
    sampled=dt.datetime.now(dt.timezone.utc).isoformat()
    model=runpy.run_path(str(price_dir/'capacity.py'))['complete_roster'](False,fifth162_third=True,active143_for_retry=True)
    window=dict(started=sampled,finished=dt.datetime.now(dt.timezone.utc).isoformat())
    head=model['fleet']
    lane=model[CURRENT]
    need(model['package']==p and model['writer']==owner and model['base_169']['native']['observed_actors']==model['base_169']['observed_actors']
         and head==old.latest() and lane['charged'] and lane['phase']=='precharged' and not lane['writer_enrolled'] and not lane['owner']
         and lane['remaining_output']==3*G and model['fifth_162_accounting']==model['fifth_162_retry_accounting']
         and len({model[key]['owner']['invocation_id'] for key in ('closed_fifth_162_accounting','fifth_162_retry_accounting')})==2
         and all(model[key]['additional_home']==3*G+(64<<20) for key in ('fifth_162_retry_accounting','closed_fifth_162_accounting',CURRENT))
         and model['fifth162_simultaneous_runways']['epoch162']==3*G and model['publication168_allocation']
         and model['private_verification167'] and model['original_172_accounting']['retained_home_cap']==288*G
         and model['hourly170_from_73787145_accounting']['scope']==ready['hourly170_from_73787145_interface']
         and model['third143_exit_recorder'] and not model['resource_credit_bytes'],'incomplete fifth census')
    observed,checks,positive,peer=check_geometry(model,price_dir)
    observation=save(deploy.stamp('FIXTURE_PRICE'),dict(revision=rev,fleet=head,writer_parent=owner,price_parent=price,
        price_members=deploy.signature(p),census_window_utc=window,physical_price=observed,runways=model['fifth162_simultaneous_runways'],
        actors=model['base_169']['native']['observed_actors'],production_started=False))
    recovery=incident_cases(scratch)
    handoff=deploy.proposal(writer,wv+1,owner,head,w)
    siblings=compare_assignments(model,handoff)
    for key in ('fifth_162_retry_accounting','checkpoint_169_73265924_third_accounting','hourly170_from_73787145_accounting'):
        actor=model[key].get('owner') or model[key].get('actor')
        if not actor:continue
        unit=actor['unit'];unit=unit['Id'] if isinstance(unit,dict) else unit
        iid=actor.get('invocation_id') or actor.get('invocation')
        wanted=handoff['terminal_private_invocations'].get(unit) if actor['phase']=='terminal' else handoff['protected_private_assignments'].get(unit,{}).get('iid')
        need(iid==wanted,'different shared assignment '+key)
        siblings[key]=dict(unit=unit,invocation=iid,phase=actor['phase'])
    from fixture_writer_cutover import exercise
    h=save(scratch/'HANDOFF.json',handoff)
    from qualify_fifth162_postguard import exercise as full_postguard
    complete_price=full_postguard(price_dir,model,handoff,h,positive,scratch,rev)
    cycle=exercise(scratch,h,active['new'],Path(active['new']['program']).parent,writer,old.shared.LOCK,head)
    wire=next_tick(writer,head)
    event=event_reader(True,interval='fifth-third')
    need(event.__globals__['ROOT']==op.NEW and event.__globals__['PIN']==INTERFACE['sha256'],'incorrect progress route')
    report=dict(revision=rev,interface=INTERFACE,incident=op.INCIDENT,held_indexes=pkg.INDEX,price_parent=price,writer_parent=owner,
                writer_parent_package=ready['package'],price_members=deploy.signature(p),writer_members=deploy.signature(w),handoff=handoff,
                fleet=head,private_mounts=True,physical_price=observed,census_window_utc=window,price_observation=observation,
                funded_fixture=positive,checks=checks,held_failure_fixture=recovery,peer169=peer,
                runways=model['fifth162_simultaneous_runways'],peer_assignments=siblings,complete_cutover=cycle,
                next_wire_routes=wire,full_postguard=complete_price,next_observer_config=handoff['config'],retained_home=[model[k]['additional_home'] for k in ('closed_fifth_162_accounting','fifth_162_retry_accounting',CURRENT)],
                observed_actors=model['base_169']['native']['observed_actors'],production_started=False)
    pin=save(deploy.stamp('QUALIFIED'),report)
    deploy.checked_proof(pin,rev)
    return dict(qualification=pin,old_price=price,old_writer=owner,new_price=pv+1,new_writer=wv+1,
                **{k:observed[k] for k in ('fits','home_margin','ram_margin','guard_floor')})
