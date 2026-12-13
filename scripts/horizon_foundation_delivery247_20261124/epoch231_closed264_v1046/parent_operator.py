"""Separate E231 parent admission using verified E264 closure and the intact V2 compiler."""
from pathlib import Path
import datetime
import fcntl
import hashlib
import json
import os
import re
import runpy
import stat
import subprocess
import sys
import time

if not __debug__:
    raise SystemExit("Assertions must be enabled")

HERE = Path(__file__).resolve().parent
V = Path('/var/lib/jetstreamer')
OPERATOR = V/'horizon231-99958116-parent-after264-dec13-v1'
KIT = V/'horizon231-99958116-retained-parent-build-dec13-v2'
CONTROL = KIT/'controls'
CLONE = V/'horizon231-99958116-parent-cargo-clone-dec13-v2'
REV = '4826f26fad5f61c30ce99925ff0ea6eaa35c0fab'
OLD_OPERATOR = '47937660b8ad9a92410716e55dbd0d7fe88a22fa'
SOURCE = 'scripts/horizon_foundation_delivery247_20261124/epoch231_closed264_v1046/'
FILES = ('parent_operator.py', 'current266.py', 'prepare_operator.py')
HELPER = '9012c99a370d22bf2bf1c78434841d56b7b4a138ecec5b61fd14c20c1a2ac01b'
SEALER = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
SCHEMA = 'foundation-231-99958116-closed264-operator-v1'
SCOPE = 'foundation231-99958116-parent-readback-dec13-v2.scope'
CPUS = {16, 17}


def pin(path, sha):
    assert re.fullmatch('[0-9a-f]{64}', sha)
    return {'path': str(path), 'sha256': sha}


BINDING = pin(CONTROL/'roster-binding.json', '8f20e3845fe37aa83abeef5d2f1fc36b04419490d956012c88734ecdd3679b20')
SEAL = pin(CONTROL/'deployment-seal-receipt.json', 'd928523c2df2cc0bbfa5303e819e7a9829b6cc3662f882422ecc59ddb628b166')
CUSTODY = pin(CLONE/'custody.json', 'f65b3bfc04a174affd7a3a10a5c9be46836f86a9088206b33776b1b41881039e')


def read_locked(path, sha=None):
    p = Path(path)
    s = p.lstat()
    assert p.resolve(strict=True) == p and stat.S_ISREG(s.st_mode)
    assert s.st_uid == 0 and s.st_nlink == 1 and not s.st_mode & 0o222 and 0 < s.st_size <= 16 << 20
    raw = p.read_bytes()
    assert s == p.lstat() and (sha is None or hashlib.sha256(raw).hexdigest() == sha)
    return raw


def json_ref(reference):
    return json.loads(read_locked(reference['path'], reference['sha256']))


def seal_fields(seal, destination, expected):
    assert seal['schema'] == 'jetstreamer-sealed-deployment-receipt-v1'
    assert seal['destination'] == str(destination) and seal['sealer_sha256'] == SEALER
    assert all(seal[k] is False for k in ('publication_authorized','replay_launch_authorized','r2_mutations','remote_mutations'))
    assert len(seal['members']) == len(expected)
    assert {m['name']: m['sha256'] for m in seal['members']} == expected
    for m in seal['members']:
        assert m['mode'] == ('0555' if m['name']=='parent-link.py' else '0444')
        assert 0 < m['bytes'] <= 16 << 20


def previous_fields(binding, seal):
    assert binding['schema'] == 'foundation-231-99958116-parent-compiler-binding-v1'
    assert binding['operator_revision'] == OLD_OPERATOR and binding['parent_revision'] == REV
    assert binding['compiler_started'] is False and binding['released_custody'] == CUSTODY
    assert binding['maximum_seconds'] == 900 and binding['postexit_allowance_seconds'] == 180
    assert len(binding['controls']) == 46 and len(binding['operator_sources']) == 51
    assert set(binding['metadata_files']) == {'compiler-manifest.json','verified-worker-input.json'}
    members = binding['controls'] | binding['metadata_files'] | {'roster-binding.json': BINDING}
    assert len(members) == 49
    for name, ref in members.items():
        assert Path(name).name == name and ref == pin(CONTROL/name, ref['sha256'])
    seal_fields(seal, CONTROL, {name:r['sha256'] for name,r in members.items()})
    return members


def verify_members(directory, seal):
    for m in seal['members']:
        p = directory/m['name']
        assert len(read_locked(p, m['sha256'])) == m['bytes']
        assert stat.S_IMODE(p.stat().st_mode) == int(m['mode'], 8)


def donor():
    binding, original = json_ref(BINDING), json_ref(SEAL)
    previous_fields(binding, original)
    verify_members(CONTROL, original)
    launch = runpy.run_path(str(CONTROL/'launch.py'))
    common, base = launch['M'], launch['Q']
    assert common['CONTROL'] == CONTROL and common['REV'] == REV
    assert common['CLONE'] == CLONE and common['MAXIMUM'] == 900
    assert base['HERE'] == CONTROL and not base['CHECKOUT'] and base['CPUS'] == CPUS
    assert binding['release'] == base['RELEASE'] and binding['report_completion'] == base['FIRST']
    assert len(base['FILES']) == 22
    assert all(binding['controls'][n] == pin(CONTROL/n, sha) for n, sha in base['FILES'].items())
    clone = common['bound'](CUSTODY)
    assert clone['invocation_id'] == 'b1618e046b8b46b89b94d6cf11e69993'
    assert (clone['image']['device'], clone['image']['inode']) == (66305, 110460681)
    assert clone['image']['filesystem_uuid'] == common['IMAGE_UUID']
    return binding, launch


def git(repo, *args):
    return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(repo),
                                    '-C',str(repo),*args])


def published(repo, revision):
    assert re.fullmatch('[a-f0-9]{40}', revision)
    tip = git(repo,'rev-parse','refs/remotes/origin/account-updates^{commit}').decode().strip()
    assert tip == git(repo,'ls-remote','origin','refs/heads/account-updates').decode().split()[0]
    git(repo,'merge-base','--is-ancestor',revision,tip)
    result = {}
    for name in FILES:
        path = SOURCE+name
        raw = git(repo,'show',revision+':'+path)
        assert raw == git(repo,'show',tip+':'+path)
        result[name] = hashlib.sha256(raw).hexdigest()
    assert result['current266.py'] == HELPER
    return result


def transition(binding, files, source, revision, helper):
    assert set(source) == set(FILES) and source['current266.py'] == HELPER
    assert len(files) == 22 and 'current266.py' in files and 'pricing.py' in files
    retained = {k:v for k,v in files.items() if k != 'current266.py'}
    assert all(binding['controls'][name] == pin(CONTROL/name, digest) for name,digest in retained.items())
    return dict(schema=SCHEMA, original_binding=BINDING, original_seal=SEAL, clone=CUSTODY,
                compiler_revision=REV, operator_revision=revision, source=source,
                controls=retained | {k:source[k] for k in ('parent_operator.py','current266.py')},
                release=binding['release'], history=helper['V1046'], verified264=helper['CLOSURE264'],
                compiler_started=False, replay_admitted=False, publication_authorized=False)


def checked_operator(sha):
    assert os.geteuid()==0 and HERE==OPERATOR and Path(__file__).resolve()==OPERATOR/'parent_operator.py'
    reference = pin(HERE/'transition.json', sha)
    tr = json_ref(reference)
    binding, launch = donor()
    repo = Path(launch['M']['CONFIG']['operator_checkout'])
    src = published(repo, tr['operator_revision'])
    seal_path = HERE/'deployment-seal-receipt.json'
    raw = read_locked(seal_path)
    seal = json.loads(raw)
    seal_fields(seal, HERE, tr['controls'] | {'transition.json': sha})
    assert tr['controls']['current266.py'] == HELPER
    assert tr['controls']['parent_operator.py'] == src['parent_operator.py']
    assert {k:v for k,v in tr['controls'].items() if k!='parent_operator.py'} == dict(
        launch['Q']['FILES'], **{'current266.py': HELPER})
    verify_members(HERE, seal)
    helper = runpy.run_path(str(HERE/'current266.py'))
    assert helper['P']['CPUS'] == CPUS and helper['RELEASE'] == launch['Q']['RELEASE']
    assert tr == transition(binding, launch['Q']['FILES'], src, tr['operator_revision'], helper)
    assert helper['verification264'](launch['M']['bound']) == tr['verified264']
    witness = dict(transition=reference, seal=pin(seal_path, hashlib.sha256(raw).hexdigest()),
                   actor=pin(HERE/'parent_operator.py', src['parent_operator.py']),
                   original_binding=BINDING, original_seal=SEAL, clone=CUSTODY, verified264=tr['verified264'])
    return binding, launch, helper, witness


def closed_binding(J, read):
    previous = read(read(J['HISTORY'])['configuration'])['joint_91692166']['activation']
    args = [previous[k]['sha256'] for k in J['A']['KEYS']]
    prior = dict(schema='foundation-227-eof5-joint-controls-binding-v2',
                 activation=J['A']['arguments'](*args),release=J['G']['PRIOR_RELEASE'])
    return J['checked'](J['binding'](prior))


def review_pair(Q, J, report, root, common):
    report_history,trusted,RELEASE = (Q[name] for name in ('report_history','trusted','RELEASE'))
    read = common['bound']
    version = report_history(report, read)
    pair = J['validate'](closed_binding(J, read),report,root,read,trusted,common['success'])
    assert pair['version'] == version
    assert pair['scope_bindings']['roster_release'] == RELEASE
    assert pair['roster'] == read(RELEASE)['roster']
    assert pair['publication_authorized'] is False
    return pair


def price(Q, J, role, kit, basis, review_pair, report, common, allocation=0):
    CHECKOUT,HERE,DIRECTORIES,RELEASE,window,budget,F = (Q[name] for name in
        ('CHECKOUT','HERE','DIRECTORIES','RELEASE','window','budget','F'))
    assert J['P']['CPUS']==CPUS==Q['CPUS']
    assert not CHECKOUT and HERE == kit/'controls'
    assert common['CONTROL'] == DIRECTORIES['build']/'controls'
    assert common['CLONE'] == DIRECTORIES['copy']
    assert review_pair['report'] == report and review_pair['scope_bindings']['roster_release'] == RELEASE
    window(role,review_pair,time.time())
    J['J']['fresh'](basis,time.time())
    ram,disk = budget(role,kit,allocation)
    result = F['live'](basis,kit,CPUS,ram,disk)
    J['check_fit'](basis,result,report,common['bound'],CPUS,ram,disk,review_pair,common['props'])
    assert result['registered_controller_227'] is None
    window(role,review_pair,time.time())
    return dict(result,control_pair=review_pair,phase=role,admission_release=RELEASE)


def compile_parent(launch, J, witness, report):
    binding,release=launch['check']()
    M,Q,UNIT,LOCK,IMAGE,ref,props,run,save=(launch[k] for k in
        ('M','Q','UNIT','LOCK','IMAGE','ref','props','run','save'))
    repo=Path(M['CONFIG']['operator_checkout'])
    review=review_pair(Q,J,report,repo,M);deadline=review['deadline']
    binding=binding|dict(report_completion=report,next_routine_not_before_utc=deadline)
    M['check_window'](binding,time.time())
    assert props(UNIT,['LoadState','ActiveState','Job','MainPID'])==dict(LoadState='not-found',ActiveState='inactive',Job='',MainPID='0')
    assert not (KIT/'admission.json').exists() and not list((KIT/'output').iterdir())
    folder=V/('horizon262-foundation-roster-231-99958116-parent-'+str(time.time_ns()))
    census_ref,census=Q['census'](release,folder,M)
    custody=runpy.run_path(str(CONTROL/'custody.py'))
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert review_pair(Q,J,report,repo,M)==review
        c=custody['custody'](binding)
        disk=M['IMAGE_BYTES']-c['image']['allocated_bytes']+M['EVIDENCE']
        assert disk>0
        fit=price(Q,J,'build',KIT,census,review,report,M,c['image']['allocated_bytes'])
        assert fit['persistent_bytes']==disk
        M['check_window'](binding,time.time())
        assert M['worker_binding'](binding['worker_drain'],binding['worker'],binding['worker_recipe'])==binding['worker_binding']
        assert custody['metadata'](IMAGE)=={k:v for k,v in c['image'].items() if k!='filesystem_uuid'}
        custody['no_consumers'](c['image'])
        assert props(UNIT,['LoadState','ActiveState','Job','MainPID'])==dict(LoadState='not-found',ActiveState='inactive',Job='',MainPID='0')
        tc=save(KIT/'target-custody.json',c)
        wb=binding['worker_binding'];linker=ref(CONTROL/'parent-link.py')
        a=dict(schema='foundation-231-99958116-parent-compiler-admission-v1',actor=ref(CONTROL/'build.py'),unit=UNIT,admission_controller=witness,
            report_completion=report,next_routine_not_before_utc=deadline,revision=REV,manifest=ref(CONTROL/'compiler-manifest.json'),target_custody=tc,worker_binding=ref(CONTROL/'verified-worker-input.json'),
            worker=wb['worker'],worker_drain=wb['worker_drain'],source_packet=binding['source_packet'],cpus=[16,17],linker_wrapper=linker,fit=fit,census=census_ref,
            roster_release=binding['release'],target_image=str(IMAGE),time_limit=M['MAXIMUM'],swap_bytes=0,
            hard_memory_bytes=M['MEMORY'],scratch_tmpfs_bytes=8<<30,hard_image_bytes=M['IMAGE_BYTES'],
            executable_and_evidence_limit_bytes=M['EVIDENCE'],publication_authorized=False,replay_admitted=False)
        a_ref=save(KIT/'admission.json',a)
        opts=['AllowedCPUs=16-17','CPUAffinity=16-17','MemoryMax=28G','MemorySwapMax=0','TasksMax=160','RuntimeMaxSec='+str(M['MAXIMUM']),
            'ProtectSystem=strict','ProtectHome=read-only','PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','OOMPolicy=kill','Restart=no',
            'KillMode=control-group','UMask=0077','TemporaryFileSystem=/tmp:size=8G,noswap,mode=1777',f'MountImages={IMAGE}:/work:nosuid,nodev','ReadWritePaths=/work',
            'CapabilityBoundingSet=CAP_DAC_READ_SEARCH','RestrictSUIDSGID=yes',f'ReadWritePaths={KIT}/output',
            f'StandardOutput=append:{KIT}/build.log',f'StandardError=append:{KIT}/build.log']
        J['J']['fresh'](census,time.time());M['check_window'](binding,time.time())
        run('systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*['--property='+v for v in opts],'--','/usr/bin/python3','-IB',CONTROL/'build.py')
        owner=props(UNIT,['MainPID','InvocationID','ControlGroup','AllowedCPUs','MemoryMax','MemorySwapMax'])
        assert int(owner['MainPID'])>0 and owner['AllowedCPUs']=='16-17' and owner['MemoryMax']==str(M['MEMORY']) and owner['MemorySwapMax']=='0'
        print(json.dumps(save(KIT/'launch.json',dict(admission=a_ref,owner=owner,command_properties=opts))))


def reviewed_admission(J, witness, phase, admission, read):
    assert phase in ('build','readback') and admission['admission_controller']==witness
    assert admission['actor']==read(BINDING)['controls']['build.py' if phase=='build' else 'verify-drain.py']
    report=admission['report_completion' if phase=='build' else 'report']
    fit=admission['fit']
    assert fit['phase']==phase and fit['admission_release']==J['RELEASE']
    pair=fit['control_pair']
    assert pair['deadline']==admission['next_routine_not_before_utc']
    assert J['archived'](pair,report,closed_binding(J,read),read)
    assert admission['cpus']==fit['cpus']==[16,17] and fit['siblings']==[80,81]
    assert admission['swap_bytes']==0
    if phase=='build':
        assert admission['unit']=='qa-foundation-231-99958116-retained-parent-build-dec13-v2.service'
        assert admission['revision']==REV and admission['time_limit']==900
        assert admission['hard_memory_bytes']==fit['ram_bytes']==28<<30
        assert admission['roster_release']==J['RELEASE'] and admission['target_image']==str(CLONE/'target.raw')
    else:
        assert admission['unit']==SCOPE and admission['maximum_seconds']==180
        assert admission['memory_bytes']==fit['ram_bytes']==1<<30


def compiled_admission(J, witness, common):
    launch=common['read'](KIT/'launch.json')
    ref=common['ref'](KIT/'admission.json')
    assert launch['admission']==ref
    reviewed_admission(J,witness,'build',common['bound'](ref),common['bound'])
    return ref


def readback(launch, J, witness, report):
    common,Q=launch['M'],launch['Q']
    CONTROLS=CONTROL
    ref=common['ref']
    validate=runpy.run_path(str(CONTROL/'verify-drain.py'))['validate']
    compiled_admission(J,witness,common)
    binding=common['bound'](BINDING)
    release=Q['native'](binding['release'],common['bound'],common['ref'],common['success'])
    repo=Path(common['CONFIG']['operator_checkout'])
    review=review_pair(Q,J,report,repo,common);deadline=review['deadline']
    assert time.time()+180<datetime.datetime.fromisoformat(deadline.replace('Z','+00:00')).timestamp()
    common['no_unit'](common['UNIT'])
    folder=V/('horizon262-foundation-roster-231-99958116-parent-readback-'+str(time.time_ns()))
    census_ref,census=Q['census'](release,folder,common)
    with common['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert review_pair(Q,J,report,repo,common)==review
        fit=price(Q,J,'readback',KIT,census,review,report,common)
        os.sched_setaffinity(0,{16,17})
        scope='foundation231-99958116-parent-readback-dec13-v2.scope'
        owner=common['props'](scope,['InvocationID','ActiveState','ControlGroup','MemoryMax','MemorySwapMax'])
        assert owner['ActiveState']=='active' and owner['MemoryMax']==str(1<<30) and owner['MemorySwapMax']=='0' and owner['ControlGroup']
        assert Path('/proc/self/cgroup').read_text().strip()=='0::'+owner['ControlGroup']
        admission=common['save'](KIT/'readback-admission.json',dict(unit=scope,owner=owner,boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),report=report,census=census_ref,fit=fit,actor=ref(CONTROLS/'verify-drain.py'),admission_controller=witness,cpus=[16,17],memory_bytes=1<<30,swap_bytes=0,maximum_seconds=180,next_routine_not_before_utc=deadline))
        J['J']['fresh'](census,time.time());Q['window']('readback',review,time.time())
        validate(admission)


def confirm(launch, J, witness, drain_sha):
    common=launch['M']
    result=common['bound'](pin(KIT/'verified-drain.json', drain_sha))
    assert result['schema']=='foundation-epoch231-retained-99958116-parent-verified-drain-v2'
    assert result['source_revision']==REV and result['admission']==compiled_admission(J,witness,common)
    assert result['postexit_admission']==common['ref'](KIT/'readback-admission.json')
    postexit=common['bound'](result['postexit_admission'])
    reviewed_admission(J,witness,'readback',postexit,common['bound'])
    assert result['launch']==common['ref'](KIT/'launch.json')
    assert result['invocation']==common['bound'](result['launch'])['owner']['InvocationID']
    assert result['image_filesystem_uuid']==common['IMAGE_UUID']
    common['success'](result['unit'],result['invocation'],result['pid1_success_cursor'],result['boot_id'])
    # Keep the V2 confirmation authority, physical readback gate and receipt schema.
    os.execv('/usr/bin/python3',['/usr/bin/python3','-IB',str(CONTROL/'confirm.py'),drain_sha])


def main(argv):
    assert len(argv)>=2 and argv[0] in ('check','run','readback','confirm')
    action, sha, *args = argv
    assert len(args)=={'check':0,'run':2,'readback':2,'confirm':1}[action]
    binding, launch, helper, witness = checked_operator(sha)
    if action=='check':
        assert launch['check']()[0]==binding
        print(json.dumps(dict(checked=witness,compiler_started=False,admission_issued=False)))
    elif action=='confirm':
        confirm(launch,helper,witness,args[0])
    else:
        report=pin(*args)
        if action=='run':
            compile_parent(launch,helper,witness,report)
        else:
            readback(launch,helper,witness,report)


if __name__=='__main__':
    main(sys.argv[1:])
