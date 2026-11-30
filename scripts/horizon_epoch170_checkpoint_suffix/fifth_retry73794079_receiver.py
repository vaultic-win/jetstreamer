"""Qualify the fifth checkpoint receiver using the separately deployed epoch 170 guard."""
import argparse
from copy import deepcopy
import fcntl
import json
import os
from pathlib import Path
import runpy
import sys
from types import ModuleType

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fourth_retry73794079_packages as prior
from closed_successor import persist
from following_prepare import git, need, read, reference, save, seal
from physical170_guard_turnover import CLOSE, CONTROL, IID, OWNER, PREVIOUS, qualified_guard

previous, once, reg = prior.fourth, prior.once, prior.reg
DEST = CONTROL/'observer-modules-physical-v1'
PREFIX = 'fifth73794079'
READY = reg.PREFIX+'_fifth_interface'
FAILURE_KEY = reg.PREFIX+'_fifth_drain'
GUARD_PACKAGE = 'a87cd1d926207aeaeaa54641263f67f263d4abec28657ed0faa06b0e0ddff69e'
ENTRY = prior.shared.ENTRY
LOCK = Path('/run/horizon-epoch171-to136-g1.operation.lock')


def root_ref(path):
    info=path.lstat()
    need(path.resolve(strict=True)==path and info.st_uid==0 and info.st_nlink==1 and not info.st_mode & 0o222,
         'unsafe receiver pin '+str(path))
    return reference(path)


def identity():
    scope=root_ref(CONTROL/'RETRY_WRITER_INTERFACE.json')
    previous_end=root_ref(CLOSE)
    end=read(previous_end)
    guard=qualified_guard()
    need(guard['guard_seal']['sha256']==GUARD_PACKAGE and end['owner']==OWNER and end['refused_plan']==PREVIOUS
         and end['scope']==prior.SCOPE and end['native_terminal']['INVOCATION_ID']==IID
         and read(scope)['unreleased_failed_attempt']==previous_end and all(read(scope)[k]==v for k,v in guard.items()),
         'different physical-guard successor')
    return scope, previous_end, guard


def members(scope):
    exact, drain, guard=identity()
    need(scope==exact, 'incorrect fifth interface')
    parent=read(prior.QA)
    need(parent['interface']==prior.SCOPE and parent['drain']==previous.DRAIN and parent['package']==reference(previous.DEST/'deployment-seal-receipt.json'),
         'different fourth receiver')
    source=reg.read_package(previous.DEST,parent['package']['sha256'])
    need(source==previous.members(prior.SCOPE),'unqualified receiver input')
    old=previous.FOURTH
    code=source[old+'_contract.py'][0].decode()
    for before,after in ((previous.previous.THIRD+'_contract as original',old+'_contract as original'),
         ('CONTROL = ROOT / "retry-v4"','CONTROL = ROOT / "retry-v5"'),(previous.IID,IID),
         (repr(previous.DRAIN),repr(drain)),(repr(prior.SCOPE),repr(scope)),(repr(previous.READY),repr(READY)),
         ('producer-attempt4.log','producer-attempt5.log')):
        # The prior IID also occurs in the pinned drain path. Replace only its declared constant.
        if before==previous.IID:
            before,after=f'FAILURE_IID = "{before}"',f'FAILURE_IID = "{after}"'
        code=once(code,before,after)
    original='    need(scope == expected and not os.path.lexists(prior["barrier"])'
    code=once(code,original,'    expected.update('+repr(guard)+')\n'+original)
    anchor='    return drain["owner"], actor, terminal'
    code=once(code,anchor,'    need(drain["refused_plan"] == '+repr(PREVIOUS)+
              ' and checked(drain["held_price"])["retained170_booking"] == drain["owner"] and drain["validation_exit"] == 1, "different fourth guard refusal")\n'+anchor)
    native=source[old+'_native.py'][0].decode()
    native=once(native,'from '+old+'_contract import','from '+PREFIX+'_contract import')
    native=once(native,'iid not in (FAILURE_IID, ','iid not in (FAILURE_IID, '+repr(previous.IID)+', ')
    point='and physical_funding(funding, plan["minimum_free_bytes"])'
    native=once(native,point,point+'\n         and checked(plan["archive_inventory"]) == checked(funding["physical_disk"]["inventory"]["inventory"])'
          +'\n         and plan["archive_inventory"]["sha256"] == funding["physical_disk"]["inventory"]["inventory"]["sha256"]')
    status=source[old+'_status.py'][0].decode()
    for before,after in ((previous.previous.THIRD+'_status as history',old+'_status as history'),
         (old+'_contract as contract',PREFIX+'_contract as contract'),(old+'_native as gap',PREFIX+'_native as gap'),
         ('third_no_permit_terminal','fourth_no_permit_terminal'),(repr(previous.FAILURE_KEY),repr(FAILURE_KEY))):
        status=once(status,before,after)
    point='    history.history.contract.require_failed(fleet[history.history.FAILED_FIELD])'
    status=once(status,point,'    history.history.history.contract.require_failed(fleet[history.history.history.FAILED_FIELD])\n'+point)
    return {PREFIX+'_'+name+'.py':(body.encode(),0o444) for name,body in (('contract',code),('native',native),('status',status))}


def check(scope,files):
    exact,drain,guard=identity()
    need(scope==exact and reference(ENTRY)['sha256']==prior.shared.ENTRY_SHA,'different roster selector')
    api=runpy.run_path(str(ENTRY))
    _,(_,active)=api['current']()
    owner=read(reference(active)); directory=Path(owner['new']['program']).parent
    need(read(owner['ready'])[previous.READY]==prior.SCOPE,'current writer lost fourth scope')
    runpy.run_path(str(directory/'status_cycle.py'))
    history=sys.modules[previous.FOURTH+'_status']
    need(Path(history.__file__)==directory/(previous.FOURTH+'_status.py') and history.INTERFACE==prior.SCOPE,'foreign previous receiver')
    for name,(raw,_) in files.items():
        module=ModuleType(Path(name).stem)
        module.__file__=str(DEST/name)
        sys.modules[module.__name__]=module
        exec(compile(raw,module.__file__,'exec'),module.__dict__)
    route=sys.modules[PREFIX+'_status']; head=read(drain)['fleet']; fleet=read(head)
    current=route.interface()
    need(current['previous_interface_for_retry']==prior.SCOPE and current['unreleased_failed_attempt']==drain
         and all(current[key]==value for key,value in guard.items())
         and not any(os.path.lexists(current[k]) for k in ('barrier','plan_path','release_path','actor_path','enrollment_path')),
         'different fifth scope or premature runtime authority')
    row=fleet[route.FIELD]; sha=fleet[history.FAILED_FIELD]; prior2=history.history; prior3=prior2.history
    all_rows = (row,sha,fleet[prior2.FAILED_FIELD],fleet[prior3.FAILED_FIELD])
    for receiver,expected in zip((route,history,prior2,prior3),all_rows,strict=True):
        need(receiver.contract.require_failed(expected)==expected,'lost a retained native exit')
    need(route.retained_population(fleet,read(fleet['sole_next_observer']))==row,'different prestart population')
    view=deepcopy(fleet)
    route.install(view,row,sha)
    need(view[route.FIELD]==row and view[history.FAILED_FIELD]==sha and route.legacy_fleet(view)==view,'changed historical rows')
    for foreign in (*all_rows[1:],dict(row,phase='worker')):
        try: route.contract.require_failed(foreign)
        except ValueError: continue
        raise ValueError('fifth scope accepted a foreign terminal')
    return dict(interface=scope,prior=prior.SCOPE,drain=drain,fleet=head,guard=guard,previous_invocations=
        [x['actor']['producer_invocation_id'] for x in reversed(all_rows)],verifies_physical_guard_and_overlap=True,
        receiver_files=list(files),producer_started=False)


def run(expected, install):
    scope,_,_=identity()
    need(scope['sha256']==expected, 'different expected fifth scope')
    files=members(scope); qa=check(scope,files)
    if not install: return qa
    path=Path(__file__).resolve(); repo=HERE.parents[1]
    rev=git(repo,'log','-1','--format=%H','HEAD','--',str(path.relative_to(repo))).decode().strip()
    git(repo,'merge-base','--is-ancestor',rev,'origin/account-updates')
    need(path.read_bytes()==git(repo,'show',rev+':'+str(path.relative_to(repo))), 'unpublished fifth receiver')
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        need(files==members(scope),'fifth receiver changed')
        stage=CONTROL/'observer-source-v1';stage.mkdir(mode=0o700,exist_ok=True)
        for name,(raw,_) in files.items(): persist(stage/name,raw)
        receipt=seal(DEST,{name:(stage/name,mode) for name,(_,mode) in files.items()},CONTROL/'OBSERVER_PLAN.json')
        need(reg.read_package(DEST,receipt['sha256'])==files,'different sealed receiver')
        return save(CONTROL/'OBSERVER_QA.json',dict(qa,revision=rev,package=receipt))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('check','seal'))
    cli.add_argument('scope_sha')
    args=cli.parse_args()
    os.umask(0o022)
    print(json.dumps(run(args.scope_sha,args.action=='seal'),indent=2),flush=True)

