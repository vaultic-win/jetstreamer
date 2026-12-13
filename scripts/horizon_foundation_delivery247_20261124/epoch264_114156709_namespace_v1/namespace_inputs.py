"""Exact readonly mounts and independent current V4 fixture source binding."""
from pathlib import Path
import hashlib,json,re,runpy,stat
HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE/'controls.py'));C=H['C'];bound=H['bound']
FIELDS=('device','inode','size','mtime_ns','ctime_ns','uid','gid','mode')
FLAGS={'ro','nosuid','nodev','noexec'}
def metadata(path):
    p=Path(path);s=p.lstat();assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1
    return dict(device=s.st_dev,inode=s.st_ino,size=s.st_size,ctime_ns=s.st_ctime_ns,mtime_ns=s.st_mtime_ns,uid=s.st_uid,gid=s.st_gid,mode=stat.S_IMODE(s.st_mode))
def validate_identity(expected,actual):
    assert all(type(expected[k]) is int and expected[k]==actual[k] for k in FIELDS)
    plan=bound(H['ref'](HERE/'namespace-plan.json'));d=plan['profile']
    rows=[r for r in [*d['readonly_bindings'],d['worker_binding']] if r['path']==expected['path']]
    assert len(rows)==1 and rows[0]==expected
    assert len(d['readonly_bindings'])==7 and d['worker_binding']['sha256']=='88581898fb68efa52bbb2415eeb0c229c68d32cd36ee40d124c87761ba2b7486'
def validate_mount(expected,actual,flags):validate_identity(expected,actual);assert FLAGS<=set(flags)
def validate_cli_layout(profile,directories):
    run=Path(profile['run_root']);assert profile['environment']['JETSTREAMER_PRIVATE_RUN_ROOT']==str(run/'state') and profile['argv'][2]==str(run/'ledger')
    names=[str(run),*[str(run/n) for n in ('ledger','state','scratch','output','observer')]];assert set(directories)==set(names)
    for path in names:
        r=directories[path];assert r['directory'] is True and r['symlink'] is False and r['uid']==r['gid']==1000 and r['mode']==0o700 and r['device']==directories[str(run)]['device']
    return directories
def cli_layout(profile):
    run=Path(profile['run_root']);out={}
    for p in [run,*[run/n for n in ('ledger','state','scratch','output','observer')]]:
        s=p.lstat();assert p.resolve()==p
        out[str(p)]=dict(directory=stat.S_ISDIR(s.st_mode),symlink=stat.S_ISLNK(s.st_mode),uid=s.st_uid,gid=s.st_gid,mode=stat.S_IMODE(s.st_mode),device=s.st_dev,inode=s.st_ino)
    return validate_cli_layout(profile,out)
def validate_profile(d,candidate,phase):
    run=C['ROOTS'][phase];kit=C['KITS'][phase]
    assert d['run_root']==str(run) and d['unit']==C['UNITS'][phase] and d['backend']=='solana-v1.7.15'
    assert d['node']==candidate['node'] and d['worker']==candidate['worker'] and d['parent_build']==C['PARENT_BUILD']
    assert d['source_revision']=='4dc85f96a3e9eda88cd9c162a78364851a2389c0'
    assert d['checkpoint_chain']==[candidate[k] for k in ('cold','older_intermediate','intermediate','seam')]
    assert len(d['readonly_bindings'])==7 and d['last_slot']==114156709 and d['first_slot']==114128537
    for original,current in zip(candidate['held_inputs'],d['readonly_bindings'],strict=True):
        assert {k:v for k,v in original.items() if k!='destination'}=={k:v for k,v in current.items() if k!='destination'}
        suffix=Path(original['destination']).relative_to('/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v3')
        assert current['destination']==str(run/suffix)
    assert d['checkpoint_names']['path']==str(kit/'epoch-hashes.txt') and d['checkpoint_names']['sha256']==candidate['checkpoint_names']['sha256']
    assert d['argv']==[d['node']['path'],'264',str(run/'ledger'),'--verify','--snapshot-archive='+d['readonly_bindings'][0]['destination'],'--epoch-hashes='+str(kit/'epoch-hashes.txt'),'--qualification-end-slot=114156709','--horizon-output='+str(run/'output/epoch-264-slots-114128537-114156709.jet'),'--replay-scratch='+str(run/'scratch')]
    assert d['production_admitted'] is d['publication_authorized'] is False
    assert d['worker_binding']['destination']==str(run/'ledger/historical-worker') and d['worker_binding']['path']==d['worker']['path']
    assert d['worker_binding']['sha256']==d['worker']['sha256'] and d['worker_binding']['size']==6511712
    env=d['environment'];assert env['JETSTREAMER_HISTORICAL_WORKER_V1_7_15']==d['worker_binding']['destination']
    assert env['JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST']==str(kit/'slot-ranges.json') and env['JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256']==d['slot_ranges']['sha256']
    assert env['JETSTREAMER_PRIVATE_RUN_ROOT']==str(run/'state') and env['TMPDIR']==str(run/'scratch') and env['CLOUDSDK_CONFIG']==str(run/'scratch/empty-gcloud')
    assert env['JETSTREAMER_ENFORCE_ARCHIVE_HASH']==env['JETSTREAMER_VERIFY_SNAPSHOTS']=='1' and env['JETSTREAMER_SKIP_SNAPSHOT_VERIFY']=='0'
    assert d['guard']['sha256']=='12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9'
    route=d['worker_execution_route'];assert route['probe_helper']==H['ref'](kit/'worker_exec_probe.py')
    assert route['probe_protocol_frames']==0 and route['probe_maximum_copy_bytes']==8<<20 and route['probe_maximum_seconds']==5 and route['source_mount_noexec'] is True
    assert route['method']=='hash-copy-then-exec' and route['parent_source_manifest']==C['PARENT_SOURCES'] and route['parent_historical_source_sha256']=='e28b138160422cfefdd03ac09d7fe91c06c6b6a8c1c9b8b78e57b725045b5a6d'
    return d

def validate_seal(manifest,seal,binding,hashes):
    assert set(binding['operator_hashes'])==set(C['OPERATOR_FILES'])
    members=seal['members'];names=[r['name'] for r in members]
    assert len(names)==len(set(names)) and set(names)==set(manifest['files'])|{'package.json'}
    assert set(hashes)==set(names)
    for row in members:
        name=row['name'];assert Path(name).name==name and name not in ('.','..')
        assert row['mode']=='0444' and row['bytes']>0 and hashes[name]==row['sha256']
        if name!='package.json':assert row['sha256']==manifest['files'][name]
    for name,digest in binding['operator_hashes'].items():assert manifest['files'][name]==digest==hashes[name]

def package(kit,phase):
    assert HERE==kit==C['KITS'][phase]
    manifest=bound(H['ref'](kit/'package.json'));seal=bound(H['ref'](kit/'deployment-seal-receipt.json'))
    assert manifest['schema']=='foundation-264-114156709-namespace-package-v1' and manifest['phase']==phase and manifest['destination']==str(kit)
    assert seal['schema']=='jetstreamer-sealed-deployment-receipt-v1' and seal['destination']==str(kit)
    assert seal['sealer_sha256']=='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
    assert {r['name'] for r in seal['members']}==set(manifest['files'])|{'package.json'}
    for row in seal['members']:
        path=kit/row['name'];st=path.lstat()
        assert path.resolve()==path and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==0 and stat.S_IMODE(st.st_mode)==0o444
        assert row['mode']=='0444' and row['bytes']>0 and H['ref'](kit/row['name'])['sha256']==row['sha256']
        if row['name']!='package.json':assert row['sha256']==manifest['files'][row['name']]
    binding=bound(H['ref'](kit/'source-binding.json'));plan=bound(H['ref'](kit/'namespace-plan.json'))
    assert binding['schema']=='foundation-264-114156709-namespace-source-binding-v1' and plan['phase']==phase
    assert plan['production_assignment']==C['assignment']() and plan['source']==binding['candidate'] and plan['source_acceptance']==binding['acceptance']
    assert binding['production_admitted'] is binding['publication_authorized'] is False
    validate_seal(manifest,seal,binding,{row['name']:H['ref'](kit/row['name'])['sha256'] for row in seal['members']})
    for key in ('namespace_qualified','copied_worker_eof_qualified','production_admitted','publication_authorized'):assert plan[key] is False
    generator=runpy.run_path(str(kit/'prepare.py'))
    assert manifest['donors']==generator['DONORS'][phase]
    for name in ('fixture.py','mount_namespace.py','guard_proof.py','worker_exec_probe.py'):
        expected=generator['transform'](phase,name,generator['donor'](phase,name))
        assert hashlib.sha256(expected).hexdigest()==manifest['files'][name]
    candidate=C['source'](binding,bound);H['published'](binding)
    d=validate_profile(plan['profile'],candidate,phase)
    assert d['source']==binding['candidate'] and d['source_acceptance']==binding['acceptance']
    assert bound(d['slot_ranges'])==C['manifest'](candidate,C['ROOTS'][phase]) and H['ref'](kit/'epoch-hashes.txt')==d['checkpoint_names']
    return binding,plan,d

def authenticate_controls(binding):return H['authenticate'](binding)
def negative_receipt(digest,binding):
    r=C['ref'](C['KITS']['workerless']/'verified-drain.json',digest);d=bound(r);scope=bound(d['fixture_scope']);result=bound(d['stdout'])
    assert d['schema']=='foundation-264-114156709-workerless-namespace-drain-v1'
    assert d['fixture_drained'] is d['namespace_preflight_passed'] is d['privileges_dropped'] is True
    assert d['worker_started'] is d['copied_worker_eof_qualified'] is d['production_admitted'] is d['publication_authorized'] is False
    assert d['source_acceptance']==binding['acceptance'] and d['source_candidate']==binding['candidate']
    for key,name in [('runner','fixture.py'),('mount_helper','mount_namespace.py'),('guard_copy_helper','guard_proof.py')]:assert d[key]==H['ref'](C['KITS']['workerless']/name)
    assert d['parent']==scope['profile']['node'] and d['worker']==scope['profile']['worker']
    assert scope['profile']['source']==binding['candidate'] and scope['profile']['run_root']==str(C['ROOTS']['workerless']) and scope['profile']['unit']==C['UNITS']['workerless']
    assert result['scope']==d['fixture_scope']['sha256'] and result['invocation']==d['producer']['InvocationID']
    assert result['exit']==1 and result['kernel_worker_execve_errno']=='EACCES' and result['worker_started'] is False
    assert result['privileges_dropped'] is result['worker_exec_mount_noexec'] is True and result['remount_proof']==d['remount_proof']
    assert result['bound_worker_source_sha256']==scope['profile']['worker']['sha256']
    assert d['pid1_success_cursor'].startswith('s=') and re.fullmatch('[a-f0-9]{32}',d['producer']['InvocationID']) and d['negative_fixture'] is None
    h=H['helper']()
    for unit in (C['UNITS']['workerless'],C['UNITS']['workerless'].replace('.service','-guard.service')):h['drained'](unit)
    assert h['clean_success'](C['UNITS']['workerless'],d['producer']['InvocationID'],scope['boot_id'].replace('-',''))==d['pid1_success_cursor']
    return r
