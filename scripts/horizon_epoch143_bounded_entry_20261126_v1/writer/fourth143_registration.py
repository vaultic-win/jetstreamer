"""Qualify and issue the sealed scheduler packages for the fourth private epoch 143 interval."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
REPO = SCRIPTS.parent
sys.path[:0] = [str(HERE), str(SCRIPTS / "horizon_epoch170_checkpoint_suffix")]
from following_prepare import git, need, read, reference, save, seal
from stage_adjacent_hourly170 import frozen, persist_members, recent
from stage_next_hourly170_cadence import read_package
from qualify_adjacent_hourly170 import overlay
from fourth143_operator import BASE, RT
import fourth143_price as price
import fourth143_writer as writer

PRICES = RT / "epoch162-first-hourly-completion-20261127-v2"
WRITERS = RT / "survivor172-cadence-20261122-v1"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
STATIC = dict(path=str(BASE / "FOURTH_STATIC.json"), sha256="f4ef5853ac1d1aa3206aa5eeed7040820b264945e85f184570b13f03193c1b8f")
STATIC_QA = dict(path=str(BASE / "static-qa-1795903736675227556/CHECKED.json"), sha256="7f4420c44483afb4e8a714ca24f8bb4e9f3c9c1e2a059be48050811a68ae9205")
P59 = dict(path=str(PRICES / "issued-price-v59/deployment-seal-receipt.json"), sha256=price.PRICE)
P60 = PRICES / "issued-price-v60"
V93 = WRITERS / "tools-cold168-retry5-failed166-v93-entry146"
MIB = 1 << 20
FIXTURE_RAM, TMPFS, HOME, CPU = 512*MIB, 96*MIB, 8*MIB, 500_000


def members(pin):
    directory = Path(pin['path']).parent
    files = read_package(directory, pin['sha256'])
    rows = read(pin)['members']
    need(len(files) == len(rows) and all(Path(n).name == n and frozen(directory/n)['sha256'] == hashlib.sha256(v).hexdigest()
         and stat.S_IMODE((directory/n).stat().st_mode) == mode for n,(v,mode) in files.items()),
         'unexpected sealed members or modes')
    return files


def signature(files):
    return {name:[hashlib.sha256(raw).hexdigest(), format(mode, 'o')] for name,(raw,mode) in files.items()}


def head():
    return reference(max(RT.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda p:p.stat().st_mtime_ns))


def parents():
    pv, path = recent(PRICES, r'issued-price-v([1-9][0-9]*)', True)
    wv, active_path = recent(WRITERS, r'FAILED166_CADENCE_V([1-9][0-9]*)_ACTIVE.json', False)
    owner = reference(active_path)
    active = read(owner)
    ready = read(active['ready'])
    program = Path(active['new']['program'])
    need(pv in (59,60) and wv in (91,92,93) and not active['producer_mutations']
         and program.parent == WRITERS / f'tools-cold168-retry5-failed166-v{wv}-entry146'
         and ready['package'] == frozen(program.with_name('deployment-seal-receipt.json')),
         'different shared price or active writer')
    # The existing reader checks the manager PID/invocation, running argv, start ticks and open cadence lock inode.
    prior = Path(P59['path']).parent
    members(P59)
    native = runpy.run_path(str(prior/'continuation_price.py'))['prior']
    actual = runpy.run_path(str(prior/'following_peers.py'))['current_writer'](native,ready['split169_provider'])
    need(actual==owner, 'recorded writer is not the current lock owner')
    return frozen(path/'deployment-seal-receipt.json'), owner, active, ready


def source():
    paths = [HERE / (n+'.py') for n in ('fourth143_price','fourth143_writer','fourth143_operator','fourth143_registration',
                                      'fourth143_fixture','qualify_fourth143_static')]
    paths += [HERE/'derive143_bootstrap_retry.py']
    paths += [SCRIPTS/'horizon_epoch170_checkpoint_suffix'/(n+'.py') for n in
              ('following_prepare','stage_adjacent_hourly170','stage_next_hourly170_cadence','qualify_adjacent_hourly170','fixture_writer_cutover')]
    names = [str(p.relative_to(REPO)) for p in paths]
    rev = git(REPO,'log','-1','--format=%H','HEAD','--',*names).decode().strip()
    git(REPO,'merge-base','--is-ancestor',rev,'origin/account-updates')
    for path, name in zip(paths,names,strict=True):
        need(git(REPO,'show',rev+':'+name)==path.read_bytes(), 'unpublished scheduler source '+name)
    return rev


def stage(kind, current, directory, rev, expected=None):
    prior, owner, active, ready = current
    static = read(STATIC)
    checks = read(STATIC_QA)
    need(checks['static']==STATIC and checks['fixture_only'] and not checks['producer_started']
         and prior in (P59, frozen(P60/'deployment-seal-receipt.json') if P60.is_dir() else None),
         'different static qualification or parent price')
    guard = Path(static['operator']['path']).with_name('fourth143_guard.py')
    need(members(static['operator'])[guard.name][0] == guard.read_bytes(), 'unsealed guard reader')
    if kind == 'price':
        old = P59
        target, files = price.derive(members(old),old,static,rev,guard.read_text())
        need(target == P60, 'different fourth price destination')
    else:
        old = ready['package']
        target, files = writer.derive(members(old),owner,active,ready,static,rev,guard.read_text())
        need(target == V93, 'different fourth writer destination')
    values = signature(files)
    if expected is not None:
        need(values == expected, 'different '+kind+' members after qualification')
    work = directory / (kind+'-'+rev+'-'+old['sha256'][:12])
    entries = persist_members(work,files,Path(old['path']).parent)
    package = seal(target,entries,work/'PLAN.json')
    need(signature(members(package)) == values, 'deployment seal differs from source')
    return package


def booking(current):
    """Fund only this serial, read-only fixture and its private manager subprocesses."""
    capgroup = Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
    quota,period = map(int,(capgroup/'cpu.max').read_text().split())
    need(int((capgroup/'memory.max').read_text()) == FIXTURE_RAM and int((capgroup/'memory.swap.max').read_text()) == 0
         and quota*1_000_000 == CPU*period and not os.path.samefile('/proc/self/ns/mnt','/proc/1/ns/mnt'),
         'fixture requires its bounded private cgroup and mount namespace')
    funding = BASE/'parent-operator-v3/book.py'
    need(frozen(funding)['sha256']=='1311ed103a51578a11a7f922942a2dc77720debfa653c670713044c1ef4cc1cf','foreign complete-roster provider')
    raw, margin = runpy.run_path(str(funding))['funding']()
    need(raw['package']==current[0] and current[0]['path'] in (P59['path'],str(P60/'deployment-seal-receipt.json')) and raw['writer']==current[1] and raw['fleet']==head(), 'shared owners changed before fixture')
    q172 = RT/'epoch172-current-delivery-20261121-v1/committed-verifier-v1/FINAL_NATIVE_QUOTE.json'
    need(frozen(q172)['sha256']=='2d901fa27874fa1dccfb807c59f5da4204437397d0ef869d5c1314a43e751f5e','changed 172 verification plan')
    verify = read(frozen(q172))['prospective']['plan']
    checksum = RT/'closed168-trace-144-index-inputs-20261128-v1/CHECKSUM_BOOKING.json'
    sublease = raw['closed_167_suballocations']['checksum_read']
    need(frozen(checksum)['sha256']=='971496bea25b81ea943d83a2b089a8aa6eef1affd7e862a555e810812dc88368','changed checksum booking')
    booked = read(frozen(checksum))
    need(read(booked['quote'])['sublease']==sublease and sublease==dict(ram_bytes=128*MIB,cpu_micros_per_second=250000,home_evidence_bytes=2*MIB)
         and verify['epoch']==172 and (verify['ram_bytes'],verify['cpu_quota_micros'],verify['home_bytes'])==(2048*MIB,500000,16*MIB),
         'unpriced checksum or epoch 172 verifier')
    # Leave the requested 172 verification, existing independent checksum and pending 169 handoff entirely funded.
    charged = dict(ram=FIXTURE_RAM+TMPFS+verify['ram_bytes']+sublease['ram_bytes'],
                   cpu=CPU+verify['cpu_quota_micros']+sublease['cpu_micros_per_second'],
                   home=HOME+verify['home_bytes']+sublease['home_evidence_bytes']+64*MIB)
    reader = Path('/home/sol/.jetstreamer-private/epoch170-checkpoint-73794079-20261128.3nvETnbR/custody/custody.py')
    if raw['hourly170_from_73787145_accounting']['actor']['phase']=='terminal':
        drain = dict(path=str(RT/'epoch170-from-73787145-ram-20261128-v1/HOURLY_GUARD_DRAIN.json'),
                     sha256='69c485b153e9a75ba9e5dd9b8525a5ee77366e9ecb0644ccaca7d8c6e8b67f61')
        read(drain)
        need(reference(reader)['sha256']=='c77f87624f09ec76abe2b7a91d6ef0a54a1863fff3bd3778ada3ac7c0325ce24','changed terminal disk accounting')
        disk = runpy.run_path(str(reader))['disk_headroom'](raw)['margin']
    else:
        disk = margin['observed_home_margin']
    room = dict(ram=margin['ram_after_incumbent_auxiliaries']-charged['ram'],cpu=margin['cpu_after_incumbent_auxiliaries']-charged['cpu'],
                home=disk-charged['home'])
    need(raw['fits'] and min(room.values())>=0,'fixture funding refused '+str(room))
    return dict(fleet=raw['fleet'],price=current[0],writer=current[1],scope=str(capgroup),charges=charged,room=room,
                verifier_172=frozen(q172),checksum=frozen(checksum),pending_169_handoff_home=64*MIB,
                existing_169=raw['checkpoint_169_73272879_accounting']['phase'],resource_credit_bytes=0)


def validate_qa(ref, kind, rev):
    path = Path(ref['path'])
    need(path.parent == BASE and re.fullmatch('FOURTH_'+kind.upper()+'_QA_[0-9]+[.]json',path.name)
         and frozen(path) == ref, 'foreign scheduler proof')
    doc = read(ref)
    need(doc['kind']==kind and doc['source']==rev and doc['static']==STATIC and doc['static_qa']==STATIC_QA
         and doc['prior_price']==P59 and doc['results']['checks'] and all(doc['results']['checks'].values())
         and doc['members'] and doc['isolated'] and not doc['production_started'] and doc['booking']['resource_credit_bytes']==0,
         'unqualified scheduler result')
    if kind=='writer':
        need(doc['prior_package']['sha256']==writer.WRITER_SEAL and doc['results']['cutover']['exact_cli_exit']==0
             and doc['results']['cutover']['fixture_lock_transferred'] and not doc['results']['cutover']['production_lock_transferred'],
             'unqualified writer owner or cutover')
    return doc


def handoff(package, owner, fleet):
    cli = [sys.executable,'-IB',str(V93/'status_cycle.py'),'--check-v93-handoff',fleet['path'],fleet['sha256']]
    result = json.loads(subprocess.check_output(cli,text=True,timeout=180))
    static = read(STATIC)
    need(result['package']==package and result['old_owner']==owner and result['fleet']==fleet==head()
         and result['fourth_hourly143_contract']==static['contract'] and result['fourth_hourly143_operator']==static['operator']
         and result['fourth_hourly143_reader']==frozen(V93/'fourth_hourly143.py')
         and result['fourth_hourly143_guard']==frozen(V93/'fourth143_guard.py')
         and result['terminal_private_invocations']['horizon-qualify-143-third-hourly-20261128-v1.service']==writer.IID,
         'unbound ordinary fourth writer handoff')
    return result


def qualify(kind, current, rev):
    import fourth143_fixture as fixture
    allowance = booking(current)
    scratch = Path('/tmp')
    subprocess.run(['mount','-t','tmpfs','-o','size=96M,noswap,mode=0700','tmpfs',str(scratch)],check=True)
    for directory in (PRICES, WRITERS):
        overlay(scratch,directory)
    if kind=='writer':
        price_package=stage('price',current,scratch,rev) if current[0]==P59 else current[0]
    package = stage(kind,current,scratch,rev)
    if kind == 'price':
        result = fixture.price_cases(package,current)
    else:
        result = fixture.writer_cases(package,current,scratch)
        result['price_members']=signature(members(price_package))
        result['price_qualification']=fixture.price_cases(price_package,current)
    proof = save(BASE/f'FOURTH_{kind.upper()}_QA_{time.time_ns()}.json',dict(kind=kind,source=rev,static=STATIC,static_qa=STATIC_QA,
        prior_price=P59,prior_writer=current[1],prior_package=current[3]['package'],booking=allowance,results=result,isolated=True,
        members=signature(members(package)),fixture_package=package,production_started=False))
    validate_qa(proof,kind,rev)
    return proof


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('fixture-price','fixture-writer','issue-price','issue-writer','ready'))
    parser.add_argument('--proof',nargs=2,metavar=('PATH','SHA256'))
    parser.add_argument('--parents',nargs=2,metavar=('PRICE_SHA256','OWNER_SHA256'),required=True)
    args = parser.parse_args()
    need(os.geteuid()==0 and __debug__,'requires the privileged campaign reader')
    os.umask(0o077)
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        current = parents()
        rev = source()
        need(args.parents == [current[0]['sha256'],current[1]['sha256']], 'shared price or writer changed')
        kind = 'price' if args.mode.endswith('price') else 'writer'
        if args.mode.startswith('fixture'):
            result = qualify(kind,current,rev)
        else:
            need(args.proof,'supply exact isolated QA proof')
            proof_kind = 'writer' if Path(args.proof[0]).name.startswith('FOURTH_WRITER_QA_') else kind
            proof = validate_qa(dict(zip(('path','sha256'),args.proof,strict=True)),proof_kind,rev)
            need(current[1]==proof['prior_writer'] and current[3]['package']==proof['prior_package'],
                 'active writer changed after the fixture')
            expected=proof['results']['price_members'] if kind=='price' and proof_kind=='writer' else proof['members']
            if kind == 'writer':
                need(current[1]==proof['prior_writer'] and current[3]['package']==proof['prior_package']
                     and current[0]['path']==str(P60/'deployment-seal-receipt.json')
                     and read(frozen(P60/'SOURCE.json'))['fourth_hourly143_contract']==read(STATIC)['contract'],
                     'require corrected actual writer and issued fourth price')
            if args.mode.startswith('issue'):
                result = stage(kind,current,BASE,rev,expected)
            else:
                package = frozen(V93/'deployment-seal-receipt.json')
                need(signature(members(package))==proof['members'],'different V93 release')
                result = save(BASE/f'FOURTH_V93_HANDOFF_{time.time_ns()}.json',handoff(package,current[1],head()))
    print(json.dumps(result),flush=True)


if __name__=='__main__':
    main()
