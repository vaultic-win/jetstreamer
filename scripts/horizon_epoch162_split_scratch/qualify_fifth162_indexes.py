"""Qualify this sealed gate under its actual replay UID and distinguish both held predecessor images."""
import fcntl
import os
from pathlib import Path
import runpy
import sys
import time
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'horizon_epoch169_hourly_retry')]
import fifth162_third_operator as op
import qualify_held169_indexes as fixture
from checkpoint169_registration import frozen,need,read,shared
from following_prepare import git,save

UNIT='horizon-162-fifth-third-held-index-fixture.service'


def qualify():
    _,directory,package,_,writer,_,_=shared.current()
    model=runpy.run_path(str(directory/'capacity.py'))['whole_roster']()
    loan=model['base_169']['native']['fourth162_effective_cap']
    protected=model['base_169']['native']['observed_actors']
    prior=model['fifth_162_retry_accounting']
    need(model['package']==package and model['writer']==writer and loan['selected'] and loan['producer_max']==54<<30
         and loan['guard_max']==1<<30 and all(row['epoch']!=162 for row in protected) and not loan['resource_credit_bytes']
         and not model['resource_credit_bytes'] and model['private_verification167'] and model['publication168_allocation']
         and model['original_172_accounting']['retained_home_cap']==288<<30 and model['third_hourly_143_accounting']
         and model['adjacent_hourly170_accounting']['scope'] and model['third143_exit_recorder']['memory']==48<<20
         and prior['phase']=='terminal' and prior['owner']['invocation_id']==op.incident.IID and prior['additional_home']==(3<<30)+(64<<20)
         and model['closed_fifth_162_accounting']['owner']['invocation_id']==op.prior.OLD_IID,
         'different available 162 loan or incomplete native roster')
    peer=runpy.run_path(str(directory/'fifth162_runways.py'))['report169'](model,read)
    need(peer['phase']=='worker' and peer['invocation_id']=='46762b8bc63547f480b93ce7a436ad17' and peer['grant']
         and model['checkpoint_169_73265924_third_accounting']['charged'],'different registered 169 replay')
    l=SimpleNamespace(**runpy.run_path(str(op.PKG/'layout.py')))
    for unit in (UNIT,l.UNIT,l.TIMER,l.TIMER.replace('.timer','.service')):
        state=l.manager(unit)
        need(state['ActiveState'] in ('inactive','failed') and not state['Job'] and not state.get('ControlGroup'),'occupied 162 fixture')
    need(all(not os.path.lexists(p) for p in (l.DATA,l.RUN,l.ALLOW.parent)),'production path present')
    st=os.statvfs(op.NEW)
    floor=max(model['required_home'],*model['observed_sibling_guard_floors'],*(v for k,v in model.items() if k.endswith('_joint_guard_requirement')))
    disk=min(model['home_margin'],st.f_bavail*st.f_frsize-floor)-fixture.HOME_BUDGET
    ram=min(model['ram_margin'],model['available_ram']-model['required_ram'])+loan['producer_max']-fixture.CAP-(64<<20)
    need(min(disk,ram)>=0 and l.profile(36)['producer_cpu_micros']==2000000,'held-index fixture lacks its fresh whole-roster fit')
    stage=op.NEW/f'held-index-fixture-{time.time_ns()}'
    stage.mkdir(mode=0o700)
    claim=save(stage/'BOOKING.json',dict(whole=model,package=package,writer=writer,peer169=peer,
              idle_162_loan=loan,unit=UNIT,cpu_micros=500000,ram=fixture.CAP,home_budget=fixture.HOME_BUDGET,
              home_margin=disk,ram_margin=ram,auxiliary_170_exit_ram=64<<20))
    evidence,guard,plan,pid1=fixture.observe_fixture(l,stage,UNIT,Path(__file__).resolve(),op.PKG/'held162_outcome.py')
    seed=frozen(stage/'SEED.json')
    case,=read(seed)['cases']
    need(case['exit']==0 and case['producer_uid']==1001 and case['producer_gid']==1003 and case['projections']==3
         and len(evidence['indexes'])==3 and all(not os.path.lexists(p) for p in (l.DATA,l.RUN,l.ALLOW.parent)),'fixture scope escaped')
    return save(op.NEW/'HELD_INDEX_ACCESS.json',dict(interface=frozen(op.INTERFACE_FILE),native=op.GUARD_PROOF,booking=claim,
        helper=frozen(op.PKG/'held162_outcome.py'),seed=seed,actual=evidence,guard=guard,guard_plan=plan,pid1=pid1,
        fixture_unit=UNIT,production_unit=l.UNIT,production_started=False))


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='inside':
        fixture.inside(Path(sys.argv[2]),package=op.PKG,unit=UNIT)
    else:
        need(len(sys.argv)==1 and os.geteuid()==0 and __debug__,'use the private qualification controller')
        revision=git(HERE.parents[1],'rev-parse','HEAD').decode().strip()
        git(HERE.parents[1],'merge-base','--is-ancestor',revision,'origin/account-updates')
        for p in (Path(__file__).resolve(),Path(fixture.__file__).resolve()):
            need(git(HERE.parents[1],'show',revision+':'+str(p.relative_to(HERE.parents[1])))==p.read_bytes(),'unpublished held fixture')
        with shared.LOCK.open('rb') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            print(qualify(),flush=True)
