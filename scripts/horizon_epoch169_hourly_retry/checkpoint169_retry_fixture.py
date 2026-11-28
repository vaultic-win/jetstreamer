"""Qualify both retained 169 images, the new guard and the exact handoff on the active roster."""
from copy import deepcopy
import json
import os
from pathlib import Path
import runpy
import subprocess
import time

import checkpoint169_turnover as deploy
import checkpoint169_retry_operator as op
from checkpoint169_retry_price import OLD_ACCOUNT, ACCOUNT, OLD_KEY, KEY
from checkpoint169_registration import frozen, need, read, shared
from following_prepare import save
from qualify_adjacent_hourly170 import overlay
from qualify_checkpoint169 import refused
from qualify_fifth162_retry import compare_assignments

G = 1 << 30
OUTPUT = 4*G
CONTROL = 64 << 20


def mounted(contract):
    reference=frozen(op.NEW/'MOUNTED_PRODUCER_ACCESS.json')
    row=read(reference)
    before,after=row['baseline']['cases'][0],row['case']['cases'][0]
    need(row['scope']==contract.interface and row['prior']==op.OLD_INTERFACE and not row['production_started']
         and row['case']['sealed_repair'] and row['case']['original_layout']==frozen(op.OP/'layout.py')['sha256']
         and before['exit']!=0 and before['directory_mode']=='0o700' and after['exit']==0
         and after['directory_mode']=='0o755' and after['producer_uid']==1001 and after['producer_gid']==1003
         and after['umask']=='0077' and before['projections']==after['projections']>=2 and after['readback'],
         'operator did not prove real producer access to all mounted indexes')
    return reference


def native(contract):
    layout=runpy.run_path(str(op.OP/'layout.py'))
    guard=contract.info['guard']
    exact=frozen(op.NEW/'static-proof-v1/exact.json')
    need(layout['guard_plan']('1'*32,layout['MIN_FLOOR'])==read(exact)
         and layout['UNIT']==op.UNIT and layout['IMAGE'].name=='mutable.ext4'
         and ('--unit='+op.UNIT) in layout['producer_argv'](44,layout['scope'](),layout['sources']()),
         'different mounted operator, producer or native guard')
    validated=read(contract.info['guard_validation'])
    codes=[]
    for case in validated['cases']:
        plan=case['plan']
        actual=subprocess.run([guard['path'],plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',guard['sha256'],
                               '--validate-plan-only'],capture_output=True,check=False)
        codes.append(actual.returncode)
        need(actual.returncode==case['exit'] and plan==frozen(Path(plan['path'])),'native CLI accepted another scope')
    need(codes==[0,1,1,1,1,1] and not json.loads(validated['cases'][0]['stdout'])['replay_launch_authorized'],
         'foreign native guard or previous unit qualified')
    from next169_first_progress import first
    for tx in (False,True):
        refused(lambda:first('foreign',tx,bootstrap_slot=73_265_924,retry=True),'different interface or invocation')
    return dict(guard=guard,exact=exact,guard_validation=contract.info['guard_validation'],codes=codes,
                first_progress_recorder=frozen_source(Path(__file__).with_name('next169_first_progress.py')))


def frozen_source(path):
    from hashlib import file_digest
    with path.open('rb') as stream:
        return dict(path=str(path),sha256=file_digest(stream,'sha256').hexdigest())


def cases(whole,head,contract,rules,joint,peer):
    funds=whole['available_home'],whole['available_ram']
    def start(w,free,ram,proposal=True):
        return rules['geometry'](w,'prestart',None,free,ram,proposal=proposal)
    measured=start(whole,*funds)
    bad=dict(unregistered_start=refused(lambda:start(whole,*funds,False),'wrong image or borrowed compute'))
    disk=start(whole,whole['required_home']-1,funds[1])
    ram=start(whole,funds[0],whole['required_ram']-1)
    bad.update(underfunded_disk=not disk['fits'] and disk['home_margin']<0,underfunded_ram=not ram['fits'] and ram['ram_margin']<0)
    broken=deepcopy(whole)
    broken[OLD_ACCOUNT+'_accounting']['additional_home']-=1
    bad['underpaid_predecessor']=refused(lambda:start(broken,*funds),'underpaid failed epoch 169 booking')
    bad['duplicate_allocation']=refused(lambda:peer['checked_reserve'](whole,True),'duplicate 169 image')
    reader=dict(bound=read,idle=lambda _:None)
    fleet=read(head)
    failed_ref=peer['failed_custody'](reader,fleet)
    need(failed_ref==whole[ACCOUNT+'_accounting']['failed']==contract.info['failed_attempt'],'different retained 169 custody')
    wrong_image=dict(reader,bound=lambda ref: dict(read(ref),image=[0,0,0]) if ref==op.CLOSED else read(ref))
    bad['failed_inode']=refused(lambda:peer['failed_custody'](wrong_image,fleet),'failed 169 custody')
    wrong_grant=dict(reader,bound=lambda ref: dict(read(ref),held=None) if ref==op.GRANT else read(ref))
    bad['failed_grant']=refused(lambda:peer['failed_custody'](wrong_grant,fleet),'failed 169 custody')
    custody=peer['custody'](reader,fleet)
    need(custody==whole[ACCOUNT+'_accounting']['previous'] and custody['terminal']==contract.previous,
         'different successful bootstrap custody')
    def changed(key,value):
        return dict(reader,bound=lambda ref: dict(read(ref),**{key:value}) if ref==contract.previous else read(ref))
    bad['missing_grant']=refused(lambda:peer['custody'](changed('grant',None),fleet),'retained 169 inode')
    bad['wrong_output']=refused(lambda:peer['custody'](changed('image',[0,0,0]),fleet),'retained 169 inode')
    historical=contract.original.old['field']
    wrong=dict(fleet)
    wrong[historical]=dict(fleet[historical],producer_invocation_id='9'*32)
    bad['wrong_invocation']=refused(lambda:peer['custody'](reader,wrong),'retained 169 inode')
    overlap=dict(fleet,actual_active_private_diagnostics=fleet['actual_active_private_diagnostics']+[fleet[op.original.ROUTE.field]])
    bad['overlap']=refused(lambda:peer['prior_fleet'](reader,overlap),'foreign live 169')
    reported=joint['report169'](whole,read)
    need(reported['phase']=='terminal' and reported['invocation_id']==op.IID and reported['held']==op.HELD
         and reported['grant']==op.GRANT and reported['lease']==op.LEASE and not reported['resident_bytes'],
         'other lanes see a different 169 compute occupant')
    # Isolate the positive and negative policy cases from the physical capacity of this sample.
    paid=deepcopy(whole)
    paid.update(available_home=whole['available_home']+128*G,home_margin=128*G,available_ram=whole['required_ram']+G,ram_margin=G,fits=True)
    money=paid['available_home'],paid['available_ram']
    positive=start(paid,*money)
    iid='1'*32
    actor=dict(unit=dict(Id=op.UNIT),actor=dict(path='/in-memory/retry-HELD_OWNER.json',sha256='1'*64),
               phase='held',invocation_id=iid,release=None)
    paid[ACCOUNT+'_accounting'].update(phase='held',owner=actor,writer_enrolled=True,enrollment=dict(fixture=True),
                                        observed_floor=positive['guard_floor'])
    def held(invocation):
        return rules['geometry'](paid,'postguard',invocation,*money)
    matched=held(iid)
    need(positive['fits'] and matched['fits'] and matched['guard_floor']==positive['guard_floor'],'funded fixture crossed the guard')
    bad['foreign_held']=refused(lambda:held('2'*32),'different 169 held gate')
    actor.update(unit=dict(Id=op.original.ROUTE.unit),actor=op.HELD,invocation_id=op.IID)
    bad['old_actor']=refused(lambda:held(op.IID),'different 169 held gate')
    return measured,bad,dict(prestart=positive,guarded=matched,synthetic_available_capacity=True)


def check_retry(proof,contract):
    old,new=proof['predecessor'],proof['checkpoint']
    need(all(proof['handoff'][KEY+'_'+k]==v for k,v in contract.additional.items())
         and proof['projection']==mounted(contract) and proof['operator']['codes']==[0,1,1,1,1,1]
         and old['phase']=='terminal' and old['owner']['invocation_id']==op.IID and old['owner']['actor']==op.HELD
         and old['owner']['lease']==op.LEASE and new['predecessor']==contract.previous
         and old['additional_home']==new['additional_home']==OUTPUT+CONTROL and not old['resident_bytes']
         and not new['additional_ram'] and not new['additional_cpu'] and not new['resident_bytes']
         and proof['positive_fixture']['prestart']['fits'] and proof['positive_fixture']['guarded']['fits']
         and proof['checks']['old_actor'] and proof['checks']['duplicate_allocation'] and proof['checks']['failed_inode'] and proof['checks']['failed_grant'],'unqualified 169 retry')


def run(contract,current,rev):
    need(not os.path.samefile('/proc/self/ns/mnt','/proc/1/ns/mnt'),'use a private mount namespace')
    pv,pdir,prior,wv,owner,active,ready=current
    need(KEY+'_interface' not in ready,'already enrolled')
    baseline=runpy.run_path(str(pdir/'capacity.py'))['whole_roster']()
    cap=baseline['base_169']['native']['adjacent_169_effective_cap']
    donor=baseline[OLD_ACCOUNT+'_accounting']
    # The fixture occupies part of the idle producer reservation under the same operation lock.
    # Its sibling guard, every retained output, and the live 170 recorder stay charged.
    fixture_ram=512<<20
    need(baseline['package']==prior and baseline['writer']==owner and cap['producer_max']==48*G and cap['guard_max']==G
         and cap['selected'] and donor['phase']=='terminal' and donor['owner']['lease']==op.LEASE
         and donor['owner']['invocation_id']==op.IID and donor['resident_bytes']==0
         and all(a['epoch']!=169 for a in baseline['base_169']['native']['observed_actors'])
         and not (op.NEW/'split-v1').exists(), '169 fixture loan occupied')
    group=Path('/sys/fs/cgroup')/Path(Path('/proc/self/cgroup').read_text().strip().removeprefix('0::/'))
    ram_limit=(group/'memory.max').read_text().strip()
    cpu_limit,cpu_period=(group/'cpu.max').read_text().split()
    need(ram_limit.isdecimal() and int(ram_limit)<=fixture_ram and cpu_limit.isdecimal()
         and int(cpu_limit)<=2*int(cpu_period) and int((group/'memory.swap.max').read_text())==0,
         'run the private fixture with a 512 MiB memory cap, zero swap and at most two CPUs')
    fixture_fit=dict(old=prior,epoch169_future_ram=cap['producer_max'],fixture_ram=fixture_ram,
                     retained_170_recorder=64<<20,original_ram_margin=baseline['ram_margin'],original_home_margin=baseline['home_margin'],
                     required_ram=baseline['required_ram']-cap['producer_max']+fixture_ram+(64<<20),
                     available_ram=baseline['available_ram'],retained_169_guard_ram=cap['guard_max'],home_bytes=2<<20)
    need(fixture_fit['available_ram']>=fixture_fit['required_ram'] and baseline['home_margin']>=fixture_fit['home_bytes'],
         'bounded 169 turnover fixture lacks capacity')
    projection=mounted(contract)
    commands=native(contract)
    subprocess.run(['/usr/bin/mount','-t','tmpfs','-o','size=96M,noswap,mode=0700','tmpfs','/tmp'],check=True)
    scratch=Path('/tmp')
    for parent in (shared.price.PRICE_ROOT,shared.price.WRITER_ROOT):
        overlay(scratch,parent)
    sealed=deploy.stage('price',contract,current,rev,scratch)
    accepted=deploy.stage('writer',contract,current,rev,scratch)
    price=Path(sealed['path']).parent
    writer=Path(accepted['path']).parent
    whole=runpy.run_path(str(price/'capacity.py'))['complete_roster'](False,**{KEY:True})
    head=whole['fleet']
    new=whole[ACCOUNT+'_accounting']
    old=whole[OLD_ACCOUNT+'_accounting']
    need(whole['package']==sealed and whole['writer']==owner and head==deploy.latest_fleet()
         and old['charged'] and old['phase']=='terminal' and old['owner']['actor']==op.HELD and old['owner']['lease']==op.LEASE
         and old['owner']['invocation_id']==op.IID and new['charged'] and new['phase']=='precharged'
         and not new['owner'] and not new['writer_enrolled'] and new['additional_home']==old['additional_home']==OUTPUT+CONTROL
         and all(not (r['additional_ram'] or r['additional_cpu'] or r['resident_bytes']) for r in (old,new))
         and whole['fifth162_simultaneous_runways']['epoch169']==OUTPUT
         and whole['private_verification167'] and 'scanner' in whole['private_verification167'] and whole['publication168_allocation']
         and whole['original_172_accounting']['retained_home_cap']==288*G and whole['third_hourly_143_accounting']
         and whole['closed_fifth_162_accounting']['charged'] and 'fifth_162_retry_accounting' in whole
         and whole['next_hourly170_accounting']['scope']==ready['next_hourly170_interface']
         and whole['adjacent_hourly170_accounting']['scope']==ready['adjacent_hourly170_interface'],
         'incomplete whole-roster retry quote')
    measured,checks,positive=cases(whole,head,contract,runpy.run_path(str(price/(KEY+'_price.py'))),
                                   runpy.run_path(str(price/'fifth162_runways.py')),runpy.run_path(str(price/(KEY+'_peer.py'))))
    handoff=deploy.proposal(writer,wv+1,owner,head,accepted,contract)
    siblings=compare_assignments(whole,handoff)
    new162=whole['fifth_162_retry_accounting']
    if new162['owner']:
        occupant=new162['owner']
        unit=occupant['unit']['Id']
        live,closed=handoff['protected_private_assignments'],handoff['terminal_private_invocations']
        need((closed.get(unit) if occupant['phase']=='terminal' else live.get(unit,{}).get('iid'))==occupant['invocation_id'],
             'live 162 retry omitted from 169 writer handoff')
    for name in ('fifth162_retry_interface','fifth162_retry_closed','third143_guard_retry',OLD_KEY+'_interface'):
        need(handoff[name]==ready[name],'lost prior enrollment '+name)
    from fixture_writer_cutover import exercise
    proposed=save(scratch/'HANDOFF.json',handoff)
    cycle=exercise(scratch,proposed,active['new'],Path(active['new']['program']).parent,writer,shared.LOCK,head)
    proof=dict(revision=rev,interface=contract.interface,previous=contract.previous,previous_iid=op.IID,private_mounts=True,
               price_parent=prior,writer_parent=owner,writer_package=ready['package'],price_members=deploy.sealed_values(sealed),
               writer_members=deploy.sealed_values(accepted),handoff=handoff,fleet=head,complete_cutover=cycle,
               price=measured,positive_fixture=positive,fixture_fit=fixture_fit,checks=checks,predecessor=old,checkpoint=new,projection=projection,operator=commands,
               observed_actors=whole['base_169']['native']['observed_actors'],siblings=siblings,
               simultaneous_runways=whole['fifth162_simultaneous_runways'],production_started=False)
    receipt=save(op.NEW/f'CHECKPOINT169_REGISTRATION_QA_{time.time_ns()}.json',proof)
    deploy.check_proof(receipt,contract,rev)
    return dict(qualification=receipt,price_version=pv+1,writer_version=wv+1,price_parent=prior,writer_parent=owner,
                fleet=head,**{k:measured[k] for k in ('fits','home_margin','ram_margin')})
