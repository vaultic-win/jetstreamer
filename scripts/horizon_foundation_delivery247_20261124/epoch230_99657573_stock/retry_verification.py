"""Reprice the exact closed 230 verifier with the native roster that enrolls peer 264."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy

BASE = Path('/var/lib/jetstreamer')
STATE = BASE / 'horizon230-99657573-stock-private-verification-v1'
RUNTIME = BASE / 'horizon230-99657573-stock-disk-v1'
KIT = BASE / 'horizon230-99665644-stock-bank-native-build-dec10-v1'
PACKAGE = BASE / 'horizon230-99657573-stock-verification-roster-transition-v1'
BANK = BASE / 'horizon230-99665644-stock-frozen-bank-dec10-v1'
RELATIVE = 'scripts/horizon_foundation_delivery247_20261124/epoch230_99657573_stock/retry_verification.py'
FAILED = '6b2ba310465248adb302ebf099fca101'
IID = '25dc79e777314873bccd78628ccefd00'
TERMINAL = '385926af380db52119a4c92452be3e4155171875c5e0e31f9215d379600fb32c'
SOURCE = 'dc6991e0555ef286a402e2c674592eb969c43ec3'
OLD_TREE = '/home/ubuntu/.jetstreamer-private/foundation230-stock-99657573-dec10'
NEW_TREE = '/home/ubuntu/.jetstreamer-private/foundation264-114121424-namespace-dec10'
MOD = 'tools/singleton211-launch/src/native262/foundation_roster'
SCRIPTS = 'scripts/horizon_foundation_delivery247_20261124/'
ADDED = {MOD+'/standalone264_114121424.rs', SCRIPTS+'epoch264_114121424_standalone/verify_private.py', SCRIPTS+'epoch230_99665644_bank_handoff.py'}
CHANGED = {MOD+'.rs', *(MOD+'/'+name+'.rs' for name in ('focused', 'verification_handoff', 'bank_handoff230'))}
OPTS = ('AllowedCPUs=32-33','CPUAffinity=32-33','MemoryMax=5G','MemorySwapMax=0','TasksMax=48','RuntimeMaxSec=850',
        'KillMode=control-group','OOMPolicy=kill','ProtectSystem=strict','ProtectHome=read-only','PrivateNetwork=yes','NoNewPrivileges=yes',
        'UMask=0077','LimitFSIZE=24M','Restart=no','OnSuccess=foundation-230-99657573-stock-verification-collect-v1.service',
        f'ReadWritePaths={STATE}','CapabilityBoundingSet=CAP_DAC_OVERRIDE','AmbientCapabilities=CAP_DAC_OVERRIDE')

def binding(path, digest):
    return {'path':str(path), 'sha256':digest}

def original():
    path = STATE/'verify-private.py'
    assert hashlib.sha256(path.read_bytes()).hexdigest() == '844f4e552228c954e98fb99832960039e9b0035fd7f29b68575b0e0612d54ca1'
    return runpy.run_path(str(path))

def normalized(commands, tree):
    return [[arg.removeprefix(tree+'/') if arg.startswith(tree+'/') else arg for arg in argv] for argv in commands]

def compare_builds(old, new, old_inputs, new_inputs):
    before, after = old['source_hashes'], new['source_hashes']
    assert before.keys() <= after.keys() and after.keys()-before.keys() == ADDED
    assert {path for path in before if before[path]!=after[path]} == CHANGED
    assert old['tests_passed'] and new['tests_passed'] and old['publication_authorized'] is new['publication_authorized'] is False
    assert old['additional_exact_tests'].keys() <= new['additional_exact_tests'].keys()
    assert all('1 passed; 0 failed' in text for text in new['additional_exact_tests'].values())
    assert 'verification_handoff::tests::registry_binds_both_handlers_and_the_real_qa_worker ... ok' in new['suite']
    for key in ('donor', 'compiler', 'dependency_hashes'):
        assert old_inputs[key] == new_inputs[key]
    assert normalized(old_inputs['commands'],OLD_TREE) == normalized(new_inputs['commands'],NEW_TREE)
    return {'old_compiled_paths':len(before), 'current_compiled_paths':len(after),
            'changed':sorted(CHANGED), 'added':sorted(ADDED), 'commands_and_features_equal':True,
            'rustc':new_inputs['compiler'], 'donor':new_inputs['donor'], 'retained_native_tests':sorted(new['additional_exact_tests'])}

def closed(a,h):
    dispatch = binding(STATE/f'dispatch-{FAILED}.json','6b81d7e56222b8f0b2492b2658c1afed1202a8ba48bbef7ca01376e932d2ebfc')
    failed = h['bound'](dispatch)
    assert failed['owner']['InvocationID'] == FAILED and failed['owner']['Id'] == a['DISPATCH']
    props = dict(h['EMPTY'],ActiveState='failed',InvocationID=FAILED,Result='exit-code',ExecMainStatus='1')
    h['drained'](a['DISPATCH'],props)
    for unit in (a['UNIT'],a['COLLECTION']):
        h['drained'](unit)
    for name in ('admission','launch','completion','verified-drain'):
        assert not (STATE/(name+'.json')).exists(), name
    log = h['run']('journalctl','-b','--no-pager','-o','json',f'_SYSTEMD_INVOCATION_ID={FAILED}',
                   '--grep=^unregistered Foundation peer 264$')
    assert json.loads(log)['_BOOT_ID'] == Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    closure = a['drained_inputs']()
    assert closure == failed['closure'] and closure['terminal'] == binding(RUNTIME/'terminal.json',TERMINAL)
    assert h['bound'](closure['registration'])['invocation_id']==IID
    return dispatch,failed,closure

def source_basis(a,h):
    dispatch,failed,closure = closed(a,h)
    scope_ref = binding(STATE/'dispatch-scope.json','129291d5327b6fc891518ed0bd7600eb25682d5831ef3f9b354e0837b4c7dec3')
    scope = h['bound'](scope_ref)
    actor = h['reference'](STATE/'verify-private.py')
    assert failed['scope']==scope_ref and failed['actor']==scope['actor']==actor
    origin = h['bound'](scope['roster_release'])
    assert origin['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    assert origin['native_builds']['roster']==scope['verification_roster'] and not origin['publication_authorized']
    assert origin['stock230_99657573']['profile']==scope['guarded_replay_profile']==h['reference'](RUNTIME/'profile.json')
    assert scope['handback_unit']==a['DISPATCH'] and scope['collection_unit']==a['COLLECTION'] and scope['verifier_cpus']==[32,33]
    assert not scope['publication_authorized'] and scope['producer']==a['PRODUCER']
    old = h['bound'](scope['verification_roster'])
    assert a['verification_roster'](origin,actor)==old['artifact']
    rel = binding(BANK/'native-roster-release.json','460731fd349a1e42637ee8f52c4d40a0b67e2db2b975aedf4ec22dde376e0e66')
    current = h['bound'](rel)
    new = h['bound'](current['build'])
    assert current['source_revision']==new['source_revision']==SOURCE
    assert not current['producer_admitted'] and not current['publication_authorized']
    assert a['verification_roster']({'roster':current['roster'],'native_builds':{'roster':current['build']}},actor)==new['artifact']
    compared = compare_builds(old,new,h['bound'](old['inputs']),h['bound'](new['inputs']))
    plan = a['plan']()
    tip=plan['tip']
    a['git']('merge-base','--is-ancestor',scope['actor_revision'],tip)
    assert scope['reader']==plan['reader'] and scope['actor_source']==a['ACTOR_SOURCE']
    for rev in (scope['actor_revision'], tip):
        assert hashlib.sha256(a['git']('show',rev+':'+scope['actor_source'])).hexdigest()==actor['sha256']
    for name,digest in new['source_hashes'].items():
        assert hashlib.sha256(a['git']('show',tip+':'+name)).hexdigest()==digest,name
    fragment = h['props'](a['COLLECTION'],'FragmentPath')['FragmentPath']
    assert Path(fragment).resolve()==STATE/(a['COLLECTION'])
    assert h['reference'](STATE/(a['COLLECTION']))['sha256']=='af137c2004eeb1bc74773ebe97da8a1788761dad448082e64de7107d274f651e'
    return dict(dispatch=dispatch,scope=scope_ref,actor=actor,closure=closure,terminal=closure['terminal'],verifier=plan['reader'],
                old_release=scope['roster_release'],current_release=rel,verification_roster=current['build'],roster=current['roster'],
                compared=compared,reader_compiled_paths=plan['compiled_paths'],source_tip=tip,publication_authorized=False)

def price(a,h,common,census,owners,guards,extra_disk,extra_ram):
    cpus={32,33}
    excluded=cpus|{96,97}
    for cpu in cpus:
        assert common['cpus'](Path(f'/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list').read_text())=={cpu,cpu+64}
    for owner in owners.values():
        assert excluded.isdisjoint(common['cpus'](owner['AllowedCPUs']))
    for guard in guards:
        assert excluded.isdisjoint(common['cpus'](h['props'](guard,'AllowedCPUs')['AllowedCPUs']))
    for task in Path('/proc').glob('[0-9]*/task/[0-9]*'):
        try:
            affinity=os.sched_getaffinity(int(task.name))
            assert len(affinity)==os.cpu_count() or excluded.isdisjoint(affinity) or not (task/'cmdline').read_bytes(), task
        except (FileNotFoundError,ProcessLookupError):
            continue
    mounts,mount_ram=a['held_receiver_ram'](owners)
    cap=census['capacity']
    assert cap['fits'] and cap['protected_226_suffix_state']=='verified-closed'
    fs=os.statvfs(STATE)
    mem=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024
    ram=extra_ram+mount_ram+(5<<30)
    margins=dict(disk=min(fs.f_bavail*fs.f_frsize,cap['available_disk_bytes'])-cap['required_disk_bytes']-extra_disk-a['EVIDENCE'],
                 hard_ram=cap['host_total_memory_bytes']-cap['required_hard_memory_bytes']-ram,
                 available_ram=min(mem,cap['available_memory_bytes'])-cap['required_remaining_memory_bytes']-ram)
    assert min(margins.values())>=0,margins
    assert a['held_receiver_ram'](owners)==(mounts,mount_ram)
    return dict(margins=margins,ram_custody=mounts,additional_mount_ram_bytes=mount_ram,cpus=sorted(cpus),siblings=[96,97])

def run(mode):
    assert __debug__ and os.geteuid()==0
    a=original()
    h=a['helper']()
    basis=source_basis(a,h)
    if mode=='source':
        return basis
    script=Path(__file__).resolve()
    assert script==PACKAGE/'retry_verification.py'
    operator=h['reference'](script)
    assert operator['sha256']==hashlib.sha256(a['git']('show',basis['source_tip']+':'+RELATIVE)).hexdigest()
    common=h['support_tools']()
    with a['admission_census'](h,basis['roster']) as (reply,census):
        # Recheck the exact closure under the campaign lock and identify every incumbent.
        assert closed(a,h)[2]==basis['closure']
        owners,guards,support,extra_disk,extra_ram=common['live_scope'](census)
        assert {a['PRODUCER'],a['WATCHER'],a['UNIT'],a['GUARD']+'.service',a['DISPATCH']}.isdisjoint(owners)
        assert census['filesystem_device']==STATE.stat().st_dev==a['ARCHIVE'].stat().st_dev
        fit=price(a,h,common,census,owners,guards,extra_disk,extra_ram)
        fit['supplemental']=support
        common['assert_same_running'](owners,census)
        fit.update(census=reply,roster_release=basis['current_release'],verification_roster=basis['verification_roster'],
                   owners=owners,periodic_guards=sorted(guards),memory_bytes=5<<30,evidence_bytes=a['EVIDENCE'])
        if mode=='quote':
            return dict(basis=basis,fit=fit,admission_issued=False)
        assert mode=='admit'
        assert h['reference'](basis['current_release']['path'])==basis['current_release']
        assert h['reference'](RUNTIME/'terminal.json')==basis['terminal']
        admission=h['publish'](STATE/'admission.json',dict(actor=basis['actor'],terminal=basis['terminal'],closure=basis['closure'],
                   verifier=basis['verifier'],dispatch=basis['dispatch'],scope=basis['scope'],transition=operator,
                   original_roster_release=basis['old_release'],fit=fit,publication_authorized=False))
        h['run']('systemd-run','--quiet','--service-type=exec','--unit='+a['UNIT'],*('--property='+v for v in OPTS),
                 '--','/usr/bin/python3','-IB',basis['actor']['path'],'verify',admission['sha256'])
        return dict(admission=admission,owner=h['props'](a['UNIT'],'Id,InvocationID,MainPID,AllowedCPUs,MemoryMax'),collection=a['COLLECTION'])

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation',choices=['source','quote','admit'])
    print(json.dumps(run(parser.parse_args().operation),sort_keys=True,indent=2))
