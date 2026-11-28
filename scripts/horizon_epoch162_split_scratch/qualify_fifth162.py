"""Qualify the shared price and proposed single writer without changing either active family."""
from copy import deepcopy
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fifth162_turnover as deploy
from qualify_adjacent_hourly170 import overlay
from following_prepare import need, read, reference, save


def refused(fn):
    try:
        fn()
    except (KeyError,ValueError) as error:
        return str(error)
    raise ValueError('fixture accepted a foreign reservation')


def checks(whole, module, extra):
    phase='prestart'
    drawdown=module['MEASURED']
    def geometry(row, free, ram, **kwargs):
        return module['geometry'](row,phase,None,free,ram,drawdown,**kwargs)

    funds=whole['available_home'],whole['available_ram']
    candidate=geometry(whole,*funds,proposal=True)
    proof={}
    proof['unregistered_production']=refused(lambda:geometry(whole,*funds))
    row=deepcopy(whole)
    row['fourth_162_accounting']['additional_home']-=1
    proof['underpaid_predecessor']=refused(lambda:extra['complete'](row))
    row=deepcopy(whole)
    row['successor_169_accounting']['owner']['lease']=row['fourth_162_accounting']['owner']['lease']
    proof['wrong_169_grant']=refused(lambda:extra['report169'](row,read))
    low=geometry(whole,whole['available_home'],whole['required_ram']-1,proposal=True)
    proof['underfunded_ram']=not low['fits'] and low['ram_margin']<0
    low=geometry(whole,candidate['guard_floor']-1,whole['available_ram'],proposal=True)
    proof['underfunded_disk']=not low['fits'] and low['home_margin']<0
    # Exercise the normal held geometry on a synthetic owner while preserving the measured
    # underlying whole-fleet budget. Never persist a fake held actor or production enrollment.
    row=deepcopy(whole)
    iid='1'*32
    lane=row['fifth_162_accounting']
    lane.update(phase='held',owner=dict(invocation_id=iid,phase='held',release=None),observed_floor=candidate['guard_floor'],
                writer_enrolled=True,enrollment=dict(fixture=True))
    row['fifth162_simultaneous_runways']['minimum_floor']=candidate['guard_floor']
    row['fifth162_joint_guard_requirement']=max(row['fifth162_joint_guard_requirement'],
                                              candidate['guard_floor']+row['fifth162_simultaneous_runways']['total'])
    held=module['geometry'](row,'postguard',iid,*funds,drawdown)
    need(held['guard_floor']==candidate['guard_floor'] and held['fits']==candidate['fits'],
         'matching held floor did not retain the whole-fleet decision')
    proof['foreign_postguard']=refused(lambda:module['geometry'](row,'postguard','9'*32,*funds,drawdown))
    need(all(proof.values()),'missing negative geometry or custody case')
    return candidate,proof


def run(parent_pin,owner_pin,revision):
    need(not os.path.samefile('/proc/self/ns/mnt','/proc/1/ns/mnt'),'use a private mount namespace')
    need(os.geteuid()==0 and parent_pin and owner_pin,'supply exact parent price and writer owner')
    subprocess.run(['/usr/bin/mount','-t','tmpfs','-o','size=96M,noswap,mode=0700','tmpfs','/tmp'],check=True)
    with deploy.LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        pv,price_dir,prior,wv,owner,active,ready=deploy.current()
        need(prior['sha256']==parent_pin and owner['sha256']==owner_pin,'writer or price changed')
        for family in (deploy.price.PRICE_ROOT,deploy.price.WRITER_ROOT):
            overlay(Path('/tmp'),family)
        sealed=deploy.stage('price',prior,owner,revision)
        path=Path(sealed['path']).parent
        common=runpy.run_path(str(path/'capacity.py'))
        whole=common['complete_roster'](False,fifth162=True)
        lane=whole['fifth_162_accounting']
        rules=runpy.run_path(str(path/'fifth162_price.py'))
        joint=runpy.run_path(str(path/'fifth162_runways.py'))
        need(whole['package']==sealed and whole['writer']==owner and lane['prospective'] and lane['charged']
             and lane['additional_home']==(3<<30)+(64<<20) and not lane['writer_enrolled'] and not lane['owner']
             and whole['fourth_162_accounting']['phase']=='terminal' and whole['private_verification167']
             and 'scanner' in whole['private_verification167'] and 'publication168_allocation' in whole
             and whole['adjacent_hourly170_accounting']['scope']==ready['adjacent_hourly170_interface'],'incomplete current roster')
        current169=joint['report169'](whole,read)
        candidate,negative=checks(whole,rules,joint)
        writer_seal=deploy.stage('writer',prior,owner,revision)
        program=Path(writer_seal['path']).with_name('status_cycle.py')
        head=whole['fleet']
        handoff=json.loads(subprocess.check_output([sys.executable,'-IB',str(program),f'--check-v{wv+1}-handoff',
                                                   head['path'],head['sha256']],text=True,timeout=180))
        info,_=deploy.price.contract()
        directory=program.parent
        need(handoff['old_owner']==owner and handoff['package']==writer_seal and handoff['fleet']==head
             and handoff['fifth162_interface']==deploy.price.INTERFACE and handoff['fifth162_scope']==info['scope']
             and handoff['fifth162_provider']==info['provider'] and handoff['fifth162_reader']==reference(directory/'fifth162_status.py')
             and handoff['fifth162_reader']['sha256']==info['reader']['sha256']
             and handoff['fifth162_predecessor']==deploy.price.PREVIOUS
             and handoff['fourth162_interface']==ready['fourth162_interface']
             and handoff['adjacent_hourly170_interface']==ready['adjacent_hourly170_interface']
             and handoff['third_hourly143_contract']==ready['third_hourly143_contract']
             and handoff['successor169_interface']==ready['successor169_interface']
             and handoff['terminal_private_invocations'][deploy.price.run.UNIT.replace('fifth','fourth')]==deploy.price.run.OLD_IID
             and deploy.price.run.UNIT not in handoff['protected_private_assignments'],'incomplete writer handoff')
        if current169['phase']!='terminal':
            need(handoff['protected_private_assignments'][current169['unit']]['iid']==current169['invocation_id'],
                 'writer displaced the real active 169 worker')
        from fixture_writer_cutover import exercise
        proposed=save(deploy.BASE/f'FIFTH162_FIXTURE_HANDOFF_{time.time_ns()}.json',handoff)
        cycle=exercise(deploy.BASE,proposed,active['new'],Path(active['new']['program']).parent,directory,deploy.LOCK,head)
        proof=dict(complete_cutover=cycle,source_commit=revision,interface=deploy.price.INTERFACE,predecessor=deploy.price.PREVIOUS,
            price_parent=prior,writer_parent=owner,price_members=deploy.signature(sealed),writer_members=deploy.signature(writer_seal),
            native_peer_169=current169,writer_handoff=handoff,fleet=head,checks=negative,prospective_price=candidate,
            fourth_accounting=whole['fourth_162_accounting'],fifth_accounting=lane,epoch143=whole['third_hourly_143_accounting'],
            epoch167=whole['private_verification167'],epoch170=whole['adjacent_hourly170_accounting'],production_started=False)
        result=save(deploy.BASE/f'FIFTH162_FIXTURE_{time.time_ns()}.json',proof)
        confirmed=deploy.qualified(result,prior,owner,revision)
        acceptance_path=deploy.qualified_path(revision)
        if not acceptance_path.exists():
            save(acceptance_path,confirmed)
        receipt=deploy.frozen(acceptance_path)
        deploy.qualified(receipt,prior,owner,revision)
        return dict(receipt=receipt,fixture=result,fleet=head,handoff_version=wv+1,
                    home_margin=candidate['home_margin'],ram_margin=candidate['ram_margin'],fits=candidate['fits'])
