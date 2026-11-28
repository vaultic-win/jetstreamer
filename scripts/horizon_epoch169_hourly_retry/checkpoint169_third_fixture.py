"""Exercise the current roster, actual held descriptors, startup drawdown and sole-writer turnover."""
from copy import deepcopy
import json
import os
from pathlib import Path
import runpy
import subprocess
import time

import checkpoint169_third_operator as op
import checkpoint169_turnover as deploy
from checkpoint169_registration import frozen,need,read,shared
from checkpoint169_third_price import ACCOUNT,OLD_ACCOUNT,OLD_KEY,KEY
from qualify_checkpoint169 import refused
from qualify_adjacent_hourly170 import overlay
from qualify_fifth162_retry import compare_assignments
from following_prepare import save

G=1<<30
OUTPUT=4*G
CONTROL=64<<20


def mounted(contract):
    pin=frozen(op.NEW/'HELD_INDEX_ACCESS.json')
    r=read(pin)
    actual=r['actual']
    need(r['interface']==contract.interface and r['helper']==contract.info['held_outcome'] and r['native']==op.GUARD_PROOF
         and r['baseline']==op.SOURCE2 and r['production_unit']==op.UNIT and r['fixture_unit']==actual['unit']
         and actual['invocation']==r['pid1']['INVOCATION_ID'] and r['guard']['validated'] and not r['production_started']
         and actual['uid']==1001 and actual['gid']==1003 and len({x['mount_id'] for x in actual['indexes']})==3
         and all(x['header']==b'compiszd'.hex() and x['position']==8 for x in actual['indexes'])
         and read(r['seed'])['cases'][0]['exit']==0 and read(r['booking'])['one_idle_169_allocation']['selected'],
         'missing actual held index readback')
    cmds=read(op.GUARD_PROOF)['cases']
    need([c['exit'] for c in cmds]==[0,1,1,1,1,1,1],'unregistered native guard')
    for item in cmds:
        p=item['plan'];guard=contract.info['guard']
        result=subprocess.run([guard['path'],p['path'],'--plan-sha256',p['sha256'],'--self-sha256',guard['sha256'],'--validate-plan-only'],
                              capture_output=True)
        need(result.returncode==item['exit'],'changed production guard scope')
    from next169_first_progress import first
    for tx in (False,True):
        refused(lambda:first('zero',tx,bootstrap_slot=73_265_924,third=True),'different interface or invocation')
    return pin


def cases(whole,rules,peer,joint,head,contract):
    funds=(whole['available_home'],whole['available_ram'])
    def price(w,phase='prestart',iid=None,money=None,proposal=True):
        return rules['geometry'](w,phase,iid,*(money or funds),proposal=proposal)
    measured=price(whole)
    bad=dict(unregistered_start=refused(lambda:price(whole,proposal=False),'wrong image or borrowed compute'))
    low=price(whole,money=(whole['required_home']-1,funds[1]))
    bad['underfunded_disk']=not low['fits'] and low['home_margin']<0
    low=price(whole,money=(funds[0],whole['required_ram']-1))
    bad['underfunded_ram']=not low['fits'] and low['ram_margin']<0
    for key,label,warning in ((OLD_ACCOUNT,'underpaid_predecessor','underpaid closed second 169 booking'),
                              (op.first.original.ACCOUNT,'underpaid_original','underpaid failed epoch 169 booking')):
        wrong=deepcopy(whole);wrong[key+'_accounting']['additional_home']-=1
        bad[label]=refused(lambda:price(wrong),warning)
    reader=dict(bound=read,idle=lambda unit:None)
    fleet=read(head)
    previous=peer['custody'](reader,fleet)
    need(previous==whole[ACCOUNT+'_accounting']['previous'] and previous['terminal']==contract.previous,'wrong bootstrap custody')
    def changed(key,v):return dict(reader,bound=lambda ref:dict(read(ref),**{key:v}) if ref==contract.previous else read(ref))
    bad['missing_grant']=refused(lambda:peer['custody'](changed('grant',None),fleet),'retained 169 inode')
    bad['wrong_output']=refused(lambda:peer['custody'](changed('image',[0,0,0]),fleet),'retained 169 inode')
    f='current_private169_from_73259077'
    foreign=dict(fleet);foreign[f]=dict(fleet[f],producer_invocation_id='7'*32)
    bad['wrong_invocation']=refused(lambda:peer['custody'](reader,foreign),'retained 169 inode')
    active=dict(fleet,actual_active_private_diagnostics=fleet['actual_active_private_diagnostics']+[fleet[op.first.FIELD]])
    bad['overlap']=refused(lambda:peer['prior_fleet'](reader,active),'foreign live 169')
    bad['duplicate_image']=refused(lambda:peer['checked_reserve'](whole,True),'duplicate 169 image')
    native=joint['report169'](whole,read)
    need(native['phase']=='terminal' and native['invocation_id']==op.gate.IID and native['held']==op.gate.HELD
         and native['lease']==op.gate.LEASE and native['grant'] is None and native['resident_bytes']==0,'different current 169 loan')
    paid=deepcopy(whole)
    paid.update(available_home=funds[0]+128*G,home_margin=128*G,available_ram=whole['required_ram']+G,ram_margin=G,fits=True)
    money=(paid['available_home'],paid['available_ram'])
    funded=price(paid,money=money)
    iid='1'*32
    actor=dict(unit=dict(Id=op.UNIT),actor=dict(path='/tmp/fixture/HELD_OWNER.json',sha256='a'*64),
               phase='held',invocation_id=iid,release=None)
    paid[ACCOUNT+'_accounting'].update(phase='held',owner=actor,writer_enrolled=True,enrollment=dict(fixture=True),observed_floor=funded['guard_floor'])
    held=price(paid,'postguard',iid,money)
    bad['foreign_held']=refused(lambda:price(paid,'postguard','2'*32,money),'different 169 held gate')
    bad['startup_charge_once']=funded['startup_allowance']>0 and held['startup_allowance']==0 and funded['guard_floor']==held['guard_floor']
    import checkpoint169_third_geometry as policy
    evidence=policy.evidence(read)
    pre=read(policy.BEFORE)
    desk=pre['whole_roster'];fair=pre['minimum_fair_floor'];grow=desk['fifth162_simultaneous_runways']['total']
    free=min(pre['current_free_home'],desk['available_home'])
    mandatory=max(desk['required_home'],desk['epoch143_protected_runway_required_home'],fair+grow,
                  *(v for k,v in desk.items() if k.endswith('_joint_guard_requirement')))
    incident=policy.budget(desk,free,desk['available_ram'],fair,grow,mandatory,0,'prestart')
    bad['reject_historical_failure']=not incident['fits'] and incident['home_margin']==pre['home_margin']-policy.ALLOWANCE<0
    small={'fits':True,'home_margin':2*policy.ALLOWANCE,'required_ram':1,'ram_margin':1}
    def boundary(free):
        return policy.budget(small,free,2,0,0,0,0,'prestart')
    lo,hi=0,2*policy.ALLOWANCE
    while lo<hi:
        mid=(lo+hi)//2
        if boundary(mid)['fits']:hi=mid
        else:lo=mid+1
    minus,exact=boundary(lo-1),boundary(lo)
    bad['startup_boundary']=not minus['fits'] and minus['home_margin']==-1 and exact['fits'] and exact['home_margin']==0
    need(funded['fits'] and held['fits'] and all(bad.values()),'unqualified held gate cases')
    return measured,bad,dict(prestart=funded,postguard=held,prior_incident=incident,evidence=evidence,boundary=[minus,exact],synthetic_available_capacity=True)


def check_third(proof,contract):
    need(proof['projection']==mounted(contract) and proof['positive_fixture']['postguard']['fits']
         and proof['positive_fixture']['prior_incident']['home_margin']<0 and proof['predecessor']['owner']['invocation_id']==op.gate.IID
         and proof['first_attempt']['owner']['invocation_id']==op.first.IID and proof['checkpoint']['phase']=='precharged'
         and proof['unreleased_recovery']['repeated_closure'] and proof['unreleased_recovery']['quote_saved_before_rejection']
         and proof['siblings'] and proof['simultaneous_runways']['epoch169']==OUTPUT
         and all(v['additional_home']==OUTPUT+CONTROL and v['resident_bytes']==v['additional_ram']==v['additional_cpu']==0
                 for v in [proof['first_attempt'],proof['predecessor'],proof['checkpoint']]),'different third attempt qualification')


def run(contract,current,rev):
    need(not os.path.samefile('/proc/self/ns/mnt','/proc/1/ns/mnt'),'run in private mounts')
    pv,pdir,prior,wv,owner,active,ready=current
    need(KEY+'_interface' not in ready,'already enrolled')
    h=runpy.run_path(str(pdir/'capacity.py'))['whole_roster']()
    cap=h['base_169']['native']['adjacent_169_effective_cap']
    group=Path('/sys/fs/cgroup')/Path(Path('/proc/self/cgroup').read_text().strip().removeprefix('0::/'))
    memory=int((group/'memory.max').read_text());quota,period=map(int,(group/'cpu.max').read_text().split())
    need(memory<=512<<20 and int((group/'memory.swap.max').read_text())==0 and quota<=2*period
         and h['package']==prior and h['writer']==owner and cap['selected'] and cap['producer_max']==48*G
         and cap['guard_max']==G and h[OLD_ACCOUNT+'_accounting']['owner']['invocation_id']==op.gate.IID
         and h[op.first.original.ACCOUNT+'_accounting']['owner']['invocation_id']==op.first.IID
         and not any(row['epoch']==169 for row in h['base_169']['observed_actors']) and not (op.NEW/'split-v1').exists(),
         'occupied 169 booking or unexpected fixture limits')
    price_room=dict(retained_other_and_guard=h['required_ram']-cap['producer_max'],fixture_ram=memory,
                    reserve170_recorder=64<<20,home_margin=h['home_margin'],ram_available=h['available_ram'])
    need(h['available_ram']>=price_room['retained_other_and_guard']+memory+(64<<20) and h['home_margin']>=2<<20,'no in-lane fixture room')
    projection=mounted(contract)
    subprocess.run(['/usr/bin/mount','-t','tmpfs','-o','size=96M,noswap,mode=0700','tmpfs','/tmp'],check=True)
    scratch=Path('/tmp')
    for parent in (shared.price.PRICE_ROOT,shared.price.WRITER_ROOT):overlay(scratch,parent)
    price=deploy.stage('price',contract,current,rev,scratch)
    writer=deploy.stage('writer',contract,current,rev,scratch)
    d=Path(price['path']).parent;w=Path(writer['path']).parent
    whole=runpy.run_path(str(d/'capacity.py'))['complete_roster'](False,**{KEY:True})
    head=whole['fleet'];lane=whole[ACCOUNT+'_accounting'];second=whole[OLD_ACCOUNT+'_accounting'];first=whole[op.first.original.ACCOUNT+'_accounting']
    need(whole['package']==price and whole['writer']==owner and head==deploy.latest_fleet() and lane['charged'] and lane['phase']=='precharged'
         and lane['owner'] is None and not lane['writer_enrolled'] and complete_inputs(whole,ready),'different native roster')
    observed,negative,positive=cases(whole,runpy.run_path(str(d/(KEY+'_price.py'))),runpy.run_path(str(d/(KEY+'_peer.py'))),
                                     runpy.run_path(str(d/'fifth162_runways.py')),head,contract)
    from rehearse_held169_outcome import run as run_refusal
    recovery=run_refusal(scratch,contract,runpy.run_path(str(d/'fifth162_runways.py')),whole)
    handoff=deploy.proposal(w,wv+1,owner,head,writer,contract)
    siblings=compare_assignments(whole,handoff)
    for key in ('fifth_162_retry_accounting',OLD_ACCOUNT+'_accounting'):
        actor=whole[key]['owner']
        if actor:
            unit=actor['unit']['Id'];iid=actor['invocation_id']
            actual=handoff['terminal_private_invocations'].get(unit) if actor['phase']=='terminal' else handoff['protected_private_assignments'].get(unit,{}).get('iid')
            need(actual==iid,'writer omitted '+key)
    for name in ('closed169_retry','fifth162_retry_interface','fifth162_retry_closed','third143_guard_retry',OLD_KEY+'_interface'):
        need(handoff[name]==ready[name],'lost prior enrollment '+name)
    from fixture_writer_cutover import exercise
    proposed=save(scratch/'HANDOFF.json',handoff)
    cycle=exercise(scratch,proposed,active['new'],Path(active['new']['program']).parent,w,shared.LOCK,head)
    result=dict(revision=rev,interface=contract.interface,previous=contract.previous,previous_iid=op.gate.IID,private_mounts=True,
                price_parent=prior,writer_parent=owner,writer_package=ready['package'],price_members=deploy.sealed_values(price),
                writer_members=deploy.sealed_values(writer),handoff=handoff,fleet=head,complete_cutover=cycle,fixture_fit=price_room,
                price=observed,positive_fixture=positive,checks=negative,predecessor=second,first_attempt=first,checkpoint=lane,
                projection=projection,siblings=siblings,unreleased_recovery=recovery,observed_actors=whole['base_169']['native']['observed_actors'],
                simultaneous_runways=whole['fifth162_simultaneous_runways'],production_started=False)
    receipt=save(op.NEW/f'CHECKPOINT169_REGISTRATION_QA_{time.time_ns()}.json',result)
    deploy.check_proof(receipt,contract,rev)
    return dict(qualification=receipt,price_version=pv+1,writer_version=wv+1,price_parent=prior,writer_parent=owner,
                fleet=head,**{k:observed[k] for k in ('fits','home_margin','ram_margin')})


def complete_inputs(whole,ready):
    return (whole['private_verification167'] and whole['publication168_allocation'] and whole['original_172_accounting']['retained_home_cap']==288*G
            and whole['third_hourly_143_accounting'] and whole['closed_fifth_162_accounting']['charged'] and whole['fifth_162_retry_accounting']
            and whole['next_hourly170_accounting']['scope']==ready['next_hourly170_interface']
            and whole['adjacent_hourly170_accounting']['scope']==ready['adjacent_hourly170_interface'])
