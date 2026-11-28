"""Exercise the complete checkpoint price, actual sole-writer handoff and refusal paths in a private namespace."""
from copy import deepcopy
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

from checkpoint169_registration import ACCOUNT, KEY, ROUTE, frozen, need, read, reference, shared
from qualify_adjacent_hourly170 import overlay
from following_prepare import save


def refused(operation, expected):
    try:
        operation()
    except ValueError as exc:
        need(expected in str(exc),'unrelated fixture failure: '+str(exc))
        return str(exc)
    raise ValueError('accepted '+expected)


def cases(whole, lane, rules, joint, peer, contract, head, *, account=ACCOUNT, previous_account="successor_169",
          measured_startup=False):
    G=1<<30
    available=(whole['available_home'],whole['available_ram'])
    start=rules['geometry'](whole,'prestart',None,*available,proposal=True)
    bad={}
    def geometry(row,free,ram):
        return rules['geometry'](row,'prestart',None,free,ram,proposal=True)
    bad['unregistered_start']=refused(lambda:rules['geometry'](whole,'prestart',None,*available),'wrong image or borrowed compute')
    scarce=geometry(whole,whole['required_home']-1,available[1])
    bad['underfunded_disk']=not scarce['fits'] and scarce['home_margin']<0
    scarce=geometry(whole,available[0],whole['required_ram']-1)
    bad['underfunded_ram']=not scarce['fits'] and scarce['ram_margin']<0
    low=deepcopy(whole)
    low[previous_account+'_accounting']['additional_home']-=1
    bad['underpaid_predecessor']=refused(lambda:peer['checked_reserve'](low,True),'previous 169 image and controls')
    combined=whole['fifth162_simultaneous_runways']
    fifth = whole['fifth_162_accounting']
    third = whole.get('fifth_162_third_accounting')
    if third and third['charged']:
        need(fifth['charged'] and fifth['phase'] == 'terminal', 'overlapping fifth 162 bookings')
        fifth = third
    need(fifth['charged'] and combined['epoch169']==4*G
         and combined['epoch162']==(0 if fifth['phase']=='terminal' else fifth['remaining_output'])
         and combined['total']==sum(combined[k] for k in ('epoch143','epoch162','epoch169','epoch170')),
         'missing simultaneous fifth 162 runway')
    # Use the verified previous closure for the actual positive read. Alter only the copied inputs.
    fleet=read(head)
    reader={'bound':read,'idle':lambda unit: None}
    custody=peer['custody'](reader,fleet)
    need(custody==lane['previous'] and custody['terminal']==contract.previous,'different source custody in shared roster')
    missing=dict(reader,bound=lambda ref: dict(read(ref),grant=dict(path='fixture-foreign',sha256='0'*64))
                 if ref==contract.previous else read(ref))
    bad['missing_grant']=refused(lambda:peer['custody'](missing,fleet),'retained 169 inode')
    stale=dict(reader,bound=lambda ref: dict(read(ref),image=[0,0,0]) if ref==contract.previous else read(ref))
    bad['wrong_output']=refused(lambda:peer['custody'](stale,fleet),'retained 169 inode')
    history=dict(fleet)
    history[contract.old['field']]=dict(fleet[contract.old['field']],producer_invocation_id='9'*32)
    bad['wrong_invocation']=refused(lambda:peer['custody'](reader,history),'retained 169 inode')
    duplicate=dict(fleet,actual_active_private_diagnostics=fleet['actual_active_private_diagnostics']+[fleet[contract.old['field']]])
    bad['overlap']=refused(lambda:peer['prior_fleet'](reader,duplicate),'foreign live 169')
    held=deepcopy(whole)
    if measured_startup:
        held.update(available_home=available[0]+128*G, home_margin=128*G, available_ram=whole["required_ram"]+G,
                    ram_margin=G, fits=True)
        available=(held["available_home"],held["available_ram"])
        funded=rules["geometry"](held,"prestart",None,*available,proposal=True)
    else:
        funded=start
    alleged=held[account+'_accounting']
    alleged.update(phase='held',enrollment={'in_memory_fixture':True},writer_enrolled=True,observed_floor=funded['guard_floor'],
                   owner=dict(phase='held',invocation_id='1'*32,release=None))
    matching=rules['geometry'](held,'postguard','1'*32,*available)
    need(matching['guard_floor']==funded['guard_floor'] and matching['fits']==funded['fits'],'paid held geometry diverged from prestart')
    if measured_startup:
        bad["startup_charge_once"] = funded["fits"] and funded["startup_allowance"]>0 and matching["startup_allowance"]==0
    bad['foreign_held']=refused(lambda:rules['geometry'](held,'postguard','2'*32,*available),'different 169 held gate')
    need(all(bad.values()) and joint['report169'](whole,read)['phase']=='terminal','incomplete refusal set or unexpected current owner')
    return start,bad


def run(contract,current,rev):
    import checkpoint169_turnover as deploy
    need(not os.path.samefile('/proc/self/ns/mnt','/proc/1/ns/mnt'),'use unshare --mount --propagation private')
    pv,pdir,prior,wv,owner,active,ready=current
    need(KEY+'_interface' not in ready,'already registered')
    subprocess.run(['/usr/bin/mount','-t','tmpfs','-o','size=96M,noswap,mode=0700','tmpfs','/tmp'],check=True)
    scratch=Path('/tmp')
    for family in (shared.price.PRICE_ROOT,shared.price.WRITER_ROOT):
        overlay(scratch,family)
    sealed=deploy.stage('price',contract,current,rev,scratch)
    accepted=deploy.stage('writer',contract,current,rev,scratch)
    price=Path(sealed['path']).parent
    directory=Path(accepted['path']).parent
    common=runpy.run_path(str(price/'capacity.py'))
    whole=common['complete_roster'](False,**{KEY:True})
    lane=whole[ACCOUNT+'_accounting']
    older=whole['successor_169_accounting']
    head=whole['fleet']
    need(whole['package']==sealed and whole['writer']==owner and head==deploy.latest_fleet()
         and lane['charged'] and lane['owner'] is None and not lane['writer_enrolled'] and lane['phase']=='precharged'
         and lane['additional_home']==(4<<30)+(64<<20) and lane['additional_ram']==lane['additional_cpu']==0
         and older['phase']=='terminal' and older['owner']['invocation_id']==ROUTE.previous_iid
         and older['owner']['lease']==contract.info['previous_lease'] and older['additional_home']==(4<<30)+(64<<20)
         and whole['private_verification167'] and 'scanner' in whole['private_verification167']
         and 'publication168_allocation' in whole and whole['adjacent_hourly170_accounting']['scope']==ready['adjacent_hourly170_interface']
         and whole['next_hourly170_accounting']['scope']==ready['next_hourly170_interface']
         and 'third_hourly_143_accounting' in whole and whole['original_172_accounting']['retained_home_cap']==288<<30,
         'private fixture lost a current owner, custody or original loan')
    rules=runpy.run_path(str(price/(KEY+'_price.py')))
    joint=runpy.run_path(str(price/'fifth162_runways.py'))
    peer=runpy.run_path(str(price/(KEY+'_peer.py')))
    proposed,negative=cases(whole,lane,rules,joint,peer,contract,head)
    handoff=deploy.proposal(directory,wv+1,owner,head,accepted,contract)
    reg_active=handoff['protected_private_assignments']
    # Verify every native live private actor in the signed head survives the handoff.
    closed=handoff['terminal_private_invocations']
    for binding in ('fifth_162_accounting','third_hourly_143_accounting','adjacent_hourly170_accounting'):
        booking=whole[binding]
        native=booking.get('owner') if binding!='adjacent_hourly170_accounting' else booking['actor']
        if native is None:
            continue
        raw=native['unit']
        unit=raw['Id'] if isinstance(raw,dict) else raw
        iid=native.get('invocation_id') or native.get('invocation') or native.get('iid')
        need(iid and (closed.get(unit)==iid if native['phase'] in ('terminal','drained') else
                      reg_active.get(unit,{}).get('iid')==iid),'price and writer disagree about '+binding)
    for row in read(head)['actual_active_private_diagnostics']:
        unit=row['unit']
        name=unit['Id'] if isinstance(unit,dict) else unit
        retained=reg_active.get(name)
        if row.get('epoch') in (143,162,169,170) and row.get('producer_invocation_id'):
            need(retained and retained['iid']==row['producer_invocation_id'],'handoff omitted '+name)
    from fixture_writer_cutover import exercise
    proposal_ref=save(scratch/'CHECKPOINT169_HANDOFF.json',handoff)
    cycle=exercise(ROUTE.base,proposal_ref,active['new'],Path(active['new']['program']).parent,directory,shared.LOCK,head)
    proof=dict(complete_cutover=cycle,revision=rev,interface=contract.interface,previous=contract.previous,previous_iid=ROUTE.previous_iid,
               price_parent=prior,writer_parent=owner,writer_package=ready['package'],price_members=deploy.sealed_values(sealed),
               writer_members=deploy.sealed_values(accepted),handoff=handoff,fleet=head,checks=negative,price=proposed,
               predecessor=older,checkpoint=lane,simultaneous_runways=whole['fifth162_simultaneous_runways'],
               private_mounts=True,production_started=False)
    receipt=save(ROUTE.base/f'CHECKPOINT169_REGISTRATION_QA_{time.time_ns()}.json',proof)
    deploy.check_proof(receipt,contract,rev)
    return dict(qualification=receipt,price_version=pv+1,writer_version=wv+1,price_parent=prior,writer_parent=owner,
                fleet=head,**{k:proposed[k] for k in ('fits','home_margin','ram_margin')})
