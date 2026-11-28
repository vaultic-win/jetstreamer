"""Exercise the staged fourth 143 capacity, guarded-owner and cadence interfaces."""
from copy import deepcopy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import runpy
import sys
import time
from types import FunctionType, SimpleNamespace

import fourth143_registration as reg
from following_prepare import need, read, save
from fixture_writer_cutover import exercise

G = 1 << 30
M = 1 << 20
IID = 'd'*32
THIRD = '41c5ecff798649b58ca2c8a2fdd9971e'


def refused(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except (ValueError, FileNotFoundError, PermissionError):
        return True
    return False


def guarded_cases(api, scratch, contract):
    """The sample, process table and manager are explicit fixture dependencies."""
    folder=scratch/'guarded-fourth'
    folder.mkdir(mode=0o700)
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    pid=os.getpid()
    ticks=int(Path(f'/proc/{pid}/stat').read_text().rsplit(') ',1)[1].split()[19])
    unit, guard = contract['unit'], contract['guard_timer'].removesuffix('.timer')
    booking=save(folder/'BOOKING_1.json',dict(unit=unit,contract=api['CONTRACT'],native_census_enrolled=True,
        recording_authorized=True,RAM_bytes=41*G,HOME_bytes=60*G+64*M,cpu_quota_micros=3000000,archive_publication_authorized=False))
    plan=save(folder/'ACTUAL_GUARD_PLAN.json',dict(unit=unit,invocation_id=IID,worker_root=str(api['RUN']),
        maximum_root_physical_bytes=60*G,filesystem='/home/sol',receipt_directory=contract['guard_receipts'],
        maximum_worker_vmas=3500000,minimum_free_bytes=contract['guard_minimum_supported_floor_bytes']))
    a=dict(schema='horizon-epoch143-fourth-hourly-held-owner-v1',unit=unit,contract=api['CONTRACT'],
           booking=booking,guard_plan=plan,closure=contract['prefix_acceptance'],boot_id=boot,
           producer_invocation_id=IID,producer_pid=pid,start_ticks=ticks,first_guard_inode=[7,9],guard_timer_invocation_id='e'*32)
    held=folder/'HELD_OWNER.json'
    actor_ref=save(held,a)
    timer=dict(ActiveState='active',BindsTo=unit,Job='',InvocationID=a['guard_timer_invocation_id'])
    cap=dict(MemoryMax=str(G),MemorySwapMax='0',CPUQuotaPerSecUSec='1s')
    manager=dict(MainPID=str(pid),ControlPID='0',ActiveState='active',ControlGroup='/system.slice/'+unit,
                 Job='',InvocationID=IID,MemoryMax=str(40*G),MemorySwapMax='0',CPUQuotaPerSecUSec='2s')
    physical=dict(physical_bytes=64000)
    obs=read(reg.STATIC_QA)['recorder']['source']
    old=read(obs)
    historical=read(old['guard_before']['receipt'])
    sample=dict(historical,producer_invocation_id=IID,producer=dict(historical['producer'],pid=pid),plan_sha256=plan['sha256'],
        minimum_free_bytes=read(plan)['minimum_free_bytes'],producer_stop_enabled=True,
        root_physical_observation=dict(first=physical,second=physical,exceeds_budget=False),trip_reason=None,
        root_physical_observation_error=None,worker_observation_error=None,recorded_unix_seconds=time.time())
    fg=api['guarded_owner']
    cgroup=folder/'cgroup';cgroup.mkdir()
    (cgroup/'cgroup.procs').write_text(str(pid))
    cg=folder/'proc.cgroup';cg.write_text('0::/system.slice/'+unit)
    def path(s):
        raw=str(s)
        if raw==f'/proc/{pid}/cgroup':return cg
        if raw=='/sys/fs/cgroup/system.slice':return folder/'system.slice'
        return Path(s)
    system_slice=folder/'system.slice';system_slice.mkdir();(system_slice/unit).symlink_to(cgroup)
    values=dict(a)
    def read_bound(pin):
        return dict(values) if pin==actor_ref else read(pin)
    actual=FunctionType(fg.__code__,dict(fg.__globals__,Path=path,read=read_bound,
        runpy=SimpleNamespace(run_path=lambda _:dict(RECEIPTS=Path(contract['guard_receipts']),latest=lambda *_:({},sample))),
        manager=lambda name: timer if name==guard+'.timer' else cap))
    row=actual(manager,folder)
    need(row['phase']=='held' and row['iid']==IID and row['floor']==sample['minimum_free_bytes'],'wrong guarded held fixture')
    (folder/'barrier').mkdir()
    permit=folder/'barrier/allow';permit.write_text(IID);permit.chmod(0o400)
    released=actual(manager,folder)
    need(released['phase']=='released' and released['actor']==actor_ref,'released fixture lost held actor')
    tests={}
    def changed(label,record,field,value):
        old=record[field];record[field]=value
        tests[label]=refused(actual,manager,folder)
        record[field]=old
    changed('wrong_boot',values,'boot_id','0'*32)
    changed('wrong_pid',manager,'MainPID',str(pid+1))
    changed('wrong_ticks',values,'start_ticks',ticks+1)
    changed('wrong_timer',timer,'InvocationID','f'*32)
    changed('wrong_guard_plan',sample,'plan_sha256','a'*64)
    changed('wrong_held_contract',values,'contract',dict(api['CONTRACT'],sha256='0'*64))
    cg.write_text('0::/different');tests['wrong_process_cgroup']=refused(actual,manager,folder)
    cg.write_text('0::/system.slice/'+unit)
    (cgroup/'cgroup.procs').write_text('');tests['missing_manager_pid']=refused(actual,manager,folder)
    return row,released,tests


def price_cases(package, current):
    root=Path(package['path']).parent
    entry=runpy.run_path(str(root/'capacity.py'))
    whole=entry['complete_roster'](False)
    candidate=entry['complete_roster'](False,fourth143=True)
    need(whole['fourth_hourly_143_accounting']==dict(phase='prepared',charged=False,owner=None)
         and whole['fleet']==candidate['fleet']==reg.head() and whole['writer']==candidate['writer']==current[1]
         and whole['package']==candidate['package']==package,'other roster, writer or producer during quote')
    control=runpy.run_path(str(root/'fourth143_account.py'))
    guard=runpy.run_path(str(root/'fourth143_guard.py'))
    contract=read(control['CONTRACT'])
    need(control['native']() is None and control['BASE']==reg.BASE and guard['BASE']==reg.BASE,'unexpected fourth owner during fixture')
    stage=Path('/tmp')
    held,released,checks=guarded_cases(control,stage,contract)
    need(candidate['fourth_hourly_143_accounting']['phase']=='prospective'
         and candidate['closed_third_hourly_143_accounting']['owner']==whole['third_hourly_143_accounting']['owner']
         and candidate['closed_third_hourly_143_accounting']['owner']['iid']==THIRD
         and candidate['closed143_compute_return']==whole['closed143_compute_return']
         and candidate['third143_exit_recorder']['phase']==whole['third143_exit_recorder']['phase']=='terminal'
         and candidate['fourth_hourly_143_accounting']['additional_ram']==candidate['fourth_hourly_143_accounting']['additional_cpu']==0
         and candidate['fourth_hourly_143_accounting']['combined_ram']==41*G,'duplicate fourth compute or lost predecessor custody')
    initial=control['reserve'](deepcopy(whole),None,None,prospective=True)
    floor=initial['fourth_hourly_143_accounting']['minimum_sibling_floor']
    held.update(floor=floor);released.update(floor=floor)
    wrong=deepcopy(whole);wrong['third_hourly_143_accounting']['owner']['iid']='0'*32
    checks['wrong_predecessor']=refused(control['reserve'],wrong,None,None,prospective=True)
    checks['double_booking']=refused(control['reserve'],deepcopy(whole),held,held,prospective=True)
    checks['owner_turnover_within_price']=refused(control['reserve'],deepcopy(whole),held,released)
    low=deepcopy(whole);low['ram_margin']=-1
    checks['negative_ram']=not control['reserve'](low,None,None,prospective=True)['fits']
    low=deepcopy(whole);low['home_margin']=-1
    checks['negative_home']=not control['reserve'](low,None,None,prospective=True)['fits']
    sample_focus={}
    for phase,owner in [('held',held),('released',released)]:
        for paired in (False,True):
            model=deepcopy(whole)
            if paired:
                model['fifth162_simultaneous_runways'].update(epoch162=3*G,epoch169=4*G)
                runways=model['fifth162_simultaneous_runways']
                runways['total']=sum(runways['epoch'+str(i)] for i in (143,162,169,170))
            projected=control['reserve'](deepcopy(model),None,None,prospective=True,measured=owner['physical'])
            planned=projected['fourth_hourly_143_accounting']['minimum_sibling_floor']
            who=dict(owner,floor=planned)
            actual=control['reserve'](model,who,who)
            row=actual['fourth_hourly_143_accounting']
            peers=actual['fifth162_simultaneous_runways']
            need(row['phase']==phase and row['owner']==who and row['current_tree']+row['remaining_runway']==60*G
                 and row['geometry']['drawdown']==20_011_974_656 and row['geometry']['evidence']==64*M
                 and row['geometry']['future_sibling_output']==sum(peers['epoch'+str(i)] for i in (162,169,170))
                 and peers['epoch143']==actual['third_hourly_143_accounting']['remaining_runway']==row['remaining_runway']
                 and actual['required_home']==projected['required_home'] and actual['fits']==projected['fits']
                 and actual['closed_third_hourly_143_accounting']['current_tree']==whole['third_hourly_143_accounting']['current_tree'],
                 'incorrect held/union price or changed former tree')
            sample_focus[phase+('-peers' if paired else '')]=dict(runways=peers,floor=planned,required_home=actual['required_home'],fits=actual['fits'])
    under=dict(held,floor=floor-1)
    checks['postguard_floor_shortfall']=not control['reserve'](deepcopy(whole),under,under)['fits']
    # Reuse the actual deployed peer reader at the path sealed into the parent compiler's funding routine.
    funding=runpy.run_path(str(reg.BASE/'parent-operator-v3/book.py'))
    provider=funding['PRICE170']/'runways_73787145.py'
    need(reg.frozen(provider)['sha256']=='a54e0fb9c08657706c6251cc54294ec35a6defb045f6e92819605dbf2894ffac','different 170 peer reader')
    peer=runpy.run_path(str(provider))['price'](candidate,20_011_974_656)
    need(peer['protected_143_remaining']==candidate['fourth_hourly_143_accounting']['remaining_runway'],'170 double-counted or missed the fourth runway')
    # Project an actual held 162 booking and the accepted prospective 169 into the current common base.
    # Each exact sealed peer geometry must accept the substituted fourth runway and its own joint bound.
    held162_ref=reg.frozen(reg.RT/'epoch162-fifth-replay-20261128-v3/split-v1/POST_GUARD.json')
    next169_ref=dict(path=str(reg.RT/'epoch169-from-73272879-20261128-v1/CHECKPOINT169_REGISTRATION_QA_1795902362442674096.json'),
                     sha256='c0b6cf370c7bd7fb4945cac7c4c77cea9253cf06a1240ed7832d41eb555d7d9d')
    model=deepcopy(whole)
    model['fifth_162_third_accounting']=read(held162_ref)['whole_roster']['fifth_162_third_accounting']
    model['checkpoint_169_73272879_accounting']=read(next169_ref)['checkpoint']
    joint=runpy.run_path(str(root/'fifth162_runways.py'))['complete'](model)
    model=control['reserve'](joint,released,released)
    geo162=runpy.run_path(str(root/'fifth162_third_price.py'))
    args=(model['available_home'],model['available_ram'])
    q162=geo162['geometry'](model,'postguard',model['fifth_162_third_accounting']['owner']['invocation_id'],
                           *args,geo162['MEASURED'])
    geo169=runpy.run_path(str(root/'checkpoint169_73272879_price.py'))
    q169=geo169['geometry'](model,'prestart',None,*args,proposal=True)
    need(q162['protected_143_runway']==q169['protected_143_remaining']==model['fourth_hourly_143_accounting']['remaining_runway']
         and q162['protected_169_runway']==q169['charged_169_remaining']
         and q162['remaining']==q169['protected_162_remaining'] and q162['protected_170_runway']==q169['protected_170_remaining'],
         'mixed prospective 169 and held 162 lost a peer')
    sample_focus['native_162_169_readers']=dict(held162=held162_ref,prospective169=next169_ref,quote162=q162,quote169=q169)
    checks.update(operative_162_and_169_fields=True,ordinary_complete_roster=True,prospective_complete_roster=True,measured_peer_interface=True,
                  closed_third_custody=True,existing_41gib_booking=True,mixed_held_released=True)
    need(all(checks.values()),'price accepted a broken fixture '+str(checks))
    keys=('fleet','writer','available_home','required_home','home_margin','available_ram','required_ram','ram_margin','fits',
          'fourth_hourly_143_accounting','closed_third_hourly_143_accounting','fifth162_simultaneous_runways')
    return dict(checks=checks,quote={k:candidate[k] for k in keys},native_peers=candidate['base_169']['observed_actors'],
                terminal_recorder=candidate['third143_exit_recorder']['phase'],qualified_170_peer=peer,mixed_cases=sample_focus)


def writer_cases(package, current, scratch):
    fleet_ref=reg.head()
    fleet=read(fleet_ref)
    proposed=reg.handoff(package,current[1],fleet_ref)
    api=runpy.run_path(str(reg.V93/'status_cycle.py'))
    route=api['fourth_hourly143']
    pop=api['hourly_population']
    old=fleet[route.previous.PROFILE.field]
    old_iid=old['actor']['producer_invocation_id']
    need(old_iid==THIRD and old['phase']=='terminal','different actual third prefix')
    context=SimpleNamespace(fleet=fleet,fleet_ref=fleet_ref,sample_ref=old['observer'])
    rows=pop.census(context)
    pop.recheck_all(rows)
    need(rows[-1]==(route.PROFILE,None) and rows[-2][1]['held_owner']==old['held_owner']
         and rows[-2][1]['native_terminal']==old['native_terminal'],'ordinary census lost terminal 143')
    base=route.PROFILE
    proof=read(reg.STATIC)
    actor=dict(unit=base.unit,contract=proof['contract'],producer_invocation_id=IID)
    pin=save(scratch/'fourth-fixture-held.json',actor)
    row=dict(epoch=143,phase='bootstrap',unit=dict(Id=base.unit,InvocationID=IID,MainPID='1234'),actor=actor,
             held_owner=pin,canonical_replay_claimed=False,archive_publication_authorized=False,resource_credit_bytes=0,
             observer_config=None,transaction_replay_claimed=False)
    synthetic=dict(fleet,**{base.field:row},actual_active_private_diagnostics=[*fleet['actual_active_private_diagnostics'],row])
    stripped=route.legacy_fleet(synthetic)
    need(stripped==fleet and route.legacy_fleet(stripped)==fleet,'fourth forecast removed a sibling or the predecessor')
    bad=dict(row,unit=dict(row['unit'],InvocationID='1'*32))
    refused_owner=refused(route.legacy_fleet,dict(synthetic,**{base.field:bad},actual_active_private_diagnostics=[bad]))
    # The normal hourly implementation must keep the new active actor, observer row and three-core reservation.
    reservation=dict(row,phase='worker',observer_config=dict(range='143',producer_unit=base.unit,expected_producer_invocation_id=IID))
    cfg=SimpleNamespace(next_cfg=dict(diagnostic_replays=[dict(range='162'),dict(range='143')]))
    pop.project_all(cfg,[(base,reservation)])
    need(cfg.next_cfg['diagnostic_replays']==[dict(range='162'),reservation['observer_config']],
         'ordinary projection dropped a different lane or retained the closed 143')
    status,=(entry['current_authenticated_status_receipt'] for entry in fleet['epochs'] if entry['epoch']==143)
    need(route.baseline(status)==status,'ordinary status chain refused the authentic third receipt')
    old_status=read(status)
    now=datetime.now(timezone.utc)
    fc=SimpleNamespace(now=now,stamp=now.isoformat(),prior=dict(inventory=old_status['delivery_forecast']['inventory']))
    forecast,detail=route.forecast(fc,row,old_status)
    previous_forecast,_=route.forecast(fc,old,old_status)
    need(detail[route.ACTOR_FIELD]==pin and detail[route.PROGRESS_FIELD] is None and detail['producer_invocation_id']==IID
         and forecast['estimated_remaining_millis']==sum(detail['planning_milliseconds'].values())
         and forecast['phase']==previous_forecast['phase']=='verification' and forecast['epoch']==143
         and detail['delivery_forecast']['projected_archive_bytes']>0,'ordinary forecast lost phase or delivery')
    proof_reader=read(reg.STATIC_QA)['recorder']
    checks=dict(exact_handoff=True,ordinary_census=True,ordinary_project=True,historical_predecessor=True,
                ordinary_forecast=True,authenticated_baseline=True,repeatable_history=True,foreign_active=refused_owner,
                protected_recorder=bool(proof_reader['fourth_first']))
    old_dir=Path(current[2]['new']['program']).parent
    isolated=exercise(scratch,save(scratch/'FOURTH_HANDOFF.json',proposed),current[2]['new'],old_dir,reg.V93,reg.LOCK,fleet_ref)
    checks['cutover_kept_clock']=isolated['exact_cli_exit']==0 and isolated['fixture_lock_transferred']
    need(all(checks.values()),'writer accepted a broken fixture '+str(checks))
    return dict(checks=checks,cutover=isolated,handoff=proposed,previous=rows[-2][1]['held_owner'])
