"""Derive and qualify the third 73,794,079 receiver from the installed second receiver."""
import argparse
import copy
import json
import os
from pathlib import Path
import runpy
import sys
from types import ModuleType

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import control_live169_retry170 as retry
from following_prepare import git, need, read, reference, save, seal

ROOT = retry.registration.ROUTE
PREVIOUS = ROOT/'retry-v2'
CONTROL = ROOT/'retry-v3'
IID = 'c21acb2db86e4448879c4dc574a9fd7f'
DRAIN = dict(path=str(PREVIOUS/f'ROOT_UNRELEASED_DRAIN_{IID}.json'),
             sha256='cf218eb1d57520135b1dcb2c397dd0e12d1458a51276242d547b7765ebec685c')
SCOPE = dict(path=str(CONTROL/'RETRY_WRITER_INTERFACE.json'),
             sha256='41985374ca9e1d919f8790bf956651e2690567729ea85c6f9ec29d990e40f896')
SECOND = 'retry73794079'
THIRD = 'third73794079'
READY = 'hourly170_from_73794079_third_interface'
FAILURE_KEY = 'hourly170_from_73794079_third_drain'
ACCEPTED = dict(path=str(retry.registration.ROOT/'root014808-live166167170-20261130-v1'/'ROOT_COMPLETE_OPERATIONAL_FLEET.json'),
                sha256='23462acce1003e1b496e405d61a5ac4a3b753075368e8864410597cbebd9833c')
DEST = CONTROL/'observer-modules'
once = retry.registration.once


def members():
    prior = retry.registration.read_package(PREVIOUS/'observer-modules',retry.RECEIVER['sha256'])
    expected = {SECOND+'_'+part+'.py' for part in ('contract','native','status')}
    need(set(prior) == expected and all(mode == 0o444 for _,mode in prior.values()), 'wrong second receiver members')
    contract = prior[SECOND+'_contract.py'][0].decode()
    contract = once(contract,'import hourly170_from_73794079_contract as original','import '+SECOND+'_contract as original')
    contract = once(contract,'CONTROL = ROOT / "retry-v2"','CONTROL = ROOT / "retry-v3"')
    contract = once(contract,retry.registration.IID,IID)
    begin,end = contract.index('FAILURE = '),contract.index('\nINTERFACE = ')
    contract = contract[:begin]+'FAILURE = '+repr(DRAIN)+contract[end:]
    begin,end = contract.index('INTERFACE = '),contract.index('\nREADY_KEY = ')
    contract = contract[:begin]+'INTERFACE = '+repr(SCOPE)+contract[end:]
    contract = once(contract,'READY_KEY = "hourly170_from_73794079_retry_interface"','READY_KEY = '+repr(READY))
    contract = once(contract,'producer-attempt2.log','producer-attempt3.log')
    native = prior[SECOND+'_native.py'][0].decode()
    native = once(native,'from '+SECOND+'_contract import','from '+THIRD+'_contract import')
    native = once(native,'iid != FAILURE_IID','iid not in (FAILURE_IID, '+repr(retry.registration.IID)+')')
    status = prior[SECOND+'_status.py'][0].decode()
    status = once(status,'import '+SECOND+'_contract as contract','import '+THIRD+'_contract as contract')
    status = once(status,'import '+SECOND+'_native as gap','import '+THIRD+'_native as gap')
    status = once(status,'import hourly170_from_73794079_status as history','import '+SECOND+'_status as history')
    status = once(status,'retained_private170_from_73794079_no_permit_terminal',
                  'retained_private170_from_73794079_second_no_permit_terminal')
    status = once(status,'    contract.original.stopped_owner(fleet)',
                  '    history.contract.require_failed(fleet[history.FAILED_FIELD])\n    contract.original.stopped_owner(fleet)')
    status = once(status,'history.install(fleet, contract.require_failed(row))',
                  'history.install(fleet, contract.require_failed(row), predecessor)')
    status = once(status,'ready["hourly170_from_73794079_interface"]','ready[history.contract.READY_KEY]')
    status = once(status,'ready["hourly170_from_73794079_retry_drain"]','ready['+repr(FAILURE_KEY)+']')
    return {THIRD+'_'+part+'.py':(value.encode(),0o444) for part,value in
            (('contract',contract),('native',native),('status',status))}


def check(files):
    writer_dir = retry.PARENTS.writer(1)
    owner = read(dict(path=str(retry.registration.WRITER/'FAILED166_CADENCE_V107_ACTIVE.json'),
                      sha256='69e224f3e32c022fcad1daf5c6bc3e1dd86066d4e4c021885f1e2311a784ddda'))
    parent = retry.registration.read_package(writer_dir,read(owner['ready'])['package']['sha256'])
    expected = retry.registration.read_package(PREVIOUS/'observer-modules',retry.RECEIVER['sha256'])
    need(all(parent[name] == contents for name,contents in expected.items()),'writer and price disagree on the second receiver')
    runpy.run_path(str(writer_dir/'status_cycle.py'))
    import retry73794079_status as second
    need(Path(second.__file__) == writer_dir/(SECOND+'_status.py') and second.INTERFACE == retry.SCOPE,
         'fixture has a different previous receiver')
    for name,(raw,_) in files.items():
        module = ModuleType(Path(name).stem)
        module.__file__ = str(DEST/name)
        sys.modules[module.__name__] = module
        exec(compile(raw,module.__file__,'exec'),module.__dict__)
    route = sys.modules[THIRD+'_status']
    fleet = read(ACCEPTED)
    row, oldest = fleet[route.FIELD],fleet[second.FAILED_FIELD]
    scope = route.interface()
    need(route.INTERFACE == SCOPE and scope['previous_interface_for_retry'] == second.INTERFACE
         and scope['unreleased_failed_attempt'] == route.contract.FAILURE == DRAIN
         and route.contract.require_failed(row) == row and second.contract.require_failed(oldest) == oldest
         and route.retained_population(fleet,read(fleet['sole_next_observer'])) == row
         and not any(os.path.lexists(scope[key]) for key in ('actor_path','release_path','enrollment_path','barrier','plan_path')),
         'third receiver does not preserve both exact terminals before admission')
    copy_fleet = copy.copy(fleet)
    copy_fleet['epochs'] = [dict(entry) for entry in fleet['epochs']]
    route.install(copy_fleet,row,oldest)
    need(copy_fleet[route.FIELD] == row and copy_fleet[second.FAILED_FIELD] == oldest
         and route.legacy_fleet(copy_fleet) == copy_fleet,'old terminal or owner changed during projection')
    for changed in (dict(row,actor_ref=oldest['actor_ref']),dict(row,phase='worker'),dict(row,native_terminal=oldest['native_terminal'])):
        try:
            route.contract.require_failed(changed)
        except ValueError:
            continue
        raise ValueError('third receiver accepted a foreign predecessor')
    return dict(interface=SCOPE,prior=retry.SCOPE,drain=DRAIN,prior_fleet=ACCEPTED,
                previous_invocations=[oldest['actor']['producer_invocation_id'],row['actor']['producer_invocation_id']],
                receiver_files=list(files),producer_started=False)


def prepare(install):
    repo = HERE.parents[1]
    files = members()
    evidence = check(files)
    if not install:
        return evidence
    import fcntl
    api = runpy.run_path(str(retry.registration.ROOT/'epoch169-from-73286733-20261129-v1/input-operator-v1/stage.py'))
    revision = git(repo,'log','-1','--format=%H','HEAD','--',str(Path(__file__).relative_to(repo))).decode().strip()
    git(repo,'merge-base','--is-ancestor',revision,'origin/account-updates')
    need(git(repo,'show',revision+':'+str(Path(__file__).relative_to(repo))) == Path(__file__).read_bytes(),'unpublished receiver')
    with api['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        stage = CONTROL/'observer-source'
        stage.mkdir(mode=0o700,exist_ok=True)
        from closed_successor import persist
        for name,(raw,_) in files.items():
            persist(stage/name,raw)
        pin = seal(DEST,[(name,stage/name,mode) for name,(_,mode) in files.items()],CONTROL/'OBSERVER_PLAN.json')
        need(retry.registration.read_package(DEST,pin['sha256']) == files,'sealed receiver mismatch')
        return save(CONTROL/'OBSERVER_QA.json',dict(evidence,revision=revision,package=pin))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('check','seal'))
    print(json.dumps(prepare(parser.parse_args().action == 'seal'),indent=2))
