"""Bind the next epoch 170 receiver to the three retained no-permit exits."""
import argparse
from copy import copy
import fcntl
import json
import os
from pathlib import Path
import runpy
import sys
from types import ModuleType

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import third_retry73794079_receiver as previous
from closed_successor import persist
from following_prepare import git, need, read, reference, save, seal

retry, once = previous.retry, previous.once
ROOT = previous.ROOT
CONTROL = ROOT / 'retry-v4'
DEST = CONTROL / 'observer-modules-physical-v1'
IID = '92a13b2efe234c6b921b10b9d5e62198'
DRAIN = dict(path=str(previous.CONTROL / f'ROOT_UNARMED_DRAIN_{IID}.json'),
             sha256='22ea422449ec09738eae69be21e4fccd6437bf8722b72f0ad0bc440d06462008')
HEAD = dict(path=str(retry.registration.ROOT / 'root041808-live166167170-20261130-v1/ROOT_COMPLETE_OPERATIONAL_FLEET.json'),
            sha256='083b9d8e16f59d393a832c17addbba33bfa2f7aa2d6580c5712f8182740910cb')
PRIOR_QA = dict(path=str(previous.CONTROL / 'OBSERVER_QA.json'),
                sha256='ff1a31832c9353507a6ebe6930dbbc55190da4643109c7e9ee809cd3319d37e8')
FOURTH = 'fourth73794079'
READY = retry.registration.PREFIX + '_fourth_interface'
FAILURE_KEY = retry.registration.PREFIX + '_fourth_drain'


def scope():
    return reference(CONTROL / 'RETRY_WRITER_INTERFACE.json')


def members(scope_pin):
    need(scope_pin == scope(), 'different fourth interface')
    parent = read(PRIOR_QA)
    need(parent['interface'] == previous.SCOPE and parent['drain'] == previous.DRAIN
         and parent['package'] == reference(previous.DEST / 'deployment-seal-receipt.json'),
         'different third receiver qualification')
    original = retry.registration.read_package(previous.DEST, parent['package']['sha256'])
    need(original == previous.members(), 'unexpected third receiver')
    third = previous.THIRD
    contract = original[third + '_contract.py'][0].decode()
    contract = once(contract, 'import '+previous.SECOND+'_contract as original', 'import '+third+'_contract as original')
    contract = once(contract, 'CONTROL = ROOT / "retry-v3"', 'CONTROL = ROOT / "retry-v4"')
    contract = once(contract, 'FAILURE_IID = "'+previous.IID+'"', 'FAILURE_IID = "'+IID+'"')
    contract = once(contract, 'FAILURE = '+repr(previous.DRAIN), 'FAILURE = '+repr(DRAIN))
    contract = once(contract, 'INTERFACE = '+repr(previous.SCOPE), 'INTERFACE = '+repr(scope_pin))
    contract = once(contract, repr(previous.READY), repr(READY))
    contract = once(contract, '"horizon-170-prepermit-native-drain-v1"', '"horizon-170-unarmed-native-drain-v1"')
    contract = once(contract, 'drain["timer_stopped_after_exit"]', '''drain["guard_never_armed"] and drain["scope"] == original.INTERFACE
         and drain["prior_drain"] == original.FAILURE and drain["native_terminal"] == terminal
         and checked(drain["start"])["interface"] == original.INTERFACE''')
    contract = once(contract, 'producer-attempt3.log', 'producer-attempt4.log')
    native = original[third + '_native.py'][0].decode()
    native = once(native, 'from '+third+'_contract import', 'from '+FOURTH+'_contract import')
    native = once(native, 'iid not in (FAILURE_IID, ', 'iid not in (FAILURE_IID, '+repr(previous.IID)+', ')
    native = once(native,'and plan["minimum_free_bytes"] >= 8958105897878',
                  'and plan["minimum_free_bytes"] > 0')
    native = once(native,'and funding["runway"]["drawdown_allowance"] == 20_011_974_656',
                  'and physical_funding(funding, plan["minimum_free_bytes"])')
    anchor = 'def release(scope, actor_ref, actor, closed_ref):'
    native = once(native,anchor,'''def physical_funding(funding, floor):
    physical = funding["physical_disk"]
    census = physical["inventory"]
    fleet = checked(funding["fleet"])
    inventory = checked(census["inventory"])
    entries = inventory["entries"]
    ready = [v["archive_length"] for v in entries if v["state"] == "ready-pair"]
    if not ready or min(ready) <= 0:
        return False
    reserve = (2 * sum(ready) + len(ready) - 1) // len(ready)
    candidate = physical["candidate"]
    auxiliaries = sum(physical["auxiliaries"].values())
    lanes = physical["active"]
    live = max([reserve] + [row["minimum_free"] for row in lanes])
    lifetime = reserve + candidate + auxiliaries + sum(row["remaining_cap"] for row in lanes)
    overlap = live + candidate + auxiliaries + sum(row["overlap_growth"] for row in lanes)
    return (funding["disk_policy"] == "live-guard-overlap-and-century-reserve-v1"
            and census["inventory"] == fleet["authenticated_inventory"]
            and inventory["schema"] == "jetstreamer-horizon-r2-inventory-v1"
            and [row["epoch"] for row in entries] == list(range(101,201))
            and census["published"] == inventory["ready_pairs"] == len(ready) and census["total"] == sum(ready)
            and floor == reserve == census["minimum"] == physical["guard_floor"]
            and floor == funding["selected_guard_floor"] == funding["minimum_guard_floor"]
            and candidate == 8 << 30 and physical["maximum_scratch_per_lane"] == 1_000_000_000_000
            and live == physical["live_floor"] and max(lifetime,overlap) == physical["required"]
            and physical["available"] - physical["required"] == physical["margin"] == funding["home_margin"]
            and physical["margin"] >= 0 and funding["runway"]["drawdown_allowance"] == 0)


'''+anchor)
    status = original[third + '_status.py'][0].decode()
    status = once(status, 'import '+previous.SECOND+'_status as history', 'import '+third+'_status as history')
    status = once(status, 'import '+third+'_contract as contract', 'import '+FOURTH+'_contract as contract')
    status = once(status, 'import '+third+'_native as gap', 'import '+FOURTH+'_native as gap')
    status = once(status, 'second_no_permit_terminal', 'third_no_permit_terminal')
    status = once(status, '    history.contract.require_failed(fleet[history.FAILED_FIELD])',
                  '''    history.history.contract.require_failed(fleet[history.history.FAILED_FIELD])
    history.contract.require_failed(fleet[history.FAILED_FIELD])''')
    status = once(status, repr(previous.FAILURE_KEY), repr(FAILURE_KEY))
    return {f'{FOURTH}_{part}.py':(source.encode(), 0o444)
            for part, source in (('contract', contract), ('native', native), ('status', status))}


def check(scope_pin, files):
    entry = retry.registration.ROOT / 'epoch169-from-73286733-20261129-v1/input-operator-v1/stage.py'
    need(reference(entry)['sha256'] == '33802a8957c544b1903aed2dbef670cd576b5202013d0fad1d6c661966f51d00',
         'different current receiver selection')
    api = runpy.run_path(str(entry))
    (_, _), (_, owner_path) = api['current']()
    owner = api['ref'](owner_path)
    ready = read(read(owner)['ready'])
    directory = Path(read(owner)['new']['program']).parent
    need(ready[previous.READY] == previous.SCOPE and ready[previous.FAILURE_KEY] == previous.DRAIN
         and ready['package'] == api['package'](directory), 'current writer lost the third replay')
    runpy.run_path(str(directory/'status_cycle.py'))
    prior = sys.modules[previous.THIRD+'_status']
    need(Path(prior.__file__) == directory/(previous.THIRD+'_status.py') and prior.INTERFACE == previous.SCOPE,
         'foreign third receiver')
    for name,(raw,_) in files.items():
        module = ModuleType(Path(name).stem)
        module.__file__ = str(DEST/name)
        sys.modules[module.__name__] = module
        exec(compile(raw, module.__file__, 'exec'), module.__dict__)
    route = sys.modules[FOURTH+'_status']
    fleet = read(HEAD)
    old = fleet[route.FIELD]
    middle = fleet[prior.FAILED_FIELD]
    first = fleet[prior.history.FAILED_FIELD]
    current = route.interface()
    need(route.INTERFACE == scope_pin and current['unreleased_failed_attempt'] == DRAIN
         and current['previous_interface_for_retry'] == previous.SCOPE
         and route.contract.require_failed(old) == old and prior.contract.require_failed(middle) == middle
         and prior.history.contract.require_failed(first) == first
         and route.retained_population(fleet, read(fleet['sole_next_observer'])) == old
         and not any(os.path.lexists(current[k]) for k in ('actor_path','release_path','enrollment_path','barrier','plan_path')),
         'fourth receiver lost a native predecessor or already has startup authority')
    view = copy(fleet)
    view['epochs'] = [dict(v) for v in fleet['epochs']]
    route.install(view, old, middle)
    need(view[route.FIELD] == old and view[prior.FAILED_FIELD] == middle and view[prior.history.FAILED_FIELD] == first
         and route.legacy_fleet(view) == view, 'fourth receiver changed historical owners')
    for substitute in (middle, first, dict(old, phase='worker'), dict(old, native_terminal=middle['native_terminal'])):
        try:
            route.contract.require_failed(substitute)
        except ValueError:
            continue
        raise ValueError('fourth receiver accepted a different native exit')
    observed=read(dict(path=str(CONTROL/'PHYSICAL_ADMISSION_CHECK_1796014091289831737.json'),
        sha256='a5ab18f88ac6eda275c9f860d2deca1d4f9666fe21266ac19447cb44ec213d11'))
    d=observed['physical']
    price=dict(disk_policy='live-guard-overlap-and-century-reserve-v1',physical_disk=d,fleet=observed['fleet'],
               home_margin=d['margin'],selected_guard_floor=d['guard_floor'],minimum_guard_floor=d['guard_floor'],
               runway=dict(drawdown_allowance=0))
    valid=dict(price,physical_disk=dict(d,available=d['required'],margin=0),home_margin=0)
    need(not route.gap.physical_funding(price,d['guard_floor'])
         and route.gap.physical_funding(valid,d['guard_floor'])
         and not route.gap.physical_funding(valid,d['live_floor']), 'physical guard substitution was accepted')
    return dict(interface=scope_pin, prior=previous.SCOPE, drain=DRAIN, fleet=HEAD,
                verifies_physical_guard_and_overlap=True,
                previous_invocations=[x['actor']['producer_invocation_id'] for x in (first,middle,old)],
                receiver_files=list(files), producer_started=False)


def run(scope_sha, install):
    pin = scope()
    need(pin['sha256'] == scope_sha, 'scope digest changed')
    files = members(pin)
    result = check(pin, files)
    if not install:
        return result
    repo = HERE.parents[1]
    path = Path(__file__).resolve().relative_to(repo)
    rev = git(repo, 'log','-1','--format=%H','HEAD','--',str(path)).decode().strip()
    git(repo,'merge-base','--is-ancestor',rev,'origin/account-updates')
    need(git(repo,'show',rev+':'+str(path)) == (repo/path).read_bytes(), 'unpublished fourth receiver')
    with Path('/run/horizon-epoch171-to136-g1.operation.lock').open('rb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        need(scope() == pin and members(pin) == files, 'fourth receiver bindings changed before sealing')
        stage = CONTROL/'observer-physical-source-v1'
        stage.mkdir(mode=0o700, exist_ok=True)
        for name,(raw,_) in files.items():
            persist(stage/name,raw)
        package = seal(DEST,{name:(stage/name, mode) for name,(_,mode) in files.items()},CONTROL/'OBSERVER_PHYSICAL_PLAN.json')
        need(retry.registration.read_package(DEST,package['sha256']) == files, 'sealed fourth receiver mismatch')
        return save(CONTROL/'OBSERVER_PHYSICAL_QA.json',dict(result,revision=rev,package=package))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('check','seal'))
    cli.add_argument('scope_sha')
    args = cli.parse_args()
    print(json.dumps(run(args.scope_sha, args.action == 'seal'),indent=2))
