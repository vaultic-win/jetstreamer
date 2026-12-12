"""Link the sealed E229 parent readback to the corrected E266 controls."""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import os
import re
import runpy
import stat
import time

V = Path('/var/lib/jetstreamer')
FAMILY = 'horizon229-98994104-bank98989675'
PARENT = V / (FAMILY+'-parent-build-dec12-v1')
CONTROL = PARENT / 'controls'
DRAIN = PARENT / 'verified-drain.json'
CONFIRM = PARENT / 'postexit-confirmed.json'
SEAL = '550cd404163652810ec71745eb83bcb22b79e2bff2fdca10e6288c7c448fb9b0'
ADAPTER = '9fe2547a677827124a5761067664087cf927f5913a337ec572bce47c9537b6ba'
BINDING = '17875fc47e686d02b1bd4a685a0fa88158fd5a318311ac0e32644e1c5974b46f'
WORKER = 'ff32a25d30901ff55e6b51715da87ed5b88f92996f6eabc196076de3aa40d63f'
SOURCE = '2c41352a89e42f26d0ee0a344e36763aa760de70'
CPU = {0,1,2,3}
FIT_SHA = '8f467516197fb409958f0ee41e5305ffc8f4b4f1c8a193c2485f9759fc4180b4'
REGISTRATION = dict(path=str(V/'horizon266-115161723-retained-disk-dec12-v1/cadence-registration.json'),
                    sha256='1dc92be5f33265239b44b82cdcb34685a6cb77aa33f3ed5dda9616969cf054dc')


def pin(path,digest):
    assert re.fullmatch('[0-9a-f]{64}',digest) and int(digest,16)
    return dict(path=str(path),sha256=digest)


def checked(path,digest):
    path=Path(path)
    info=path.lstat()
    assert path.resolve(strict=True)==path and stat.S_ISREG(info.st_mode)
    assert info.st_uid==0 and not info.st_mode&0o222 and info.st_nlink==1 and info.st_size<=1<<20
    data=path.read_bytes()
    assert hashlib.sha256(data).hexdigest()==digest
    return data


def adapter():
    assert __debug__
    checked(CONTROL/'admission266.py',ADAPTER)
    checked(CONTROL/'roster-binding.json',BINDING)
    checked(CONTROL/'deployment-seal-receipt.json',SEAL)
    return runpy.run_path(str(CONTROL/'admission266.py'))


def version(reference):
    directory=Path(reference['path']).parent.name
    assert re.fullmatch('horizon-foundation-seven-lane-v[0-9]+',directory)
    number=int(directory.rsplit('-v',1)[1])
    assert number>=1007
    return number


def parent_fields(a,drain_ref,confirmation_ref,d,c,post,build):
    m=a['M']
    assert drain_ref==pin(DRAIN,drain_ref['sha256']) and confirmation_ref==pin(CONFIRM,confirmation_ref['sha256'])
    assert c['verified_drain']==drain_ref and c['postexit']==d['postexit_admission']
    assert c['readback_physically_drained'] is True and c['readback_pid1_success_cursor']
    assert d['schema']=='foundation-epoch229-retained-98994104-bank98989675-parent-verified-drain-v1'
    assert d['source_revision']==build['source']==SOURCE==m['REV']
    assert d['unit']==m['UNIT'] and d['independent_verifier']==m['ref'](CONTROL/'verify-drain.py')
    assert d['invocation']==build['invocation_id'] and re.fullmatch('[0-9a-f]{32}',d['invocation']) and int(d['invocation'],16)
    assert d['worker']==c['worker']==build['worker']==a['Q']['bound'](a['DRAIN'])['worker']
    assert d['worker']['sha256']==WORKER and build['worker_drain']==a['DRAIN']
    assert build['worker_pin_value']==WORKER and build['worker_pin_setting']=='JETSTREAMER_EPOCH229_98989675_WORKER_SHA256'
    assert d['parent']==c['parent']==build['parent'] and d['parent']['path']==str(PARENT/'output/jetstreamer-node')
    assert d['parent']==pin(d['parent']['path'],d['parent']['sha256'])
    assert d['parent']['sha256'] not in (WORKER,'011da09f533e176dfec9dbd8fd98926f06c595ab49a162cf46034f4998ee16d6')
    assert d['released_copy']==a['COPY'] and d['pid1_success_cursor'] and d['clean_ext4_check']
    assert d['cgroup_drained'] is d['mount_drained'] is d['exact_runtime_namespace_preflight_pending'] is True
    assert d['causal_bank_test_run'] is False and d['native_registry_packages']==1171
    assert d['unique_cargo_files_rehashed_from_unmounted_ext4']>900
    assert d['capability']==build['capability'] and d['capability']['worker_spawned'] is False
    assert d['capability']['worker_sha256']==WORKER and d['capability']['worker_executable']==d['worker']['path']
    assert d['capability']['schema']=='foundation-epoch229-retained-98994104-bank98989675-parent-capability-v1'
    assert d['capability']['run_root']=='/home/ubuntu/.jetstreamer-private/qualification-229-98994104-bank98989675-disk-v1'
    assert d['probe_exit_codes']=={'correct-worker':0,'foreign-epoch':2,'wrong-worker':2}
    assert sorted(d['features'])==sorted(m['FEATURES']) and len(d['features'])==8
    assert d['passed_native_tests']==[cmd[cmd.index('--')+1] for cmd in m['read'](CONTROL/'recipe.json')['argv'][1:]]
    assert post['actual_launch']==d['launch'] and post['compiler_drained'] is True
    assert post['scope']==m['VERIFY_SCOPE'] and post['maximum_seconds']==180
    assert re.fullmatch('[0-9a-f]{32}',post['scope_iid']) and int(post['scope_iid'],16)
    assert c['postexit']['path']==str(PARENT/('postexit-admission-'+post['scope_iid']+'.json'))
    assert d['native_registered_checkout_inputs']['jetstreamer-node/src/historical.rs']=='b703a57f4e7590065e8e7693290a747d73ee5b0ca52b420f7884e8d844eebaa6'
    assert post['release']['accepted']==a['ACCEPTED'] and post['release']['release']==a['REFS']['release']
    version(post['report'])
    for proof in (d,c,post,build):
        assert proof['publication_authorized'] is proof['replay_admitted'] is False


def verify_controls(drain_ref,confirmation_ref,report):
    """Replay every existing admission and receipt gate without re-opening the cache."""
    assert __debug__ and os.geteuid()==0
    a=adapter()
    m,q=a['M'],a['Q']
    bound=q['bound']
    assert q['sealed'](CONTROL)==pin(CONTROL/'deployment-seal-receipt.json',SEAL)
    binding=bound(pin(CONTROL/'roster-binding.json',BINDING))
    assert a['binding_fields'](binding,a['SELECTED'])
    assert drain_ref==pin(DRAIN,drain_ref['sha256']) and confirmation_ref==pin(CONFIRM,confirmation_ref['sha256'])
    d,c=bound(drain_ref),bound(confirmation_ref)
    assert d['build']==m['ref'](PARENT/'output/build.json')
    post=bound(d['postexit_admission'])
    build=bound(d['build'])
    parent_fields(a,drain_ref,confirmation_ref,d,c,post,build)
    ad=bound(d['admission'])
    assert d['launch']==m['ref'](PARENT/'launch.json') and d['admission']==m['ref'](PARENT/'admission.json')
    version(ad['report_completion'])
    assert ad['selected_pair']==a['SELECTED'] and ad['qualified_controls']['accepted']==a['ACCEPTED']
    assert m['scope_exit'](post['scope'],post['scope_iid'],d['boot_id'])==c['readback_pid1_success_cursor']
    m['success'](d['unit'],d['invocation'],d['pid1_success_cursor'],d['boot_id'])
    assert m['worker_binding'](a['DRAIN'])==binding['worker_binding']
    a['confirmed_history'](binding,d,post)
    assert q['file'](d['parent'])==PARENT/'output/jetstreamer-node'
    version(report)
    deadline=a['report'](report,time.time())
    return dict(schema='foundation-229-98989675-namespace-selection-v1',
                parent_drain=drain_ref,confirmation=confirmation_ref,parent=d['parent'],
                worker=d['worker'],worker_drain=a['DRAIN'],cache=a['COPY'],binding=pin(CONTROL/'roster-binding.json',BINDING),
                controls_seal=pin(CONTROL/'deployment-seal-receipt.json',SEAL),accepted=a['ACCEPTED'],
                release=a['REFS']['release'],report=report,
                deadline_unix=int(datetime.datetime.fromisoformat(deadline).timestamp()),
                replay_admitted=False,publication_authorized=False)


def checked_selection(sr):
    x=adapter()['Q']['bound'](sr)
    assert x==verify_controls(x['parent_drain'],x['confirmation'],x['report'])
    return x


def check_registration(census,a):
    if a['N'].PRODUCER in census['owners']:
        assert census['active_hourly_266_registration']==REGISTRATION
        registration=a['Q']['bound'](REGISTRATION)
        worker=census['owners'][a['N'].PRODUCER]
        assert registration['unit']==a['N'].PRODUCER and registration['profile']==a['N'].PROFILE
        assert worker['process_start_ticks']==registration['process_start_ticks']
        assert worker['systemd']['InvocationID']==registration['invocation_id']
        assert worker['systemd']['MainPID']==str(registration['main_pid'])


def live(census,kit,ram,disk,selection):
    """Use the four-CPU frozen parent placement after both parent scopes drain."""
    a=adapter()
    assert selection['release']==a['REFS']['release'] and selection['accepted']==a['ACCEPTED']
    version(selection['report'])
    assert a['report'](selection['report'],time.time())==datetime.datetime.fromtimestamp(
        selection['deadline_unix'],datetime.timezone.utc).isoformat().replace('+00:00','Z')
    check_registration(census,a)
    checked(CONTROL/'fit.py',FIT_SHA)
    fit=runpy.run_path(str(CONTROL/'fit.py'))['live'](census,kit,CPU,ram,disk)
    assert 0<=time.time()-census['recorded_unix_seconds']<90
    return a['check_fit'](census,fit,selection['report'],ram,disk)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    modes=ap.add_subparsers(dest='op',required=True)
    capture=modes.add_parser('capture')
    for name in ('parent-drain','confirmation','report'):
        capture.add_argument('--'+name,nargs=2,required=True)
    capture.add_argument('--output',type=Path,required=True)
    modes.add_parser('check').add_argument('selection',nargs=2)
    args=ap.parse_args()
    assert __debug__ and os.geteuid()==0
    if args.op=='capture':
        result=verify_controls(*(pin(*getattr(args,k)) for k in ('parent_drain','confirmation','report')))
        assert args.output.is_absolute() and args.output.parent.resolve(strict=True)==args.output.parent
        assert args.output.is_relative_to('/home/ubuntu/.jetstreamer-private')
        print(json.dumps(adapter()['M']['save'](args.output,result)))
    else:
        print(json.dumps(checked_selection(pin(*args.selection))))


if __name__=='__main__':
    main()
