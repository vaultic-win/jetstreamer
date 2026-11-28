"""Hold the exact fifth replay's PID1 reference through exit and run its existing custody reader."""
from pathlib import Path
import argparse
import fcntl
import hashlib
import json
import os
import runpy
import subprocess
import sys
import time

RT = Path('/var/lib/jetstreamer/horizon_runtime_data')
FIFTH = RT/'epoch162-fifth-replay-20261128-v3'
DATA = FIFTH/'split-v1'
DEST = FIFTH/'fifth-exit-capture-v1'
OP = FIFTH/'operator-54-v3'
PACKAGE = FIFTH/'fifth-exit-operator-v1'
HELPERS = RT/'epoch170-from-73780397-ram-20261128-v1/operator-v1'
sys.path.insert(0,str(HELPERS))
from following_prepare import git, need, read, reference, save, seal

UNIT = 'horizon-qualify-162-fifth-replay-20261128-v3.service'
COLLECTOR = 'horizon-capture-162-fifth-exit-20261128-v1.service'
IID = 'd9549a048bdc4673947294053acf3826'
EXPECTED = dict(RuntimeMaxUSec='4h',ExecMainStartTimestampMonotonic='4248716476367')
WATCHER = RT/'epoch143-first-hourly-20261127-v1/terminal-capture-tools-v1/epoch141-hourly-exit.py'
FUNDING = RT/'epoch143-fourth-hourly-20261128-v1/parent-operator-v3/book.py'
DISK = Path('/home/sol/.jetstreamer-private/epoch170-checkpoint-73794079-20261128.3nvETnbR/custody/custody.py')
LOCK = Path('/run/horizon-epoch171-to136-g1.operation.lock')
M = 1 << 20
REL = 'scripts/horizon_epoch162_split_scratch/fifth162_exit_capture.py'


def pin(path, digest):
    ref = reference(path)
    need(ref['sha256'] == digest, 'changed '+str(path))
    return ref


def bindings():
    inputs = {
        'held': (DATA/'HELD_OWNER.json','b76fb538e49a85004c26ebffd8a9b89ebf14a0b294d9e332cef18762b38394bf'),
        'release': (DATA/'GRANT.json','2053cf96a19d3b9338992c7650255c9ada19cf95c21366ffcf118a54aaecb964'),
        'guard': (DATA/'GUARD_PLAN.json','a82072d9ff411c34a38f5731b7e089dee1fed6a796b75c4a453a50b4a8feb239'),
        'postguard': (DATA/'POST_GUARD.json','55175fbc08f942ae37cb17d3fcdbabe2c1d483cbd3050bf81975074a64dcb332'),
        'scope': (FIFTH/'SCOPE_54.json','a957cf80e05dede36a9f91a7cce53ed2d7be618835e3d9635cc778c7cc1a0d71'),
        'first_progress': (FIFTH/'FIFTH_THIRD162_FIRST_PROTECTED_TRANSACTIONS.json','fc6fdeb79b29e2dd3f62c9478d677d560f71440152496e90f54f5e4ee6adae31'),
        'operator': (OP/'deployment-seal-receipt.json','c458ce416ff43d2f16d870592bab7de6ed9a4df6d899efd994fe90ac34b8f992'),
        'watcher': (WATCHER,'c3fcbcecd064601335b3b50638f9b9b2bae70eab73ce87339acac934c273eafb'),
        'watcher_helper': (WATCHER.with_name('epoch140-accept-suffix.py'),'4a2312f417cfdaaad8da47bef77ef33b158f7ae62628ad269c76ff5ee0d4a4d2'),
    }
    refs = {name:pin(*values) for name,values in inputs.items()}
    held,release,guard,post,scope,progress = [read(refs[k]) for k in ('held','release','guard','postguard','scope','first_progress')]
    need(held['producer_pid']==progress['actor']['pid']==1724230 and held['start_ticks']==progress['actor']['start_ticks']==424871647
         and held['producer_unit']==progress['actor']['unit']==guard['unit']==UNIT and IID==held['producer_invocation_id']
         ==progress['actor']['invocation']==guard['invocation_id']==post['held_invocation']==release['iid']
         and held['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
         and progress['held']==release['held']==refs['held'] and progress['scope']==refs['scope'] and progress['grant']==refs['release']
         and held['guard_plan']==refs['guard'] and release['postguard']==refs['postguard'] and post['fits']
         and scope['first_slot']<=progress['slot']<=scope['last_slot']==70_019_040 and progress['cumulative_transactions']>0
         and scope['position_count']==7052 and (FIFTH/'barrier/allow').read_bytes()==IID.encode(), 'different fifth replay')
    for entry in read(refs['operator'])['members']:
        pin(OP/entry['name'],entry['sha256'])
    return held,refs


def stage():
    here = Path(__file__).resolve()
    repo = here.parents[2]
    rev = git(repo,'log','-1','--format=%H','HEAD','--',REL).decode().strip()
    git(repo,'merge-base','--is-ancestor',rev,'origin/account-updates')
    need(git(repo,'show',rev+':'+REL)==here.read_bytes() and here==repo/REL, 'source not merged')
    member = FIFTH/'fifth-exit-source-v1.py'
    if not member.exists():
        with member.open('xb') as out:
            out.write(here.read_bytes())
            os.fchmod(out.fileno(),0o400)
            out.flush()
            os.fsync(out.fileno())
    need(member.stat().st_uid==0 and member.read_bytes()==here.read_bytes(), 'different sealed source')
    result = seal(PACKAGE,{'capture.py':(member,0o444)},FIFTH/'fifth-exit-plan-v1.json')
    return save(FIFTH/'FIFTH_EXIT_OPERATOR_V1.json',dict(package=result,commit=rev,file=REL,source=reference(member)))


def installed():
    deployment = reference(FIFTH/'FIFTH_EXIT_OPERATOR_V1.json')
    info = read(deployment)
    actual = Path(__file__).resolve()
    members = read(info['package'])['members']
    need(actual==PACKAGE/'capture.py' and len(members)==1 and members[0]['name']==actual.name
         and members[0]['sha256']==reference(actual)['sha256']==info['source']['sha256'], 'unsealed capture operator')
    return deployment


def funding():
    pin(FUNDING,'1311ed103a51578a11a7f922942a2dc77720debfa653c670713044c1ef4cc1cf')
    raw,remaining = runpy.run_path(str(FUNDING))['funding']()
    fifth = raw['fifth_162_third_accounting']
    need(fifth['charged'] and fifth['phase']=='worker' and raw['resource_credit_bytes']==0,'fifth booking is not live')
    checksum = pin(RT/'closed168-trace-144-index-inputs-20261128-v1/CHECKSUM_BOOKING.json','971496bea25b81ea943d83a2b089a8aa6eef1affd7e862a555e810812dc88368')
    verifier = pin(RT/'epoch172-current-delivery-20261121-v1/committed-verifier-v1/FINAL_NATIVE_QUOTE.json','2d901fa27874fa1dccfb807c59f5da4204437397d0ef869d5c1314a43e751f5e')
    prec = raw['closed_167_suballocations']['checksum_read']
    ver = read(verifier)['prospective']['plan']
    need(read(read(checksum)['quote'])['sublease']==prec and ver['epoch']==172, 'unidentified auxiliary booking')
    home = remaining['observed_home_margin']
    if raw['hourly170_from_73787145_accounting']['actor']['phase']=='terminal':
        pin(RT/'epoch170-from-73787145-ram-20261128-v1/HOURLY_GUARD_DRAIN.json','69c485b153e9a75ba9e5dd9b8525a5ee77366e9ecb0644ccaca7d8c6e8b67f61')
        pin(DISK,'c77f87624f09ec76abe2b7a91d6ef0a54a1863fff3bd3778ada3ac7c0325ce24')
        home = runpy.run_path(str(DISK))['disk_headroom'](raw)['margin']
    charged = dict(ram=64*M+ver['ram_bytes']+prec['ram_bytes'],
                   cpu=50_000+ver['cpu_quota_micros']+prec['cpu_micros_per_second'],
                   home=2*M+ver['home_bytes']+prec['home_evidence_bytes']+64*M)
    margin = dict(home=home-charged['home'],ram=remaining['ram_after_incumbent_auxiliaries']-charged['ram'],
                  cpu=remaining['cpu_after_incumbent_auxiliaries']-charged['cpu'])
    return raw,dict(fits=raw['fits'] and min(margin.values())>=0,margin=margin,charged=charged,
                    watcher=dict(ram=64*M,home=2*M,cpu=50_000),verifier=verifier,checksum=checksum,
                    terminal_reader=dict(ram=512*M,cpu=1_000_000,after_producer_drain_inside_its_booking=True),
                    pending169_home=64*M,resource_credit_bytes=0)


def capture(mode, booking):
    dep = installed()
    actor, refs = bindings()
    price_ref = reference(booking)
    grant = read(price_ref)
    need(Path(booking).parent==DEST and grant['fits'] and grant['operator']==dep and grant['intended_unit']==COLLECTOR
         and grant['held']==refs['held'],'foreign capture reservation')
    refs.update(booking=price_ref,expected_last_slot=70_019_040,ordinal=5,exit_operator=dep)
    args = dict(epoch=162)
    watcher = runpy.run_path(str(WATCHER))['capture']
    if mode=='check':
        wrong = dict(actor,start_ticks=actor['start_ticks']+1)
        try:
            watcher(UNIT,wrong,refs,EXPECTED,DEST,'check',**args)
        except ValueError as exc:
            need(str(exc)=='native producer changed before pidfd attachment','unexpected foreign-owner failure')
        else:
            raise ValueError('accepted a different owner')
        check = watcher(UNIT,actor,refs,EXPECTED,DEST,'check',**args)
        proof = json.loads(subprocess.check_output(['/usr/bin/python3','-IB',str(OP/'terminal_bank.py'),'--fixture'],text=True))
        need(proof['negative']>=7 and proof['positive']==1 and check['pidfd_bound'] and check['unit_reference_held']
             and check['native']['InvocationID']==IID,'invalid close qualification')
        return dict(native=check,bank_fixture=proof,foreign_start_ticks_refused=True)
    check = read(reference(DEST/'PREFLIGHT.json'))
    need(check['native']['bindings']==refs and check['foreign_start_ticks_refused'], 'different qualified inputs')
    exit_result = watcher(UNIT,actor,refs,EXPECTED,DEST,'capture',**args)
    end = exit_result['properties']
    need(end['Id']==UNIT and end['InvocationID']==IID and end['ExecMainPID']==str(actor['producer_pid'])
         and end['MainPID']==end['ControlPID']=='0' and end['ExecMainStartTimestampMonotonic']==EXPECTED['ExecMainStartTimestampMonotonic'],
         'changed native exit')
    # A clean or failed native exit is recorded first. The existing closer checks the journal and exact guard before reading.
    subprocess.run(['/usr/bin/python3','-IB',str(OP/'close.py'),'close'],check=True,timeout=1000)
    custody = reference(DATA/'TERMINAL.json')
    result = read(custody)
    need(result['held']==refs['held'] and result['image']==actor['mounts']['image'], 'different custody owner')
    matched = result['private_checkpoint_matched']
    if matched:
        need((end['ActiveState'],end['Result'],end['ExecMainCode'],end['ExecMainStatus'])==('inactive','success','1','0')
             and result['archive']['typed_manifest']['output_slot_count']==7052, 'custody and PID1 disagree')
    return save(DEST/'COLLECTION.json',dict(pid1_exit=reference(DEST/'PID1_EXIT.json'),custody=custody,
            private_checkpoint_matched=matched,archive_bytes=result.get('archive',{}).get('bytes'),publication_authorized=False))


def arm():
    dep = installed()
    actor,refs = bindings()
    need(os.geteuid()==0 and FIFTH.stat().st_dev==Path('/home/sol').stat().st_dev, 'wrong owner or filesystem')
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        DEST.mkdir(mode=0o700,exist_ok=True)
        armed = DEST/'ARMED.json'
        if armed.exists():
            existing = read(reference(armed))
            need(existing['actor']==actor and existing['bindings']['exit_operator']==dep and existing['pidfd_bound']
                 and existing['native']['InvocationID']==IID, 'foreign armed receipt')
            return reference(armed)
        raw,price = funding()
        stamp = str(time.time_ns())
        price.update(intended_unit=COLLECTOR,operator=dep,held=refs['held'],roster=save(DEST/('ROSTER_'+stamp+'.json'),raw))
        booking = DEST/('BOOKING_'+stamp+'.json')
        print(json.dumps(save(booking,price)),flush=True)
        need(price['fits'],'exit capture does not fit '+str(price['margin']))
        props = ['MemoryMax=64M','MemorySwapMax=0','CPUQuota=5%','TasksMax=24','Restart=no','RuntimeMaxSec=4h',
                 'PrivateTmp=yes','PrivateNetwork=yes','ProtectSystem=strict','ProtectHome=read-only','NoNewPrivileges=yes',
                 'UMask=0077','ReadWritePaths='+str(DEST)+' '+str(DATA)]
        common = ['/usr/bin/systemd-run','--quiet','--service-type=exec','--slice=horizonaudit.slice',*['--property='+v for v in props]]
        app = ['/usr/bin/python3','-IB',str(PACKAGE/'capture.py')]
        p = subprocess.run(common+['--unit=horizon-162-fifth-exit-preflight-'+stamp,'--pipe','--wait','--',*app,'check',str(booking)],
                           check=True,capture_output=True,text=True,timeout=60)
        proof = json.loads(p.stdout)
        save(DEST/'PREFLIGHT.json',proof)
        subprocess.run(common+['--unit='+COLLECTOR,'--',*app,'capture',str(booking)],check=True,timeout=30)
        return dict(unit=COLLECTOR,booking=reference(booking),preflight=reference(DEST/'PREFLIGHT.json'))


if __name__=='__main__':
    os.umask(0o077)
    cli = argparse.ArgumentParser(__doc__)
    cli.add_argument('action',choices=('stage','arm','capture','check'))
    cli.add_argument('booking',nargs='?')
    opts = cli.parse_args()
    if opts.action in ('stage','arm'):
        need(opts.booking is None,'unexpected booking')
        outcome = stage() if opts.action=='stage' else arm()
    else:
        need(opts.booking is not None,'missing booking')
        outcome = capture(opts.action,opts.booking)
    print(json.dumps(outcome),flush=True)
