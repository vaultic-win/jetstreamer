"""Exercise the retry on the complete native roster, the original writer clock, and a private manager."""
from copy import deepcopy
import os
from pathlib import Path
import runpy
import subprocess

import fifth162_retry_turnover as deploy
from fifth162_retry_turnover import INTERFACE, frozen, need, op, read, save, shared
from qualify_adjacent_hourly170 import overlay
from qualify_projection_seed import run as test_projection


def refusal(operation, reason):
    try:
        operation()
    except ValueError as error:
        need(reason in str(error),'unexpected refusal '+str(error))
        return str(error)
    raise ValueError('accepted '+reason)


def geometry(whole, price):
    funds=whole['available_home'],whole['available_ram']
    draw=price['MEASURED']
    def start(q,free,ram,proposal=True):
        return price['geometry'](q,'prestart',None,free,ram,draw,proposal=proposal)
    candidate=start(whole,*funds)
    proofs=dict(unregistered_candidate=refusal(lambda:start(whole,*funds,proposal=False),'fifth image or loan'))
    disk=start(whole,candidate['minimum_fair_floor']-1,funds[1])
    ram=start(whole,funds[0],whole['required_ram']-1)
    proofs.update(underfunded_disk=not disk['fits'] and disk['home_margin']<0,
                  underfunded_ram=not ram['fits'] and ram['ram_margin']<0)
    corrupt=deepcopy(whole)
    corrupt['closed_fifth_162_accounting']['additional_home']-=1
    proofs['underpaid_closed']=refusal(lambda:start(corrupt,*funds),'missing closed fifth image or lease')
    held=deepcopy(whole)
    iid='1'*32
    actor=dict(unit=dict(Id=op.UNIT),invocation_id=iid,phase='held',release=None,
               actor=dict(path='/in-memory/HELD_OWNER.json',sha256='a'*64))
    lane=held['fifth_162_retry_accounting']
    lane.update(phase='held',owner=actor,observed_floor=candidate['guard_floor'],writer_enrolled=True,enrollment=dict(fixture=True))
    def post(known):
        return price['geometry'](held,'postguard',known,*funds,draw)
    normal=post(iid)
    need(normal['guard_floor']==candidate['guard_floor'] and normal['home_margin']==candidate['home_margin'],
         'paid held geometry differs from the proposed fixed floor')
    proofs['foreign_held']=refusal(lambda:post('2'*32),'different held fifth producer')
    actor.update(invocation_id=op.OLD_IID,actor=op.HELD,unit=dict(Id=op.first.UNIT))
    proofs['old_actor']=refusal(lambda:post(op.OLD_IID),'different held fifth producer')
    need(all(proofs.values()),'missing custody or geometry refusal')
    return candidate,proofs


def native_operator(scratch):
    from fourth162_first_progress import event_reader
    info,_=deploy.packages.checked()
    entry=runpy.run_path(str(op.PKG/'layout.py'))
    scope=entry['scope']()
    plan=entry['guard_plan']('1'*32,entry['MIN_FLOOR'])
    exact=frozen(op.NEW/'static-proof-v1/exact.json')
    need(read(exact)==plan and plan['unit']==entry['UNIT']==op.UNIT
         and entry['TIMER']==op.UNIT.replace('qualify','guard').replace('.service','.timer')
         and plan['worker_root']==str(entry['RUN']) and plan['receipt_directory']==str(entry['GUARDS'])
         and entry['CGROUP']==Path('/sys/fs/cgroup/system.slice')/op.UNIT,'native operator names another retry')
    guard=info['guard']
    proc=subprocess.run([guard['path'],exact['path'],'--plan-sha256',exact['sha256'],'--self-sha256',guard['sha256'],
                         '--validate-plan-only'],check=True,capture_output=True,text=True)
    argv=entry['producer_argv'](36,scope,entry['sources']())
    need('--unit='+op.UNIT in argv and str(op.PKG.parent/'static-v1/hold') in ' '.join(argv)
         and not any('-fifth-replay-20261128-v1.service' in s for s in argv),'different producer unit or native gate')
    reader=event_reader(True,interval='fifth-retry')
    need(reader.__globals__['ROOT']==op.NEW and reader.__globals__['PIN']==INTERFACE['sha256'],'wrong progress recorder')
    return test_projection(op.PKG,scratch,sealed_repair=True),dict(plan=exact,guard=guard,argv=argv,
                                                                   stdout=proc.stdout,stderr=proc.stderr,returncode=proc.returncode)


def compare_assignments(whole,handoff):
    live,closed=handoff['protected_private_assignments'],handoff['terminal_private_invocations']
    evidence={}
    for key in ('third_hourly_143_accounting','closed_fifth_162_accounting','checkpoint_169_73265924_accounting',
                'adjacent_hourly170_accounting'):
        booked=whole[key]
        actor=booked.get('owner') if key!='adjacent_hourly170_accounting' else booked['actor']
        if not actor:
            evidence[key]=None
            continue
        unit=actor['unit']
        if isinstance(unit,dict):
            unit=unit['Id']
        iid=actor.get('invocation_id') or actor.get('invocation') or actor.get('iid')
        value=closed.get(unit) if actor['phase'] in ('terminal','drained') else live.get(unit,{}).get('iid')
        need(value==iid and iid,'native price and writer assignments disagree for '+key)
        evidence[key]=dict(unit=unit,iid=iid,phase=actor['phase'])
    return evidence


def run(current,rev):
    need(not os.path.samefile('/proc/self/ns/mnt','/proc/1/ns/mnt'),'use a private mount namespace')
    pv,pdir,prior,wv,owner,active,ready=current
    need('fifth162_retry_interface' not in ready,'retry already registered')
    subprocess.run(['/usr/bin/mount','-t','tmpfs','-o','size=96M,noswap,mode=0700','tmpfs','/tmp'],check=True)
    scratch=Path('/tmp')
    for parent in (shared.price.PRICE_ROOT,shared.price.WRITER_ROOT):
        overlay(scratch,parent)
    projection,commands=native_operator(scratch)
    sealed=deploy.stage('price',current,rev,scratch)
    target=deploy.stage('writer',current,rev,scratch)
    directory=Path(sealed['path']).parent
    writer=Path(target['path']).parent
    candidate=runpy.run_path(str(directory/'capacity.py'))['complete_roster'](False,fifth162_retry=True)
    head=candidate['fleet']
    old=candidate['closed_fifth_162_accounting']
    new=candidate['fifth_162_retry_accounting']
    need(candidate['package']==sealed and candidate['writer']==owner and head==deploy.latest()
         and old['charged'] and old['phase']=='terminal' and old['owner']['invocation_id']==op.OLD_IID
         and old['owner']['actor']==op.HELD and old['owner']['lease']==op.LEASE and old['additional_home']==(3<<30)+(64<<20)
         and new['charged'] and new['phase']=='precharged' and not new['owner'] and not new['writer_enrolled']
         and new['additional_home']==old['additional_home'] and new['additional_ram']==new['additional_cpu']==0
         and candidate['fifth_162_accounting']==new and candidate['fifth162_simultaneous_runways']['epoch162']==3<<30
         and candidate['private_verification167'] and 'scanner' in candidate['private_verification167']
         and 'publication168_allocation' in candidate and candidate['original_172_accounting']['retained_home_cap']==288<<30
         and candidate['next_hourly170_accounting']['scope']==ready['next_hourly170_interface']
         and candidate['adjacent_hourly170_accounting']['scope']==ready['adjacent_hourly170_interface']
         and candidate['checkpoint_169_73265924_accounting'] and candidate['third_hourly_143_accounting']
         and candidate['fourth_162_accounting']['additional_home']==old['additional_home'],'incomplete guarded whole-roster census')
    price,checks=geometry(candidate,runpy.run_path(str(directory/'fifth162_retry_price.py')))
    proposal=deploy.proposal(writer,wv+1,owner,head,target)
    siblings=compare_assignments(candidate,proposal)
    for key in deploy.REGISTRATIONS:
        need(proposal[key]==ready[key],'cutover changed '+key)
    from fixture_writer_cutover import exercise
    proposed=save(scratch/'HANDOFF.json',proposal)
    cycle=exercise(scratch,proposed,active['new'],Path(active['new']['program']).parent,writer,shared.LOCK,head)
    proof=dict(revision=rev,interface=INTERFACE,old_iid=op.OLD_IID,failed_fifth=op.CLOSED,price_parent=prior,writer_parent=owner,
               writer_parent_package=ready['package'],price_members=shared.signature(sealed),writer_members=shared.signature(target),
               private_mounts=True,production_started=False,fleet=head,closed_fifth=old,retry=new,price=price,checks=checks,
               simultaneous_runways=candidate['fifth162_simultaneous_runways'],siblings=siblings,handoff=proposal,
               complete_cutover=cycle,projection=projection,operator=commands)
    receipt=save(deploy.stamp('QUALIFIED'),proof)
    deploy.check_proof(receipt,rev)
    return dict(qualification=receipt,price_version=pv+1,writer_version=wv+1,price_parent=prior,
                writer_parent=owner,fleet=head,**{k:price[k] for k in ('fits','home_margin','ram_margin')})
